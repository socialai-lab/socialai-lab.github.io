"""Synthetic QA accounts only. Tests are not human-subject data."""
import os,tempfile,sys,io,zipfile,csv,time,unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
T=tempfile.TemporaryDirectory();os.environ.update(LAB_DB=str(Path(T.name)/'test.db'),LAB_ADMIN_TOKEN='admin-test-only',LAB_INVITE_CODE='test-invite',LAB_DEMO='1')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import app,db,STIMULI,CONTROL
from fastapi.testclient import TestClient
from analysis import run
c=TestClient(app);admin={'X-Admin-Token':'admin-test-only'}
def post(path,data,headers=None):
 r=c.post('/api'+path,json=data,headers=headers or {});assert r.status_code==200,(path,r.status_code,r.text);return r.json()
def get(path,h=None):
 r=c.get('/api'+path,headers=h or {});assert r.status_code==200,(path,r.text);return r.json()
def enroll(i):
 r=post('/enroll',{'alias':f'Test {i}','invite':'test-invite','consent':True,'adult':True});return {'Authorization':'Bearer '+r['token']},r['id']
assert c.get('/api/admin/dashboard').status_code==403
assert c.get('/api/forum').status_code==401
assert c.post('/api/enroll',json={'alias':'No Consent','invite':'test-invite','consent':False,'adult':True}).status_code==400
users=[enroll(i) for i in range(16)]
p=post('/posts',{'domain':'Sports','title':'Testing a fictional idea','body':'What do you think?','kind':'idea'},users[0][0])
assert not get('/forum',users[1][0])['posts'];post('/admin/moderate',{'kind':'post','id':p['id'],'decision':'approved'},admin)
assert len(get('/forum',users[1][0])['posts'])==1
post('/posts/'+str(p['id'])+'/view',{},users[1][0]);post('/posts/'+str(p['id'])+'/replies',{'body':'QA reply'},users[1][0]);assert not get('/posts/'+str(p['id'])+'/replies',users[0][0]);d=get('/admin/dashboard',admin);post('/admin/moderate',{'kind':'reply','id':d['pending_replies'][0]['id'],'decision':'approved'},admin);assert len(get('/posts/'+str(p['id'])+'/replies',users[0][0]))==1
rooms=post('/admin/batches',{'blocks':1,'domain':'Research','title':'QA room'},admin);assert len(rooms)==4
for j,r in enumerate(rooms):
 hs=[x[0] for x in users[j*4:(j+1)*4]];rid=r['id'];base='/rooms/'+rid
 for h in hs:post('/rooms/join',{'code':r['code']},h)
 assert c.get('/api'+base,headers=users[(j*4+4)%16][0]).status_code==403
 assert get(base,hs[0])['stimulus'] is None
 for h in hs:post(base+'/baseline',{'score':50},h)
 states=[get(base,h) for h in hs];assert sum(s['role']=='focal' for s in states)==1
 assert all(s['stimulus']==CONTROL for s in states if s['role']=='peer')
 assert c.post('/api'+base+'/private',json={'score':50},headers=hs[0]).status_code==400
 for h in hs:post(base+'/exposure',{},h);post(base+'/private',{'score':55},h)
 state=get(base,hs[0]);assert state['phase']=='interaction'
 if state['can_chat']:
  assert c.post('/api'+base+'/messages',json={'body':'unreviewed text'},headers=hs[0]).status_code==400
  post(base+'/messages',{'body':'I support testing the proposal.'},hs[0]);msgs=get(base,hs[1])['messages'];assert len(msgs)==1
  post(base+'/message-views',{'ids':[msgs[0]['id']]},hs[1])
 else:assert c.post('/api'+base+'/messages',json={'body':'I support testing the proposal.'},headers=hs[0]).status_code==400
 assert c.post('/api'+base+'/next',json={},headers=hs[0]).status_code==400
 with db(True) as conn:conn.execute('UPDATE rooms SET advanced=? WHERE id=?',((datetime.now(timezone.utc)-timedelta(seconds=91)).isoformat(),rid)) # QA clock only
 post(base+'/next',{},hs[0]);post(base+'/outcome',{'score':60,'opt_in':True},hs[0]);post(base+'/extra',{'body':'Add a time slot.'},hs[0]);post(base+'/outcome',{'score':50,'opt_in':False},hs[1]);post(base+'/outcome',{'score':50,'opt_in':True},hs[2]);post(base+'/decline',{},hs[2]);post('/admin/rooms/'+rid+'/close',{},admin)
 # 4th missing outcome stays missing
 assert get(base,hs[3])['completed'] is None
r=c.get('/api/admin/export',headers=admin);assert r.status_code==200;file=Path(T.name)/'export.zip';file.write_bytes(r.content)
with zipfile.ZipFile(io.BytesIO(r.content)) as z:
 assert 'token_hash' not in z.read('users.csv').decode();assert 'alias' not in z.read('users.csv').decode();assert len(list(csv.DictReader(io.StringIO(z.read('members.csv').decode()))))==16
res=run(file);assert len(res['rooms'])==4 and all(x['completion']['all']['low']==.25 and x['completion']['all']['high']==.5 for x in res['rooms'])
post('/withdraw',{},users[0][0]);assert c.get('/api/me',headers=users[0][0]).status_code==401
assert c.get('/').status_code==200
print('PASS: 16 synthetic QA users, 4 cells, role isolation, phase gating, approved forum, missingness, private export, bounds, withdrawal.')
from unittest.mock import patch
from io import BytesIO
class FeedOpener:
 def open(self,*args,**kwargs):return BytesIO(b'<rss><channel><item><title>Fictional QA sports headline</title><link>https://example.org/sport/test</link><pubDate>Fri, 11 Dec 2026 12:00:00 GMT</pubDate></item></channel></rss>')
os.environ['LAB_FEEDS_JSON']='[{"domain":"Sports","source":"QA only","url":"https://example.org/rss"}]'
with patch('app.build_opener',return_value=FeedOpener()):
 assert post('/admin/news/refresh',{},admin)['results'][0]['added']==1
 assert post('/admin/news/refresh',{},admin)['results'][0]['added']==0
assert not get('/forum?domain=Sports',users[1][0])['news'];n=get('/admin/dashboard',admin)['pending_news'][0];post('/admin/moderate',{'kind':'news','id':n['id'],'decision':'approved'},admin);assert len(get('/forum?domain=Sports',users[1][0])['news'])==1
print('PASS synthetic RSS ingestion, deduplication, moderation gate')
