"""NBA dashboard API entry point. Feature routers extend the shared catalog."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.catalog import router as catalog_router
from api.comparison import router as comparison_router
from api.leaderboards import router as leaderboards_router
from api.standings import router as standings_router
from api.replay import router as replay_router
from api.team_trends import router as team_trends_router
from api.storage import fetch_rows
from api.logging_setup import configure_logging, log_request

@asynccontextmanager
async def lifespan(app):
    configure_logging()
    yield


app = FastAPI(title="NBA Interactive Dashboard", version="0.2.0", lifespan=lifespan)
app.middleware("http")(log_request)
app.include_router(catalog_router)
app.include_router(comparison_router)
app.include_router(leaderboards_router)
app.include_router(standings_router)
app.include_router(replay_router)
app.include_router(team_trends_router)


@app.get("/health")
def health() -> dict:
    """Check schema readiness and return live row counts without caching."""
    counts = fetch_rows(
        "SELECT (SELECT COUNT(*) FROM teams) AS teams, "
        "(SELECT COUNT(*) FROM players) AS players"
    )[0]
    return {"status": "ok", **counts}
