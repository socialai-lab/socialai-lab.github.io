<div align="center">

# SOCIAL-LAB

**Human–AI Networked Intelligence**

*A research platform for language, collective cognition, and causally reliable decision-making.*

[Website](https://socialai-lab.github.io/) · [简体中文](README.zh-CN.md) · [Research Protocol](RESEARCH_PROTOCOL.md) · [Issues](https://github.com/socialai-lab/socialai-lab.github.io/issues)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-storage-003B57?logo=sqlite&logoColor=white) ![Research](https://img.shields.io/badge/Status-research%20prototype-8466C0)

<img src="docs/preview.png" alt="SOCIAL-LAB research workspace preview" width="95%">

<sub>Research workspace preview rendered with synthetic demonstration data.</sub>

</div>

## Overview

Language is more than a channel for exchanging information. Its social meaning may influence individual judgments, interpersonal interactions, and collective decisions. SOCIAL-LAB investigates these processes in networks of humans and AI advisers.

The platform connects naturalistic discussions with controlled behavioral experiments, keeping observational evidence separate from randomized interventions. Its goal is to support reproducible research on social language, network interference, human–AI interaction, and reliable collective decisions.

## Research spaces

| Space | Purpose |
| --- | --- |
| **Idea Exchange** | Share research ideas, exchange moderated feedback, and observe discussion patterns. |
| **Global Observatory** | Explore news across sports, education, technology, community, and research; preserve source attribution and article versions. |
| **Social Language Lab** | Study evaluative language and peer interaction through randomized group experiments. |
| **Human–AI Lab** | Compare AI advice availability and chain versus complete human communication networks. |
| **Research Console** | Configure experiment blocks, review materials, manage adviser versions, and export private research records. |

## Research questions

- How do socially evaluative expressions affect judgments and subsequent behavior?
- When does the influence of a message extend beyond its direct recipient?
- How do communication structures change the effects of AI advice on human groups?
- Can language-grounded evidence improve the reliability of collective decisions?

These are research questions, not established findings of the platform.

## Design principles

- **Evidence before inference:** observational discussion data alone do not establish causal effects.
- **Controlled interventions:** randomize assigned conditions and preserve treatment versions.
- **Human agency:** real participants make private decisions; scripts do not substitute for missing human participants.
- **Reproducibility:** retain experiment conditions, exposure acknowledgments, interaction logs, and analysis protocols.
- **Responsible research:** protect participant data, respect content rights, and obtain applicable ethics approval before research recruitment.

## Quick start

Requires Python 3.11 (recommended). Run a synthetic-data demonstration locally:

```bash
git clone https://github.com/socialai-lab/socialai-lab.github.io.git
cd socialai-lab.github.io
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run_demo.py
```

Open [localhost:7860](http://localhost:7860). The terminal prints the demo invitation and administrator credentials. Use separate browser sessions for multi-user tests. Do not collect research participant data in demo mode.

The public project website is static; the interactive workspace requires a separate running backend. Local Ollama and optional hosted model inference are supported for generating reviewed, frozen adviser content. Live experimental evidence answers are currently scripted.

## Documentation

| Document | Contents |
| --- | --- |
| [Deployment guide](DEPLOY_FREE.md) | Local execution, hosting options, and model setup |
| [Operations guide](OPERATIONS.md) | Configuration and administrative workflows |
| [News setup](NEWS_SETUP.md) | Approved feeds, rights, and content review |
| [Research protocol](RESEARCH_PROTOCOL.md) | Human–AI experiment design and estimands |
| [Social language protocol](RESEARCH_PROTOCOL_V1.md) | Social-language experimental design |
| [Data dictionary](DATA_DICTIONARY.md) | Research records and export schema |
| [Quality assurance](QA_REPORT.md) | Tests, coverage, and known limitations |

## Project status and collaboration

SOCIAL-LAB is an actively developed research prototype. Synthetic integration and interface tests are documented in the QA report. Cloud deployment, live news connectivity, real model calls, and formal human-participant studies require separate validation. No participant dataset or scientific results are claimed here.

Researchers interested in causal NLP, computational social science, network science, and human–AI interaction are welcome to discuss research designs and report reproducible issues through [GitHub Issues](https://github.com/socialai-lab/socialai-lab.github.io/issues). Please never include participant records, credentials, or restricted article content in a public issue.

The repository is publicly viewable; a software license has not yet been specified. Contact the project maintainers before redistribution or reuse beyond applicable rights.

---

<div align="center">

**SOCIAL-LAB · Language / Cognition / Interaction / Decision**

[Project website](https://socialai-lab.github.io/) · [中文文档](README.zh-CN.md)

</div>
