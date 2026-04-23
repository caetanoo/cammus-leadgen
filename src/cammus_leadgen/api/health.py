"""Health check endpoints."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check() -> dict[str, str]:
    """Basic health check — returns 200 if app is running."""
    return {"status": "ok"}


@router.get("/deep")
async def deep_health_check() -> dict[str, object]:
    """Deep health check — validates all external dependencies.

    TODO (SPEC-007): implement actual dependency checks for:
    - Supabase (DB + Storage)
    - Redis (arq queue)
    - Apify
    - Anthropic (Claude API)
    - SMTP
    """
    return {
        "status": "ok",
        "dependencies": {
            "database": "not_checked",
            "redis": "not_checked",
            "apify": "not_checked",
            "anthropic": "not_checked",
            "smtp": "not_checked",
        },
    }
