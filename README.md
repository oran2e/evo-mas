# Evolutionary Multi-Agent Collaboration System

NLP final project — a domain-general task executor that finishes unattended.

- **Architecture**: [`docs/architecture.md`](docs/architecture.md)
- **Execution plan**: [`docs/plan.md`](docs/plan.md)

## Backbone

`https://api1.hkgai.net/v1`, model `t2_hkgai-v3_fp8_1m_e7`. Native OpenAI tool calling,
verified 2026-10-27 — see `docs/architecture.md` §14.

## Setup

```bash
cp .env.example .env   # then fill HKGAI_API_KEY — .env is gitignored
```

## Status

| phase | status |
|---|---|
| P0 endpoint probe | done |
| P1 harness | next |
| P2 single-agent slice | pending |
