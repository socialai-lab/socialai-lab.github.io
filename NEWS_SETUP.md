# Global Observatory · Source onboarding

候选来源（先核验使用权、HTTP 状态和返回内容；目录链接不等于授权或实时连通）：

| Channel | Source | Candidate |
|---|---|---|
| NBA | ESPN RSS | https://www.espn.com/espn/rss/nba/news |
| CBA | CBA league official website (manual link/authorized import) | https://www.cbaleague.com/ |
| CBA | Google News search RSS (unofficial discovery; metadata only; results may be irrelevant; indirect links) | https://news.google.com/rss/search?q=CBA%20basketball&hl=en-US&gl=US&ceid=US:en |
| EuroLeague | TalkBasket publisher RSS directory | https://www.talkbasket.net/rss-feeds |
| EuroLeague | TalkBasket feed | https://www.talkbasket.net/euroleague/feed |
| EuroLeague | Dunkest publisher RSS directory | https://www.dunkest.com/en/rss |
| EuroLeague | Dunkest feed | https://www.dunkest.com/en/rss/news/euroleague/latest |
| EuroLeague | official media releases | https://mediacentre.euroleague.net/mediacentre/en/press_releases |
| FIBA | FIBA feed directory | https://www.fiba.basketball/en/news/fcom-news-news-feeds |
| FIBA | TalkBasket feed | https://www.talkbasket.net/fiba/feed |
| WNBA | ESPN candidate | https://www.espn.com/espn/rss/wnba/news |
| NCAA | ESPN candidate | https://www.espn.com/espn/rss/ncb/news |

Source URLs listed by publishers or third-party feed directories; live endpoints have **not** been end-to-end tested. Google News search feed is not official CBA. For a genuine CBA publisher feed use a verified licensed source provided by the operator, not a guessed endpoint. Use metadata mode unless rights for more are explicitly verified.

## Workflow

`LAB_V4_ALLOWED_FEEDS` exact HTTPS URLs JSON array → Human–AI Control → source config → refresh → status → approve article version → participant Global Observatory → channel → reading & discussion. No auto approval. Set `LAB_V4_POLL_MIN=15` to refresh while the service is active. Source requests capped to 20 enabled sources, 40 items/source, 12 s request timeout, 2 MB XML, redirects intentionally rejected; verify canonical HTTPS URL if redirect errors. DNS public-IP check and operator-only allowlist reduce risk, not comprehensive SSRF hardening. For production restrict network egress as well. No arbitrary web page scraping, paywall bypass, image copying or automatic translation. The RSS parser supports RSS/Atom and explicit content fields, not every vendor JSON API. An authorized syndication service can expose a permitted RSS/Atom feed or export content for manual import.

## Full reports vs briefs

- `licensed_full`: authorization explicitly covers reuse of complete material; feed must provide full content field and editor must verify it truly is the whole report. Manual import supports body, attribution and permission record. If missing/oversize feed body, fallback to summary or metadata. Do not mark as licensed without rights.
- `research_brief`: author a new independent report grounded in reliable sources. Not a copy or a translation of full third-party text. Example structure: headline, event date & context, verified facts, competing explanations, uncertainty, open research question, source links. Primary source URL stored as link; additional sources can be written in body as plain text. Editor controls publication; no automatic fabricated headlines or claims.
- `feed_summary`: only authorized source preview (up to 1600 characters). `metadata`: title and link; the source website may have its own access rules.

For research, article version is immutable (digest + source + timestamp); content edits create new versions requiring separate approval. Opens are observational and don't prove reading. News discussion and fixed Human–AI task are separate; causal attribution requires appropriate randomization, not natural comment order. Do not include licensed full text or human comments in public GitHub exports.
