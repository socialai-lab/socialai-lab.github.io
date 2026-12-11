import os, sys, tempfile, json, subprocess
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
with tempfile.TemporaryDirectory() as tmp:
 os.environ.update(LAB_DEMO='1',LAB_DB=str(Path(tmp)/'test.sqlite3'),LAB_ADMIN_TOKEN='test-admin',LAB_INVITE_CODE='test-invite',LAB_V4_POLL_MIN='0',LAB_OLLAMA_MODEL='qwen2.5:1.5b')
 from app import app
 import v4
 from fastapi.testclient import TestClient
 c=TestClient(app);h={'X-Admin-Token':'test-admin'}
 assert 'lang="zh-CN"' in c.get('/?lang=zh').text and 'lang="en"' in c.get('/?lang=en').text
 assert '/static/v4.en.js' in c.get('/?lang=en').text
 assert c.get('/api/v4/catalog').json()['ai_provider']=='ollama'
 class Response:
  def __enter__(self):return self
  def __exit__(self,*a):pass
  def read(self,n):return json.dumps({'model':'qwen2.5:1.5b','message':{'content':'Synthetic test output: verify the budget independently.'}}).encode()
 class Opener:
  def open(self,req,timeout):
   assert req.full_url=='http://127.0.0.1:11434/api/chat'
   d=json.loads(req.data);assert d['messages']==[{'role':'user','content':v4.PROMPT}] and d['stream'] is False
   return Response()
 with patch.object(v4,'build_opener',return_value=Opener()):
  assert c.post('/api/v4/admin/agents/generate',json={'confirm':True}).status_code!=200
  assert c.post('/api/v4/admin/agents/generate',headers=h,json={'confirm':False}).status_code!=200
  r=c.post('/api/v4/admin/agents/generate',headers=h,json={'confirm':True});assert r.status_code==200,r.text
  a=next(x for x in c.get('/api/v4/admin/agents',headers=h).json() if x['id']==r.json()['id']);assert a['status']=='pending' and a['model'].startswith('ollama:')
 subprocess.run([sys.executable,str(ROOT/'backup_db.py'),os.environ['LAB_DB'],str(Path(tmp)/'backup.sqlite3')],check=True)
 print('PASS bilingual routes, mocked local Ollama, pending review and verified SQLite snapshot')
