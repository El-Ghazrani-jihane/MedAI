"""Contrat vocal : transcription -> message -> confirmation -> bilan, sans clic."""
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from app.main import create_app
from app.services.session_store import MemoryStore
from app.guardrails.privacy import redact

class Classifier:
    def classify(self, text):
        return ("hemorragie", "rule") if "sang" in text else (None, "unknown")

class NoProtocols:
    def find(self, *args):
        return None

class FakeASR:
    def ready(self): return True
    def transcribe(self, audio):
        return {"text": audio.decode(), "confirm_required": True}

class VoiceDialogueTests(unittest.TestCase):
    def setUp(self):
        self.db=QdrantClient(":memory:")
        self.client=TestClient(create_app(store=MemoryStore(), classifier=Classifier(), registry=NoProtocols(), db=self.db, asr=FakeASR()))
        self.state=self.client.post("/v1/sessions", json={"language":"fr"}).json()
        self.path="/v1/sessions/"+self.state["session_id"]
        self.headers={"Authorization":"Bearer "+self.state["token"]}

    def tearDown(self):
        self.client.close()
        self.db.close()

    def speak(self, text):
        r=self.client.post(self.path+"/transcribe", headers=self.headers, files={"audio":("test.wav",text.encode(),"audio/wav")})
        self.assertEqual(r.status_code,200,r.text)
        r=self.client.post(self.path+"/messages",headers=self.headers,json={"kind":"text","value":r.json()["text"],"input_source":"voice","revision":self.state["revision"]})
        self.assertEqual(r.status_code,200,r.text)
        self.state=r.json()
        self.assertIsNone(self.state["protocol"])
        self.assertNotIn("Aucun guidage clinique n’est actif",self.state["message"])
        return self.state

    def test_voice_conversation_confirms_observations_and_generates_bilan(self):
        self.speak("Il perd beaucoup de sang")
        self.assertEqual(self.state["scenario"],"hemorragie")
        self.assertFalse(self.state["scenario_confirmed"])
        self.speak("oui")
        self.assertTrue(self.state["subject_question"])
        self.speak("une autre personne")
        self.assertTrue(self.state["subject_confirmation"])
        self.speak("oui")
        for expected in ("bleeding_continues","visible_wound"):
            self.assertEqual(self.state["observation_question"],expected)
            self.speak("oui")
            self.assertTrue(self.state["voice_confirmation"])
            self.speak("oui")
        self.assertEqual(self.state["observation_question"],"victim")
        self.speak("C'est un adulte")
        self.assertTrue(self.state["voice_confirmation"])
        self.assertEqual(self.state["observations"]["victim"],"inconnu")
        self.speak("non")
        self.assertEqual(self.state["observations"]["victim"],"inconnu")
        self.speak("un adulte")
        self.speak("oui")
        self.assertEqual(self.state["observations"]["victim"],"adulte")
        self.speak("Il me répond")
        self.speak("oui")
        self.speak("Il respire normalement")
        self.speak("oui")
        self.assertIsNone(self.state["observation_question"])
        b=self.client.get(self.path+"/bilan",headers=self.headers).json()
        self.assertEqual((b["victim"],b["consciousness_reported"],b["breathing_normal_reported"]),("adulte","oui","oui"))
        self.assertEqual(b["confirmed_steps"],[])
        self.assertIn("sang",b["circumstances_reported"])

    def test_tts_uses_current_fixed_message_and_revision(self):
        self.speak("Il perd beaucoup de sang")
        with patch("app.services.tts.synthesize",return_value=b"RIFFtest") as say:
            url=self.path+"/reply-audio"
            self.assertEqual(self.client.get(url,params={"revision":0},headers=self.headers).status_code,409)
            self.assertEqual(self.client.get(url,params={"revision":self.state["revision"]}).status_code,401)
            r=self.client.get(url,params={"revision":self.state["revision"]},headers=self.headers)
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.content,b"RIFFtest")
            say.assert_called_once_with(self.state["message"],"fr")

    def test_approved_audio_rejects_stale_revision(self):
        self.speak("Il perd beaucoup de sang")
        url=self.path+"/audio"
        self.assertEqual(self.client.get(url,params={"revision":0},headers=self.headers).status_code,409)
        self.assertEqual(self.client.get(url,params={"revision":self.state["revision"]},headers=self.headers).status_code,404)

    def test_pii_patterns(self):
        result=redact("Contact: test@example.test ou +212 612 345 678")
        self.assertIn("[email]",result)
        self.assertIn("[numero]",result)
        self.assertNotIn("example.test",result)
        self.assertNotIn("345",result)
