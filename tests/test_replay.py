"""Cumulative standings must follow game dates, scores, filters, and cache keys."""

import importlib
import sqlite3

from fastapi.testclient import TestClient
import pytest

from api.cache import response_cache
from api.main import app
from api.storage import initialize_database


@pytest.fixture
def replay_client(tmp_path, monkeypatch):
    database = tmp_path / "replay.sqlite3"
    initialize_database(database)
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS team_games (season TEXT, team_id TEXT, game_date TEXT, opponent_id TEXT, points INTEGER, opponent_points INTEGER, PRIMARY KEY(season, team_id, game_date))")
        connection.executemany("INSERT INTO teams VALUES (?, ?, ?, ?, ?, ?)", [
            ("2024-25", "BOS", "Boston", "East", 1, 1),
            ("2024-25", "NYK", "New York", "East", 2, 0),
            ("2024-25", "GSW", "Golden State", "West", 0, 2),
            ("2023-24", "BOS", "Boston", "East", 0, 1),
            ("2023-24", "NYK", "New York", "East", 1, 0),
        ])
        # A real game appears twice, once from each team's point of view.
        connection.executemany("INSERT INTO team_games VALUES (?, ?, ?, ?, ?, ?)", [
            ("2024-25", "BOS", "2024-10-22", "GSW", 110, 100),
            ("2024-25", "GSW", "2024-10-22", "BOS", 100, 110),
            ("2024-25", "NYK", "2024-10-23", "BOS", 105, 95),
            ("2024-25", "BOS", "2024-10-23", "NYK", 95, 105),
            ("2024-25", "NYK", "2024-10-24", "GSW", 120, 100),
            ("2024-25", "GSW", "2024-10-24", "NYK", 100, 120),
            ("2023-24", "NYK", "2023-10-24", "BOS", 100, 90),
            ("2023-24", "BOS", "2023-10-24", "NYK", 90, 100),
        ])
    monkeypatch.setenv("NBA_DB_PATH", str(database))
    response_cache.clear()
    yield TestClient(app), database
    response_cache.clear()


def test_history_uses_only_results_through_each_date_and_unplayed_teams_are_unranked(replay_client):
    client, _ = replay_client
    response = client.get("/standings/history", params={"season": "2024-25"})
    assert response.status_code == 200
    result = response.json()
    assert result["dates"] == ["2024-10-22", "2024-10-23", "2024-10-24"]
    first = {r["team_id"]: r for r in result["frames"][0]["items"]}
    assert (first["BOS"]["wins"], first["BOS"]["losses"], first["BOS"]["rank"]) == (1, 0, 1)
    assert first["NYK"]["games_played"] == 0
    assert first["NYK"]["win_pct"] is None and first["NYK"]["rank"] is None
    final = result["frames"][-1]["items"]
    assert [r["team_id"] for r in final] == ["NYK", "BOS", "GSW"]
    assert [(r["wins"], r["losses"]) for r in final] == [(2, 0), (1, 1), (0, 2)]
    assert final[1]["win_pct"] == 0.5


def test_history_filters_conference_and_isolates_cached_seasons(replay_client):
    client, _ = replay_client
    for _ in range(2):
        east = client.get("/standings/history", params={"season": "2024-25", "conference": "East"}).json()
        assert len(east["frames"][-1]["items"]) == 2
        assert all(r["conference"] == "East" for f in east["frames"] for r in f["items"])
        west = client.get("/standings/history", params={"season": "2024-25", "conference": "West"}).json()
        assert [r["team_id"] for r in west["frames"][-1]["items"]] == ["GSW"]
        old = client.get("/standings/history", params={"season": "2023-24"}).json()
        assert old["dates"] == ["2023-10-24"]
        assert old["frames"][0]["items"][0]["team_id"] == "NYK"


@pytest.mark.parametrize("params,status", [
    ({"season": "2026-27"}, 404),
    ({"season": "bad"}, 422),
    ({"season": "2024-25", "conference": "Unknown"}, 422),
])
def test_history_rejects_invalid_or_unknown_filters(replay_client, params, status):
    client, _ = replay_client
    assert client.get("/standings/history", params=params).status_code == status


def test_history_requests_game_import_for_season_without_games(replay_client):
    client, database = replay_client
    with sqlite3.connect(database) as connection:
        connection.execute("DELETE FROM team_games WHERE season = '2024-25'")
    response = client.get("/standings/history", params={"season": "2024-25"})
    assert response.status_code == 404
    assert "game" in response.json()["detail"].lower()


def test_initialization_creates_game_storage(tmp_path):
    database = tmp_path / "schema.sqlite3"
    initialize_database(database)
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'team_games'").fetchone() == ("team_games",)
