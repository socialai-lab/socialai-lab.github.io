# Private export schema

All timestamps UTC ISO 8601. IDs are pseudonymous. All exported CSVs are confidential; user-generated text may contain identifiers even if instructions prohibit them. `manifest.json` includes protocol version, treatment text, control, task, demo flag and export timestamp. Preserve each run separately; avoid pooling demo with research.

| CSV | Unit | Main fields |
|---|---|---|
| users | participant | id, consent version, created, withdrawn flag; no aliases or token hashes |
| rooms | randomized group | id, code, domain, title, block, arm (0/1), interaction (0/1), phase, created, advanced |
| members | participant-room | room_id, user_id, role (focal/peer/unassigned), baseline, first_score, final_score, opt_in, completed |
| messages | structured peer feedback | id, room_id, user_id, body, created |
| events | audit event | id, user_id, room_id, event, payload JSON, created |
| posts | observational thread | id, user_id, domain, kind, title, body, source, status, created |
| replies | observational reply | id, post_id, user_id, body, status, created |
| news | reviewed link metadata | id, domain, title, url, source, published, fetched, status |

`stimulus_render_ack`: browser acknowledged rendered assigned material; no guarantee of comprehension. `peer_render_ack`: rendered message IDs, no guarantee of reading. `forum_open`: opened approved post. `optional_task_submitted`: actual submitted text. `optional_task_declined`: explicit refusal after opt-in. `outcome`: final judgment and opt-in. `phase`: state transition. `withdrawal_requested`: administrative action required. No IP address, browser fingerprint or exact location is collected in app database; host infrastructure may retain access logs. Do not publish raw text or trace IDs without approved privacy process.
