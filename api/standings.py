"""Team standings by conference, ordered by win percentage from stored records."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from api.cache import query_cache_key, response_cache
from api.storage import fetch_rows

router = APIRouter()

# Ties on win percentage are listed by team name. This is a statistical ordering,
# not the NBA's official tiebreaker (head-to-head, division record, and so on).
STANDINGS_SQL = (
    "SELECT team_id, team_name, conference, wins, losses, "
    "CAST(wins AS REAL) / (wins + losses) AS win_pct "
    "FROM teams WHERE season = ? AND wins + losses > 0 {conference_filter}"
    "ORDER BY win_pct DESC, team_name COLLATE NOCASE, team_id"
)


@router.get("/standings")
def standings(
    season: str = Query(pattern=r"^\d{4}-\d{2}$"),
    conference: Literal["East", "West", "All"] = "All",
) -> dict:
    """Return the selected conference's teams with full-precision win percentages."""

    def calculate():
        seasons = fetch_rows("SELECT season FROM teams WHERE season = ? LIMIT 1", (season,))
        if not seasons:
            raise HTTPException(status_code=404, detail="Season not found")
        if conference == "All":
            rows = fetch_rows(STANDINGS_SQL.format(conference_filter=""), (season,))
        else:
            rows = fetch_rows(
                STANDINGS_SQL.format(conference_filter="AND conference = ? "),
                (season, conference),
            )
        return {"season": season, "conference": conference, "items": rows}

    key = query_cache_key("standings", season=season, conference=conference)
    return response_cache.get_or_compute(key, calculate)
