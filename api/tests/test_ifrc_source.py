import tempfile
import unittest
from pathlib import Path

import pymupdf

from app.knowledge.ifrc_source import IFRC_FILENAME, IFRC_PAGE_COUNT, IFRC_SECTIONS, verify_ifrc, extracted_ifrc_digest
from app.knowledge.review_catalog import catalog_fields, review_key


class IFRCSourceTests(unittest.TestCase):
    def fake_pdf(self, path, *, missing_topic=None, count=IFRC_PAGE_COUNT):
        # Aucun contenu clinique ; seuls les titres servent de repères structurels.
        titles = {start: heading for topic, (start, _, heading) in IFRC_SECTIONS.items()
                  if topic != missing_topic}
        with pymupdf.open() as doc:
            for page in range(1, count + 1):
                pg = doc.new_page()
                pg.insert_text((50, 50), titles.get(page, "Document de test non clinique"))
            doc.save(path)

    def test_valid_structure_and_manifest_match(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / IFRC_FILENAME
            self.fake_pdf(path)
            info = verify_ifrc(path, full=True)
            self.assertEqual(info["page_count"], 594)
            self.assertFalse(info["clinical_use"])
            digest = info["source_sha256"]
            manifest = {"sources": [{"issuer": "IFRC", "source": IFRC_FILENAME,
                                     "status": "extracted", "sha256": digest}]}
            self.assertEqual(extracted_ifrc_digest(path.parent, manifest), digest)
            manifest["sources"][0]["sha256"] = "wrong"
            with self.assertRaises(ValueError):
                extracted_ifrc_digest(path.parent, manifest)

    def test_wrong_page_count_and_missing_heading(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / IFRC_FILENAME
            self.fake_pdf(path, count=1)
            with self.assertRaises(ValueError):
                verify_ifrc(path)
            path.unlink()
            self.fake_pdf(path, missing_topic="avc")
            with self.assertRaises(ValueError):
                verify_ifrc(path)

    def test_reference_only_and_exact_local_digest(self):
        digest = "a" * 64
        for topic, (start, end, _) in IFRC_SECTIONS.items():
            for page in (start, end):
                p = {"issuer": "IFRC", "source": IFRC_FILENAME, "page": page,
                     "source_sha256": digest}
                self.assertEqual(catalog_fields(p)["review_keys"], [])
                self.assertEqual(catalog_fields(p, "b" * 64)["review_keys"], [])
                tag = catalog_fields(p, digest)
                self.assertEqual(tag["review_audience"], "referentiel")
                self.assertIn(review_key(topic, "referentiel"), tag["review_keys"])
                p["page"] = 1
                self.assertEqual(catalog_fields(p, digest)["review_keys"], [])

    def test_blocked_manifest_not_used(self):
        self.assertIsNone(extracted_ifrc_digest(Path("/missing"), {"sources": [
            {"source": IFRC_FILENAME, "issuer": "IFRC", "status": "blocked"}]}))
