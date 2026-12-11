# SOCIAL-LAB · World Atlas / 全球资讯地球

## Upgrade an already-deployed site / 已部署网站增量升级

Requires the previous community and scoped news-ingestion migrations. Keep your existing `docs/config.js`, `scripts/feeds.json`, administrator and GitHub Actions secrets. This archive intentionally excludes those configuration files. No new services or paid map APIs.

1. Supabase → SQL Editor → New query. Run **all** of `supabase/world_upgrade.sql` once. It creates two private regional lookup tables, inserts taxonomy/source lookup rows and adds a public read-only listing RPC with an administrator-only regional assignment operation. It does not change credentials, existing rows, consent or experiment logic. Do not rerun `setup.sql` or `create_news_key.sql`. Verify:
   ```sql
   select to_regprocedure('public.social_lab_world(text,jsonb)');
   select count(*) from lab.topics;
   select public.social_lab_world('feed','{"region":"All","kind":"news"}'::jsonb);
   ```
2. Upload this archive's files into the same paths in the existing GitHub repository. Keep Pages `main /docs`. Do not erase the repository. On Mac show hidden `.github` folder (Command+Shift+.).
3. Actions → Cloud research protocol checks. Check the PostgreSQL integration test and Pages build. `world_test.sql` is only for disposable CI, never the production SQL Editor.
4. Refresh website. Overview and Today contain the real rotatable globe. Region controls in Discover/Today query the database server-side. China edition filters domestic source mapping; clicking China on the globe includes international feeds covering China. Global edition includes foreign source coverage of China. Existing unmatched manual articles remain under All / Unclassified; future manual imports can choose region in the console. Regional selection filters news, not independent community posts; posts are shared globally. No country or location inference about testers.
5. Actions → Approved news metadata → Run workflow. First use `test_only` checked to verify the existing scoped ingestion credential. Then uncheck and run the real intake. Check logs for successful/failed feeds, and approve eligible items in the research console. The original workflow and credentials are preserved. No need to rotate the key. The pipeline imports metadata (not full text), with source link and rights note. Today uses UTC dates. No payment/API subscription required by this code.

## Source catalog

25 domains, 307 topic IDs, 636 directory entries (not unique publishers), 44 specific feed URLs, 18 default configured endpoints. Catalog entries are not proof of availability or licensing. `scripts/feeds.world.json` configures the new feeds; existing enabled feeds in `scripts/feeds.json` override matching URLs. To disable a feed, set enabled=false in the world file and in any existing enabled override. For new candidates, check provider terms and live feed first, record the applicable rights statement, then add a specific URL and enable. The searchable directory in the website represents bundled catalog configuration, not runtime health or later changes to local overrides. Never treat it as an availability dashboard. `scripts/source_catalog.json` is the machine-readable catalog. `docs/world-catalog.js` is the browser snapshot. Update both if modifying catalog data.

Default configured endpoints: UN Geneva press releases (website display explicitly allowed); SAnews (two feeds); PIB India; Japan Digital Agency; NASA JPL and CNEOS; 11 Mongabay location feeds (coverage tags from its documented template). Terms may exclude third-party content; review before publishing. Mongabay regional tags describe coverage, not media nationality. Original article link is retained. Metadata only; no copying body, images or translations. Feed policy URLs recorded in JSON. Other sources (including China News RSS, Korea.net, The Conversation, BBC, sports and entertainment outlets) are candidates until rights and access are confirmed. Some candidates have directory links but no machine endpoint. No paywall bypass or external image scraping. For Chinese domestic news, verify applicable rights and local regulatory requirements before public operation.

The feed process rotates through up to 20 sources every six hours, accepts up to two recent dated items per source per run and deduplicates via the existing scoped SQL endpoint. No automatic deletion of research records. Existing 5,000-item and 350 MB database guard remains; monitor usage, stop ingestion or export/curate old news before hitting it. No promise of 10,000 concurrent users or permanent free quotas. News content remains in the existing Supabase database so comments and research IDs stay intact; a static archive migration is not included. Full text can still be imported manually where licensed; full text harvesting is not included. GitHub workflow can fail on networking, source changes, rate limits or credentials. The schedule is best-effort, not real-time.

Map geometry: Natural Earth low-resolution land outlines (public domain), https://www.naturalearthdata.com/about/terms-of-use/ . Rendered as a local point-cloud globe; no administrative borders, location permission, third-party map tiles, or live tracking. The map is editorial navigation, not measured influence.

## Validation

Actual browser DOM (English/Chinese) passed region button navigation, source search, grouped Basketball filtering and lab navigation in offline mode. JS syntax and Python compilation passed. SQL integration test supplied; cloud PostgreSQL, actual RSS connections, user session and capacity tests remain pending. No change to existing CAPTCHA login path. Screenshot generated from offline front-end, not fake live news.
