import json
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from qdrant_client import QdrantClient, models

from app.knowledge.review_catalog import ERC_SHA, CICR_SHA, SCENARIOS, catalog_fields
from app.knowledge.review import export_review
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


if __name__ == "__main__":
    unittest.main()
