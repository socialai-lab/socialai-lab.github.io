"""Bounded public-feed intake. No paid APIs, no user text, no access-control bypass."""
import json, os, sys, urllib.request, xml.etree.ElementTree as ET, time, concurrent.futures, re, ipaddress
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from html import unescape
from html.parser import HTMLParser
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw): return None

def host_key(host):
    return (host or '').lower().removeprefix('www.')
def feed_redirect_ok(original, target):
    a,b=urlsplit(original),urlsplit(target)
    return (b.scheme=='https' and b.hostname and not b.username and not b.password and b.port in (None,443)
            and host_key(a.hostname)==host_key(b.hostname))
def read_feed(url, opener=None):
    if not feed_redirect_ok(url,url): raise ValueError('HTTPS feed required')
    opener=opener or urllib.request.build_opener(NoRedirect()); current=url
    for _ in range(4):
        req=urllib.request.Request(current,headers={'User-Agent':'SOCIAL-LAB research metadata reader','Accept':'application/rss+xml, application/atom+xml, application/xml, text/xml'})
        try:
            with opener.open(req,timeout=10) as r: raw=r.read(2_000_001)
            if len(raw)>2_000_000: raise ValueError('Feed too large')
            return raw
        except HTTPError as e:
            if e.code not in (301,302,303,307,308): raise
            target=urljoin(current,e.headers.get('Location',''))
            e.close()
            if not feed_redirect_ok(url,target) or target==current: raise ValueError('Unapproved feed redirect')
            current=target
    raise ValueError('Feed redirect limit')

def normalized_date(value):
    if not value:return ''
    try:d=parsedate_to_datetime(value)
    except (TypeError,ValueError,OverflowError):
        try:d=datetime.fromisoformat(value.replace('Z','+00:00'))
        except (TypeError,ValueError,OverflowError):return ''
    if d.tzinfo is None:return ''
    return d.astimezone(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
class Plain(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
    def handle_starttag(self,t,attrs):
        if t in ('script','style'):self.skip+=1
        if t in ('p','br','li','div'):self.parts.append('\n')
    def handle_endtag(self,t):
        if t in ('script','style') and self.skip:self.skip-=1
        if t in ('p','li','div'):self.parts.append('\n')
    def handle_data(self,d):
        if not self.skip:self.parts.append(d)
def plain(text):
    p=Plain();p.feed(text);return re.sub(r'\n\s*\n+', '\n\n', ''.join(p.parts)).strip()
def get_entries(raw):
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('Unexpected XML declaration')
    root=ET.fromstring(raw)
    def local(e):return e.tag.rsplit('}',1)[-1]
    for node in [e for e in root.iter() if local(e) in ('item','entry')][:20]:
        fields={local(c):c for c in node}
        def text(k):return unescape(''.join(fields[k].itertext())).strip() if k in fields else ''
        links=[c for c in node if local(c)=='link']
        url=next((c.get('href') or (c.text or '').strip() for c in links if c.get('rel','alternate')=='alternate'),'')
        title=plain(text('title')); u=urlsplit(url)
        if u.scheme=='http' and u.hostname in ('www.info.gov.hk','sc.isd.gov.hk','www.ruanyifeng.com','ruanyifeng.com'):
            url='https://'+url[7:];u=urlsplit(url)
        if title and len(title)<=240 and len(url)<=1500 and u.scheme=='https' and u.hostname and not u.username and not u.password:
            summary=plain(text('description') or text('summary'));author=plain(text('creator') or text('author'))
            if 'author' in fields:
                author=next(((c.text or '').strip() for c in fields['author'] if local(c)=='name'),author)
            yield dict(title=title,url=url,published=normalized_date(text('pubDate') or text('published') or text('date')),author=author[:240],summary=summary if len(summary)<=12000 else '')

def credentials():
    base=os.environ.get('LAB_SUPABASE_URL','').strip().rstrip('/');u=urlsplit(base)
    if u.scheme!='https' or not u.hostname or not u.hostname.endswith('.supabase.co') or u.path or u.query or u.fragment or u.username or u.password:raise ValueError('LAB_SUPABASE_URL')
    key=os.environ.get('LAB_PUBLISHABLE_KEY','').strip();token=os.environ.get('LAB_NEWS_INGEST_KEY','').strip()
    if not key.startswith('sb_publishable_'):raise ValueError('LAB_PUBLISHABLE_KEY')
    if not re.fullmatch(r'[a-fA-F0-9]{64}',token):raise ValueError('LAB_NEWS_INGEST_KEY')
    return base,key,token

def submit(article):
    base,key,token=credentials()
    req=urllib.request.Request(base+'/rest/v1/rpc/social_lab_editorial_ingest',data=json.dumps(dict(ingest_key=token,article=article)).encode(),headers={'apikey':key,'Content-Type':'application/json'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as r:return json.load(r)

# Local CPU inference, only when explicitly provisioned in the workflow. No hosted inference calls.
MODELS={}; translate_count=0; translation_disabled=False
def translate_title(title,lang):
    global translate_count,translation_disabled
    if translation_disabled or os.getenv('LAB_TRANSLATE','').lower()!='true' or lang not in ('en','zh') or translate_count>=16:return {}
    direction='en-zh' if lang=='en' else 'zh-en'; name='Helsinki-NLP/opus-mt-'+direction
    try:
        import torch
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        if name not in MODELS:
            torch.set_num_threads(2)
            tok=AutoTokenizer.from_pretrained(name,trust_remote_code=False)
            mod=AutoModelForSeq2SeqLM.from_pretrained(name,trust_remote_code=False);mod.eval();MODELS[name]=(tok,mod)
        tok,mod=MODELS[name];translate_count+=1
        with torch.inference_mode():out=mod.generate(**tok(title,return_tensors='pt',truncation=True,max_length=256),max_new_tokens=128,num_beams=3)
        value=tok.decode(out[0],skip_special_tokens=True).strip()
        if not value or value==title or len(value)>480:return {}
        if lang=='en' and not re.search(r'[\u3400-\u9fff]',value):return {}
        if lang=='zh' and not re.search(r'[a-zA-Z]',value):return {}
        revision=getattr(mod.config,'_commit_hash',None) or 'unresolved'
        return {('title_zh' if lang=='en' else 'title_en'):value,'translation_model':name+'@'+revision}
    except Exception as e:
        translation_disabled=True; print('Local translation unavailable:',type(e).__name__,file=sys.stderr);return {}

def choose_batch(feeds,slot):
    # Do not let one publisher's regional channels monopolize intake; rotate within groups.
    groups={'china':[],'environment':[],'gv':[],'other':[]}
    for f in feeds:
        n=f['source'];g='environment' if n.startswith('Mongabay') else 'gv' if n.startswith('Global Voices') else 'china' if f.get('region')=='CN' else 'other';groups[g].append(f)
    out=[]
    for g,cap in [('china',4),('other',10),('gv',8),('environment',4)]:
        xs=groups[g]
        if xs:
            i=(slot*cap)%len(xs);out.extend((xs[i:]+xs[:i])[:cap])
    return out[:26]

def classify(title,default):
    if default not in ('General','Headlines','Society'):return default
    terms=[('Sports',r'\b(sport|football|basketball|olympic|tennis|cricket)\b|体育|籃球|篮球|足球|賽事|赛事|運動會|运动会'),('Technology',r'\b(technology|robotics|artificial intelligence|semiconductor|AI)\b|科技|芯片|晶片|人工智能|机器人'),('Entertainment News',r'\b(film|cinema|celebrity|festival|concert)\b|电影|電影|演唱會|演唱会|娛樂|娱乐'),('Health',r'\b(health|hospital|vaccine)\b|健康|醫療|医疗|医院|醫院'),('Education',r'\b(school|university|education)\b|教育|大學|大学|學校|学校'),('Economy',r'\b(economy|trade|inflation|finance|employment)\b|經濟|经济|金融|貿易|贸易|就業|就业')]
    return next((k for k,p in terms if re.search(p,title,re.I)),default)

def fetch(f):
    raw=read_feed(f['feed']); now=datetime.now(timezone.utc);cutoff=now-timedelta(days=7)
    entries=[]
    for e in get_entries(raw):
        if not e['published']:continue
        if f.get('weekly') and '科技爱好者周刊' not in e['title']:continue
        if f.get('article_hosts') and urlsplit(e['url']).hostname not in f['article_hosts']:continue
        dt=datetime.fromisoformat(e['published'].replace('Z','+00:00'))
        if cutoff<=dt<=now+timedelta(hours=6):entries.append(e)
    return sorted(entries,key=lambda e:e['published'],reverse=True)[:2]

def main():
    credentials()
    if os.getenv('LAB_NEWS_TEST_ONLY','').lower()=='true':
        result=submit(dict(league='NBA',source='SOCIAL-LAB TEST',title='Automatic news pipeline — SYNTHETIC TEST',url='https://socialai-lab.github.io/#synthetic-news-pipeline-test',rights='Original synthetic software test; not a real report',published=''))
        print('Synthetic test:', 'pending item inserted' if result['inserted'] else 'already exists; deduplicated');return
    catalog=json.loads((ROOT/'scripts/feeds.world.json').read_text());existing=json.loads((ROOT/'scripts/feeds.json').read_text())
    # New registry policy wins on overlapping URLs. Separate administrator-approved additions still work.
    merged={f['feed']:f for f in existing if f.get('feed')};merged.update({f['feed']:f for f in catalog if f.get('feed')})
    feeds=[f for f in merged.values() if f.get('enabled') is True and str(f.get('rights','')).strip()]
    if not feeds:raise ValueError('No approved feeds enabled')
    batch=choose_batch(feeds,int(time.time()//21600));deadline=time.monotonic()+420; ok=errors=inserted=automatic=0
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        fs={pool.submit(fetch,f):f for f in batch}
        for future in concurrent.futures.as_completed(fs):
            f=fs[future]
            try:
                entries=future.result();added=auto=0
                for e in entries:
                    if time.monotonic()>deadline:raise TimeoutError('Run budget reached')
                    article=dict(league=classify(e['title'],f['league']),source=f['source'],rights=f['rights'],title=e['title'],url=e['url'],published=e['published'],author=e['author'])
                    if f.get('summary') and e['summary']:article['summary']=e['summary']
                    z=submit(article);added+=bool(z['inserted']);auto+=bool(z.get('auto_published'))
                    if f.get('translation') and z.get('needs_translation') and (not f['source'].startswith('Global Voices') or e['author']):
                        translated=translate_title(e['title'],f.get('language'))
                        if translated:submit(dict(article,**translated))
                inserted+=added;automatic+=auto;ok+=1;print(f['source'],len(entries),'recent;',added,'new;',auto,'auto-published',flush=True)
            except HTTPError as e:errors+=1;print(f['source'],'HTTP',e.code,file=sys.stderr)
            except Exception as e:errors+=1;print(f['source'],type(e).__name__,file=sys.stderr)
    print('Run summary:',ok,'successful feeds;',errors,'failed feeds;',inserted,'new;',automatic,'auto-published')
    if not ok:sys.exit(1)
if __name__=='__main__':
    try:main()
    except HTTPError as e:print('News pipeline HTTP',e.code,file=sys.stderr);sys.exit(1)
    except ValueError as e:
        msg=str(e); print('News pipeline configuration:',msg if msg in ('LAB_SUPABASE_URL','LAB_PUBLISHABLE_KEY','LAB_NEWS_INGEST_KEY','No approved feeds enabled') else 'invalid payload',file=sys.stderr);sys.exit(1)
    except Exception as e:print('News pipeline',type(e).__name__,file=sys.stderr);sys.exit(1)
