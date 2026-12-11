# V4 data dictionary

Private export tables (V1 retained separately). IDs are pseudonymous; not anonymous. Timestamp UTC except advanced epoch seconds. Import CSV fields as text; may contain untrusted content.

| table | content |
|---|---|
| v4_rooms | room id, blind invite code, block, ai assignment 0/1, topology, frozen agent version, phase, time |
| v4_members | room/user id, random slot 0–3, baseline/first/final JSON choice + confidence, completed 1/0/NULL |
| v4_messages | structured message, sender and slot, round, creation; permitted recipients determined by assigned graph |
| v4_receipts | rendered peer message acknowledgment per user/message (not proof of reading) |
| v4_agent_queries | fixed scripted question and answer, round, user, room |
| v4_agents | immutable reviewed content, model label, kind scripted/llm, prompt, digest, status |
| v4_sources | operator-approved RSS URL, channel, mode, rights, enabled, last attempt/result |
| v4_articles | immutable version of title/text/link/source/channel/date/mode/rights/digest; status can be moderated |
| v4_article_replies | moderated comment with pseudonymous ID, article version, status |
| events | V4 event log, time, JSON; exposure and message recipients, phases, decisions, optional behavior |
| users | id, consent version, created, withdrawn; no token hash or alias in export |
| manifest.json | V4 task, correct answer, timings, questions, demo flag and warning |

`completed=1` means an optional suggestion was submitted (not independently validated task quality), 0 means explicitly skipped, blank means missing/not submitted. Incomplete enrollment slots are planned slots, not observed persons. For `final` etc., blank = missing. Never silently turn missing into observed zero. No edge influence weights inferred from receipt events. V4 user data requires version-specific consent.
