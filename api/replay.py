"""Reconstruct cumulative statistical standings on every regular-season game date."""

from itertools import groupby
from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from api.cache import query_cache_key, response_cache
from api.storage import fetch_rows

router = APIRouter()


@router.get("/standings/history")
def standings_history(
    season: str = Query(pattern=r"^\d{4}-\d{2}$"),
    conference: Literal["East", "West", "All"] = "All",
) -> dict:
    def calculate():
        teams = fetch_rows(
            "SELECT team_id, team_name, conference FROM teams WHERE season = ?", (season,)
        )
        if not teams:
            raise HTTPException(status_code=404, detail="Season not found")
        games = fetch_rows(
            "SELECT team_id, game_date, points, opponent_points FROM team_games "
            "WHERE season = ? ORDER BY game_date, team_id", (season,)
        )
        if not games:
            raise HTTPException(status_code=404, detail="No game results for this season. Run python -m scripts.import_games.")
        records = {team["team_id"]: {**team, "wins": 0, "losses": 0} for team in teams}
        frames = []
        for game_date, day_games in groupby(games, key=lambda game: game["game_date"]):
            for game in day_games:
                team = records[game["team_id"]]
                team["wins" if game["points"] > game["opponent_points"] else "losses"] += 1
            items = []
            for team in records.values():
                if conference != "All" and team["conference"] != conference:
                    continue
                played = team["wins"] + team["losses"]
                items.append({**team, "games_played": played,
                              "win_pct": team["wins"] / played if played else None})
            items.sort(key=lambda row: (row["win_pct"] is None, -(row["win_pct"] or 0), row["team_name"]))
            for position, row in enumerate(items, start=1):
                row["rank"] = position if row["games_played"] else None
            frames.append({"date": game_date, "items": items})
        return {"season": season, "conference": conference,
                "dates": [frame["date"] for frame in frames], "frames": frames}

    key = query_cache_key("standings_history", season=season, conference=conference)
    return response_cache.get_or_compute(key, calculate)
