"""Test fonctionnel de l'API avec une vraie base SQL SQLite isolée, sans données réelles."""
import tempfile
import unittest
from pathlib import Path
from sqlalchemy import create_engine, select
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from app.main import create_app
from app.services.accounts import AccountStore, users, tokens, conversations
from app.diagnostics import check_accounts_db
from unittest.mock import patch
from app.services.session_store import MemoryStore

ACTION = {"X-MedAI-Action":"1"}
PASSWORD = "mot-de-passe-test-solide"

class Classifier:
    def classify(self, text):
        return "hemorragie", "test"

class NoProtocol:
    def find(self, *args):
        return None

class AccountTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = create_engine("sqlite:///" + str(Path(self.tmp.name)/"test.db"))
        self.accounts = AccountStore(self.engine)
        self.db = QdrantClient(":memory:")
        self.client = self.new_client()

    def new_client(self):
        return TestClient(create_app(store=MemoryStore(), classifier=Classifier(), registry=NoProtocol(),
                                     db=self.db, accounts=self.accounts))

    def tearDown(self):
        self.client.close()
        self.db.close()
        self.engine.dispose()
        self.tmp.cleanup()

    def register(self, client, email):
        r=client.post("/v1/accounts/register", headers=ACTION, json={"email":email,"password":PASSWORD})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertIn("httponly",r.headers["set-cookie"].lower())
        self.assertIn("samesite=strict",r.headers["set-cookie"].lower())
        return r

    def begin(self, client, archive=False, language="fr"):
        r=client.post("/v1/sessions", headers=ACTION, json={"language":language,"save_history":archive})
        self.assertEqual(r.status_code,201,r.text)
        s=r.json()
        return s, "/v1/sessions/"+s["session_id"], {"Authorization":"Bearer "+s["token"]}

    def say(self, client, path, headers, state, text):
        r = client.post(path+"/messages",headers=headers,json={"kind":"text","value":text,"revision":state["revision"]})
        self.assertEqual(r.status_code,200,r.text)
        self.assertIsNone(r.json()["protocol"])
        return r.json()

    def test_guest_no_database_required_and_no_history(self):
        state,path,h=self.begin(self.client)
        self.assertFalse(state["history_saved"])
        self.say(self.client,path,h,state,"Bonjour")
        self.assertFalse(self.accounts._initialized)
        self.assertEqual(self.client.get("/v1/history").status_code,401)
        self.assertEqual(self.client.post("/v1/sessions",headers=ACTION,json={"save_history":True}).status_code,401)

    def test_account_archive_persists_and_is_private(self):
        self.register(self.client,"Witness@Example.test")
        with self.engine.connect() as c:
            u=c.execute(select(users)).mappings().one()
            self.assertEqual(u["email"],"witness@example.test")
            self.assertNotEqual(u["password_hash"],PASSWORD)
            self.assertNotEqual(c.execute(select(tokens.c.digest)).scalar_one(),self.client.cookies.get("medai_account"))
        state,path,h=self.begin(self.client,True)
        self.assertTrue(state["history_saved"])
        state=self.say(self.client,path,h,state,"Il saigne, test@example.test")
        state=self.say(self.client,path,h,state,"oui")
        self.assertTrue(state["scenario_confirmed"])
        self.assertEqual(state["observation_question"],"bleeding_continues")
        for answer in ("oui","oui","C'est un adulte","Il me répond","Il respire normalement"):
            state=self.say(self.client,path,h,state,answer)
            self.assertTrue(state["history_saved"])
        self.assertIn("Bilan",state["message"])
        self.assertEqual(self.client.post(path+"/position",headers=h,json={"latitude":35,"longitude":-6,"revision":state["revision"]}).status_code,200)
        sid=path.split("/")[-1]
        archive=self.client.get("/v1/history/"+sid).json()
        self.assertEqual(len(archive["messages"]),15)
        self.assertNotIn("test@example.test",str(archive))
        self.assertNotIn("latitude",str(archive))
        self.assertEqual(self.client.delete(path,headers=h).status_code,204)
        # Connexion depuis une nouvelle instance API : historique SQL, pas Redis.
        with self.new_client() as second:
            self.assertEqual(second.get("/v1/history/"+sid).status_code,401)
            self.assertEqual(second.post("/v1/accounts/login",headers=ACTION,json={"email":"witness@example.test","password":PASSWORD}).status_code,200)
            self.assertEqual(second.get("/v1/history").json()[0]["id"],sid)
            self.assertEqual(second.get("/v1/history/"+sid).json()["messages"],archive["messages"])
        with self.new_client() as other:
            self.register(other,"other@example.test")
            self.assertEqual(other.get("/v1/history").json(),[])
            self.assertEqual(other.get("/v1/history/"+sid).status_code,404)
            self.assertEqual(other.delete("/v1/history/"+sid,headers=ACTION).status_code,404)
        self.assertEqual(self.client.delete("/v1/history/"+sid).status_code,403)
        self.assertEqual(self.client.delete("/v1/history/"+sid,headers=ACTION).status_code,204)
        self.assertEqual(self.client.get("/v1/history").json(),[])

    def test_account_auth_and_optout(self):
        body={"email":"user@example.test","password":PASSWORD}
        self.assertEqual(self.client.post("/v1/accounts/register",json=body).status_code,403)
        self.register(self.client,body["email"])
        self.begin(self.client,False)
        self.assertEqual(self.client.get("/v1/history").json(),[])
        old=self.client.cookies.get("medai_account")
        self.assertEqual(self.client.post("/v1/accounts/logout",headers=ACTION).status_code,204)
        self.assertEqual(self.client.get("/v1/accounts/me").status_code,401)
        self.client.cookies.set("medai_account",old)
        self.assertEqual(self.client.get("/v1/accounts/me").status_code,401)
        self.assertEqual(self.client.post("/v1/accounts/login",headers=ACTION,json={**body,"password":"incorrect-long-password"}).status_code,401)
        self.assertEqual(self.client.post("/v1/accounts/login",headers=ACTION,json=body).status_code,200)

    def test_account_bearer_without_cookies_and_history(self):
        r=self.register(self.client,"cookie-blocked@example.test")
        token=r.json()["account_token"]
        h={**ACTION,"Authorization":"Bearer "+token}
        self.client.cookies.clear()
        self.assertEqual(self.client.get("/v1/accounts/me",headers=h).json()["email"],"cookie-blocked@example.test")
        started=self.client.post("/v1/sessions",headers=h,json={"save_history":True})
        self.assertEqual(started.status_code,201)
        self.assertTrue(started.json()["history_saved"])
        self.assertEqual(len(self.client.get("/v1/history",headers=h).json()),1)
        self.assertEqual(self.client.get("/v1/history",headers={"Authorization":"Bearer bad"}).status_code,401)
        self.assertEqual(self.client.post("/v1/accounts/logout",headers=h).status_code,204)
        self.assertEqual(self.client.get("/v1/accounts/me",headers=h).status_code,401)
        login=self.client.post("/v1/accounts/login",headers=ACTION,json={"email":"cookie-blocked@example.test","password":PASSWORD})
        self.client.cookies.clear()
        self.assertEqual(len(self.client.get("/v1/history",headers={**ACTION,"Authorization":"Bearer "+login.json()["account_token"]}).json()),1)

    def test_logout_revokes_archive_but_keeps_emergency_session(self):
        registered=self.register(self.client,"active@example.test").json()
        auth={**ACTION,"Authorization":"Bearer "+registered["account_token"]}
        state,path,h=self.begin(self.client,True)
        self.assertTrue(state["history_saved"])
        state=self.say(self.client,path,h,state,"Simulation")
        self.assertTrue(state["history_saved"])
        self.assertEqual(self.client.post("/v1/accounts/logout",headers=auth).status_code,204)
        self.assertEqual(self.client.get("/v1/accounts/me",headers=auth).status_code,401)
        state=self.say(self.client,path,h,state,"oui")
        self.assertFalse(state["history_saved"])
        new=self.client.post("/v1/accounts/login",headers=ACTION,json={"email":"active@example.test","password":PASSWORD}).json()
        archive=self.client.get("/v1/history/"+state["session_id"],headers={"Authorization":"Bearer "+new["account_token"]}).json()
        self.assertEqual(len(archive["messages"]),3)
        self.assertEqual(self.client.get(path,headers=h).status_code,200)

    def test_archive_deletion_does_not_reappear(self):
        self.register(self.client,"user@example.test")
        state,path,h=self.begin(self.client,True)
        self.assertEqual(self.client.delete("/v1/history/"+state["session_id"],headers=ACTION).status_code,204)
        state=self.say(self.client,path,h,state,"Bonjour")
        self.assertFalse(state["history_saved"])
        self.assertEqual(self.client.get("/v1/history").json(),[])

    def test_account_db_diagnostic_removes_rows(self):
        check_accounts_db(self.engine)
        with self.engine.connect() as conn:
            self.assertEqual(conn.execute(select(users)).all(), [])
            self.assertEqual(conn.execute(select(conversations)).all(), [])
            self.assertEqual(conn.execute(select(tokens)).all(), [])

    def test_history_failure_never_blocks_guest_or_dialogue(self):
        self.register(self.client,"user@example.test")
        state,path,h=self.begin(self.client,True)
        with patch.object(self.accounts,"archive_turn",side_effect=RuntimeError("database unavailable")):
            state=self.say(self.client,path,h,state,"Simulation")
            self.assertFalse(state["history_saved"])
            self.assertEqual(state["mode"],"clarify")
        self.assertTrue(self.say(self.client,path,h,state,"oui")["scenario_confirmed"])

    def test_declared_form_produces_answer_and_archive(self):
        self.register(self.client,"user@example.test")
        state,path,h=self.begin(self.client,True)
        r=self.client.post(path+"/observations",headers=h,json={"victim":"adulte","consciousness":"oui","breathing_normal":"oui","circumstances":"confidential note","revision":state["revision"]})
        self.assertEqual(r.status_code,200)
        self.assertIn("Bilan",r.json()["message"])
        self.assertTrue(r.json()["history_saved"])
        self.assertNotIn("confidential note",str(self.client.get("/v1/history/"+state["session_id"]).json()))
        self.assertIsNone(r.json()["protocol"])

    def test_clinical_step_not_replayed_in_history(self):
        from app.schemas.agent import SessionState
        from app.agent.graph import now, public_view
        owner = self.accounts.register("fixture@example.test", PASSWORD)
        state = SessionState(id="00000000-0000-0000-0000-000000000001",language="fr",created_at=now(),history_owner=owner["id"])
        self.accounts.archive_start(owner["id"],state,public_view(state))
        state.revision = 1
        self.assertTrue(self.accounts.archive_turn(state,"Choix fictif",{"message":"Étape fictive réservée au test","protocol":{"step_id":"test"}},clinical=True))
        archive = str(self.accounts.detail(owner["id"],state.id))
        self.assertNotIn("Étape fictive réservée au test",archive)
        self.assertNotIn("Choix fictif",archive)
        self.assertIn("Étape clinique non archivée",archive)

    def test_conversation_three_languages(self):
        for lang,confirm,answers in [
            ("fr","oui",["oui","oui","C'est un adulte","Il me répond","Il respire normalement"]),
            ("ar","نعم",["نعم","نعم","شخص بالغ","يستجيب","يتنفس بشكل طبيعي"]),
            ("darija","آه",["آه","آه","راجل كبير","كيجاوب","كيتنفس عادي"]),
        ]:
            state,path,h=self.begin(self.client,language=lang)
            state=self.say(self.client,path,h,state,"Simulation")
            state=self.say(self.client,path,h,state,confirm)
            self.assertTrue(state["subject_question"])
            q=self.client.post(path+"/messages",headers=h,json={"kind":"subject","value":"other","revision":state["revision"]})
            self.assertEqual(q.status_code,200)
            state=q.json()
            for answer in answers:
                state=self.say(self.client,path,h,state,answer)
            self.assertIsNone(state["observation_question"])
            self.assertEqual(state["observations"]["victim"],"adulte")
            self.assertEqual(state["observations"]["consciousness"],"oui")
            self.assertEqual(state["observations"]["breathing_normal"],"oui")
            self.assertEqual(state["mode"],"blocked")

if __name__=="__main__":
    unittest.main()
