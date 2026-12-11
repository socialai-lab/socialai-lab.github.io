from pathlib import Path
from playwright.sync_api import sync_playwright
import re
root=Path(__file__).resolve().parents[1]/'docs'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); errors=[]
 for lang,fn in [('en','index.html'),('zh','index.zh.html')]:
  page=b.new_page(viewport={'width':1440,'height':960});page.on('pageerror',lambda e:errors.append(str(e)))
  html=re.sub(r'<script defer.*?</script>','',(root/fn).read_text()).replace('<link rel="stylesheet" href="style.css">','<style>'+(root/'style.css').read_text()+'</style>')
  page.set_content(html);page.evaluate("""()=>{const s=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>s.get(k)||null,setItem:(k,v)=>s.set(k,v),removeItem:k=>s.delete(k)}});history.replaceState=()=>{}}""")
  for js in ['config.js','home-'+lang+'.js','workspace.js']:page.add_script_tag(content=(root/js).read_text())
  page.wait_for_selector('.hero');page.screenshot(path='/mnt/data/SOCIAL-LAB_Cloud_'+('English' if lang=='en' else 'Chinese')+'.png',full_page=True)
  page.click('nav [data-page=forum]');page.wait_for_selector('#new');page.click('#new');page.wait_for_selector('#enroll');assert page.locator('#alias').count()==1;assert page.locator('#invite').count()==0;assert page.locator('#email').count()==0;page.click('#closemodal')
  page.click('nav [data-page=global]');page.wait_for_selector('[data-filter=NBA]');page.click('[data-filter=NBA]');page.wait_for_selector('[data-filter=NBA].active');page.click('nav [data-page=hybrid]');page.wait_for_selector('#join');page.click('nav [data-page=study]');page.wait_for_selector('#join');page.click('nav [data-page=protocol]');page.wait_for_selector('.compact');page.click('nav [data-page=vcontrol]');page.wait_for_selector('#adminlogin');page.close()
 assert not errors,errors;b.close()
print('PASS: actual EN/ZH UI rendering, all navigation, anonymous dialog, no email/invite for public participation; offline DOM test.')
