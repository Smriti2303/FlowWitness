import os,tempfile,unittest
from fastapi.testclient import TestClient
from app import app,evaluate
class TestFlow(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();os.environ['APP_DATA_DIR']=self.tmp.name;self.c=TestClient(app);self.d=self.c.get('/api/demo').json()
 def tearDown(self):self.tmp.cleanup();os.environ.pop('APP_DATA_DIR',None)
 def test_mismatch(self):
  r=self.c.post('/api/evaluate',json=self.d);self.assertEqual(r.status_code,200);x=r.json();self.assertEqual(x['reported_status'],'success');self.assertEqual(x['verdict'],'Mismatch');self.assertEqual(x['source_rows'],30);self.assertEqual(x['output_rows'],29);self.assertEqual(x['verified'],27);self.assertEqual(x['missing'],2);self.assertEqual(x['extra'],1);self.assertTrue(x['count_conflict'])
 def test_healthy(self):
  d=self.c.get('/api/demo?mode=healthy').json();x=evaluate(d);self.assertEqual(x['verdict'],'Matched records');self.assertEqual(x['coverage'],100)
 def test_hash_mismatch(self):
  d=self.c.get('/api/demo?mode=healthy').json();d['output_hash']='0'*64;x=evaluate(d);self.assertEqual(x['hashes']['output']['status'],'Mismatch');self.assertEqual(x['verdict'],'Mismatch')
 def test_wrong_timestamp(self):
  d=self.c.get('/api/demo?mode=healthy').json();d['manifest']['steps'][0]['end']='2026-12-20T06:00:00+05:30';x=evaluate(d);self.assertGreater(x['timeline_issues'],0)
 def test_unexpected_key(self):
  self.d['key']='wrong';self.assertEqual(self.c.post('/api/evaluate',json=self.d).status_code,400)
 def test_upload_manifest(self):self.assertEqual(self.c.post('/api/upload-manifest',files={'file':('m.json',b'{"steps":[]}')}).status_code,200)
 def test_history_report(self):
  x=self.c.post('/api/evaluate',json=self.d).json();self.assertEqual(self.c.get('/api/history').json()[0]['id'],x['id']);self.assertIn('INV-0008',self.c.get('/api/runs/'+x['id']+'/csv').text)
 def test_origin(self):self.assertEqual(self.c.post('/api/evaluate',headers={'Origin':'https://evil.example'},json=self.d).status_code,403)
if __name__=='__main__':unittest.main()
