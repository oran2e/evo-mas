# Evolutionary Multi-Agent Collaboration System

[![CI/CD](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml/badge.svg)](https://github.com/oran2e/evo-mas/actions/workflows/ci.yml)

NLP final project — a domain-general task executor that finishes unattended.
Repository: https://github.com/oran2e/evo-mas · Team of 2

## Start here

- **Project handbook** (proposal, roadmap, how we work, deliverables, report skeleton):
  [`docs/HANDBOOK.md`](docs/HANDBOOK.md)
- **System architecture** (contracts, schemas, topology, endpoint probe):
  [`docs/architecture.md`](docs/architecture.md)
- **Execution plan** (8 phases, each with a gate): [`docs/plan.md`](docs/plan.md)
- **Decision log**: [`docs/decisions.md`](docs/decisions.md)
- **Robustness review**: [`docs/robustness.md`](docs/robustness.md)
- **Development prompt** (paste into a coding session to start a phase):
  [`docs/DEV_PROMPT.md`](docs/DEV_PROMPT.md)

## Before pushing

```bash
python scripts/robustness_check.py   # secrets, timeouts, swallowed errors, isolation
gh run list --limit 5               # CI status
```

CI (`.github/workflows/ci.yml`) runs the same gate on every push/PR, then packages the docs
bundle, commit history and contributor stats as artifacts.

## Backbone

`https://api1.hkgai.net/v1`, model `t2_hkgai-v3_fp8_1m_e7`. Native OpenAI tool calling,
verified 2026-10-27 — see `docs/architecture.md` §14.

## Setup

```bash
cp .env.example .env   # then fill HKGAI_API_KEY — .env is gitignored
python -m bench.runner --tasks bench/tasks/ --out runs/dev/report.json   # Phase 1 target
```

## Status

| phase | status |
|---|---|
| P0 endpoint probe | done |
| P1 harness before agents | **in progress** — repo + remote done, runner TODO |
| P2 single-agent slice | pending |
| P3 multi-agent + gate | pending |
| P4 memory & evolution | pending |
| P5 HITL & robustness | pending |
| P6 self-benchmark | pending |
| P7 Test Set freeze | pending |
| P8 report & defence | pending |

> All document outputs are `.md` / `.txt` only. No frontend work is planned.
