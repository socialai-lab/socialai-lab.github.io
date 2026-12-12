import io, json, os, unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from datetime import datetime,timezone
import fetch_news as f
class EditorialTest(unittest.TestCase):
 def test_rss(self):
  x=list(f.get_entries(b'<rss xmlns:dc="http://purl.org/dc/elements/1.1/"><channel><item><title>Science &amp; society</title><link>https://example.org/a</link><pubDate>Fri, 11 Dec 2026 12:00:00 GMT</pubDate><dc:creator>Writer</dc:creator><description>&lt;p&gt;Text&lt;/p&gt;&lt;script&gt;unsafe&lt;/script&gt;</description></item></channel></rss>'))[0]
  self.assertEqual(x['title'],'Science & society');self.assertEqual(x['author'],'Writer');self.assertEqual(x['summary'],'Text');self.assertEqual(x['published'],'2026-12-11T12:00:00Z')
 def test_atom(self):
  x=list(f.get_entries(b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>News</title><link rel="alternate" href="https://example.org/a"/><published>2026-12-11T12:00:00+08:00</published><author><name>Reporter</name></author></entry></feed>'))[0]
  self.assertEqual(x['published'],'2026-12-11T04:00:00Z');self.assertEqual(x['author'],'Reporter')
 def test_reject_xml(self):
  with self.assertRaises(ValueError):list(f.get_entries(b'<!DOCTYPE rss><rss/>'))
 def test_redirect(self):
  self.assertTrue(f.feed_redirect_ok('https://www.example.org/a','https://example.org/b'))
  for bad in ['http://example.org/a','https://evil.org/a','https://example.org:81/a','https://user@example.org/a']:
   self.assertFalse(f.feed_redirect_ok('https://example.org/a',bad))
  from unittest.mock import Mock
  op=Mock();op.open.side_effect=[HTTPError('https://example.org/a',301,'redirect',{'Location':'/b'},None),io.BytesIO(b'<rss/>')];self.assertEqual(f.read_feed('https://example.org/a',op),b'<rss/>')
  op=Mock();op.open.side_effect=HTTPError('https://example.org/a',403,'denied',{},None)
  with self.assertRaises(HTTPError):f.read_feed('https://example.org/a',op)
 def test_rotation(self):
  feeds=[x for x in json.loads((f.ROOT/'scripts/feeds.world.json').read_text()) if x.get('enabled')]
  self.assertEqual(len(feeds),38);seen=set()
  for i in range(50):
   b=f.choose_batch(feeds,i);self.assertLessEqual(len(b),26);self.assertLessEqual(sum(x['source'].startswith('Mongabay') for x in b),4);seen.update(x['source'] for x in b)
  self.assertEqual(seen,{x['source'] for x in feeds})
 def test_taxonomy(self):
  c=json.loads((f.ROOT/'docs/taxonomy.json').read_text());topics={t[0] for a in c for t in a['topics']}|{a['id'] for a in c}
  self.assertIn(f.classify('Basketball and football','General'),'Sports');self.assertEqual(f.classify('医院健康','General'),'Health')
  for x in json.loads((f.ROOT/'scripts/feeds.world.json').read_text()): self.assertIn(x['league'],topics)
 def test_credentials(self):
  with patch.dict(os.environ,{'LAB_SUPABASE_URL':'https://example.supabase.co','LAB_PUBLISHABLE_KEY':'sb_publishable_demo','LAB_NEWS_INGEST_KEY':'a'*64},clear=True):self.assertEqual(f.credentials()[0],'https://example.supabase.co')
  with patch.dict(os.environ,{},clear=True):
   with self.assertRaises(ValueError):f.credentials()
 def test_disabled_translation(self):
  with patch.dict(os.environ,{'LAB_TRANSLATE':'false'}):self.assertEqual(f.translate_title('News','en'),{})
if __name__=='__main__':unittest.main()
