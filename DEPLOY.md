# Deploy SOCIAL-LAB (GitHub Pages + Supabase Free)

## 1. Replace your current GitHub files
Upload the contents of this archive to `socialai-lab/socialai-lab.github.io`, keeping paths. `Settings → Pages → Deploy from a branch → main → /docs`. `docs/index.html` now runs the actual interface. It does not redirect or embed a screenshot. `docs/index.zh.html` is the Chinese interface. Backend not configured means navigation works but no shared data can be submitted.

## 2. Create Supabase
1. Open https://supabase.com/dashboard and create a Free project. Keep the database password private. Pick a region appropriate to participants and institutional policy.
2. SQL Editor → New query → paste **supabase/setup.sql** in full → Run. Use a new project; the script does not migrate existing SQLite records. Do not run bootstrap_test.sql or test.sql in a real project.
3. Authentication → Sign In / Providers → enable anonymous sign-ins. Keep email provider for administrator login only. Enable CAPTCHA/Turnstile before public recruitment (see https://supabase.com/docs/guides/auth/auth-anonymous and https://supabase.com/docs/guides/auth/auth-captcha). The configured default anonymous signup IP rate limit may affect a shared classroom network. Do not disable anti-abuse protection to bypass it.
4. Project Connect / Settings → API keys: copy Project URL and **Publishable key** (sb_publishable_…). Never put secret or service_role keys into GitHub Pages. Edit `docs/config.js` in GitHub:

```js
window.SOCIAL_LAB = {
  url: 'https://YOUR_PROJECT_REF.supabase.co',
  publishableKey: 'sb_publishable_YOUR_PUBLIC_KEY',
  turnstileSiteKey: ''
};
```

Set `turnstileSiteKey` to the public site key after enabling Turnstile in Supabase and configuring `socialai-lab.github.io` in the Cloudflare dashboard. The Turnstile *secret* goes only into Supabase Authentication CAPTCHA settings. No participant keys or emails are needed. A valid public key grants only the RPC's allowed operations, never admin access.

## 3. Admin
Authentication → Users → Add user → create your own email/password user and confirm email. This is the only ordinary website account requiring email. Copy the UUID from the Users table. SQL Editor, run (replace UUID):

```sql
insert into lab.admins(uid) values ('YOUR-ADMIN-UUID');
```

Open your site → Research Console → sign in. Admin token stays in page memory; switching language signs admin out. Public visitors can browse without creating auth users. Anonymous enrollment occurs only when they choose to contribute. Formal study recruitment defaults OFF; enable only in a disposable QA project for synthetic tests, or after applicable institutional approval, consent, data protection and power analysis. In the research console create a randomized block and copy the four room codes, four participants per room. Keep allocation order pre-specified. Separate browser profiles are needed for synthetic users. Check private results and chain-only visibility, close incomplete rooms, export blocks to your private computer. No real participants for software QA.

## 4. Global news
Manual: console → Reviewed news import → title/source/league/link/content mode/rights basis → import → approve. Full text requires permission; original research briefs are supported. Do not auto-publish copyrighted articles. `scripts/feeds.json` has disabled candidate sources NBA, CBA (unofficial discovery), EuroLeague, FIBA, WNBA, NCAA. Confirm terms and reachable feed before setting `enabled:true` and filling `rights`. The automated workflow collects metadata only. It never stores participant records. Source titles/links are deduplicated; no arbitrary URL fetch from browser.

For automated ingestion, create a separate confirmed email/password Auth user for the importer, then run:
```sql
insert into lab.importers(uid) values ('YOUR-IMPORTER-UUID');
```
The importer cannot read private data, approve articles, or run admin exports. Under repository Settings → Secrets and variables → Actions → New repository secret, configure `LAB_SUPABASE_URL`, `LAB_PUBLISHABLE_KEY`, `LAB_FEED_EMAIL`, `LAB_FEED_PASSWORD`. Enable Actions → Approved news metadata → Run workflow. Schedule runs twice daily, not guaranteed real-time. Workflows can be disabled after repository inactivity and Supabase free projects may pause. No artificial keepalive. Never commit secrets. Review source errors in Actions, approve in console. Stop or disable sources when no longer needed.

## 5. AI adviser (zero inference service fees)
Install Ollama locally, `ollama pull qwen2.5:1.5b`, `ollama run qwen2.5:1.5b`. Give it only the fictional hybrid task shown in the app, ask for concise evidence-based advice. Review the output, copy the exact text plus model/provenance into Frozen AI adviser, save, and select for a newly randomized block. Default script is clearly scripted, not live LLM. Cloud browser cannot call your laptop's localhost; cloud platform deliberately uses frozen advice to control treatment. Existing local Docker app retains its local model interface. No automatic live agent chat or per-user model calls in this cloud edition.

## 6. Capacity / cost
Free limits can change. Check https://supabase.com/pricing and dashboard usage. Budget 10,000 cumulative testers, not 10,000 concurrent. No uploads or passive clickstream. Two posts (600 chars each), five replies (300 chars), one room per study, three messages/round, two rounds, private baseline/first/final + optional actual task. Public listings 12 items, detail replies 20. Poll only when a room is open, 5 seconds in discussion / 12 elsewhere, paused in background. 350 MB total-database guard on enrollment and forum submissions (best effort, not a hard global disk cap). News importer capped at 5,000 rows; admin should archive offline under research policy. Check storage AND egress AND auth usage monthly, and use a staged load test before promising capacity. Actual Auth and database overhead depends on workload. No paid service required to try the architecture; not a guarantee of availability or cost for arbitrary use. Avoid entering real personal data; export and back up private data before free service pauses.

## 7. Verification
Check the `Cloud research protocol checks` workflow in Actions. It runs disposable PostgreSQL with a stub Auth identity, not actual Supabase; green CI is necessary but not sufficient. Validate real anonymous signup, two independent browsers, approved forum/news visibility, admin authorization and room isolation. Disable discussion/recruitment if any check fails. Test deletion/withdrawal under an approved retention policy. See QA_REPORT.md for what was tested here.

## 本地备用
原 FastAPI + SQLite 代码保留，可使用 `python run_demo.py` 启动；它是独立环境，不会与 Supabase 数据自动合并。云版默认不使用 Render 或 Hugging Face。
