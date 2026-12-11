# Minimal data dictionary
- Auth (Supabase managed): anonymous random UUID, technical auth metadata; no app-requested real name, email or phone. Provider may retain technical logs. Admin/importer email separate.
- `lab.people`: UUID, nickname, join time, withdrawn flag. Two posts and five replies lifetime per identity. Public alias only, not internal UUID.
- `lab.posts` / `lab.replies`: domain, bounded title/body, timestamps, review state; 600 / 300 chars. News stored once in `lab.news`; 12,000 chars maximum for authorized full text or brief.
- `lab.rooms`: randomized block, assignment, topology, task, frozen adviser, phase; four participants share one room record.
- `lab.members`: per study one row per participant; three bounded private measurements, display acknowledgment, consent timestamp/reference, optional action and 300-char contribution, withdrawal. No per-poll writes except phase advance.
- `lab.messages`: up to three fixed strings per round, two rounds per study. `lab.receipts`: unique visible message/recipient pair, not repeated tracking events. No clickstream.
- Exports: private JSON one block at a time, pseudonymous UUIDs not anonymous. Public users cannot read research tables. Admin explicitly authorized by database UUID. No secret key in frontend.
- Cost estimate: 10,000 testers × illustrative 10–25 KB app/row/index/auth allocation ≈ 100–250 MB; not measured or guaranteed. Worst-case Unicode text and Auth overhead can exceed that. Monitor actual `pg_database_size` and billing egress. 350 MB guard is partial; it does not cap all writes or Auth signups. Study and discussion switches enable manual stop. Data retention/deletion handled under institutional protocol, not silently purged.
