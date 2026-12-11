# QA and deployment status
- JavaScript syntax: passed (`node --check`).
- Browser: actual English and Chinese DOM rendered using original stylesheet and home components; all nav pages, anonymous dialog, news filter, research room and console entry tested offline. Browser environment blocks real navigation; language bundles rendered separately, not a verified deployed switch. No fake shared data.
- Python scripts: compiled; disabled source configuration exits without network access.
- PostgreSQL: new cloud schema and RPC implementation not executed here (PostgreSQL server unavailable). Added disposable PostgreSQL CI with Auth stub covering role checks, moderation, room transitions, chain message visibility and forged receipts. Run it after upload. Do not treat this as passed until CI is green.
- Real Supabase anonymous signup, CAPTCHA, API permissions, RSS endpoints and cross-device experiment not yet validated. No Supabase project or credentials supplied. No production or load test; 10k is a target, not a certification. Local fallback retained but not re-tested in this migration. Some previous local features (live evidence Q&A, auto LLM generation, fine-grained open-event logs) not in cloud implementation. Existing SQLite data not migrated.
- Public UI has no release numbers; dependency/API names and historical local files can retain technical identifiers for reproducibility.
