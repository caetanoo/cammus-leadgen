"""FastAPI app entry point for CAMMUS Leadgen V2."""

from fastapi import FastAPI

from cammus_leadgen import __version__
from cammus_leadgen.api import health

app = FastAPI(
    title="CAMMUS Leadgen V2",
    version=__version__,
    description=(
        "Automated lead magnet pipeline. Receives Calendly bookings, "
        "generates personalized PDF dossier via LLM analysis, delivers via email, "
        "syncs with CRM and Todoist."
    ),
)

app.include_router(health.router)


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint — identifies the service."""
    return {
        "service": "cammus-leadgen",
        "version": __version__,
        "docs": "/docs",
    }
