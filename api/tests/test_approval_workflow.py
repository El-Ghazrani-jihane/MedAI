"""Tests techniques. Le texte et les clés de test sont fictifs, sans usage clinique."""
import base64
from datetime import date, timedelta
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from pydantic import ValidationError

from app.guardrails import protocols
from app.knowledge.approval_workflow import export_approval_pack, preflight, readiness, worksheet


class ApprovalWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_template_cannot_be_published(self):
        data = worksheet({"scenario": "avc"})
        self.assertEqual(data["steps"], [])
        self.assertFalse(data["clinical_use"])
        with self.assertRaises(ValidationError):
            protocols.Protocol.model_validate(data)

    def test_pack_preserves_annotations_and_sources(self):
        ref = {"issuer": "ERC", "source": "test.pdf", "page": 15, "chunk_id": str(uuid4()),
               "source_sha256": "a" * 64, "page_image": "pages/test.png"}
        def fake_export(db, drafts, output, scenario):
            output.mkdir(parents=True, exist_ok=True)
            (output / "avc.json").write_text(json.dumps({
                "scenario": "avc", "evidence_public": [ref],
                "evidence_contextual_only": [], "evidence_reference_only": [],
            }), encoding="utf-8")
            return {"avc": {"public_candidates": 1}}
        db = Mock()
        with patch.dict(sys.modules, {"app.knowledge.review": SimpleNamespace(export_review=fake_export)}):
            result = export_approval_pack(db, self.root, self.root / "pack", "avc")
            self.assertFalse(result["approval_granted"])
            markdown = self.root / "pack" / "avc.md"
            self.assertIn(ref["chunk_id"], markdown.read_text(encoding="utf-8"))
            self.assertIn(ref["source_sha256"], markdown.read_text(encoding="utf-8"))
            markdown.write_text("Annotations de relecture", encoding="utf-8")
            result = export_approval_pack(db, self.root, self.root / "pack", "avc")
            self.assertEqual(result["scenarios"]["avc"]["files"]["avc.md"], "preserved_existing")
            self.assertEqual(markdown.read_text(encoding="utf-8"), "Annotations de relecture")
        db.upsert.assert_not_called()

    def test_readiness_distinguishes_missing_ambiguous_and_invalid(self):
        db = Mock()
        def matches(db, scenario, victim, audience):
            if scenario != "avc" or victim != "adulte":
                return []
            return [object(), object()] if audience == "grand_public" else [object()]
        with patch.object(protocols, "exact_matches", side_effect=matches), patch.object(
                protocols.Registry, "find", return_value=None):
            result = readiness(db, self.root, self.root / "keys.json")
        self.assertEqual(result["combinations"], 36)
        self.assertEqual(result["combinations_with_verified_selection"], 0)
        self.assertEqual({row["status"] for row in result["coverage"]},
                         {"no_indexed_protocol", "ambiguous_index", "verification_failed"})
        db.upsert.assert_not_called()

    def test_readiness_counts_only_verified_languages(self):
        db = Mock()
        def matches(db, scenario, victim, audience):
            return [object()] if (scenario, victim, audience) == ("avc", "adulte", "grand_public") else []
        def find(scenario, victim, language, subject):
            return object() if language == "fr" else None
        with patch.object(protocols, "exact_matches", side_effect=matches), patch.object(
                protocols.Registry, "find", side_effect=find):
            report = readiness(db, self.root, self.root / "keys.json")
        self.assertEqual(report["language_combinations_verified"], 1)
        self.assertEqual(report["combinations_with_verified_selection"], 1)
        self.assertFalse(report["clinical_certification"])
        db.upsert.assert_not_called()

    def test_signed_preflight_is_read_only_and_rejects_conflicts(self):
        payload = protocols.Protocol.model_validate({
            "fiche_id": "test_fictif", "version": "v1", "scenario": "avc",
            "audience": "grand_public", "victim_group": "adulte",
            "status": "validated", "clinical_use": True, "reviewer": "Test fictif",
            "reviewed_on": date.today().isoformat(),
            "valid_until": (date.today() + timedelta(days=1)).isoformat(),
            "entry_conditions": {"consciousness": ["inconnu"], "breathing_normal": ["inconnu"]},
            "initial_step": "test",
            "steps": [{"id": "test", "text": {"fr": "Texte fictif de test uniquement."},
                       "choices": [], "sources": [{"chunk_id": str(uuid4()),
                                                    "source_sha256": "a" * 64, "page": 1}]}],
        })
        private = Ed25519PrivateKey.generate()
        key_file = self.root / "keys.json"
        key_file.write_text(json.dumps({"test": {"reviewer": payload.reviewer, "public_key":
            base64.b64encode(private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()}}))
        envelope = protocols.SignedProtocol(payload=payload, key_id="test",
                    signature=base64.b64encode(private.sign(protocols.canonical(payload))).decode())
        path = self.root / "test_fictif__v1.json"
        path.write_text(envelope.model_dump_json(), encoding="utf-8")
        db = Mock()
        with patch.object(protocols, "verify_sources") as verify_sources, patch.object(
                protocols, "exact_matches", return_value=[]) as matches:
            result = preflight(db, path, self.root, key_file)
            self.assertFalse(result["publication_performed"])
            verify_sources.assert_called_once_with(db, payload)
            matches.return_value = [SimpleNamespace(id=uuid4(), payload={})]
            with self.assertRaises(ValueError):
                preflight(db, path, self.root, key_file)
            matches.return_value = []
            verify_sources.side_effect = ValueError("Source absente")
            with self.assertRaises(ValueError):
                preflight(db, path, self.root, key_file)
            verify_sources.side_effect = None
            path.write_text(envelope.model_copy(update={"signature": "AAAA"}).model_dump_json(), encoding="utf-8")
            from cryptography.exceptions import InvalidSignature
            with self.assertRaises(InvalidSignature):
                preflight(db, path, self.root, key_file)
        db.upsert.assert_not_called()


if __name__ == "__main__":
    unittest.main()
