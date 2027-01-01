"""Parcours réels FastAPI + PDF locaux ; uniquement des données fictives."""
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from app.main import create_app
from app.services.session_store import MemoryStore
from app.services.classifier import Classifier
from app.services.triage_nlp import detect_subject
from app.services.bilan_pdf import render_bilan

class NoProtocols:
    def find(self,*args): return None

class SubjectPDFTests(unittest.TestCase):
    def setUp(self):
        self.db=QdrantClient(":memory:")
        self.classifier=Classifier("http://127.0.0.1:11434","test",interactive_timeout=.05)
        self.client=TestClient(create_app(store=MemoryStore(),classifier=self.classifier,registry=NoProtocols(),db=self.db))
    def tearDown(self):
        self.client.close()
        self.db.close()
        self.classifier._executor.shutdown(wait=True)
    def begin(self,lang="fr"):
        self.s=self.client.post("/v1/sessions",json={"language":lang}).json()
        self.path="/v1/sessions/"+self.s["session_id"]
        self.headers={"Authorization":"Bearer "+self.s["token"]}
    def turn(self,text,kind="text",source="text"):
        r=self.client.post(self.path+"/messages",headers=self.headers,json={"kind":kind,"value":text,"input_source":source,"revision":self.s["revision"]})
        self.assertEqual(r.status_code,200,r.text)
        self.s=r.json()
        self.assertIsNone(self.s["protocol"])
        return self.s

    def test_self_burn_no_third_person_questions_and_download(self):
        self.begin()
        self.turn("Je me suis brûlée la main")
        self.assertEqual(self.s["subject"],"self")
        self.assertEqual(self.s["scenario"],"brulure")
        self.assertIn("vous-même",self.s["message"])
        self.turn("oui")
        self.assertEqual(self.s["observation_question"],"burn_chemical_electric")
        self.turn("non")
        self.assertEqual(self.s["observation_question"],"burn_blisters")
        self.turn("non")
        self.assertEqual(self.s["observation_question"],"victim")
        self.assertIn("Êtes-vous",self.s["message"])
        self.assertNotIn("nourrisson",[o["id"] for o in self.s["observation_options"]])
        self.turn("Je suis adulte")
        self.assertIsNone(self.s["observation_question"])
        self.turn("Je respire normalement")
        self.assertIsNone(self.s["observation_question"])
        self.assertIn("brûlure",self.s["message"])
        r=self.client.get(self.path+"/bilan",headers=self.headers)
        b=r.json()
        self.assertEqual((b["subject"],b["scenario_reported"],b["victim"],b["consciousness_reported"],b["breathing_normal_reported"]),("self","brulure","adulte","inconnu","oui"))
        url=self.path+"/bilan/pdf"
        self.assertEqual(self.client.get(url,params={"revision":self.s["revision"]}).status_code,401)
        self.assertEqual(self.client.get(url,headers={"Authorization":"Bearer "+"x"*43},params={"revision":self.s["revision"]}).status_code,404)
        self.assertEqual(self.client.get(url,headers=self.headers,params={"revision":0}).status_code,409)
        response=self.client.get(url,headers=self.headers,params={"revision":self.s["revision"]})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.headers["content-type"],"application/pdf")
        self.assertIn("attachment",response.headers["content-disposition"])
        self.assertEqual(response.headers["cache-control"],"no-store")
        self.assertTrue(response.content.startswith(b"%PDF-"))
        self.assertGreater(len(response.content),10000)

    def test_unknown_subject_ask_then_decline(self):
        self.begin()
        self.turn("Brûlure")
        self.turn("oui")
        self.assertTrue(self.s["subject_question"])
        self.assertIsNone(self.s["observation_question"])
        self.assertEqual([o["id"] for o in self.s["subject_options"]],["self","other","unknown"])
        self.turn("Je ne sais pas")
        self.assertFalse(self.s["subject_question"])
        self.assertEqual(self.s["subject"],"unknown")
        self.assertEqual(self.s["observation_question"],"burn_chemical_electric")

    def test_cross_subject_resets_facts(self):
        self.begin()
        self.turn("Mon frère saigne")
        self.assertEqual(self.s["subject"],"other")
        self.turn("oui")
        self.turn("oui")  # saignement persistant
        self.turn("oui")  # plaie visible
        self.turn("adulte")
        self.assertEqual(self.s["observation_question"],"consciousness")
        self.turn("Il me répond")
        self.turn("Je me suis brûlée")
        self.assertTrue(self.s["subject_question"])
        self.assertEqual(self.s["observations"]["victim"],"inconnu")
        self.assertEqual(self.s["observations"]["consciousness"],"inconnu")
        self.assertIsNone(self.s["scenario"])
        self.turn("moi-même")
        self.assertEqual(self.s["subject"],"self")
        self.assertNotEqual(self.s["observation_question"],"consciousness")

    def test_mixed_subjects_reset_previous_facts(self):
        self.begin()
        self.turn("Mon frère saigne")
        self.turn("oui")
        self.turn("oui")  # saignement persistant
        self.turn("oui")  # plaie visible
        self.turn("adulte")
        self.turn("Il me répond")
        self.turn("Je me suis brûlée et mon frère saigne")
        self.assertTrue(self.s["subject_question"])
        self.assertEqual(self.s["subject"],"unknown")
        self.assertEqual(self.s["observations"]["victim"],"inconnu")
        self.assertEqual(self.s["observations"]["consciousness"],"inconnu")
        self.assertIsNone(self.s["scenario"])

    def test_self_distress_is_not_cardiac_diagnosis(self):
        self.begin()
        with patch.object(self.classifier,"_remote",side_effect=AssertionError("No model needed")):
            self.turn("Je n'arrive pas à respirer")
            self.assertEqual(self.s["subject"],"self")
            self.assertEqual(self.s["classification"],"distress")
            self.assertIsNone(self.s["scenario"])
            self.assertEqual(self.s["observation_question"],"breathing_normal")

    def test_voice_arabic_and_darija_self_requires_confirmation(self):
        for lang,desc,yes,role,age,breathe in (
            ("ar","أنا أنزف","نعم","أنا المصاب","بالغ","أتنفس بشكل طبيعي"),
            ("darija","كيخرج ليا الدم","آه","أنا","كبير","كنتنفس عادي"),
        ):
            with self.subTest(lang=lang):
                self.begin(lang)
                self.turn(desc,source="voice")
                self.assertEqual(self.s["subject"],"unknown")
                self.assertEqual(self.s["scenario"],"hemorragie")
                self.turn(yes,source="voice")
                self.assertTrue(self.s["subject_question"])
                self.turn(role,source="voice")
                self.assertTrue(self.s["subject_confirmation"])
                self.turn(yes,source="voice")
                self.assertEqual(self.s["subject"],"self")
                for expected in ("bleeding_continues","visible_wound"):
                    self.assertEqual(self.s["observation_question"],expected)
                    self.turn(yes,source="voice")
                    self.assertTrue(self.s["voice_confirmation"])
                    self.turn(yes,source="voice")
                self.turn(age,source="voice")
                self.assertTrue(self.s["voice_confirmation"])
                self.turn(yes,source="voice")
                self.turn(breathe,source="voice")
                self.assertTrue(self.s["voice_confirmation"])
                self.turn(yes,source="voice")
                self.assertEqual(self.s["observations"]["breathing_normal"],"oui")
                result=self.client.get(self.path+"/bilan/pdf",headers=self.headers,params={"revision":self.s["revision"]})
                self.assertEqual(result.status_code,200)
                self.assertTrue(result.content.startswith(b"%PDF"))

    def test_explicit_subject_parser(self):
        self.assertEqual(detect_subject("Je me suis brûlée"),"self")
        self.assertEqual(detect_subject("Je vois mon père qui saigne"),"other")
        self.assertIsNone(detect_subject("Je me suis brûlée et mon frère saigne"))
        self.assertIsNone(detect_subject("Brûlure"))
        self.assertIsNone(detect_subject("Je ne sais pas"))
        self.assertIsNone(detect_subject("Un enfant"))

    def test_pdf_long_content_paginated(self):
        self.begin("ar")
        b=self.client.get(self.path+"/bilan",headers=self.headers).json()
        b["circumstances_reported"]="معلومات تجريبية "*80
        b["location_reported"]={"latitude":35.0,"longitude":-5.0,"accuracy_m":11.5,"landmark":"حي تجريبي"}
        b["confirmed_steps"]=[{"fiche_id":"test","version":"v1","step_id":str(i),"at":b["generated_at"]} for i in range(100)]
        content=render_bilan(b,"ar")
        self.assertTrue(content.startswith(b"%PDF"))
        # ReportLab emits multiple page objects for a long synthetic annex.
        self.assertGreater(content.count(b"/Type /Page"),2)
