"""Team standings by conference, ordered by win percentage from stored records."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from api.cache import query_cache_key, response_cache
from api.storage import fetch_rows

router = APIRouter()


@router.get("/standings")
def standings(
    season: str = Query(pattern=r"^\d{4}-\d{2}$"),
    conference: Literal["East", "West", "All"] = "All",
) -> dict:
    """Return the selected conference's teams, highest win percentage first.

    Teams with equal win percentages are listed by team name. This is a
    statistical ordering, not the NBA's official tiebreaker.
    """

    def calculate():
        if not fetch_rows("SELECT 1 FROM teams WHERE season = ? LIMIT 1", (season,)):
            raise HTTPException(status_code=404, detail="Season not found")
        sql = (
            "SELECT team_id, team_name, conference, wins, losses, "
            "CAST(wins AS REAL) / (wins + losses) AS win_pct "
            "FROM teams WHERE season = ?"
        )
        parameters = [season]
        if conference != "All":
            sql += " AND conference = ?"
            parameters.append(conference)
        sql += " ORDER BY win_pct DESC, team_name"
        return {"season": season, "conference": conference, "items": fetch_rows(sql, tuple(parameters))}

    key = query_cache_key("standings", season=season, conference=conference)
    return response_cache.get_or_compute(key, calculate)
