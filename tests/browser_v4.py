"""Offline Chromium with actual FastAPI TestClient bridge; QA fixtures, not research results."""
import os,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));T=tempfile.TemporaryDirectory()
os.environ.update(LAB_DEMO='1',LAB_INVITE_CODE='demo-local',LAB_ADMIN_TOKEN='demo-admin-local',LAB_DB=str(Path(T.name)/'qa.sqlite'),LAB_V4_POLL_MIN='0',LAB_V4_ALLOWED_FEEDS='["https://www.espn.com/espn/rss/nba/news"]')
from fastapi.testclient import TestClient
from app import app,db
c=TestClient(app);out=Path(sys.argv[1] if len(sys.argv)>1 else 'previews');out.mkdir(parents=True,exist_ok=True)
html=(ROOT/'static/index.html').read_text().replace('<link rel="stylesheet" href="/static/style.css">','<style>'+(ROOT/'static/style.css').read_text()+'</style>').replace('<script defer src="/static/app.js"></script>','').replace('<script defer src="/static/v4.js"></script>','');js=(ROOT/'static/v4.js').read_text()+'\n'+(ROOT/'static/app.js').read_text()
def request(path,opts):
 resp=c.request(opts.get('method','GET'),path,headers=opts.get('headers',{}),content=opts.get('body'));return {'status':resp.status_code,'body':resp.text}
admin={'X-Admin-Token':'demo-admin-local'}
for league,title in [('NBA','QA / Fictional analysis: how evidence changes a team decision'),('CBA','QA / Fictional analysis: evaluating a youth training proposal'),('EuroLeague','QA / Fictional analysis: comparing two collaboration plans')]:
 a=c.post('/api/v4/admin/articles',headers=admin,json={'source':'Synthetic editorial fixture','league':league,'domain':'Sports','title':title,'url':'https://example.org/qa/'+league,'mode':'research_brief','body':'This is a fictional UI test article, not real news.\n\nBackground\nA fictional club considers a change in its training schedule.\n\nEvidence and uncertainty\nNo real performance or human data were collected. This article exists only to demonstrate the reading view.\n\nDiscussion question\nWhat additional evidence would support a reliable decision?','rights':'Original synthetic UI fixture'}).json();c.post('/api/v4/admin/review',headers=admin,json={'id':a['id'],'decision':'approved'})
with sync_playwright() as p:
 args={'headless':True,'args':['--no-sandbox']};exe=os.getenv('CHROMIUM_EXECUTABLE','/usr/bin/chromium')
 if Path(exe).exists():args['executable_path']=exe
 b=p.chromium.launch(**args);page=b.new_page(viewport={'width':1440,'height':1040},device_scale_factor=1);errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
 def setup(pg):
  pg.expose_function('qaRequest',request);pg.set_content(html);pg.evaluate("""()=>{const s=new Map();Object.defineProperty(window,'sessionStorage',{value:{getItem:k=>s.get(k)||null,setItem:(k,v)=>s.set(k,v),removeItem:k=>s.delete(k)}});history.replaceState=()=>{};window.fetch=async(path,opts={})=>{let r=await window.qaRequest(path,opts);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}}""");pg.add_script_tag(content=js);pg.wait_for_selector('.vhero')
 setup(page);page.screenshot(path=str(out/'SOCIAL-LAB_V4_Overview.png'),full_page=True)
 page.locator('#account').click();page.locator('#alias').fill('UI Test');page.locator('#invite').fill('demo-local');page.locator('#adult').check();page.locator('#consent').check();page.locator('#enroll').click();page.wait_for_function("document.querySelector('#account').textContent.includes('UI Test')");page.locator('[data-page=global]').click();page.wait_for_selector('[data-article]');page.screenshot(path=str(out/'SOCIAL-LAB_V4_Global.png'),full_page=True)
 page.locator('[data-league=CBA]').click();page.wait_for_function("document.querySelectorAll('[data-article]').length===1");page.locator('[data-article]').click();page.wait_for_selector('.readertext');page.screenshot(path=str(out/'SOCIAL-LAB_V4_Reader.png'));page.locator('#closemodal').click()
 page.locator('[data-page=vcontrol]').click();page.locator('#vKey').fill('demo-admin-local');page.locator('#vLogin').click();page.wait_for_selector('#vBatch');page.locator('#vBatch').click();page.wait_for_selector('.roomrow');page.screenshot(path=str(out/'SOCIAL-LAB_V4_Console.png'),full_page=True)
 with db() as conn:r=dict(conn.execute("SELECT * FROM v4_rooms WHERE ai=1 AND topology='chain'").fetchone())
 page.locator('[data-page=hybrid]').click();page.wait_for_selector('#vCode');page.locator('#vCode').fill(r['code']);page.locator('#vJoin').click();page.wait_for_selector('.steps');tok=page.evaluate('token');h={'Authorization':'Bearer '+tok};hs=[h]
 for i in range(3):
  u=c.post('/api/enroll',json={'alias':'QA peer '+str(i),'invite':'demo-local','consent':True,'adult':True}).json();hh={'Authorization':'Bearer '+u['token']};hs.append(hh);c.post('/api/v4/join',headers=hh,json={'code':r['code']})
 # Make screenshot participant the focal slot for test rendering ONLY. Never used for real experiments.
 with db(True) as conn:
  own=c.get('/api/me',headers=h).json()['id'];m=dict(conn.execute('SELECT * FROM v4_members WHERE user_id=?',(own,)).fetchone());conn.execute('UPDATE v4_members SET slot=? WHERE room_id=? AND slot=0',(m['slot'],r['id']));conn.execute('UPDATE v4_members SET slot=0 WHERE user_id=?',(own,))
 for hh in hs[1:]:c.post('/api/v4/rooms/'+r['id']+'/decision/baseline',headers=hh,json={'choice':'A','confidence':50})
 page.wait_for_selector('#vChoice');page.locator('#vChoice').select_option('A');page.locator('#vDecision').click();page.wait_for_selector('.stimulus');page.wait_for_function("document.querySelector('.stimulus').textContent.includes('AI ADVISER')")
 for hh in hs[1:]:c.post('/api/v4/rooms/'+r['id']+'/ack',headers=hh,json={});c.post('/api/v4/rooms/'+r['id']+'/decision/first',headers=hh,json={'choice':'B','confidence':75})
 page.locator('#vChoice').select_option('B');page.locator('#vDecision').click();page.wait_for_selector('#vAsk');page.locator('#vAsk').click();page.wait_for_function("document.querySelector('#vAnswers').textContent.includes('exceeds')");page.screenshot(path=str(out/'SOCIAL-LAB_V4_Hybrid.png'),full_page=True)
 assert not errs,errs
 mobile=b.new_page(viewport={'width':390,'height':844},device_scale_factor=1);setup(mobile);assert mobile.evaluate('document.documentElement.scrollWidth')<=390;b.close();print('PASS offline V4 browser flow + mobile viewport')
