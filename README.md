<div align="center">

# SOCIAL-LAB
### Human–AI Networked Intelligence

*A research workspace for language, collective cognition and causally reliable decisions.*

[Website](https://socialai-lab.github.io/) · [简体中文](README.zh-CN.md) · [Deployment](DEPLOY.md) · [Research](CLOUD_RESEARCH.md)

</div>

## Overview
Language is more than a channel for information. SOCIAL-LAB investigates how social evaluation, interpersonal interaction, and AI advice shape human judgments and collective decisions. It separates open observation from controlled experiments and keeps participant data minimal.

## Research spaces
| Space | Purpose |
|---|---|
| Idea Exchange | Anonymous, moderated discussion across domains |
| Global Observatory | Reviewed reports and source-linked research briefs |
| Social Language Lab | Evaluation framing and interaction experiments |
| Human–AI Lab | Randomized frozen advice and network topology |
| Research Console | Moderation, experiment operations, private block export |

## Design principles
- Open browsing; no participant email, password or real name.
- Pseudonymous session only on contribution; study-specific consent before enrollment.
- Bounded text, no uploads or passive clickstream, private research tables.
- Actual randomized assignments and outcomes, not invented influence scores.
- Separate observational and interventional evidence; preserve raw stimulus text.

## Getting started
The actual bilingual frontend is in `docs/`. Publish `main /docs` using GitHub Pages. Configure a Supabase Free project with `supabase/setup.sql`, then set only the public project URL and publishable key in `docs/config.js`. See [deployment guide](DEPLOY.md). An independent local FastAPI/SQLite fallback is included.

## Research & contributions
See [research protocol](CLOUD_RESEARCH.md), [data dictionary](CLOUD_DATA.md), [QA report](QA_REPORT.md), and `scripts/analyze.py`. Questions and issues are welcome. This is a research prototype, not a production recruitment or social-network service. Formal human studies require institutional review, consent, privacy and deployment validation. No real study data are included.
