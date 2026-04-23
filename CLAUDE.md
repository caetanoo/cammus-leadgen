# CLAUDE.md

Instructions for Claude Code when working in this repository.

## Project Identity

This is `cammus-leadgen` V2 — production lead magnet backend for CAMMUS. Python 3.12 + FastAPI + arq + Supabase + VPS Ubuntu.

## Hard Rules

**DO:**
- Follow Harness Engineering framework (see `docs/framework/RULES.md` and `WORKFLOW.md`)
- Write specs in `specs/features/` before writing code (Gate 1)
- Write tests before implementation (TDD)
- Use async real (httpx async, aiosmtplib, supabase async)
- Use type hints everywhere (mypy strict mode)
- Use conventional commits (feat, fix, docs, chore, refactor, test)
- Keep coverage >80%
- Respond to Caetano in Portuguese (prose), English (code/commits)

**DO NOT:**
- Write code without approved spec
- Use sync SDK inside async functions (V1 had this bug — see lessons-from-v1)
- Use `requests` library (use `httpx` async)
- Hardcode credentials (use Pydantic Settings from `.env`)
- Silence exceptions without logging (logger.exception first)
- Skip tests "to save time"

## Stack Reference

- Python 3.12, uv, ruff strict, mypy strict
- FastAPI + Pydantic v2
- arq (background jobs) + Redis
- Supabase (DB + Storage) async
- WeasyPrint + Jinja2 (PDF)
- Anthropic Claude (benchmark LLM)
- aiosmtplib (email)
- todoist-api-python (notifications)
- Sentry + structlog (observability)
- Docker + Caddy + systemd (deploy)

## Architecture

Layers: `api → orchestration → services → interfaces → clients → domain`.

4 Protocols for extensibility:
- `EnrichmentSource` (LinkedIn, Instagram, Benchmark-LLM)
- `DeliveryChannel` (Email now, WhatsApp later)
- `LeadSyncTarget` (Todoist, CRM)
- `TemplateProvider` (versioned PDF templates)

See `docs/architecture/adrs/` for decisions.

## Testing

```bash
uv run pytest                          # all tests
uv run pytest tests/unit -v            # unit only
uv run pytest --cov                    # with coverage
uv run pytest -k "test_webhook"        # specific test
```

## Deployment

VPS Ubuntu + Docker + Caddy. See `docs/deployment/DEPLOY.md` (Week 5).

## Historical Context

V1 lived at `../cammus-pipeline` (archived). See `../cammus-pipeline/docs/lessons-from-v1.md` for extracted learnings.
