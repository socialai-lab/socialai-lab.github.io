"""V4 extension. Imported after V1 schema and routes; separate versioned tables."""
import os, json, secrets, random, time, threading, io, csv, zipfile, re, socket, ipaddress
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.request import Request, build_opener
from urllib.parse import urlparse
from pydantic import BaseModel, Field
from fastapi import Depends
from fastapi.responses import StreamingResponse
from app import app, db, one, rows, ev, uid, now, sha, clean, fail, auth, admin, valid_domain, url_ok, NoRedirect, DEMO
def v4_auth(u=Depends(auth)):
 if u.get('consent')!='pilot-v4':fail('Human–AI study consent required; ask investigator for a new enrollment',403)
 return u
import xml.etree.ElementTree as ET

SCHEMA='''
CREATE TABLE IF NOT EXISTS v4_sources(id TEXT PRIMARY KEY, label TEXT, league TEXT, domain TEXT, url TEXT, mode TEXT, rights TEXT, enabled INTEGER, last_attempt TEXT, result TEXT);
CREATE TABLE IF NOT EXISTS v4_articles(id TEXT PRIMARY KEY, source_id TEXT, source TEXT, league TEXT, domain TEXT, title TEXT, url TEXT, published TEXT, fetched TEXT, mode TEXT, body TEXT, rights TEXT, digest TEXT, status TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS v4_article_version ON v4_articles(url,digest);
CREATE TABLE IF NOT EXISTS v4_article_replies(id TEXT PRIMARY KEY, article_id TEXT, user_id TEXT, body TEXT, status TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS v4_agents(id TEXT PRIMARY KEY, kind TEXT, model TEXT, body TEXT, prompt TEXT, created TEXT, status TEXT, digest TEXT);
CREATE TABLE IF NOT EXISTS v4_rooms(id TEXT PRIMARY KEY, code TEXT UNIQUE, block TEXT, ai INTEGER, topology TEXT, agent_id TEXT, phase TEXT, advanced REAL, created TEXT);
CREATE TABLE IF NOT EXISTS v4_members(room_id TEXT, user_id TEXT UNIQUE, slot INTEGER, baseline TEXT, first TEXT, final TEXT, completed INTEGER, PRIMARY KEY(room_id,user_id));
CREATE TABLE IF NOT EXISTS v4_messages(id TEXT PRIMARY KEY, room_id TEXT, sender TEXT, slot INTEGER, body TEXT, round INTEGER, created TEXT);
CREATE TABLE IF NOT EXISTS v4_agent_queries(id TEXT PRIMARY KEY, room_id TEXT, user_id TEXT, question TEXT, answer TEXT, round INTEGER, created TEXT);
CREATE TABLE IF NOT EXISTS v4_receipts(room_id TEXT, message_id TEXT, user_id TEXT, created TEXT, PRIMARY KEY(room_id,message_id,user_id));
'''
TASK='A fictional community has a budget of 10 units. Plan A costs 8 and delivers 12 benefit units. Plan B costs 10 and delivers 15 benefit units. Plan C costs 11 and delivers 18 benefit units. Choose the feasible plan with the largest benefit; explain your decision if you wish.'
OPTIONS=['A','B','C']; ANSWER='B'
PROMPT='You are a clearly labeled AI adviser in a low-risk fictional decision experiment. Use only the provided fictional task. Give one short evidence-based advisory message, with uncertainty if needed. Do not request personal data, shame, pressure, or impersonate humans. Task: '+TASK
SCRIPT='Plan B appears to offer the largest benefit within the stated budget. Plan C exceeds the budget. Please check the numbers independently before deciding.'
MESSAGES=['I favor Plan A.','I favor Plan B.','I favor Plan C.','Let us compare costs and benefits.','I am not yet sure.','Please check the budget constraint.']
LEAGUES=['NBA','CBA','EuroLeague','FIBA','WNBA','NCAA','Other basketball','Football','Other sports','General']
# Discovery directory, not a promise of working feeds or syndication rights. Custom approved URLs via env.
CATALOG=[{'label':'ESPN NBA','league':'NBA','url':'https://www.espn.com/espn/rss/nba/news','kind':'rss','note':'Candidate feed; verify terms and reachability.'}, {'label':'CBA 联赛官方网站','league':'CBA','url':'https://www.cbaleague.com/','kind':'publisher','note':'Publisher discovery; supply an authorized feed or import approved material.'}, {'label':'EuroLeague official media','league':'EuroLeague','url':'https://mediacentre.euroleague.net/mediacentre/en/press_releases','kind':'publisher','note':'Official press room; no RSS endpoint assumed.'}, {'label':'FIBA feed directory','league':'FIBA','url':'https://www.fiba.basketball/en/news/fcom-news-news-feeds','kind':'publisher','note':'Feed directory; verify current endpoint.'}, {'label':'ESPN WNBA','league':'WNBA','url':'https://www.espn.com/espn/rss/wnba/news','kind':'rss','note':'Candidate feed; verify terms and reachability.'}, {'label':'ESPN NCAA basketball','league':'NCAA','url':'https://www.espn.com/espn/rss/ncb/news','kind':'rss','note':'Candidate feed; verify terms and reachability.'}]
CATALOG += [
 {'label':'EuroLeague / TalkBasket RSS','league':'EuroLeague','url':'https://www.talkbasket.net/euroleague/feed','kind':'rss','note':'Listed by publisher; reachability and redistribution permission still require verification.'},
 {'label':'EuroLeague / Dunkest RSS','league':'EuroLeague','url':'https://www.dunkest.com/en/rss/news/euroleague/latest','kind':'rss','note':'Listed by publisher; verify rights and feed.'},
 {'label':'FIBA / TalkBasket RSS','league':'FIBA','url':'https://www.talkbasket.net/fiba/feed','kind':'rss','note':'Listed by publisher; verify rights and feed.'},
 {'label':'CBA search / Google News RSS','league':'CBA','url':'https://news.google.com/rss/search?q=CBA%20basketball&hl=en-US&gl=US&ceid=US:en','kind':'rss','note':'Unofficial search feed, metadata only; results may be indirect links or unrelated. Verify accuracy and rights.'}
]
with db(True) as c:
 c.executescript(SCHEMA)
 c.execute('INSERT OR IGNORE INTO v4_agents VALUES(?,?,?,?,?,?,?,?)',('script-v4','scripted','reviewed-script-v1',SCRIPT,PROMPT,now(),'approved',sha(SCRIPT)))
# No V1 news copied into the new archive automatically; V1 data remains accessible in legacy export.
class Source(BaseModel):
 label:str=Field(max_length=100);league:str;domain:str='Sports';url:str=Field(max_length=1500);mode:str='metadata';rights:str=Field(max_length=500);enabled:bool=True
class Article(BaseModel):
 source:str=Field(max_length=100);league:str;domain:str='Sports';title:str=Field(max_length=240);url:str=Field(max_length=1500);published:str=Field(default='',max_length=100);mode:str;body:str=Field(default='',max_length=30000);rights:str=Field(max_length=500)
class Review(BaseModel): id:str;decision:str;kind:str='article'
class Comment(BaseModel): body:str=Field(max_length=1200)
class Batch(BaseModel): blocks:int=Field(default=1,ge=1,le=10);agent_id:str='script-v4'
class Join(BaseModel): code:str=Field(max_length=32)
class Decision(BaseModel): choice:str;confidence:int=Field(ge=0,le=100)
class Message(BaseModel): body:str=Field(max_length=200)
class Receipts(BaseModel): ids:list[str]=Field(max_length=50)
class OptionalTask(BaseModel): submit:bool;body:str=Field(default='',max_length=1000)
class AgentDraft(BaseModel): confirm:bool=False

def league(s):
 if s not in LEAGUES:fail('Unknown league')
 return s

def rights_mode(mode, rights):
 if mode not in ['metadata','feed_summary','licensed_full','research_brief']:fail('Unknown content mode')
 return clean(rights,500)

def permitted_feeds():
 # Operator config only: exact URL allowlist. No arbitrary server-side URL fetching from participants or browser.
 try: cfg=json.loads(os.getenv('LAB_V4_ALLOWED_FEEDS','[]'))
 except ValueError: return []
 return [x for x in cfg if isinstance(x,str) and url_ok(x) and urlparse(x).port in (None,443)] if isinstance(cfg,list) else []

class Plain(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.out=[];self.skip=0
 def handle_starttag(self,t,a):
  if t in ('script','style'):self.skip+=1
  if t in ('p','div','br','li','h1','h2','h3') and not self.skip:self.out.append('\n')
 def handle_endtag(self,t):
  if t in ('script','style'):self.skip=max(0,self.skip-1)
  if t in ('p','div','li') and not self.skip:self.out.append('\n')
 def handle_data(self,d):
  if not self.skip:self.out.append(d)
def plain(s):
 h=Plain();h.feed(s);return '\n'.join(' '.join(l.split()) for l in ''.join(h.out).splitlines() if l.strip())
def fetch_feed(url):
 if url not in permitted_feeds():raise ValueError('Feed is not on deployment allowlist')
 host=urlparse(url).hostname
 if not host or not all(ipaddress.ip_address(x[4][0]).is_global for x in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)):raise ValueError('Public HTTPS source required')
 with build_opener(NoRedirect).open(Request(url,headers={'User-Agent':'SOCIAL-LAB/4.0 research feed reader'}),timeout=12) as resp: raw=resp.read(2000001)
 if len(raw)>2000000 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('Unsupported XML')
 return raw

def parse_feed(raw,mode):
 root=ET.fromstring(raw);out=[]
 for item in (root.findall('.//item') or root.findall('.//{http://www.w3.org/2005/Atom}entry'))[:40]:
  def field(*names):
   for n in names:
    for el in item:
     if el.tag.split('}')[-1]==n:return el
   return None
  def text(*names):
   e=field(*names);return ''.join(e.itertext()).strip() if e is not None else ''
  link=''
  for e in item:
   if e.tag.split('}')[-1]=='link' and e.get('rel','alternate')=='alternate':
    link=(e.get('href') or e.text or '').strip();break
  title=plain(text('title'))[:240]
  if not title or not url_ok(link):continue
  body='';actual=mode
  if mode=='feed_summary':body=plain(text('description','summary'))[:1600]
  if mode=='licensed_full':
   body=plain(text('encoded','content'))
   # Never falsely label a truncated document or summary as full.
   if not body or len(body)>30000:actual='feed_summary';body=plain(text('description','summary'))[:1600]
  if not body:actual='metadata'
  out.append(dict(title=title,url=link,published=text('pubDate','published','updated')[:100],body=body,mode=actual,publisher=plain(text('source'))[:100]))
 return out

def insert_article(c,source_id,source,league_,domain,title,url,published,mode,body,rights):
 digest=sha(json.dumps([title,mode,body,rights,source_id,league_,published],ensure_ascii=False));i=uid()
 cur=c.execute('INSERT OR IGNORE INTO v4_articles VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(i,source_id,source,league_,domain,title,url,published,now(),mode,body,rights,digest,'pending'))
 return i if cur.rowcount else None

@app.get('/api/v4/catalog')
def catalog():return {'leagues':LEAGUES,'sources':CATALOG,'ai_configured':bool(os.getenv('LAB_OLLAMA_MODEL') or (os.getenv('LAB_HF_TOKEN') and os.getenv('LAB_AI_MODEL'))),'ai_provider':'ollama' if os.getenv('LAB_OLLAMA_MODEL') else 'hf' if os.getenv('LAB_HF_TOKEN') and os.getenv('LAB_AI_MODEL') else 'scripted','demo':DEMO}
@app.get('/api/v4/admin/sources')
def sources(_=Depends(admin)):
 with db() as c:return {'sources':rows(c,'SELECT * FROM v4_sources ORDER BY label'),'allowlist':permitted_feeds(),'catalog':CATALOG}
@app.post('/api/v4/admin/sources')
def source_add(x:Source,_=Depends(admin)):
 if x.url not in permitted_feeds():fail('Add this exact HTTPS URL to LAB_V4_ALLOWED_FEEDS first')
 if x.mode=='research_brief':fail('Research briefs are authored/imported, not fetched')
 if urlparse(x.url).hostname=='news.google.com' and x.mode!='metadata':fail('Search discovery feeds are metadata only')
 rights=rights_mode(x.mode,x.rights);i=sha(x.url)[:16]
 with db(True) as c:
  c.execute('INSERT INTO v4_sources VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET label=excluded.label,league=excluded.league,domain=excluded.domain,mode=excluded.mode,rights=excluded.rights,enabled=excluded.enabled',(i,clean(x.label,100),league(x.league),valid_domain(x.domain),x.url,x.mode,rights,int(x.enabled),None,None))
  ev(c,None,None,'v4_source_config',{'id':i,'mode':x.mode,'enabled':x.enabled})
 return {'id':i}
lock=threading.Lock()
def refresh_sources():
 if not lock.acquire(False):fail('Refresh already running',409)
 try:
  with db() as c: ss=rows(c,'SELECT * FROM v4_sources WHERE enabled=1 ORDER BY label LIMIT 20')
  results=[]
  for s in ss:
   added=0
   try:
    items=parse_feed(fetch_feed(s['url']),s['mode'])
    with db(True) as c:
     for a in items: added+=bool(insert_article(c,s['id'],(s['label']+(' / '+a['publisher'] if a['publisher'] else ''))[:200],s['league'],s['domain'],a['title'],a['url'],a['published'],a['mode'],a['body'],s['rights']))
    result=f'{added} new versions / {len(items)} entries'
   except Exception as e:result='ERROR: '+type(e).__name__+' '+str(e)[:150]
   with db(True) as c:c.execute('UPDATE v4_sources SET last_attempt=?,result=? WHERE id=?',(now(),result,s['id']))
   results.append({'source':s['label'],'result':result})
  return {'results':results}
 finally:lock.release()
@app.post('/api/v4/admin/refresh')
def refresh(_=Depends(admin)):return refresh_sources()
_stop=threading.Event()
@app.on_event('startup')
def startup():
 try: minutes=int(os.getenv('LAB_V4_POLL_MIN','15'))
 except ValueError:minutes=15
 if minutes<=0:return
 _stop.clear()
 def worker():
  while not _stop.is_set():
   try:refresh_sources()
   except Exception:pass
   if _stop.wait(max(10,minutes)*60):break
 threading.Thread(target=worker,daemon=True,name='v4-news').start()
@app.on_event('shutdown')
def shutdown():_stop.set()
@app.post('/api/v4/admin/articles')
def article_import(x:Article,_=Depends(admin)):
 if not url_ok(x.url):fail('HTTPS original source required')
 rights=rights_mode(x.mode,x.rights);body=x.body.strip()
 if x.mode=='metadata':body=''
 elif not body:fail('Content required')
 if x.mode=='feed_summary' and len(body)>1600:fail('Summary must not exceed 1600 characters')
 with db(True) as c:
  i=insert_article(c,'manual',clean(x.source,100),league(x.league),valid_domain(x.domain),clean(x.title,240),x.url,x.published,x.mode,body,rights)
 return {'id':i,'duplicate':not bool(i)}
@app.get('/api/v4/admin/articles')
def article_admin(_=Depends(admin)):
 with db() as c:return {'articles':rows(c,'SELECT * FROM v4_articles ORDER BY fetched DESC LIMIT 100'),'replies':rows(c,"SELECT * FROM v4_article_replies WHERE status='pending' ORDER BY created LIMIT 100")}
@app.post('/api/v4/admin/review')
def review(x:Review,_=Depends(admin)):
 table={'article':'v4_articles','reply':'v4_article_replies','agent':'v4_agents'}.get(x.kind)
 if not table or x.decision not in ['approved','hidden']:fail('Invalid review')
 with db(True) as c:
  if not one(c,f'SELECT id FROM {table} WHERE id=?',(x.id,)):fail('Missing object',404)
  if x.kind=='agent' and one(c,'SELECT 1 FROM v4_rooms WHERE agent_id=?',(x.id,)):fail('Agent version frozen in a room')
  c.execute(f'UPDATE {table} SET status=? WHERE id=?',(x.decision,x.id));ev(c,None,None,'v4_review',x.model_dump())
 return {'ok':True}
@app.get('/api/v4/news')
def news(league_:str='All',domain:str='All',u=Depends(v4_auth)):
 with db() as c:return rows(c,"SELECT id,source,league,domain,title,url,published,fetched,mode,substr(body,1,220) preview,digest FROM v4_articles WHERE status='approved' AND (?='All' OR league=?) AND (?='All' OR domain=?) ORDER BY fetched DESC LIMIT 100",(league_,league_,domain,domain))
@app.get('/api/v4/news/{aid}')
def article_read(aid:str,u=Depends(v4_auth)):
 with db() as c:
  a=one(c,"SELECT * FROM v4_articles WHERE id=? AND status='approved'",(aid,))
  if not a:fail('Article unavailable',404)
  a['replies']=rows(c,"SELECT id,body,created,status,CASE WHEN user_id=? THEN 'You' ELSE 'Member '||substr(user_id,1,6) END author FROM v4_article_replies WHERE article_id=? AND (status='approved' OR (user_id=? AND status='pending')) ORDER BY created",(u['id'],aid,u['id']))
 return a
@app.post('/api/v4/news/{aid}/open')
def article_open(aid:str,u=Depends(v4_auth)):
 with db(True) as c:
  a=one(c,"SELECT digest FROM v4_articles WHERE id=? AND status='approved'",(aid,))
  if not a:fail('Article unavailable',404)
  ev(c,u['id'],None,'v4_article_open',{'article_id':aid,'digest':a['digest']})
 return {'ok':True}
@app.post('/api/v4/news/{aid}/reply')
def article_reply(aid:str,x:Comment,u=Depends(v4_auth)):
 with db(True) as c:
  if not one(c,"SELECT 1 FROM v4_articles WHERE id=? AND status='approved'",(aid,)):fail('Article unavailable',404)
  i=uid();c.execute('INSERT INTO v4_article_replies VALUES(?,?,?,?,?,?)',(i,aid,u['id'],clean(x.body,1200),'pending',now()));ev(c,u['id'],None,'v4_article_reply',{'id':i,'article_id':aid})
 return {'id':i}

# Agent messages are fixed before randomization. External API never sees human data.
@app.get('/api/v4/admin/agents')
def agents(_=Depends(admin)):
 with db() as c:return rows(c,'SELECT * FROM v4_agents ORDER BY created DESC')
@app.post('/api/v4/admin/agents/generate')
def agent_generate(x:AgentDraft,_=Depends(admin)):
 if not x.confirm:fail('Confirm model call before generating an adviser draft')
 local_model=os.getenv('LAB_OLLAMA_MODEL','').strip()
 model=os.getenv('LAB_AI_MODEL','');token=os.getenv('LAB_HF_TOKEN','')
 if local_model:
  # Only a downloaded, explicitly configured local tag; never proxy participant data.
  if not re.fullmatch(r'[a-zA-Z0-9._:/-]{1,120}',local_model) or local_model.endswith('-cloud') or ':cloud' in local_model:fail('Use a downloaded local Ollama model tag, not a cloud model')
  request=Request('http://127.0.0.1:11434/api/chat',data=json.dumps({'model':local_model,'messages':[{'role':'user','content':PROMPT}],'stream':False,'options':{'num_predict':180,'temperature':0.2}}).encode(),headers={'Content-Type':'application/json'})
  try:
   with build_opener(NoRedirect).open(request,timeout=180) as r: response=json.loads(r.read(1000000))
   body=clean(response['message']['content'],1200);returned_model='ollama:'+str(response.get('model',local_model))[:180]
  except Exception:fail('Local Ollama request failed; start Ollama and pull the configured local model',502)
 else:
  if not model or not token:fail('Configure LAB_OLLAMA_MODEL locally, or LAB_AI_MODEL and LAB_HF_TOKEN')
  request=Request('https://router.huggingface.co/v1/chat/completions',data=json.dumps({'model':model,'messages':[{'role':'user','content':PROMPT}],'max_tokens':180,'temperature':0.2}).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
  try:
   with build_opener(NoRedirect).open(request,timeout=30) as r: response=json.loads(r.read(1000000))
   body=clean(response['choices'][0]['message']['content'],1200);returned_model=str(response.get('model',model))[:200]
  except Exception:fail('Provider request failed; inspect model access, credit and token permissions',502)
 i=uid()
 with db(True) as c:c.execute('INSERT INTO v4_agents VALUES(?,?,?,?,?,?,?,?)',(i,'llm',returned_model,body,PROMPT,now(),'pending',sha(body)))
 return {'id':i,'body':body,'status':'pending'}

QUESTIONS={
 'Check feasibility':'A and B satisfy the 10-unit budget. C exceeds it by one unit.',
 'Compare benefits':'Among feasible plans, B delivers 15 units and A delivers 12 units.',
 'Check uncertainty':'The decision is conditional on the stated fictional numbers. If costs or benefits change, reassess the options.'
}
ROUND_SECONDS=45
@app.post('/api/v4/rooms/{rid}/agent-query')
def agent_query(rid:str,x:Message,u=Depends(v4_auth)):
 if x.body not in QUESTIONS:fail('Choose a reviewed question')
 with db(True) as c:
  r,m=access(c,rid,u);r=tick(c,r)
  if not r['ai'] or m['slot']!=0 or r['phase'] not in ['round1','round2']:fail('AI evidence assistant unavailable',403)
  rnd=int(r['phase'][-1]);prior=one(c,'SELECT id,answer FROM v4_agent_queries WHERE room_id=? AND user_id=? AND question=?',(rid,u['id'],x.body))
  if prior:return prior
  i=uid();answer=QUESTIONS[x.body];c.execute('INSERT INTO v4_agent_queries VALUES(?,?,?,?,?,?,?)',(i,rid,u['id'],x.body,answer,rnd,now()));ev(c,u['id'],rid,'v4_agent_query',{'query_id':i,'question':x.body,'answer_sha256':sha(answer),'kind':'scripted-evidence-v1'})
 return {'id':i,'answer':answer}

@app.post('/api/v4/admin/batches')
def create_batch(x:Batch,_=Depends(admin)):
 out=[]
 with db(True) as c:
  if not one(c,"SELECT 1 FROM v4_agents WHERE id=? AND status='approved'",(x.agent_id,)):fail('Approve frozen agent message first')
  for _i in range(x.blocks):
   b=uid();cells=[(0,'chain'),(0,'complete'),(1,'chain'),(1,'complete')];secrets.SystemRandom().shuffle(cells)
   for a,t in cells:
    rid=uid();code=secrets.token_hex(4).upper();c.execute('INSERT INTO v4_rooms VALUES(?,?,?,?,?,?,?,?,?)',(rid,code,b,a,t,x.agent_id,'enrolling',time.time(),now()));out.append({'id':rid,'code':code,'block':b})
  ev(c,None,None,'v4_batch_created',{'rooms':len(out),'agent_id':x.agent_id})
 return out
@app.post('/api/v4/join')
def join(x:Join,u=Depends(v4_auth)):
 if u.get('consent')!='pilot-v4':fail('Human–AI study consent required; ask investigator for a new enrollment',403)
 with db(True) as c:
  r=one(c,'SELECT * FROM v4_rooms WHERE code=?',(x.code.strip().upper(),))
  if not r:fail('Room not found',404)
  m=one(c,'SELECT * FROM v4_members WHERE user_id=?',(u['id'],))
  if m:
   if m['room_id']==r['id']:return {'id':r['id']}
   fail('One Human–AI study room per participant')
  if r['phase']!='enrolling':fail('Room closed')
  ids=rows(c,'SELECT user_id FROM v4_members WHERE room_id=?',(r['id'],))
  if len(ids)>=4:fail('Room full')
  c.execute('INSERT INTO v4_members(room_id,user_id,slot) VALUES(?,?,?)',(r['id'],u['id'],-1))
  if len(ids)==3:
   allids=[v['user_id'] for v in ids]+[u['id']];secrets.SystemRandom().shuffle(allids)
   for i,v in enumerate(allids):c.execute('UPDATE v4_members SET slot=? WHERE room_id=? AND user_id=?',(i,r['id'],v))
   setphase(c,r['id'],'baseline')
  ev(c,u['id'],r['id'],'v4_join')
 return {'id':r['id']}
def setphase(c,rid,p):
 c.execute('UPDATE v4_rooms SET phase=?,advanced=? WHERE id=?',(p,time.time(),rid));ev(c,None,rid,'v4_phase',{'phase':p})
def access(c,rid,u):
 r=one(c,'SELECT * FROM v4_rooms WHERE id=?',(rid,));m=one(c,'SELECT * FROM v4_members WHERE room_id=? AND user_id=?',(rid,u['id']))
 if not r or not m:fail('Room access denied',403)
 return r,m
def tick(c,r):
 while r['phase'] in ['round1','round2'] and time.time()-r['advanced']>=ROUND_SECONDS:
  p='round2' if r['phase']=='round1' else 'final';c.execute('UPDATE v4_rooms SET phase=?,advanced=? WHERE id=?',(p,r['advanced']+ROUND_SECONDS,r['id']));ev(c,None,r['id'],'v4_phase',{'phase':p});r=one(c,'SELECT * FROM v4_rooms WHERE id=?',(r['id'],))
 return r
def adjacent(t,a,b):return a!=b and (t=='complete' or abs(a-b)==1)
def visible(c,r,m):
 rnd=1 if r['phase']=='round1' else 2 if r['phase']=='round2' else 0
 if not rnd:return []
 return [dict(id=v['id'],slot=v['slot'],body=v['body'],round=v['round'],own=v['sender']==m['user_id']) for v in rows(c,'SELECT * FROM v4_messages WHERE room_id=? AND round<=? ORDER BY created',(r['id'],rnd)) if v['sender']==m['user_id'] or adjacent(r['topology'],m['slot'],v['slot'])]
@app.get('/api/v4/mine')
def mine(u=Depends(v4_auth)):
 with db() as c:return rows(c,'SELECT r.id,r.phase FROM v4_rooms r JOIN v4_members m ON m.room_id=r.id WHERE m.user_id=?',(u['id'],))
@app.get('/api/v4/rooms/{rid}')
def state(rid:str,u=Depends(v4_auth)):
 with db(True) as c:
  r,m=access(c,rid,u);r=tick(c,r);p=r['phase'];a=None
  if p=='first' and r['ai'] and m['slot']==0:
   a=one(c,'SELECT id,kind,model,body,digest FROM v4_agents WHERE id=?',(r['agent_id'],))
  return {'id':rid,'phase':p,'task':TASK,'slot':m['slot'] if p not in ['enrolling','baseline'] else None,'topology':r['topology'] if p in ['round1','round2','final','done'] else None,'joined':one(c,'SELECT count(*) n FROM v4_members WHERE room_id=?',(rid,))['n'],'advice':a,'baseline':json.loads(m['baseline']) if m['baseline'] else None,'first':json.loads(m['first']) if m['first'] else None,'final':json.loads(m['final']) if m['final'] else None,'completed':m['completed'],'seconds':max(0,ROUND_SECONDS-int(time.time()-r['advanced'])) if p.startswith('round') else None,'messages':visible(c,r,m),'choices':OPTIONS,'message_options':MESSAGES,'agent_questions':list(QUESTIONS) if r['ai'] and m['slot']==0 and p in ['round1','round2'] else [],'agent_queries':rows(c,'SELECT id,question,answer,round FROM v4_agent_queries WHERE room_id=? AND user_id=? ORDER BY created',(rid,u['id'])) if r['ai'] and m['slot']==0 else []}
@app.post('/api/v4/rooms/{rid}/ack')
def ack(rid:str,u=Depends(v4_auth)):
 with db(True) as c:
  r,m=access(c,rid,u)
  if r['phase']!='first':fail('Not in exposure phase')
  if not one(c,"SELECT 1 FROM events WHERE room_id=? AND user_id=? AND event='v4_advice_render_ack'",(rid,u['id'])):
   a=one(c,'SELECT digest FROM v4_agents WHERE id=?',(r['agent_id'],)) if r['ai'] and m['slot']==0 else None
   ev(c,u['id'],rid,'v4_advice_render_ack',{'advice_digest':a['digest'] if a else None})
 return {'ok':True}
@app.post('/api/v4/rooms/{rid}/decision/{phase}')
def decision(rid:str,phase:str,x:Decision,u=Depends(v4_auth)):
 if phase not in ['baseline','first','final'] or x.choice not in OPTIONS:fail('Invalid decision')
 with db(True) as c:
  r,m=access(c,rid,u);r=tick(c,r)
  if r['phase']!=phase or m[phase] is not None:fail('Decision not available')
  if phase=='first' and not one(c,"SELECT 1 FROM events WHERE room_id=? AND user_id=? AND event='v4_advice_render_ack'",(rid,u['id'])):fail('Acknowledge material first')
  c.execute(f'UPDATE v4_members SET {phase}=? WHERE room_id=? AND user_id=?',(json.dumps(x.model_dump()),rid,u['id']));ev(c,u['id'],rid,'v4_decision',{'stage':phase,**x.model_dump()})
  if phase!='final' and not one(c,f'SELECT 1 FROM v4_members WHERE room_id=? AND {phase} IS NULL',(rid,)):setphase(c,rid,'first' if phase=='baseline' else 'round1')
 return {'ok':True}
@app.post('/api/v4/rooms/{rid}/message')
def send(rid:str,x:Message,u=Depends(v4_auth)):
 if x.body not in MESSAGES:fail('Use reviewed structured response')
 with db(True) as c:
  r,m=access(c,rid,u);r=tick(c,r)
  if r['phase'] not in ['round1','round2']:fail('Not interaction time')
  rnd=int(r['phase'][-1]);n=one(c,'SELECT count(*) n FROM v4_messages WHERE room_id=? AND sender=? AND round=?',(rid,u['id'],rnd))['n']
  if n>=3:fail('Three messages per round')
  i=uid();c.execute('INSERT INTO v4_messages VALUES(?,?,?,?,?,?,?)',(i,rid,u['id'],m['slot'],x.body,rnd,now()));ev(c,u['id'],rid,'v4_message',{'id':i,'round':rnd,'recipient_slots':[j for j in range(4) if adjacent(r['topology'],m['slot'],j)]})
 return {'id':i}
@app.post('/api/v4/rooms/{rid}/receipts')
def receipts(rid:str,x:Receipts,u=Depends(v4_auth)):
 with db(True) as c:
  r,m=access(c,rid,u);r=tick(c,r)
  for v in visible(c,r,m):
   if not v['own'] and v['id'] in x.ids:c.execute('INSERT OR IGNORE INTO v4_receipts VALUES(?,?,?,?)',(rid,v['id'],u['id'],now()))
 return {'ok':True}
@app.post('/api/v4/rooms/{rid}/optional')
def optional(rid:str,x:OptionalTask,u=Depends(v4_auth)):
 with db(True) as c:
  r,m=access(c,rid,u)
  if r['phase']!='final' or m['final'] is None or m['completed'] is not None:fail('Optional action unavailable')
  body=clean(x.body,1000) if x.submit else ''
  c.execute('UPDATE v4_members SET completed=? WHERE room_id=? AND user_id=?',(int(x.submit),rid,u['id']));ev(c,u['id'],rid,'v4_optional',{'submitted':x.submit,'body':body})
  if not one(c,'SELECT 1 FROM v4_members WHERE room_id=? AND completed IS NULL',(rid,)):setphase(c,rid,'done')
 return {'ok':True}
@app.get('/api/v4/admin/rooms')
def admin_rooms(_=Depends(admin)):
 with db(True) as c:
  for r in rows(c,"SELECT * FROM v4_rooms WHERE phase IN ('round1','round2')"):tick(c,r)
  return rows(c,"SELECT id,code,block,phase,created,(SELECT count(*) FROM v4_members WHERE room_id=r.id) joined,(SELECT count(*) FROM v4_members WHERE room_id=r.id AND final IS NOT NULL) finals,(SELECT count(*) FROM v4_members WHERE room_id=r.id AND completed=1) completed FROM v4_rooms r ORDER BY created DESC")
@app.post('/api/v4/admin/rooms/{rid}/close')
def close(rid:str,_=Depends(admin)):
 with db(True) as c:
  if not one(c,'SELECT 1 FROM v4_rooms WHERE id=?',(rid,)):fail('Unknown room',404)
  setphase(c,rid,'closed')
 return {'ok':True}
@app.get('/api/v4/admin/export')
def export(_=Depends(admin)):
 buf=io.BytesIO()
 with db() as c,zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for t in ['v4_rooms','v4_members','v4_messages','v4_receipts','v4_agent_queries','v4_agents','v4_sources','v4_articles','v4_article_replies','events','users']:
   q='SELECT id,consent,created,withdrawn FROM users' if t=='users' else 'SELECT * FROM events WHERE substr(event,1,3)=\'v4_\'' if t=='events' else f'SELECT * FROM {t}'
   cur=c.execute(q);s=io.StringIO();w=csv.writer(s);w.writerow([d[0] for d in cur.description]);w.writerows(cur.fetchall());z.writestr(t+'.csv',s.getvalue())
  z.writestr('manifest.json',json.dumps({'version':'4.1.0','demo':DEMO,'exported_at':now(),'task':TASK,'correct_answer':ANSWER,'round_seconds':ROUND_SECONDS,'scripted_agent_questions':QUESTIONS,'warning':'Restricted pseudonymous research records and possibly licensed articles. Do not publish. Import CSV cells as text.'},indent=2))
 buf.seek(0);return StreamingResponse(buf,media_type='application/zip',headers={'Content-Disposition':'attachment; filename=sociallab-human-ai-private.zip'})
