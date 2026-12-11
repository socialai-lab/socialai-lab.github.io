# V4 release QA

- Based on extracted V1 GitHub archive. V1 legacy core smoke passed (16 synthetic test accounts, four cells, forum, role/phase access, private exports, missing bounds, withdrawal and synthetic RSS).
- V4 integration smoke passed: 16 synthetic test accounts across all four assignment cells, new consent gate, unauthorized access, private initial and final decisions, chain/complete visibility and server-side receipt restrictions, focal-only advice and scripted question access, optional task, deliberate missingness bounds, article import/approval/replies, mock RSS XML and deduplication, metadata/summary/full distinction, private export and withdrawal.
- Offline Chromium UI test passed (actual FastAPI TestClient bridge; not remote cloud browser): home, signup, article league filter and reading, control plane, random batch, room join, private decisions, AI evidence query and 390 px mobile width. Screenshot content synthetic and labeled QA; not real news or research results.
- JavaScript syntax checks and Python compilation passed.
- External provider API, actual RSS HTTP reachability, actual HF Docker build/deployment, real browser-to-cloud network, persistence on cloud mounts, and production-scale concurrency/security have not been tested. Credentials/licensing/IRB are user-side requirements. No actual research data. Default source list is discovery only, no real feeds automatically enabled. The initial LLM suggestion is frozen prior to experiment; question assistant is scripted. V4 is not a free-form autonomous multi-agent deployment.

## V4.1 additional checks
- V1/V4 synthetic integration regressions passed; JS syntax checks passed for both UI bundles.
- Bilingual HTTP routes and local Ollama request/permission/pending-review behavior verified with mocked model response; consistent SQLite snapshot verified.
- Both Chinese and English frontends rendered in offline Chromium against actual API bridge: enrollment, news and admin console passed. Browser navigation is blocked by environment policy; live toggle/reload/session retention must be verified after deployment.
- No actual cloud deployment, model weights/inference, external RSS or real human study performed. UI does not translate research payloads; Chinese interface retains some technical English labels and API errors.

## Public branding refresh
- Removed public release numbers from both languages, project landing pages and Space title. Internal API routes, schema, consent and research provenance identifiers retained for compatibility. Re-rendered landing page preview; all three synthetic smoke suites, both language browser bridge checks and JavaScript syntax checks passed. No live deployment performed.
