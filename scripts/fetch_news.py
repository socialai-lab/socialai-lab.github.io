"""Fetch operator-approved feed metadata only. No article scraping, no participant records."""
import json, os, sys, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from html import unescape
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kw): return None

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
        if title and urlsplit(url).scheme=='https' and urlsplit(url).hostname:
            yield dict(title=title[:240],url=url[:1500],published=(text('pubDate') or text('published') or text('updated'))[:100])

def main():
    feeds=[f for f in json.loads((ROOT/'scripts/feeds.json').read_text()) if f.get('enabled') and f.get('rights')]
    if not feeds: print('No approved feeds enabled');return
    base=os.environ['LAB_SUPABASE_URL'].rstrip('/'); key=os.environ['LAB_PUBLISHABLE_KEY']; token=None
    def call(path,body):
        h={'apikey':key,'Content-Type':'application/json'}
        if token:h['Authorization']='Bearer '+token
        req=urllib.request.Request(base+path,data=json.dumps(body).encode(),headers=h)
        with urllib.request.urlopen(req,timeout=20) as r:return json.load(r)
    token=call('/auth/v1/token?grant_type=password',dict(email=os.environ['LAB_FEED_EMAIL'],password=os.environ['LAB_FEED_PASSWORD']))['access_token']
    opener=urllib.request.build_opener(NoRedirect()); errors=0
    for f in feeds[:12]:
        try:
            if urlsplit(f['feed']).scheme!='https':raise ValueError('HTTPS required')
            req=urllib.request.Request(f['feed'],headers={'User-Agent':'SOCIAL-LAB research metadata reader'})
            with opener.open(req,timeout=15) as r: raw=r.read(2_000_001)
            if len(raw)>2_000_000:raise ValueError('Feed too large')
            entries=list(get_entries(raw))
            for e in entries:call('/rest/v1/rpc/social_lab',{'op':'admin_news','p':dict(e,league=f['league'],source=f['source'],mode='metadata',body='',rights=f['rights'])})
            print(f['source'],len(entries),'candidates submitted (duplicates ignored)')
        except Exception as e: errors+=1;print(f['source'],type(e).__name__,str(e)[:150],file=sys.stderr)
    if errors:sys.exit(1)
if __name__=='__main__':main()
