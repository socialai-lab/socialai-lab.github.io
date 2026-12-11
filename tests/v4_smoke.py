"""Synthetic integration tests. No real human or external model calls."""
import os,tempfile,sys,io,zipfile,json,time
from pathlib import Path
T=tempfile.TemporaryDirectory();os.environ.update(LAB_DB=str(Path(T.name)/'test.db'),LAB_ADMIN_TOKEN='admin-test-only',LAB_INVITE_CODE='test-invite',LAB_DEMO='1',LAB_V4_POLL_MIN='0',LAB_V4_ALLOWED_FEEDS='["https://example.org/feed"]')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import app,db
import v4
from analysis_v4 import analyze
from fastapi.testclient import TestClient
c=TestClient(app);admin={'X-Admin-Token':'admin-test-only'}
def post(p,d,h):
 r=c.post('/api'+p,json=d,headers=h);assert r.status_code==200,(p,r.status_code,r.text);return r.json()
def get(p,h):
 r=c.get('/api'+p,headers=h);assert r.status_code==200,(p,r.status_code,r.text);return r.json()
def enroll(i):
 a=post('/enroll',{'alias':f'QA {i}','invite':'test-invite','consent':True,'adult':True},{});return {'Authorization':'Bearer '+a['token']},a['id']
users=[enroll(i) for i in range(16)]
assert c.get('/api/v4/admin/rooms').status_code==403
assert c.get('/api/v4/news').status_code==401
# Legacy consent gate
with db(True) as conn:conn.execute("UPDATE users SET consent='pilot-v1' WHERE id=?",(users[0][1],))
assert c.get('/api/v4/news',headers=users[0][0]).status_code==403
with db(True) as conn:conn.execute("UPDATE users SET consent='pilot-v4' WHERE id=?",(users[0][1],))
# News rights modes, versioning, moderation, comments
base={'source':'QA fictional','league':'CBA','domain':'Sports','title':'Synthetic research brief','url':'https://example.org/story','published':'2026-01-01','mode':'research_brief','body':'Original fictional text.\nSecond paragraph.','rights':'QA invented material'}
a=post('/v4/admin/articles',base,admin)['id'];assert not get('/v4/news',users[0][0]);assert post('/v4/admin/articles',base,admin)['duplicate'];post('/v4/admin/review',{'id':a,'decision':'approved'},admin);assert get('/v4/news?league_=CBA',users[0][0])[0]['id']==a;assert not get('/v4/news?league_=NBA',users[0][0]);assert get('/v4/news/'+a,users[0][0])['body']==base['body'];post('/v4/news/'+a+'/open',{},users[0][0]);q=post('/v4/news/'+a+'/reply',{'body':'QA comment'},users[0][0])['id'];assert not get('/v4/news/'+a,users[1][0])['replies'];post('/v4/admin/review',{'kind':'reply','id':q,'decision':'approved'},admin);assert get('/v4/news/'+a,users[1][0])['replies']
assert c.post('/api/v4/admin/sources',headers=admin,json={'label':'QA','league':'NBA','url':'https://bad.example/feed','rights':'test'}).status_code==400
post('/v4/admin/sources',{'label':'QA feed','league':'NBA','url':'https://example.org/feed','rights':'synthetic fixture only','mode':'licensed_full'},admin)
fixture=b'''<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item><title>QA full</title><link>https://example.org/full</link><description>Short preview</description><content:encoded><![CDATA[<p>Paragraph one.</p><p>Paragraph two.</p><script>bad()</script>]]></content:encoded></item><item><title>QA preview</title><link>https://example.org/preview</link><description>Not full</description></item></channel></rss>'''
v4.fetch_feed=lambda url:fixture
assert '2 new versions' in post('/v4/admin/refresh',{},admin)['results'][0]['result'];assert '0 new versions' in post('/v4/admin/refresh',{},admin)['results'][0]['result'];ar=get('/v4/admin/articles',admin)['articles'];assert next(x for x in ar if x['title']=='QA full')['body']=='Paragraph one.\nParagraph two.';assert next(x for x in ar if x['title']=='QA preview')['mode']=='feed_summary'
assert c.post('/api/v4/admin/agents/generate',headers=admin,json={'confirm':False}).status_code==400
rooms=post('/v4/admin/batches',{'blocks':1},admin);assert len(rooms)==4
for j,r in enumerate(rooms):
 rid=r['id'];p='/v4/rooms/'+rid;hs=[x[0] for x in users[j*4:j*4+4]]
 for h in hs:post('/v4/join',{'code':r['code']},h)
 assert c.get('/api'+p,headers=users[((j+1)*4)%16][0]).status_code==403
 for h in hs:assert get(p,h)['advice'] is None;post(p+'/decision/baseline',{'choice':'A','confidence':50},h)
 with db() as conn:rr=dict(conn.execute('SELECT * FROM v4_rooms WHERE id=?',(rid,)).fetchone())
 states=[get(p,h) for h in hs];assert sum(x['advice'] is not None for x in states)==rr['ai'];ordered={s['slot']:h for s,h in zip(states,hs)}
 assert c.post('/api'+p+'/decision/first',json={'choice':'B','confidence':70},headers=hs[0]).status_code==400
 for h in hs:post(p+'/ack',{},h);post(p+'/decision/first',{'choice':'B','confidence':70},h)
 assert get(p,hs[0])['phase']=='round1'
 msg=post(p+'/message',{'body':'I favor Plan B.'},ordered[0])['id'];assert msg in [m['id'] for m in get(p,ordered[1])['messages']]
 assert (msg in [m['id'] for m in get(p,ordered[3])['messages']])==(rr['topology']=='complete')
 post(p+'/receipts',{'ids':[msg]},ordered[1]);post(p+'/receipts',{'ids':[msg]},ordered[3]);
 with db() as conn:assert conn.execute('SELECT count(*) FROM v4_receipts WHERE message_id=?',(msg,)).fetchone()[0]==(2 if rr['topology']=='complete' else 1)
 assert c.post('/api'+p+'/agent-query',headers=ordered[1],json={'body':'Check feasibility'}).status_code==403
 if rr['ai']:
  a=post(p+'/agent-query',{'body':'Check feasibility'},ordered[0]);assert a==post(p+'/agent-query',{'body':'Check feasibility'},ordered[0]);assert get(p,ordered[0])['agent_queries'];assert not get(p,ordered[1])['agent_queries']
 else:assert c.post('/api'+p+'/agent-query',headers=ordered[0],json={'body':'Check feasibility'}).status_code==403
 with db(True) as conn:conn.execute('UPDATE v4_rooms SET advanced=? WHERE id=?',(time.time()-95,rid))
 assert get(p,hs[0])['phase']=='final'
 for i,h in enumerate(hs):
  if j==0 and i==0:continue
  post(p+'/decision/final',{'choice':'B','confidence':80},h);post(p+'/optional',{'submit':i%2==0,'body':'Check arithmetic.' if i%2==0 else ''},h)
 if j==0:post('/v4/admin/rooms/'+rid+'/close',{},admin)
 else:assert get(p,hs[0])['phase']=='done'
r=c.get('/api/v4/admin/export',headers=admin);assert r.status_code==200;path=Path(T.name)/'export.zip';path.write_bytes(r.content);res=analyze(path);x=res['outcomes']['all/final_accuracy'];assert sum(c['observed_slots'] for c in x['cells'].values())==15;assert sum(c['assigned_slots'] for c in x['cells'].values())==16;assert x['contrasts']['AI_x_topology']['worst_case_upper']>=x['contrasts']['AI_x_topology']['worst_case_lower'];assert res['demo']
post('/withdraw',{},users[0][0]);assert c.get('/api/v4/news',headers=users[0][0]).status_code==401
print('PASS V4: 16 synthetic users / 4 cells, consent, private decisions, chain isolation, receipts, scripted queries, missing bounds, article modes, dedupe, review, export, withdrawal.')
