"""Journal privé des téléchargements : SQL local, sans contenu médical."""
import re
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from qdrant_client import QdrantClient
from sqlalchemy import create_engine, inspect, select

from app.main import create_app
from app.services.accounts import AccountStore, report_downloads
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
        self.accounts = AccountStore(self.engine)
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
        filename=re.fullmatch(r'attachment; filename="(MedAI-bilan-[0-9]{8}-[0-9]{6}-[a-f0-9]{12}\.pdf)"',response.headers["content-disposition"]).group(1)
        self.assertEqual(client.delete(path,headers=headers).status_code,204)
        return filename

    def record(self, client, auth, filename):
        response=client.post(HISTORY,headers=auth,json={"filename":filename})
        self.assertEqual(response.status_code,201,response.text)
        result=response.json()
        self.assertEqual(set(result),{"id","filename","downloaded_at"})
        self.assertEqual(result["filename"],filename)
        self.assertTrue(result["downloaded_at"].endswith("+00:00"))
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
        with self.new_client(AccountStore(self.engine)) as other:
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

if __name__=="__main__":
    unittest.main()
