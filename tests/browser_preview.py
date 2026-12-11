"""Offline Chromium UI check (TestClient bridge). No external URL navigation.
Optional dependencies: playwright, Chromium executable. Generates synthetic QA screenshots.
"""
import os,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));T=tempfile.TemporaryDirectory()
os.environ.update(LAB_DEMO='1',LAB_INVITE_CODE='demo-local',LAB_ADMIN_TOKEN='demo-admin-local',LAB_DB=str(Path(T.name)/'qa.sqlite'))
from fastapi.testclient import TestClient
from app import app
c=TestClient(app);out=Path(sys.argv[1] if len(sys.argv)>1 else 'previews');out.mkdir(parents=True,exist_ok=True)
html=(ROOT/'static/index.html').read_text().replace('<link rel="stylesheet" href="/static/style.css">','<style>'+(ROOT/'static/style.css').read_text()+'</style>').replace('<script defer src="/static/app.js"></script>','').replace('<script defer src="/static/v4.js"></script>','');js=(ROOT/'static/v4.js').read_text()+'\n'+(ROOT/'static/app.js').read_text()
def request(path,opts):
 resp=c.request(opts.get('method','GET'),path,headers=opts.get('headers',{}),content=opts.get('body'));return {'status':resp.status_code,'body':resp.text}
with sync_playwright() as p:
 args={'headless':True,'args':['--no-sandbox']};exe=os.getenv('CHROMIUM_EXECUTABLE','/usr/bin/chromium')
 if Path(exe).exists():args['executable_path']=exe
 b=p.chromium.launch(**args);page=b.new_page(viewport={'width':1440,'height':1060},device_scale_factor=1);errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
 def setup(page):
  page.expose_function('qaRequest',request);page.set_content(html);page.evaluate("""()=>{const s=new Map();Object.defineProperty(window,'sessionStorage',{value:{getItem:k=>s.get(k)||null,setItem:(k,v)=>s.set(k,v),removeItem:k=>s.delete(k)}});history.replaceState=()=>{};window.fetch=async(path,opts={})=>{let r=await window.qaRequest(path,opts);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}}""");page.add_script_tag(content=js);page.wait_for_selector('.hero')
 setup(page);page.screenshot(path=str(out/'SOCIAL-LAB_UI_preview.png'),full_page=True);page.locator('#account').click();page.locator('#alias').fill('UI Test');page.locator('#invite').fill('demo-local');page.locator('#adult').check();page.locator('#consent').check();page.locator('#enroll').click();page.wait_for_function("document.querySelector('#account').textContent.includes('UI Test')");page.locator('[data-page=forum]').click();page.wait_for_selector('#newpost');page.locator('#newpost').click();page.locator('#pt').fill('A pilot collaboration idea');page.locator('#pb').fill('How should a fictional club allocate equipment?');page.locator('#submitpost').click();page.wait_for_selector('.post');page.screenshot(path=str(out/'SOCIAL-LAB_Idea_preview.png'),full_page=True);page.locator('[data-page=admin]').click();page.locator('#adminkey').fill('demo-admin-local');page.locator('#adminlogin').click();page.wait_for_selector('#createbatch');page.locator('#createbatch').click();page.wait_for_selector('.roomrow');page.screenshot(path=str(out/'SOCIAL-LAB_Console_preview.png'),full_page=True);assert not errs,errs
 mobile=b.new_page(viewport={'width':390,'height':844},device_scale_factor=1);setup(mobile);assert mobile.evaluate('document.documentElement.scrollWidth')<=390;b.close();print('PASS offline UI + mobile layout')
