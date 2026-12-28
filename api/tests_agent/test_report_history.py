"""Journal privé des téléchargements : SQL local, sans contenu médical."""
import re
from urllib.parse import unquote
from uuid import uuid4
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from sqlalchemy import create_engine, inspect, select

from app.main import create_app
from app.services.accounts import AccountStore, report_downloads, saved_reports, conversation_titles
from app.services.session_store import MemoryStore

ACTION = {"X-MedAI-Action":"1"}
HISTORY = "/v1/reports/history"
PASSWORD = "compte-fictif-test-unique"

class NoProtocols:
    def find(self, *args):
        return None

class Rules:
    def classify(self, text):
        return "brulure", "test"

class ReportHistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = create_engine("sqlite:///" + str(Path(self.tmp.name)/"history.db"))
        self.key=Path(self.tmp.name)/'report.key'
        self.accounts = AccountStore(self.engine, self.key)
        self.db = QdrantClient(":memory:")
        self.client = self.new_client()

    def new_client(self, accounts=None):
        return TestClient(create_app(store=MemoryStore(), classifier=Rules(), registry=NoProtocols(),
                                     db=self.db, accounts=accounts or self.accounts))

    def tearDown(self):
        self.client.close()
        self.db.close()
        self.engine.dispose()
        self.tmp.cleanup()

    def register(self, client, email):
        result = client.post("/v1/accounts/register", headers=ACTION, json={"email":email,"password":PASSWORD})
        self.assertEqual(result.status_code,201,result.text)
        return {**ACTION,"Authorization":"Bearer "+result.json()["account_token"]}

    def download(self, client, language="fr"):
        started = client.post("/v1/sessions", headers=ACTION, json={"language":language}).json()
        path="/v1/sessions/"+started["session_id"]
        headers={"Authorization":"Bearer "+started["token"]}
        response=client.get(path+"/bilan/pdf", headers=headers, params={"revision":started["revision"]})
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.content.startswith(b"%PDF-"))
        self.assertEqual(response.headers["cache-control"],"no-store")
        filename=unquote(response.headers["content-disposition"].split("filename*=UTF-8''")[1])
        self.assertTrue(filename.startswith("MedAI - Bilan - "))
        self.assertNotRegex(filename,r"[0-9]{6}")
        self.assertEqual(client.delete(path,headers=headers).status_code,204)
        return f"MedAI-bilan-20000101-000000-{uuid4().hex[:12]}.pdf"  # fixture pour anciennes lignes

    def record(self, client, auth, filename):
        response=client.post(HISTORY,headers=auth,json={"filename":filename})
        self.assertEqual(response.status_code,201,response.text)
        result=response.json()
        self.assertEqual(set(result),{"id","filename","downloaded_at","available"})
        self.assertEqual(result["filename"],filename)
        self.assertTrue(result["downloaded_at"].endswith("+00:00"))
        self.assertFalse(result["available"])
        return result

    def test_guest_pdf_history_does_not_require_database(self):
        name=self.download(self.client)
        self.assertFalse(self.accounts._initialized)
        self.assertEqual(self.client.get(HISTORY).status_code,401)
        self.assertEqual(self.client.post(HISTORY,headers=ACTION,json={"filename":name}).status_code,401)

    def test_records_persist_owner_isolation_and_deletion(self):
        auth=self.register(self.client,"a@example.test")
        one=self.download(self.client)
        two=self.download(self.client,"ar")
        self.assertNotEqual(one,two)
        first=self.record(self.client,auth,one)
        second=self.record(self.client,auth,two)
        self.assertEqual(self.record(self.client,auth,two),second)  # retry, no duplicate
        self.assertEqual(self.client.get(HISTORY,headers=auth).json()["items"],[second,first])
        self.assertEqual(self.client.get(HISTORY+"?limit=1",headers=auth).json(),{"items":[second],"has_more":True})
        self.assertEqual(self.client.get(HISTORY+"?limit=1&offset=1",headers=auth).json(),{"items":[first],"has_more":False})
        with self.engine.connect() as conn:
            self.assertEqual(set(inspect(conn).get_columns(report_downloads.name)[i]["name"] for i in range(4)),{"id","owner_id","filename","downloaded_at"})
            self.assertEqual(len(conn.execute(select(report_downloads)).all()),2)
        with self.new_client(AccountStore(self.engine,self.key)) as other:
            other_auth=self.register(other,"b@example.test")
            self.assertEqual(other.get(HISTORY,headers=other_auth).json()["items"],[])
            self.assertEqual(other.delete(HISTORY+"/"+first["id"],headers=other_auth).status_code,404)
            self.assertEqual(other.post("/v1/accounts/login",headers=ACTION,json={"email":"a@example.test","password":PASSWORD}).status_code,200)
            self.assertEqual(other.get(HISTORY).json()["items"],[second,first])
        self.assertEqual(self.client.delete(HISTORY+"/"+first["id"],headers=auth).status_code,204)
        self.assertEqual(self.client.get(HISTORY,headers=auth).json()["items"],[second])
        self.assertEqual(self.client.post("/v1/accounts/logout",headers=auth).status_code,204)
        self.assertEqual(self.client.get(HISTORY,headers=auth).status_code,401)

    def test_invalid_file_and_no_extra_sensitive_data(self):
        auth=self.register(self.client,"a@example.test")
        name=self.download(self.client)
        self.assertEqual(self.client.post(HISTORY,json={"filename":name}).status_code,403)
        for bad in ("../confidential.pdf","patient-name.pdf","MedAI-bilan-20261228-123456-123456789abc.pdf.exe"):
            self.assertEqual(self.client.post(HISTORY,headers=auth,json={"filename":bad}).status_code,422)
        self.assertEqual(self.client.post(HISTORY,headers=auth,json={"filename":name,"patient":"private"}).status_code,422)
        self.assertEqual(self.client.get(HISTORY,headers=auth).json()["items"],[])
        self.assertEqual(self.client.delete(HISTORY+"/wrong-id",headers=auth).status_code,404)

    def test_private_export_exact_pdf_reopen_and_same_title(self):
        auth=self.register(self.client,"owner@example.test")
        s=self.client.post("/v1/sessions",headers=auth,json={"language":"fr","save_history":True}).json()
        path="/v1/sessions/"+s["session_id"]
        token=s["token"]
        reply=self.client.post(path+"/messages",headers={"Authorization":"Bearer "+token},json={"kind":"text","value":"Je me suis brûlée la main","revision":s["revision"]}).json()
        self.assertEqual(reply["conversation_title"],"Brûlure à la main")
        self.assertEqual(self.client.get("/v1/history",headers=auth).json()[0]["title"],"Brûlure à la main")
        body={"session_id":s["session_id"],"session_token":token,"revision":reply["revision"]}
        self.assertEqual(self.client.post("/v1/reports/export",headers=auth,json={**body,"session_token":"x"*43}).status_code,404)
        self.assertEqual(self.client.post("/v1/reports/export",headers=auth,json={**body,"revision":0}).status_code,409)
        results=[self.client.post("/v1/reports/export",headers=auth,json=body) for _ in range(2)]
        for result in results:
            self.assertEqual(result.status_code,200,result.text[:100] if result.status_code!=200 else "")
            self.assertEqual(result.headers["X-MedAI-Archive"],"saved")
            self.assertEqual(unquote(result.headers["content-disposition"].split("filename*=UTF-8''")[1]),"MedAI - Bilan - Brûlure à la main.pdf")
        ids=[r.headers["X-MedAI-Report-Id"] for r in results]
        self.assertNotEqual(*ids)
        self.assertEqual(self.client.delete(path,headers={"Authorization":"Bearer "+token}).status_code,204)
        with self.engine.connect() as conn:
            rows=conn.execute(select(saved_reports)).mappings().all()
            self.assertEqual(len(rows),2)
            for row in rows:
                self.assertFalse(row["encrypted_pdf"].startswith(b"%PDF-"))
                self.assertNotIn(b"%PDF-",row["encrypted_pdf"][:40])
        self.assertTrue(self.key.exists())
        self.assertEqual(self.client.post("/v1/accounts/logout",headers=auth).status_code,204)
        self.assertEqual(self.client.get(HISTORY+"/"+ids[0]+"/pdf",headers=auth).status_code,401)
        with self.new_client(AccountStore(self.engine,self.key)) as other:
            other_auth=self.register(other,"other@example.test")
            self.assertEqual(other.get(HISTORY+"/"+ids[0]+"/pdf",headers=other_auth).status_code,404)
            self.assertEqual(other.delete(HISTORY+"/"+ids[0],headers=other_auth).status_code,404)
            login=other.post("/v1/accounts/login",headers=ACTION,json={"email":"owner@example.test","password":PASSWORD}).json()
            reauth={**ACTION,"Authorization":"Bearer "+login["account_token"]}
            reports=other.get(HISTORY,headers=reauth).json()["items"]
            self.assertEqual(len(reports),2)
            self.assertTrue(all(r["available"] for r in reports))
            for index,rid in enumerate(ids):
                opened=other.get(HISTORY+"/"+rid+"/pdf",headers=reauth)
                self.assertEqual(opened.content,results[index].content)
                self.assertEqual(opened.headers["cache-control"],"no-store")
            self.assertEqual(other.delete(HISTORY+"/"+ids[0],headers=reauth).status_code,204)
            self.assertEqual(other.get(HISTORY+"/"+ids[0]+"/pdf",headers=reauth).status_code,404)

    def test_key_missing_fails_closed_without_blocking_pdf(self):
        auth=self.register(self.client,"owner@example.test")
        s=self.client.post("/v1/sessions",headers=auth,json={"language":"fr"}).json()
        body={"session_id":s["session_id"],"session_token":s["token"],"revision":s["revision"]}
        first=self.client.post("/v1/reports/export",headers=auth,json=body)
        self.assertEqual(first.headers["X-MedAI-Archive"],"saved")
        self.key.unlink()
        self.assertEqual(self.client.get(HISTORY+"/"+first.headers["X-MedAI-Report-Id"]+"/pdf",headers=auth).status_code,503)
        second=self.client.post("/v1/reports/export",headers=auth,json=body)
        self.assertEqual(second.headers["X-MedAI-Archive"],"failed")
        self.assertTrue(second.content.startswith(b"%PDF-"))
        self.assertFalse(self.key.exists())

    def test_legacy_title_from_existing_archive(self):
        auth=self.register(self.client,"owner@example.test")
        s=self.client.post("/v1/sessions",headers=auth,json={"language":"fr","save_history":True}).json()
        self.client.post("/v1/sessions/"+s["session_id"]+"/messages",
                         headers={"Authorization":"Bearer "+s["token"]},json={"kind":"text","value":"Je me suis brûlée la main","revision":0})
        from sqlalchemy import delete
        with self.engine.begin() as conn:
            conn.execute(delete(conversation_titles))
        self.assertEqual(self.client.get("/v1/history",headers=auth).json()[0]["title"],"Brûlure à la main")

if __name__=="__main__":
    unittest.main()
