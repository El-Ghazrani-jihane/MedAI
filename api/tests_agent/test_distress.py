"""Régressions des phrases paniquées et de la collecte en contexte."""
import time
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from app.main import create_app
from app.services.session_store import MemoryStore
from app.services.classifier import Classifier
from app.services.triage_nlp import urgent_intent, explicit_observation

class NoProtocols:
    def find(self,*args): return None

class DistressTests(unittest.TestCase):
    def setUp(self):
        self.db=QdrantClient(":memory:")
        self.classifier=Classifier("http://127.0.0.1:11434","test",interactive_timeout=.05)
        self.client=TestClient(create_app(store=MemoryStore(),classifier=self.classifier,registry=NoProtocols(),db=self.db))
    def tearDown(self):
        self.client.close()
        self.db.close()
        self.classifier._executor.shutdown(wait=True)
    def begin(self,language="fr"):
        self.s=self.client.post("/v1/sessions",json={"language":language}).json()
        self.path="/v1/sessions/"+self.s["session_id"]
        self.headers={"Authorization":"Bearer "+self.s["token"]}
    def say(self,text,source="text"):
        r=self.client.post(self.path+"/messages",headers=self.headers,json={"kind":"text","value":text,"input_source":source,"revision":self.s["revision"]})
        self.assertEqual(r.status_code,200,r.text)
        self.s=r.json()
        self.assertIsNone(self.s["protocol"])
        return self.s
    def test_user_exact_phrase_offline_and_progress(self):
        self.begin()
        with patch.object(self.classifier,"_remote",side_effect=AssertionError("No LLM for distress")) as infer:
            t=time.perf_counter()
            s=self.say("Une personne est en train de mourir, aidez-moi !")
            self.assertLess(time.perf_counter()-t,.8)
            self.assertEqual(s["classification"],"distress")
            self.assertTrue(s["urgent_triage"])
            self.assertEqual(s["observation_question"],"consciousness")
            self.assertIn("Appelez les secours",s["message"])
            self.assertNotIn("décrire ce que vous voyez",s["message"])
            self.assertIsNone(s["scenario"])
            self.say("Il ne réagit plus quand je lui parle")
            self.assertEqual(self.s["observations"]["consciousness"],"non")
            self.assertEqual(self.s["observation_question"],"breathing_normal")
            self.say("Il ne respire plus")
            self.assertEqual(self.s["observations"]["breathing_normal"],"non")
            self.assertEqual(self.s["observation_question"],"victim")
            self.say("C'est un adulte")
            self.assertEqual(self.s["scenario"],"arret_cardiaque")
            self.assertFalse(self.s["scenario_confirmed"])
            self.assertIn("Situation possible",self.s["message"])
            self.say("oui")
            self.assertTrue(self.s["scenario_confirmed"])
            self.assertIsNone(self.s["observation_question"])
            self.assertIn("régulateur",self.s["message"])
            infer.assert_not_called()
    def test_fallback_after_ollama_unavailable_does_not_loop(self):
        self.begin()
        with patch.object(self.classifier,"_remote",return_value=(None,"unavailable")):
            self.say("Je ne comprends pas ce qui se passe")
            self.assertTrue(self.s["subject_question"])
            self.say("une autre personne")
            self.assertEqual(self.s["observation_question"],"consciousness")
            self.say("Je suis paniqué et il va mourir")
            self.assertEqual(self.s["observation_question"],"consciousness")
            self.say("Je ne sais vraiment pas")
            self.assertEqual(self.s["observation_question"],"breathing_normal")
            self.assertEqual(self.s["observations"]["consciousness"],"inconnu")
            self.say("Je ne sais pas")
            self.assertEqual(self.s["observation_question"],"victim")
            self.say("adulte")
            self.assertIsNone(self.s["observation_question"])
            self.assertIsNone(self.s["scenario"])
    def test_voice_darija_and_arabic(self):
        for lang,message,yes,answer in [("ar","هذا الشخص سيموت","نعم","لا يستجيب"),("darija","هاد السيد غادي يموت","آه","ما كيجاوبش")]:
            self.begin(lang)
            self.say(message,"voice")
            self.assertEqual(self.s["classification"],"distress")
            self.assertTrue(self.s["subject_question"])
            self.say("شخص آخر" if lang=="ar" else "شي واحد آخر","voice")
            self.assertTrue(self.s["subject_confirmation"])
            self.say(yes,"voice")
            self.say(answer,"voice")
            self.assertTrue(self.s["voice_confirmation"])
            self.assertEqual(self.s["observations"]["consciousness"],"inconnu")
            self.say(yes,"voice")
            self.assertEqual(self.s["observations"]["consciousness"],"non")
            self.assertEqual(self.s["observation_question"],"breathing_normal")
    def test_observation_negation_and_ambiguity(self):
        self.assertIsNone(explicit_observation("breathing_normal","Il respire plus vite"))
        self.assertIsNone(explicit_observation("consciousness","Il ne parle plus"))
        self.assertIsNone(explicit_observation("consciousness","Il ne répond pas mais il répond parfois"))
        self.assertIsNone(explicit_observation("breathing_normal","Je crois qu'il ne respire plus"))
        self.assertEqual(explicit_observation("consciousness","Il ne réagit plus quand je lui parle"),"non")
        self.assertEqual(explicit_observation("breathing_normal","Oui, il respire normalement"),"oui")
