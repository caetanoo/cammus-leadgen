# cammus-leadgen

Automated lead magnet pipeline for CAMMUS. Receives leads from Calendly bookings, generates personalized PDF dossier via LLM-powered analysis, delivers via email, syncs with CRM and Todoist.

## Status

**Current phase:** V2 development (Week 1 of 5).

V2 is the production rewrite of V1 (`cammus-pipeline`, archived 2026-04-23). Built with Harness Engineering framework from day 1.

## Quick Start

### Requirements

- Python 3.12
- uv (package manager)
- Docker + docker-compose (for dev)

### Setup

```bash
# Install dependencies
uv sync

# Copy env template
cp .env.example .env.dev

# Fill in credentials in .env.dev (see .env.example for variables)
```

### Run Tests

```bash
uv run pytest                    # all tests
uv run pytest tests/unit -v      # unit only
uv run pytest --cov              # with coverage
```

### Run Locally

```bash
# Direct (requires Redis running separately)
uv run uvicorn cammus_leadgen.main:app --reload

# Or with Docker (includes Redis)
cd infra && docker compose up
```

Visit http://localhost:8000/docs for interactive API docs.

## Architecture

See:
- `docs/architecture/PLATFORM-VISION.md` (to be created from planning docs)
- `docs/architecture/adrs/` (architectural decisions)
- `../cammus-pipeline/docs/planning/LEADGEN-V2-PLAN.md` (reference plan v1.2)

## Development Workflow

This project follows Harness Engineering framework.

All features pass through 4 gates:
1. **Gate 1:** Spec approved (before code)
2. **Gate 2:** Tests pass (coverage >80%)
3. **Gate 3:** Multi-agent review approved
4. **Gate 4:** Human (Caetano) approved

See `docs/framework/WORKFLOW.md` (to be copied from landing-ds).

## License

Proprietary. CAMMUS. All rights reserved.
