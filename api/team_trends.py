"""Team records across stored seasons, with complete-game scoring averages."""

from fastapi import APIRouter, HTTPException, Query

from api.cache import query_cache_key, response_cache
from api.storage import fetch_rows

router = APIRouter()


@router.get("/teams")
def teams() -> dict:
    def calculate():
        return {"items": fetch_rows(
            "WITH named AS (SELECT team_id, team_name, ROW_NUMBER() OVER "
            "(PARTITION BY team_id ORDER BY season DESC) AS newest FROM teams) "
            "SELECT team_id, team_name FROM named WHERE newest = 1 ORDER BY team_name, team_id"
        )}
    return response_cache.get_or_compute(query_cache_key("teams"), calculate)


@router.get("/teams/history")
def team_history(team_id: str = Query(min_length=1, max_length=40)) -> dict:
    """Rank within each season's entire league before selecting one franchise.

    Alphabetical ties match the standings view, not official NBA tiebreakers.
    Scoring averages stay null if any game records are missing.
    """
    def calculate():
        rows = fetch_rows(
            "WITH ranked AS (SELECT *, wins + losses AS games_played, "
            "CAST(wins AS REAL) / NULLIF(wins + losses, 0) AS win_pct, "
            "ROW_NUMBER() OVER (PARTITION BY season ORDER BY "
            "CAST(wins AS REAL) / NULLIF(wins + losses, 0) DESC, team_name, team_id) AS league_rank, "
            "COUNT(*) OVER (PARTITION BY season) AS league_size FROM teams), "
            "scoring AS (SELECT season, team_id, COUNT(*) AS game_records, "
            "AVG(points) AS ppg, AVG(opponent_points) AS opp_ppg FROM team_games "
            "WHERE team_id = ? GROUP BY season, team_id) "
            "SELECT r.*, COALESCE(s.game_records, 0) AS game_records, "
            "CASE WHEN r.games_played > 0 AND s.game_records = r.games_played THEN s.ppg END AS points_per_game, "
            "CASE WHEN r.games_played > 0 AND s.game_records = r.games_played THEN s.opp_ppg END AS opponent_points_per_game "
            "FROM ranked r LEFT JOIN scoring s ON r.season = s.season AND r.team_id = s.team_id "
            "WHERE r.team_id = ? ORDER BY r.season", (team_id, team_id),
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Team not found")
        for row in rows:
            if not row["games_played"]:
                row["league_rank"] = None
        return {"team_id": team_id, "items": rows}
    return response_cache.get_or_compute(query_cache_key("team_history", team_id=team_id), calculate)
