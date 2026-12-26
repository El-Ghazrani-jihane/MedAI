"""Tests du budget d'inférence : sans modèle, réseau ni données de patient."""
import time
import unittest
from threading import Event
from unittest.mock import patch, Mock

from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from app.main import create_app
from app.services.classifier import Classifier, local_classification
from app.services.session_store import MemoryStore

class NoProtocol:
    def find(self, *args):
        return None

class FastClassifierTests(unittest.TestCase):
    def test_french_arabic_darija_rules_fast_and_offline(self):
        classifier = Classifier("http://localhost:11434", "test")
        cases = {
            "Une personne perd beaucoup de sang": "hemorragie",
            "Elle s'est évanouie": "inconscience",
            "Elle s'est brûlée": "brulure",
            "Il ne répond plus": "inconscience",
            "Je pense à un AVC": "avc",
            "Il s'étouffe": "etouffement",
            "Il ne respire plus": "arret_cardiaque",
            "الشخص يُعاني من اختناق": "etouffement",
            "ما كيتنفسش": "arret_cardiaque",
            "كيخرج ليه الدم": "hemorragie",
        }
        with patch.object(classifier, "_remote", side_effect=AssertionError("No inference for clear rules")) as remote:
            for text, expected in cases.items():
                with self.subTest(text=text):
                    self.assertEqual(classifier.classify_interactive(text), (expected, "rule"))
            remote.assert_not_called()
        self.assertIsNone(local_classification("Il respire plus vite"))

    def test_slow_inference_does_not_block_following_rules(self):
        classifier = Classifier("http://localhost:11434", "test", timeout=5, interactive_timeout=0.05)
        release = Event()
        def remote(*args):
            release.wait(2)
            return "hemorragie", "ollama"
        try:
            with patch.object(classifier,"_remote",side_effect=remote) as mocked:
                before=time.perf_counter()
                self.assertEqual(classifier.classify_interactive("Simulation sans description"), (None,"timeout"))
                elapsed=time.perf_counter()-before
                self.assertLess(elapsed,0.5)
                self.assertEqual(classifier.classify_interactive("Autre texte inconnu"), (None,"busy"))
                self.assertEqual(classifier.classify_interactive("Il saigne"),("hemorragie","rule"))
                self.assertEqual(mocked.call_count,1)
        finally:
            release.set()
            classifier._executor.shutdown(wait=True)

    def test_successful_local_model_returns_only_allowed_label(self):
        c = Classifier("http://localhost:11434","test",interactive_timeout=0.5)
        response=Mock()
        response.json.return_value={"message":{"content":'{"scenario":"hemorragie"}'}}
        with patch("app.services.classifier.httpx.Client") as client:
            client.return_value.__enter__.return_value.post.return_value = response
            self.assertEqual(c.classify_interactive("Simulation abstraite"),("hemorragie","ollama"))
            payload=client.return_value.__enter__.return_value.post.call_args.kwargs["json"]
            self.assertEqual(payload["options"]["num_ctx"],2048)
            self.assertFalse(payload["stream"])
            self.assertNotIn("victim",payload["format"]["properties"])
        c._executor.shutdown(wait=True)

    def test_chat_timeout_returns_safe_answer_without_guidance(self):
        c = Classifier("http://localhost:11434","test",interactive_timeout=0.05)
        db = QdrantClient(":memory:")
        with patch.object(c,"_remote",side_effect=lambda *args:(time.sleep(.2) or ("hemorragie","ollama"))):
            try:
                with TestClient(create_app(store=MemoryStore(),classifier=c,registry=NoProtocol(),db=db)) as client:
                    state=client.post("/v1/sessions",json={}).json()
                    path="/v1/sessions/"+state["session_id"]+"/messages"
                    headers={"Authorization":"Bearer "+state["token"]}
                    r=client.post(path,headers=headers,json={"kind":"text","value":"Simulation sans description","revision":state["revision"]})
                    self.assertEqual(r.status_code,200)
                    result=r.json()
                    self.assertEqual(result["classification"],"timeout")
                    self.assertIsNone(result["protocol"])
                    self.assertFalse(result["scenario_confirmed"])
                    self.assertIn("certitude",result["message"])
                    self.assertLess(result["response_ms"],700)
                    self.assertEqual(len(result["scenario_options"]),6)
                    r=client.post(path,headers=headers,json={"kind":"text","value":"Il perd beaucoup de sang","revision":result["revision"]})
                    self.assertEqual(r.json()["classification"],"rule")
                    self.assertEqual(r.json()["scenario"],"hemorragie")
            finally:
                c._executor.shutdown(wait=True)
                db.close()

if __name__=="__main__":
    unittest.main()
