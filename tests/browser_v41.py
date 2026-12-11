"""Offline real browser + actual ASGI API bridge; no external deployment claimed."""
import os,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
T=tempfile.TemporaryDirectory();os.environ.update(LAB_DEMO='1',LAB_DB=str(Path(T.name)/'qa.sqlite'),LAB_ADMIN_TOKEN='test-admin',LAB_INVITE_CODE='test-invite',LAB_V4_POLL_MIN='0')
from app import app
from fastapi.testclient import TestClient
c=TestClient(app);out=Path(sys.argv[1] if len(sys.argv)>1 else 'previews');out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox']);errs=[]
 for en in [False,True]:
  page=b.new_page(viewport={'width':1440,'height':950});page.on('pageerror',lambda e:errs.append(str(e)))
  suffix='.en' if en else ''
  html=(ROOT/f'static/index{suffix}.html').read_text().replace('<link rel="stylesheet" href="/static/style.css">','<style>'+(ROOT/'static/style.css').read_text()+'</style>')
  for name in ['language',f'v4{suffix}',f'app{suffix}']:html=html.replace(f'<script defer src="/static/{name}.js"></script>','')
  js=(ROOT/f'static/v4{suffix}.js').read_text()+'\n'+(ROOT/f'static/app{suffix}.js').read_text()
  def request(path,opts):
   resp=c.request(opts.get('method','GET'),path,headers=opts.get('headers',{}),content=opts.get('body'));return {'status':resp.status_code,'body':resp.text}
  page.expose_function('qaRequest',request);page.set_content(html);page.evaluate("""()=>{const s=new Map();Object.defineProperty(window,'sessionStorage',{value:{getItem:k=>s.get(k)||null,setItem:(k,v)=>s.set(k,v),removeItem:k=>s.delete(k)}});history.replaceState=()=>{};window.fetch=async(path,opts={})=>{let r=await window.qaRequest(path,opts);return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}}""");page.add_script_tag(content=js);page.wait_for_selector('.vhero');page.screenshot(path=str(out/('SOCIAL-LAB_English.png' if en else 'SOCIAL-LAB_Chinese.png')),full_page=True)
  page.locator('#account').click();page.locator('#alias').fill('QA Test '+str(en));page.locator('#invite').fill('test-invite');page.locator('#adult').check();page.locator('#consent').check();page.locator('#enroll').click();page.wait_for_function("document.querySelector('#account').textContent.includes('QA Test')")
  page.locator('[data-page=global]').click();page.wait_for_selector('.vtoolbar');assert ('Global basketball sources' if en else '全球篮球来源') in page.locator('#content').inner_text()
  page.locator('[data-page=vcontrol]').click();page.locator('#vKey').fill('test-admin');page.locator('#vLogin').click();page.wait_for_selector('#vBatch');assert ('Configure authorized RSS' if en else '配置已授权 RSS') in page.locator('#content').inner_text();page.close()
 assert not errs,errs;b.close();print('PASS both language bundles, enrollment, Global Observatory and control plane (offline bridge; navigation blocked)')
