"""Top 10 players for one per-game statistic, after a minimum games-played filter."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from api.cache import query_cache_key, response_cache
from api.storage import fetch_rows

router = APIRouter()

# Only these three column names are accepted, so the metric placed into the SQL
# text below is always one of them. Any other value returns 422.
Metric = Literal["points_per_game", "rebounds_per_game", "assists_per_game"]
LEADERBOARD_SIZE = 10


@router.get("/leaderboards")
def leaderboards(
    season: str = Query(pattern=r"^\d{4}-\d{2}$"),
    metric: Metric = "points_per_game",
    min_games: int = Query(default=20, ge=1),
) -> dict:
    """Return the top 10 players for the selected metric among players with at
    least min_games games played, highest value first. Ties are broken by player_id."""

    def calculate():
        if not fetch_rows("SELECT 1 FROM players WHERE season = ? LIMIT 1", (season,)):
            raise HTTPException(status_code=404, detail="Season not found")
        # The games filter runs before ranking, so low-game players cannot take a spot.
        sql = (
            f"SELECT player_id, player_name, games_played, {metric} "
            "FROM players WHERE season = ? AND games_played >= ? "
            f"ORDER BY {metric} DESC, player_id LIMIT ?"
        )
        items = fetch_rows(sql, (season, min_games, LEADERBOARD_SIZE))
        return {"season": season, "metric": metric, "min_games": min_games, "items": items}

    key = query_cache_key("leaderboards", season=season, metric=metric, min_games=min_games)
    return response_cache.get_or_compute(key, calculate)
