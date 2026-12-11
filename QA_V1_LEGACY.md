# QA report — V1.0.0

- Python syntax and Node JavaScript syntax checked.
- `tests/smoke.py`: PASS. 16 synthetic accounts; 4 randomized cells; unauthorized endpoints rejected; forum moderation and reply approval; focal/peer stimulus isolation; baseline/private/interaction/outcome gating; no-chat restriction; missing outcomes retained; ZIP export excludes aliases and token hashes; slot-level missing bounds; withdrawal disables account.
- Browser: offline Playwright/Chromium rendering of actual HTML/CSS/JS with fetch requests bridged to FastAPI TestClient. PASS homepage, participant enrollment, forum Idea creation, admin sign-in, room creation, mobile width 390 px. No browser JavaScript exceptions observed. Screenshots reflect synthetic QA state only.
- Blocker: environment browser URL navigation denied (including localhost); therefore no direct live HTTP browser end-to-end verification. Docker image build/HF deployment and authorized live RSS source not tested. Server-side automated tests do not validate production security, cross-device connectivity, storage persistence, or genuine human outcomes.
- Synthetic RSS fixture: PASS parse, deduplication, pending review, approval visibility; live network fetch remains untested.
