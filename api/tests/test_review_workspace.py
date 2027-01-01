"""Contrôles de l'atelier, uniquement avec du contenu de test non médical."""
from __future__ import annotations

from datetime import date, timedelta
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from pydantic import ValidationError
from app.guardrails.protocols import DraftProtocol, Protocol
from app.knowledge.review_workspace import check_draft, evidence_cards, render_workspace, seed_review_draft


class ReviewWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.ref = {"chunk_id": str(uuid4()), "issuer": "ERC", "source": "test.pdf",
                    "source_sha256": "a" * 64, "page": 12, "category": "grand_public"}
        self.point = SimpleNamespace(id=self.ref["chunk_id"], payload={
            **self.ref, "status": "unreviewed", "clinical_use": False,
            "text": "Extrait documentaire fictif.", "section": "Test"})
        self.payload = {"fiche_id": "test-fictif", "version": "v1", "scenario": "avc",
                        "audience": "grand_public", "victim_group": "adulte",
                        "status": "draft", "clinical_use": False, "reviewer": "Test fictif",
                        "reviewed_on": str(date.today()), "valid_until": str(date.today() + timedelta(days=1)),
                        "entry_conditions": {"consciousness": ["inconnu"], "breathing_normal": ["inconnu"]},
                        "initial_step": "a", "steps": [{"id": "a", "text": {"fr": "Simulation uniquement."},
                            "choices": [], "sources": [{k: self.ref[k] for k in ("chunk_id", "page", "source_sha256")}]}]}

    def test_document_text_and_provenance_are_exact(self):
        result = evidence_cards([self.ref], [self.point])
        self.assertEqual(result[0]["excerpt"], self.point.payload["text"])
        self.assertEqual(result[0]["source_sha256"], self.ref["source_sha256"])
        self.assertEqual(result[0]["category"], self.ref["category"])

    def test_missing_changed_or_clinical_points_refused(self):
        with self.assertRaises(ValueError):
            evidence_cards([self.ref], [])
        for key, value in (("page", 21), ("clinical_use", True), ("status", "validated"), ("source_sha256", "b"*64)):
            with self.subTest(key=key):
                point = SimpleNamespace(id=self.point.id, payload={**self.point.payload, key: value})
                with self.assertRaises(ValueError):
                    evidence_cards([self.ref], [point])

    def test_seeding_reuses_only_existing_proposals_and_matching_refs(self):
        missing = {**self.ref, "chunk_id": str(uuid4())}
        report = {"scenario": "avc", "review_candidate": {"blocks": [
            {"id": "review_a", "wording_proposals_fr": ["Texte fictif."],
             "candidate_source_refs": [self.ref, missing]},
            {"id": "review_b", "source_physical_pages": [12]},
        ]}}
        draft = seed_review_draft(report, evidence_cards([self.ref], [self.point]))
        self.assertEqual(draft["status"], "draft")
        self.assertFalse(draft["clinical_use"])
        self.assertEqual(draft["initial_step"], "")
        self.assertEqual(draft["entry_conditions"]["consciousness"], [])
        self.assertEqual(draft["steps"][0]["text"], {"fr": "Texte fictif."})
        self.assertEqual(len(draft["steps"][0]["sources"]), 1)
        self.assertEqual(draft["steps"][0]["choices"], [])
        self.assertEqual(draft["steps"][1]["text"], {})
        self.assertEqual(draft["steps"][1]["sources"], [])
        with self.assertRaises(ValidationError):
            DraftProtocol.model_validate(draft)

    def test_pdf_text_cannot_escape_embedded_json(self):
        marker = "</script><script>alert(999)</script>"
        html = render_workspace([{"notes": marker}])
        self.assertNotIn(marker, html)
        embedded = html.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(embedded)[0]["notes"], marker)
        self.assertIn("connect-src 'none'", html)
        self.assertNotIn("__MEDAI_REVIEW_DATA__", html)

    def test_structurally_valid_draft_is_never_approved(self):
        draft = DraftProtocol.model_validate(self.payload)
        with self.assertRaises(ValidationError):
            Protocol.model_validate(draft.model_dump())
        db = Mock()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.json"
            path.write_text(json.dumps(self.payload))
            with patch("app.knowledge.review_workspace.verify_sources") as source_check:
                result = check_draft(db, path)
                source_check.assert_called_once()
                self.assertTrue(result["structurally_valid"])
                self.assertFalse(result["publication_performed"])
                self.assertFalse(result["clinical_use"])
                source_check.side_effect = ValueError("Source absente")
                with self.assertRaises(ValueError):
                    check_draft(db, path)
        db.upsert.assert_not_called()

    def test_draft_rejects_invalid_transition_and_validated_flags(self):
        invalid = json.loads(json.dumps(self.payload))
        invalid["steps"][0]["choices"] = [{"id": "test", "labels": {"fr": "Test"}, "next_step": "missing"}]
        with self.assertRaises(ValidationError):
            DraftProtocol.model_validate(invalid)
        with self.assertRaises(ValidationError):
            DraftProtocol.model_validate({**self.payload, "status": "validated", "clinical_use": True})


if __name__ == "__main__":
    unittest.main()
