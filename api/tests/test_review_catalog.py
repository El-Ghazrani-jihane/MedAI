import json
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from qdrant_client import QdrantClient, models

from app.knowledge.review_catalog import ERC_SHA, CICR_SHA, SCENARIOS, catalog_fields
from app.knowledge.review import export_review, audit
from app.knowledge.ifrc_source import IFRC_FILENAME
from app.knowledge.extraction import sha256
from app.services import qdrant_service as q


VECTOR = {"dense": [1.0] + [0.0] * 1023, "indices": [7], "values": [1.0]}


def row(page, issuer="ERC", digest=ERC_SHA):
    return {"id": str(uuid4()), "payload": {
        "issuer": issuer, "source_sha256": digest, "source": f"{issuer}.pdf",
        "page": page, "chunk_number": 1, "type": "text", "text": "document synthétique",
        "status": "unreviewed", "clinical_use": False, "page_image": f"pages/{page}.png",
    }}


class ReviewCatalogTests(unittest.TestCase):
    def setUp(self):
        self.db = QdrantClient(":memory:")
        q.ensure_collection(self.db, q.KNOWLEDGE)
        q.ensure_collection(self.db, q.PROTOCOLS)

    def tearDown(self):
        self.db.close()

    def add_legacy(self, rows):
        self.db.upsert(q.KNOWLEDGE, [models.PointStruct(
            id=r["id"], vector={"dense": VECTOR["dense"], "sparse": q.sparse(VECTOR)},
            payload=r["payload"]) for r in rows])

    def test_migration_filters_without_reembedding(self):
        rows = [row(23), row(45), row(31), row(12), row(119, "CICR", CICR_SHA),
                row(257, "CICR", CICR_SHA), row(23, digest="another-edition"),
                row(215, "CICR", CICR_SHA)]
        self.add_legacy(rows)
        before = self.db.retrieve(q.KNOWLEDGE, [r["id"] for r in rows], with_vectors=True)
        report = q.enrich_documents(self.db)
        self.assertEqual(report["documents"], 8)
        self.assertEqual(report["candidats_pages"], 2)
        after = self.db.retrieve(q.KNOWLEDGE, [r["id"] for r in rows], with_vectors=True)
        self.assertEqual({str(r.id): r.vector for r in before}, {str(r.id): r.vector for r in after})
        self.assertEqual(q.enrich_documents(self.db), report)
        hits = q.search_documents(self.db, VECTOR, "ERC", scenario="arret_cardiaque",
                                  focus="reconnaissance")
        self.assertEqual([str(h.id) for h in hits], [rows[0]["id"]])
        self.assertEqual(q.search_documents(self.db, VECTOR, scenario="avc"), [])
        self.assertEqual(q.search_documents(self.db, VECTOR, scenario="brulure"), [])
        self.assertEqual(len(q.search_documents(self.db, VECTOR, scenario="brulure",
                                               audience="secouristes_formes")), 1)
        self.assertEqual(self.db.count(q.PROTOCOLS, exact=True).count, 0)

    def test_resume_only_missing_and_changed(self):
        r, other = row(23), row(24)
        q.upsert_documents(self.db, [r], [VECTOR])
        self.assertEqual(q.pending_documents(self.db, [r, other]), [other])
        changed = {"id": r["id"], "payload": {**r["payload"], "text": "different"}}
        self.assertEqual(q.pending_documents(self.db, [changed]), [changed])

    def test_unknown_fingerprint_no_tag(self):
        self.assertEqual(catalog_fields(row(23, digest="different")["payload"])["review_keys"], [])

    def test_review_workspace_exports_only_matching_documentary_text(self):
        from app.knowledge.review_workspace import export_workspace
        selected = row(23)
        selected["payload"]["text"] = "EXTRAIT SYNTHÉTIQUE DE TEST"
        rejected = row(45)
        rejected["payload"]["text"] = "HORS DU SCÉNARIO"
        q.upsert_documents(self.db, [selected, rejected], [VECTOR, VECTOR])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            drafts = root / "drafts"
            drafts.mkdir()
            (drafts / "arret_cardiaque.json").write_text(json.dumps({
                "scenario": "arret_cardiaque", "status": "draft", "clinical_use": False,
                "steps": [], "approval": None}), encoding="utf-8")
            response = export_workspace(self.db, drafts, root / "workspace", "arret_cardiaque")
            html = Path(response["output"]).read_text(encoding="utf-8")
            payload = json.loads(html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0])
            self.assertFalse(response["clinical_use"])
            self.assertEqual(response["references"], 1)
            self.assertEqual(payload[0]["evidence"][0]["excerpt"], selected["payload"]["text"])
            self.assertEqual(payload[0]["evidence"][0]["chunk_id"], selected["id"])
            self.assertNotIn(rejected["payload"]["text"], html)
            self.assertEqual(self.db.count(q.KNOWLEDGE, exact=True).count, 2)
            self.assertEqual(self.db.count(q.PROTOCOLS, exact=True).count, 0)

    def test_review_is_not_protocol(self):
        q.upsert_documents(self.db, [row(23), row(215, "CICR", CICR_SHA)], [VECTOR, VECTOR])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            drafts = root / "drafts"
            drafts.mkdir()
            for key in SCENARIOS:
                (drafts / f"{key}.json").write_text(json.dumps({
                    "scenario": key, "status": "draft", "clinical_use": False,
                    "steps": [], "approval": None}), encoding="utf-8")
            reports = export_review(self.db, drafts, root / "review")
            self.assertEqual(len(reports), 6)
            self.assertEqual(reports["arret_cardiaque"]["public_candidates"], 1)
            self.assertEqual(reports["brulure"]["public_candidates"], 0)
            self.assertEqual(reports["brulure"]["contextual_candidates"], 1)
            self.assertEqual(reports["avc"]["state"], "public_source_missing")
            evidence = json.loads((root / "review" / "arret_cardiaque.json").read_text())
            self.assertFalse(evidence["clinical_use"])
            self.assertEqual(evidence["steps"], [])
            self.assertEqual(self.db.count(q.PROTOCOLS, exact=True).count, 0)
            (drafts / "avc.json").write_text(json.dumps({"scenario": "avc", "status": "validated",
                                                        "steps": ["unsafe"]}))
            with self.assertRaises(ValueError):
                export_review(self.db, drafts, root / "review", "avc")


    def test_ifrc_reference_separate_and_audit(self):
        digest = "a" * 64
        ifrc = row(366, "IFRC", digest)
        ifrc["payload"]["source"] = IFRC_FILENAME
        stale = row(366, "IFRC", "b" * 64)
        stale["payload"]["source"] = IFRC_FILENAME
        missing = row(288, "IFRC", digest)
        missing["payload"]["source"] = IFRC_FILENAME
        erc = row(23)
        self.add_legacy([ifrc, stale, erc])
        q.enrich_documents(self.db, ifrc_sha=digest)
        self.assertEqual(q.search_documents(self.db, VECTOR, scenario="avc"), [])
        hits = q.search_documents(self.db, VECTOR, scenario="avc", audience="referentiel")
        self.assertEqual([str(h.id) for h in hits], [ifrc["id"]])
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            rows = [ifrc, missing, erc]
            chunks = output / "chunks.jsonl"
            chunks.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            (output / "manifest.json").write_text(json.dumps({
                "complete": True, "chunk_count": len(rows), "chunks_sha256": sha256(chunks)
            }), encoding="utf-8")
            result = audit(self.db, output)
            self.assertEqual(result["knowledge_points"], 3)
            self.assertEqual(result["expected_manifest_points"], 3)
            self.assertEqual(result["present_manifest_points"], 2)
            self.assertEqual(result["missing_manifest_points"], 1)
            self.assertEqual(result["index_state"], "incomplete")
            self.assertEqual(result["protocol_points"], 0)
            self.assertEqual(result["scenario_coverage"]["avc"]["referentiel"], 1)
            self.assertEqual(result["scenario_coverage"]["avc"]["grand_public"], 0)
            self.assertFalse(result["clinical_use"])
            self.assertTrue((output / "audit.json").exists())
            q.upsert_documents(self.db, [missing], [VECTOR], ifrc_sha=digest)
            self.assertEqual(audit(self.db, output)["index_state"], "indexed")
            drafts = output / "drafts"
            drafts.mkdir()
            (drafts / "avc.json").write_text(json.dumps({"scenario": "avc", "status": "draft",
                "clinical_use": False, "steps": [], "approval": None}), encoding="utf-8")
            report = export_review(self.db, drafts, output / "review", "avc")
            self.assertEqual(report["avc"]["state"], "reference_only_to_adapt")
            self.assertEqual(report["avc"]["reference_candidates"], 1)
            result = json.loads((output / "review" / "avc.json").read_text())
            self.assertEqual(result["evidence_public"], [])
            self.assertFalse(result["clinical_use"])
            self.assertEqual(result["steps"], [])
        q.enrich_documents(self.db)
        self.assertEqual(q.search_documents(self.db, VECTOR, scenario="avc", audience="referentiel"), [])


if __name__ == "__main__":
    unittest.main()
