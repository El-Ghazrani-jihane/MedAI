"""Tests reproductibles, sans modèle lourd ni serveur Qdrant distant."""
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

import pymupdf
from qdrant_client import QdrantClient, models

from app.knowledge.extraction import extract_all, extract_source, split_blocks, SOURCES
from app.services import qdrant_service as q


class KnowledgeTests(unittest.TestCase):
    def test_chunking(self):
        result = split_blocks(["premier paragraphe", "deuxième paragraphe"], 100)
        self.assertEqual(result, ["premier paragraphe\n\ndeuxième paragraphe"])
        self.assertTrue(all(len(t) <= 40 for t in split_blocks(["mot " * 100], 40)))

    def test_pdf_metadata_and_repeatable_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / next(iter(SOURCES))
            with pymupdf.open() as doc:
                pg = doc.new_page()
                pg.insert_text((50, 50), "Exemple fictif pour le test")
                pg.draw_rect(pymupdf.Rect(50, 100, 200, 200))
                doc.save(path)
            out = root / "output"
            report = extract_source(path, out)
            self.assertEqual(report["status"], "extracted")
            rows = out / report["chunks_file"]
            before = rows.read_text(encoding="utf-8")
            self.assertIn('"clinical_use": false', before)
            self.assertTrue(list(out.rglob("page-0001.png")))
            extract_source(path, out)
            self.assertEqual(rows.read_text(encoding="utf-8"), before)
            # Les deux autres fichiers absents bloquent l'indexation normale.
            with self.assertRaises(RuntimeError):
                extract_all(root, out)

    def test_hybrid_and_separation(self):
        db = QdrantClient(":memory:")
        try:
            q.ensure_collection(db, q.KNOWLEDGE)
            q.ensure_collection(db, q.PROTOCOLS)
            vector = {"dense": [1.0] + [0.0] * 1023, "indices": [10], "values": [1.0]}
            row = {"id": str(uuid4()), "payload": {"status": "unreviewed",
                    "clinical_use": False, "issuer": "ERC", "text": "exemple documentaire"}}
            q.upsert_documents(db, [row], [vector])
            q.upsert_documents(db, [row], [vector])
            self.assertEqual(db.count(q.KNOWLEDGE, exact=True).count, 1)
            self.assertEqual(len(q.search_documents(db, vector, "ERC")), 1)
            self.assertEqual(q.search_documents(db, vector, "IFRC"), [])
            self.assertEqual(q.protocol_candidates(db, vector, "scenario_test", "adulte"), [])
            row["payload"]["status"] = "validated"
            with self.assertRaises(ValueError):
                q.upsert_documents(db, [row], [vector])
            db.upsert(q.PROTOCOLS, [models.PointStruct(
                id=str(uuid4()), vector={"dense": vector["dense"], "sparse": q.sparse(vector)},
                payload={"status":"validated", "fiche_id":"fiche_test", "version":"1",
                         "scenario":"scenario_test", "audience":"adulte", "text":"ne pas exposer"}
            )])
            self.assertEqual(q.protocol_candidates(db, vector, "scenario_test", "adulte"),
                             [{"fiche_id": "fiche_test", "version": "1"}])
            self.assertEqual(q.protocol_candidates(db, vector, "scenario_test", "enfant"), [])
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
