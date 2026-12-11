"""Approved RSS metadata only; scoped credential, no user login or CAPTCHA bypass."""
import json, os, sys, urllib.request, xml.etree.ElementTree as ET, time, concurrent.futures
from pathlib import Path
from urllib.parse import urlsplit
from html import unescape
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw): return None

def normalized_date(value):
    if not value: return ''
    try:
        d=parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        try: d=datetime.fromisoformat(value.replace('Z','+00:00'))
        except (TypeError, ValueError, OverflowError): return ''
    if d.tzinfo is None: return ''  # No guessed time zone
    return d.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")

def get_entries(raw):
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper(): raise ValueError('Unexpected XML declaration')
    root=ET.fromstring(raw)
    def local(e):return e.tag.rsplit('}',1)[-1]
    for node in [e for e in root.iter() if local(e) in ('item','entry')][:8]:
        fields={local(c): c for c in node}
        def text(k):return unescape(''.join(fields[k].itertext())).strip() if k in fields else ''
        links=[c for c in node if local(c)=='link']
        url=next((c.get('href') or (c.text or '').strip() for c in links if c.get('rel','alternate')=='alternate'),'')
        title=text('title')
        if title and len(title)<=240 and len(url)<=1500 and urlsplit(url).scheme=='https' and urlsplit(url).hostname:
            yield dict(title=title,url=url,published=normalized_date(text('pubDate') or text('published') or text('date')))

def submit(article):
    base=os.environ['LAB_SUPABASE_URL'].rstrip('/')
    u=urlsplit(base)
    if u.scheme!='https' or not u.hostname or not u.hostname.endswith('.supabase.co') or u.path or u.query or u.fragment or u.username or u.password: raise ValueError('Invalid Supabase URL')
    key=os.environ['LAB_PUBLISHABLE_KEY']; token=os.environ['LAB_NEWS_INGEST_KEY']
    if not key.startswith('sb_publishable_') or len(token)!=64: raise ValueError('Invalid credential configuration')
    req=urllib.request.Request(base+'/rest/v1/rpc/social_lab_news_ingest',data=json.dumps(dict(ingest_key=token,article=article)).encode(),headers={'apikey':key,'Content-Type':'application/json'})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=20) as r: return json.load(r)['inserted']

def main():
    if os.getenv('LAB_NEWS_TEST_ONLY','').lower()=='true':
        result=submit(dict(league='NBA',source='SOCIAL-LAB TEST',title='Automatic news pipeline — SYNTHETIC TEST',url='https://socialai-lab.github.io/#synthetic-news-pipeline-test',rights='Original synthetic software test; not a real report',published=''))
        print('Synthetic test:', 'pending item inserted' if result else 'already exists; deduplicated')
        return
    # Existing administrator-approved feeds take precedence over the new defaults.
    catalog=json.loads((ROOT/'scripts/feeds.world.json').read_text())
    existing=json.loads((ROOT/'scripts/feeds.json').read_text())
    merged={f['feed']:f for f in catalog if f.get('feed')}
    for f in existing:
        # preserve previously approved overrides; legacy disabled entries do not turn on new sources
        if f.get('enabled') or f['feed'] not in merged: merged[f['feed']]=f
    feeds=[f for f in merged.values() if f.get('enabled') is True and str(f.get('rights','')).strip()]
    if not feeds: print('No approved feeds enabled');return
    # Bounded, rotating intake: maximum 20 feeds/run, 2 recent items per feed.
    # Rotate by six-hour slot so expanding the registry cannot starve later feeds.
    slot=int(time.time()//21600); offset=(slot*20)%len(feeds)
    batch=(feeds[offset:]+feeds[:offset])[:20]
    cutoff=datetime.now(timezone.utc)-timedelta(days=7)
    def fetch(f):
        if urlsplit(f['feed']).scheme!='https':raise ValueError('HTTPS required')
        req=urllib.request.Request(f['feed'],headers={'User-Agent':'SOCIAL-LAB research metadata reader'})
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as r: raw=r.read(2_000_001)
        if len(raw)>2_000_000:raise ValueError('Feed too large')
        entries=[]
        for e in get_entries(raw):
            if not e['published']: continue
            dt=datetime.fromisoformat(e['published'].replace('Z','+00:00'))
            if cutoff<=dt<=datetime.now(timezone.utc)+timedelta(hours=6):entries.append(e)
        return sorted(entries,key=lambda e:e['published'],reverse=True)[:2]
    errors=0; ok=0; deadline=time.monotonic()+220
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(fetch,f):f for f in batch}
        for future in concurrent.futures.as_completed(futures):
            f=futures[future]
            try:
                entries=future.result(); added=0
                for e in entries:
                    if time.monotonic()>deadline:raise TimeoutError('Run budget reached')
                    added+=bool(submit(dict(e,league=f['league'],source=f['source'],rights=f['rights'])))
                ok+=1; print(f['source'],len(entries),'recent candidates;',added,'new pending items')
            except HTTPError as e: errors+=1;print(f['source'],'HTTP',e.code,file=sys.stderr)
            except Exception as e: errors+=1;print(f['source'],type(e).__name__,file=sys.stderr)
    print('Run summary: successful feeds',ok,'failed feeds',errors)
    # Never report a completely failed fetch as a successful pipeline.
    if not ok:sys.exit(1)
if __name__=='__main__':
    try:main()
    except HTTPError as e: print('News pipeline HTTP',e.code,file=sys.stderr);sys.exit(1)
    except Exception as e: print('News pipeline',type(e).__name__,file=sys.stderr);sys.exit(1)
