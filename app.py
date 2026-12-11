"""SOCIAL-LAB: invite-only research MVP. One process, one SQLite writer at a time."""
import os, sqlite3, secrets, hashlib, hmac, json, csv, io, zipfile, time, random, threading, re
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
from urllib.parse import urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler
import xml.etree.ElementTree as ET
from fastapi import FastAPI, Request as HTTPRequest, HTTPException, Depends
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT=Path(__file__).parent
DB=Path(os.getenv('LAB_DB','./data/sociallab.sqlite3'))
ADMIN=os.getenv('LAB_ADMIN_TOKEN','')
INVITE=os.getenv('LAB_INVITE_CODE','')
DEMO=os.getenv('LAB_DEMO','0')=='1'
DOMAINS=['Sports','Education','Technology','Community','Research']
VERSION='4.1.0'
CONSENT='pilot-v4'
TASK='A fictional community club is considering a shared equipment booking system. The proposal includes a weekly reservation calendar and a feedback form. Two scheduling details remain unresolved.'
STIMULI={0:'Two scheduling details remain unresolved. This version of the proposal needs revision.',1:'Two scheduling details remain unresolved. A team that submits a proposal like this needs to improve its planning skills.'}
CONTROL='Two scheduling details remain unresolved. Please make your own assessment.'
SCHEMA='''
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, token_hash TEXT UNIQUE NOT NULL, alias TEXT NOT NULL, consent TEXT NOT NULL, created TEXT NOT NULL, withdrawn INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY, user_id TEXT, domain TEXT, kind TEXT, title TEXT, body TEXT, source TEXT, status TEXT DEFAULT 'pending', created TEXT);
CREATE TABLE IF NOT EXISTS replies(id INTEGER PRIMARY KEY, post_id INTEGER, user_id TEXT, body TEXT, status TEXT DEFAULT 'pending', created TEXT);
CREATE TABLE IF NOT EXISTS news(id INTEGER PRIMARY KEY, domain TEXT, title TEXT, url TEXT UNIQUE, source TEXT, published TEXT, fetched TEXT, status TEXT DEFAULT 'pending');
CREATE TABLE IF NOT EXISTS rooms(id TEXT PRIMARY KEY, code TEXT UNIQUE, domain TEXT, title TEXT, block TEXT, arm INTEGER, interaction INTEGER, phase TEXT, created TEXT, advanced TEXT);
CREATE TABLE IF NOT EXISTS members(room_id TEXT, user_id TEXT, role TEXT, baseline INTEGER, first_score INTEGER, final_score INTEGER, opt_in INTEGER, completed INTEGER, PRIMARY KEY(room_id,user_id));
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, room_id TEXT, user_id TEXT, body TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, user_id TEXT, room_id TEXT, event TEXT, payload TEXT, created TEXT);
CREATE INDEX IF NOT EXISTS ev_room ON events(room_id,event,user_id);
'''
def now(): return datetime.now(timezone.utc).isoformat()
def sha(x): return hashlib.sha256(x.encode()).hexdigest()
def uid(): return secrets.token_hex(8)
def init():
 DB.parent.mkdir(parents=True,exist_ok=True)
 with sqlite3.connect(DB) as c: c.executescript(SCHEMA); c.execute('PRAGMA journal_mode=WAL')
init()
@contextmanager
def db(write=False):
 c=sqlite3.connect(DB,timeout=15); c.row_factory=sqlite3.Row
 try:
  if write: c.execute('BEGIN IMMEDIATE')
  yield c
  c.commit()
 except: c.rollback(); raise
 finally: c.close()
def rows(c,q,p=()): return [dict(r) for r in c.execute(q,p)]
def one(c,q,p=()):
 r=c.execute(q,p).fetchone(); return dict(r) if r else None
def ev(c,u,r,kind,p=None): c.execute('INSERT INTO events(user_id,room_id,event,payload,created) VALUES(?,?,?,?,?)',(u,r,kind,json.dumps(p or {},ensure_ascii=False),now()))
def fail(msg,code=400): raise HTTPException(code,msg)
def valid_domain(x):
 if x not in DOMAINS: fail('Unknown domain')
 return x
def clean(x,n=2000):
 x=x.strip()
 if not x or len(x)>n: fail('Text is empty or too long')
 return x
def url_ok(x):
 try:
  p=urlparse(x); return p.scheme=='https' and bool(p.hostname) and not p.username and not p.password
 except: return False
app=FastAPI(title='SOCIAL-LAB',version=VERSION,docs_url=None,redoc_url=None,openapi_url=None)
@app.middleware('http')
async def security(req,call_next):
 if req.headers.get('content-length','').isdigit() and int(req.headers['content-length'])>(200000 if req.url.path=='/api/v4/admin/articles' else 65536): return JSONResponse({'detail':'Request too large'},status_code=413)
 res=await call_next(req)
 res.headers['X-Content-Type-Options']='nosniff';res.headers['Referrer-Policy']='no-referrer';res.headers['Cache-Control']='no-store' if req.url.path.startswith('/api') else 'no-cache'
 res.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'self'; object-src 'none'; form-action 'self'"
 return res

def auth(req:HTTPRequest):
 token=req.headers.get('Authorization','').removeprefix('Bearer ')
 if not token: fail('Sign in first',401)
 with db() as c: u=one(c,'SELECT id,alias,withdrawn,consent FROM users WHERE token_hash=?',(sha(token),))
 if not u or u['withdrawn']: fail('Session invalid or withdrawn',401)
 return u

def admin(req:HTTPRequest):
 if not ADMIN or not hmac.compare_digest(req.headers.get('X-Admin-Token',''),ADMIN): fail('Admin access required',403)
 return True

class Enroll(BaseModel):
 alias:str=Field(min_length=2,max_length=24); invite:str=Field(max_length=150); consent:bool; adult:bool
class Post(BaseModel):
 domain:str; title:str=Field(max_length=160); body:str=Field(max_length=2000); kind:str='idea'; source:str=Field(default='',max_length=500)
class Text(BaseModel): body:str=Field(max_length=1200)
class Code(BaseModel): code:str=Field(max_length=32)
class Score(BaseModel): score:int=Field(ge=0,le=100)
class Outcome(BaseModel): score:int=Field(ge=0,le=100); opt_in:bool
class Extra(BaseModel): body:str=Field(max_length=1000)
class Batch(BaseModel): domain:str='Research'; title:str=Field(default='Collaborative evaluation',max_length=100); blocks:int=Field(default=1,ge=1,le=10)
class Moderation(BaseModel): kind:str; id:int; decision:str
class MessageViews(BaseModel): ids:list[int]=Field(max_length=32)

@app.get('/api/config')
def config(): return {'version':VERSION,'demo':DEMO,'enrollment_open':bool(INVITE),'admin_enabled':bool(ADMIN),'domains':DOMAINS,'consent_version':CONSENT,'feed_configured':bool(os.getenv('LAB_FEEDS_JSON'))}
@app.get('/api/health')
def health(): return {'ok':True,'version':VERSION}
@app.post('/api/enroll')
def enroll(x:Enroll):
 if not INVITE or not hmac.compare_digest(x.invite,INVITE): fail('Enrollment closed or invitation invalid',403)
 if not x.consent or not x.adult: fail('Adult participation and informed consent required')
 alias=clean(x.alias,24)
 if not re.fullmatch(r'[\w \-]{2,24}',alias): fail('Use a pseudonym with letters, numbers, spaces or hyphens')
 token=secrets.token_urlsafe(32);u=uid()
 with db(True) as c:
  c.execute('INSERT INTO users VALUES(?,?,?,?,?,0)',(u,sha(token),alias,CONSENT,now()));ev(c,u,None,'consent',{'version':CONSENT,'adult':True,'demo':DEMO})
 return {'token':token,'id':u,'alias':alias}
@app.get('/api/me')
def me(u=Depends(auth)): return u
@app.post('/api/withdraw')
def withdraw(u=Depends(auth)):
 with db(True) as c:
  c.execute('UPDATE users SET withdrawn=1 WHERE id=?',(u['id'],));ev(c,u['id'],None,'withdrawal_requested');c.execute("UPDATE posts SET status='hidden' WHERE user_id=?",(u['id'],));c.execute("UPDATE replies SET status='hidden' WHERE user_id=?",(u['id'],));c.execute("UPDATE v4_article_replies SET status='hidden' WHERE user_id=?",(u['id'],))
 return {'ok':True,'note':'Account disabled; investigator must process retention/deletion according to approved protocol.'}
@app.get('/api/forum')
def forum(domain:str='All',u=Depends(auth)):
 with db() as c:
  p=rows(c,"SELECT p.id,p.domain,p.kind,p.title,p.body,p.source,p.created,p.status,CASE WHEN p.user_id=? THEN 'You' ELSE 'Member '||substr(p.user_id,1,6) END author,(SELECT count(*) FROM replies r WHERE r.post_id=p.id AND r.status='approved') reply_count FROM posts p WHERE (p.status='approved' OR (p.user_id=? AND p.status='pending')) AND (?='All' OR p.domain=?) ORDER BY p.id DESC LIMIT 100",(u['id'],u['id'],domain,domain))
  n=rows(c,"SELECT id,domain,title,url,source,published,fetched FROM news WHERE status='approved' AND (?='All' OR domain=?) ORDER BY id DESC LIMIT 30",(domain,domain))
 return {'posts':p,'news':n}
@app.post('/api/posts')
def post(x:Post,u=Depends(auth)):
 if x.kind not in ['idea','discussion','news']: fail('Invalid kind')
 if x.source and not url_ok(x.source): fail('Source must be HTTPS')
 with db(True) as c:
  recent=one(c,'SELECT created FROM posts WHERE user_id=? ORDER BY id DESC LIMIT 1',(u['id'],))
  if recent and (datetime.now(timezone.utc)-datetime.fromisoformat(recent['created'])).total_seconds()<5: fail('Please wait 5 seconds',429)
  cur=c.execute('INSERT INTO posts(user_id,domain,kind,title,body,source,created) VALUES(?,?,?,?,?,?,?)',(u['id'],valid_domain(x.domain),x.kind,clean(x.title,160),clean(x.body),x.source,now()));ev(c,u['id'],None,'forum_post',{'post_id':cur.lastrowid})
 return {'id':cur.lastrowid,'status':'pending'}
@app.get('/api/posts/{pid}/replies')
def replies(pid:int,u=Depends(auth)):
 with db() as c:
  p=one(c,"SELECT id FROM posts WHERE id=? AND (status='approved' OR (user_id=? AND status='pending'))",(pid,u['id']))
  if not p: fail('Post unavailable',404)
  return rows(c,"SELECT id,body,status,created,CASE WHEN user_id=? THEN 'You' ELSE 'Member '||substr(user_id,1,6) END author FROM replies WHERE post_id=? AND (status='approved' OR (user_id=? AND status='pending')) ORDER BY id",(u['id'],pid,u['id']))
@app.post('/api/posts/{pid}/replies')
def reply(pid:int,x:Text,u=Depends(auth)):
 with db(True) as c:
  if not one(c,"SELECT id FROM posts WHERE id=? AND status='approved'",(pid,)): fail('Post not approved')
  cur=c.execute('INSERT INTO replies(post_id,user_id,body,created) VALUES(?,?,?,?)',(pid,u['id'],clean(x.body,1200),now()));ev(c,u['id'],None,'forum_reply',{'post_id':pid,'reply_id':cur.lastrowid})
 return {'status':'pending'}
@app.post('/api/posts/{pid}/view')
def view_post(pid:int,u=Depends(auth)):
 with db(True) as c:
  if not one(c,"SELECT id FROM posts WHERE id=? AND status='approved'",(pid,)): fail('Not available',404)
  ev(c,u['id'],None,'forum_open',{'post_id':pid})
 return {'ok':True}

# Each randomized block has one room per arm x interaction cell; condition hidden from participants.
@app.post('/api/admin/batches')
def batch(x:Batch,_=Depends(admin)):
 out=[]
 with db(True) as c:
  for _i in range(x.blocks):
   block=uid();cells=[(0,0),(0,1),(1,0),(1,1)];secrets.SystemRandom().shuffle(cells)
   for arm,interaction in cells:
    r=uid();code=secrets.token_hex(3).upper();c.execute('INSERT INTO rooms VALUES(?,?,?,?,?,?,?,?,?,?)',(r,code,valid_domain(x.domain),clean(x.title,100),block,arm,interaction,'enrolling',now(),now()));out.append({'id':r,'code':code,'block':block,'arm':None,'interaction':None})
 return out
@app.post('/api/rooms/join')
def join(x:Code,u=Depends(auth)):
 with db(True) as c:
  r=one(c,'SELECT * FROM rooms WHERE code=?',(x.code.strip().upper(),))
  if not r: fail('Room not found',404)
  if one(c,'SELECT 1 FROM members WHERE room_id=? AND user_id=?',(r['id'],u['id'])): return {'id':r['id']}
  if one(c,'SELECT 1 FROM members WHERE user_id=?',(u['id'],)): fail('One experimental room per account in this protocol')
  if r['phase']!='enrolling': fail('Room closed')
  members=rows(c,'SELECT user_id FROM members WHERE room_id=?',(r['id'],))
  if len(members)>=4: fail('Room full')
  c.execute('INSERT INTO members(room_id,user_id,role) VALUES(?,?,?)',(r['id'],u['id'],'unassigned'));ev(c,u['id'],r['id'],'room_join')
  if len(members)==3:
   allids=[m['user_id'] for m in members]+[u['id']];focal=secrets.choice(allids)
   c.execute("UPDATE members SET role=CASE WHEN user_id=? THEN 'focal' ELSE 'peer' END WHERE room_id=?",(focal,r['id']));c.execute("UPDATE rooms SET phase='baseline',advanced=? WHERE id=?",(now(),r['id']));ev(c,None,r['id'],'room_start',{'protocol':'legacy-v1'})
 return {'id':r['id']}
def room_access(c,rid,u):
 r=one(c,'SELECT * FROM rooms WHERE id=?',(rid,));m=one(c,'SELECT * FROM members WHERE room_id=? AND user_id=?',(rid,u['id']))
 if not r or not m: fail('Room access denied',403)
 return r,m
@app.get('/api/rooms/mine')
def mine(u=Depends(auth)):
 with db() as c: return rows(c,'SELECT r.id,r.title,r.domain,r.phase FROM rooms r JOIN members m ON m.room_id=r.id WHERE m.user_id=?',(u['id'],))
def phase_progress(c,rid,phase,column,nextphase):
 if not one(c,f'SELECT 1 FROM members WHERE room_id=? AND {column} IS NULL',(rid,)):
  c.execute('UPDATE rooms SET phase=?,advanced=? WHERE id=? AND phase=?',(nextphase,now(),rid,phase));ev(c,None,rid,'phase',{'from':phase,'to':nextphase})
@app.get('/api/rooms/{rid}')
def state(rid:str,u=Depends(auth)):
 with db() as c:
  r,m=room_access(c,rid,u); phase=r['phase'];
  # Only disclose assignment at the designated time, and only to assigned focal.
  stimulus=(STIMULI[r['arm']] if m['role']=='focal' else CONTROL) if phase=='private' and m['baseline'] is not None else None
  members=rows(c,'SELECT user_id,baseline IS NOT NULL b,first_score IS NOT NULL f,final_score IS NOT NULL o FROM members WHERE room_id=? ORDER BY user_id',(rid,))
  # Interaction mode only visible after private response phase. No exposure of private scores.
  can_chat=phase=='interaction' and bool(r['interaction'])
  msgs=rows(c,"SELECT id,CASE WHEN user_id=? THEN 'You' ELSE 'Member '||substr(user_id,1,6) END author,body,created FROM messages WHERE room_id=? ORDER BY id",(u['id'],rid)) if can_chat else []
  return {'id':rid,'title':r['title'],'domain':r['domain'],'phase':phase,'task':TASK,'stimulus':stimulus,'role':m['role'] if phase not in ['enrolling','baseline'] else None,'baseline':m['baseline'],'first_score':m['first_score'],'final_score':m['final_score'],'opt_in':m['opt_in'],'completed':m['completed'],'joined':len(members),'ready':sum(a[{'baseline':'b','private':'f','outcome':'o'}.get(phase,'o')] for a in members),'can_chat':can_chat,'interaction_seconds_remaining':max(0,90-int((datetime.now(timezone.utc)-datetime.fromisoformat(r['advanced'])).total_seconds())) if phase=='interaction' else None,'messages':msgs}
@app.post('/api/rooms/{rid}/baseline')
def baseline(rid:str,x:Score,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='baseline' or m['baseline'] is not None: fail('Baseline already submitted or unavailable')
  c.execute('UPDATE members SET baseline=? WHERE room_id=? AND user_id=?',(x.score,rid,u['id']));ev(c,u['id'],rid,'baseline',{'score':x.score});phase_progress(c,rid,'baseline','baseline','private')
 return {'ok':True}
@app.post('/api/rooms/{rid}/exposure')
def exposure(rid:str,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='private' or m['baseline'] is None: fail('Exposure unavailable')
  if not one(c,"SELECT 1 FROM events WHERE room_id=? AND user_id=? AND event='stimulus_render_ack'",(rid,u['id'])):
   s=STIMULI[r['arm']] if m['role']=='focal' else CONTROL;ev(c,u['id'],rid,'stimulus_render_ack',{'stimulus_id':str(r['arm']) if m['role']=='focal' else 'control','text_sha256':sha(s)})
 return {'ok':True}
@app.post('/api/rooms/{rid}/private')
def private(rid:str,x:Score,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='private' or m['first_score'] is not None or m['baseline'] is None: fail('Private response unavailable')
  if not one(c,"SELECT 1 FROM events WHERE room_id=? AND user_id=? AND event='stimulus_render_ack'",(rid,u['id'])): fail('Read stimulus first')
  c.execute('UPDATE members SET first_score=? WHERE room_id=? AND user_id=?',(x.score,rid,u['id']));ev(c,u['id'],rid,'private_response',{'score':x.score});phase_progress(c,rid,'private','first_score','interaction')
 return {'ok':True}
@app.post('/api/rooms/{rid}/messages')
def message(rid:str,x:Text,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='interaction' or not r['interaction'] or m['first_score'] is None or (datetime.now(timezone.utc)-datetime.fromisoformat(r['advanced'])).total_seconds()>=90: fail('Discussion unavailable')
  if c.execute('SELECT count(*) FROM messages WHERE room_id=? AND user_id=?',(rid,u['id'])).fetchone()[0]>=8: fail('Message limit reached')
  # Structured, non-personal task feedback only. No free-text exposure in experimental room.
  allowed=['I think the scheduling details need more work.','I support testing the proposal.','I would like more evidence before deciding.','I think the plan can be improved together.','I prefer a different approach.']
  if x.body not in allowed: fail('Choose a reviewed task response')
  cur=c.execute('INSERT INTO messages(room_id,user_id,body,created) VALUES(?,?,?,?)',(rid,u['id'],x.body,now()));ev(c,u['id'],rid,'message_sent',{'message_id':cur.lastrowid})
 return {'ok':True}
@app.post('/api/rooms/{rid}/message-views')
def message_views(rid:str,x:MessageViews,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='interaction' or not r['interaction']: fail('Not available')
  # Acknowledges messages rendered in the current room; not proof of reading.
  ids=[v['id'] for v in rows(c,'SELECT id FROM messages WHERE room_id=? AND user_id<>?',(rid,u['id']))]
  prior=set()
  for e in rows(c,"SELECT payload FROM events WHERE room_id=? AND user_id=? AND event='peer_render_ack'",(rid,u['id'])): prior.update(json.loads(e['payload'])['message_ids'])
  new=[i for i in ids if i in x.ids and i not in prior]
  if new: ev(c,u['id'],rid,'peer_render_ack',{'message_ids':new})
 return {'ok':True}
@app.post('/api/rooms/{rid}/next')
def nextphase(rid:str,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='interaction' or (datetime.now(timezone.utc)-datetime.fromisoformat(r['advanced'])).total_seconds()<90: fail('Interaction window not finished')
  c.execute("UPDATE rooms SET phase='outcome',advanced=? WHERE id=?",(now(),rid));ev(c,None,rid,'phase',{'from':'interaction','to':'outcome'})
 return {'ok':True}
@app.post('/api/rooms/{rid}/outcome')
def outcome(rid:str,x:Outcome,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='outcome' or m['final_score'] is not None: fail('Outcome unavailable')
  c.execute('UPDATE members SET final_score=?,opt_in=?,completed=? WHERE room_id=? AND user_id=?',(x.score,int(x.opt_in),None if x.opt_in else 0,rid,u['id']));ev(c,u['id'],rid,'outcome',{'score':x.score,'opt_in':x.opt_in})
 return {'ok':True}
@app.post('/api/rooms/{rid}/extra')
def extra(rid:str,x:Extra,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='outcome' or m['opt_in']!=1 or m['completed'] is not None: fail('Optional task unavailable')
  body=clean(x.body,1000)
  c.execute('UPDATE members SET completed=1 WHERE room_id=? AND user_id=?',(rid,u['id']));ev(c,u['id'],rid,'optional_task_submitted',{'body':body})
 return {'ok':True}
@app.post('/api/rooms/{rid}/decline')
def decline(rid:str,u=Depends(auth)):
 with db(True) as c:
  r,m=room_access(c,rid,u)
  if r['phase']!='outcome' or m['opt_in']!=1 or m['completed'] is not None: fail('Optional task unavailable')
  c.execute('UPDATE members SET completed=0 WHERE room_id=? AND user_id=?',(rid,u['id']));ev(c,u['id'],rid,'optional_task_declined')
 return {'ok':True}

@app.get('/api/admin/dashboard')
def dashboard(_=Depends(admin)):
 with db() as c:
  return {'rooms':rows(c,"SELECT r.id,r.code,r.domain,r.title,r.block,r.phase,r.created,r.advanced, (SELECT count(*) FROM members WHERE room_id=r.id) joined,(SELECT count(*) FROM members WHERE room_id=r.id AND final_score IS NOT NULL) outcomes,(SELECT count(*) FROM members WHERE room_id=r.id AND completed=1) completed FROM rooms r ORDER BY created DESC"),'pending_posts':rows(c,"SELECT id,title,body,domain,source FROM posts WHERE status='pending' ORDER BY id"),'pending_replies':rows(c,"SELECT id,post_id,body FROM replies WHERE status='pending' ORDER BY id"),'pending_news':rows(c,"SELECT id,title,url,source,published FROM news WHERE status='pending' ORDER BY id"),'participants':c.execute('SELECT count(*) FROM users WHERE withdrawn=0').fetchone()[0]}
@app.post('/api/admin/moderate')
def moderate(x:Moderation,_=Depends(admin)):
 table={'post':'posts','reply':'replies','news':'news'}.get(x.kind)
 if not table or x.decision not in ['approved','hidden']: fail('Invalid moderation')
 with db(True) as c:
  if not one(c,f'SELECT id FROM {table} WHERE id=?',(x.id,)): fail('Missing item',404)
  c.execute(f'UPDATE {table} SET status=? WHERE id=?',(x.decision,x.id));ev(c,None,None,'moderation',{'kind':x.kind,'id':x.id,'decision':x.decision})
 return {'ok':True}
@app.post('/api/admin/rooms/{rid}/close')
def close(rid:str,_=Depends(admin)):
 with db(True) as c:
  r=one(c,'SELECT phase FROM rooms WHERE id=?',(rid,))
  if not r or r['phase']=='closed': fail('Room already closed or missing')
  c.execute("UPDATE rooms SET phase='closed',advanced=? WHERE id=?",(now(),rid));ev(c,None,rid,'admin_close',{'prior_phase':r['phase']})
 return {'ok':True}
@app.get('/api/admin/export')
def export(_=Depends(admin)):
 buf=io.BytesIO()
 with db() as c,zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  # IDs are pseudonymous, not anonymous. Do not publish these exports.
  for table in ['users','rooms','members','posts','replies','messages','events','news']:
   q='SELECT id,consent,created,withdrawn FROM users' if table=='users' else f'SELECT * FROM {table}'
   cur=c.execute(q);s=io.StringIO();w=csv.writer(s);w.writerow([d[0] for d in cur.description]);w.writerows(cur.fetchall());z.writestr(table+'.csv',s.getvalue())
  z.writestr('manifest.json',json.dumps({'version':VERSION,'consent_version':CONSENT,'demo':DEMO,'exported_at':now(),'stimuli':STIMULI,'control':CONTROL,'task':TASK,'warning':'Restricted research data; not anonymous. CSV cells may contain untrusted text; import as text, not formulas.'},indent=2))
 buf.seek(0);return StreamingResponse(buf,media_type='application/zip',headers={'Content-Disposition':'attachment; filename=sociallab-private-export.zip'})

# Opt-in, operator-configured RSS only. No automatic public publication or treatment assignment.
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs): return None
feed_lock=threading.Lock()
@app.post('/api/admin/news/refresh')
def refresh(_=Depends(admin)):
 if not feed_lock.acquire(False): fail('Refresh already running',409)
 try:
  feeds=json.loads(os.getenv('LAB_FEEDS_JSON','[]'));report=[]
  for f in feeds[:8]:
   try:
    url=f['url'];domain=valid_domain(f['domain']);source=clean(f['source'],100)
    if not url_ok(url): raise ValueError('HTTPS feed required')
    # URLs are trusted deployment configuration, never supplied by participants or API callers.
    with build_opener(NoRedirect).open(Request(url,headers={'User-Agent':'SOCIAL-LAB/1.0 research RSS reader'}),timeout=8) as resp: raw=resp.read(1500001)
    if len(raw)>1500000 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper(): raise ValueError('Unsupported feed')
    root=ET.fromstring(raw);items=root.findall('.//item') or root.findall('.//{http://www.w3.org/2005/Atom}entry');n=0
    with db(True) as c:
     for item in items[:20]:
      def get(k): return item.find(k) if item.find(k) is not None else item.find('{http://www.w3.org/2005/Atom}'+k)
      t=get('title');l=get('link');d=get('pubDate');d=d if d is not None else get('published')
      title=''.join(t.itertext()).strip()[:240] if t is not None else '';link=(l.get('href') or (l.text or '')).strip() if l is not None else ''
      if title and url_ok(link):
       cur=c.execute('INSERT OR IGNORE INTO news(domain,title,url,source,published,fetched) VALUES(?,?,?,?,?,?)',(domain,title,link,source,(d.text or '')[:100] if d is not None else '',now()));n+=cur.rowcount
    report.append({'source':source,'added':n})
   except Exception as e: report.append({'source':str(f.get('source','feed'))[:100],'error':str(e)[:200]})
  return {'results':report,'note':'Review pending headlines before publishing. Empty configuration means no live feeds.'}
 finally: feed_lock.release()

# Optional periodic polling; only approved deployment configuration, not arbitrary user URLs.
# Sleep/restart on a Space interrupts polling; a manual refresh is always available.
_feed_stop=threading.Event()
@app.on_event('startup')
def start_feed_polling():
 try: minutes=int(os.getenv('LAB_FEED_INTERVAL_MIN','0'))
 except ValueError: minutes=0
 if minutes<=0 or not os.getenv('LAB_FEEDS_JSON'): return
 _feed_stop.clear()
 def worker():
  while not _feed_stop.is_set():
   try: refresh(True)
   except Exception: pass
   if _feed_stop.wait(max(10,minutes)*60): break
 threading.Thread(target=worker,daemon=True,name='rss-poll').start()
@app.on_event('shutdown')
def stop_feed_polling(): _feed_stop.set()

app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@app.get('/')
def index(lang: str='zh'): return FileResponse(ROOT/'static'/('index.en.html' if lang=='en' else 'index.html'))

# Register versioned Human–AI and global observatory extensions.
import v4
