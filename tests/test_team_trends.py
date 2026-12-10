"""Cross-season team history must rank against each complete league field."""

import sqlite3

from fastapi.testclient import TestClient
import pytest

from api.cache import response_cache
from api.main import app
from api.storage import initialize_database


@pytest.fixture
def trends_client(tmp_path, monkeypatch):
    database = tmp_path / "trends.sqlite3"
    initialize_database(database)
    with sqlite3.connect(database) as connection:
        connection.executemany("INSERT INTO teams VALUES (?, ?, ?, ?, ?, ?)", [
            ("2023-24", "BOS", "Boston", "East", 1, 1),
            ("2023-24", "NYK", "New York", "East", 2, 0),
            ("2024-25", "BOS", "Boston", "East", 2, 0),
            ("2024-25", "NYK", "New York", "East", 2, 0),
            ("2024-25", "GSW", "Golden State", "West", 0, 2),
        ])
        connection.executemany("INSERT INTO team_games VALUES (?, ?, ?, ?, ?, ?)", [
            ("2023-24", "BOS", "2023-10-24", "NYK", 90, 100),
            ("2023-24", "BOS", "2023-10-25", "NYK", 110, 100),
            ("2024-25", "BOS", "2024-10-24", "NYK", 120, 100),
        ])
    monkeypatch.setenv("NBA_DB_PATH", str(database))
    response_cache.clear()
    yield TestClient(app), database
    response_cache.clear()


def test_team_catalog_is_unique_and_history_is_chronological(trends_client):
    client, _ = trends_client
    catalog = client.get("/teams")
    assert catalog.status_code == 200
    assert [r["team_id"] for r in catalog.json()["items"]] == ["BOS", "GSW", "NYK"]
    response = client.get("/teams/history", params={"team_id": "BOS"})
    assert response.status_code == 200
    rows = response.json()["items"]
    assert [r["season"] for r in rows] == ["2023-24", "2024-25"]
    assert [(r["league_rank"], r["league_size"]) for r in rows] == [(2, 2), (1, 3)]
    assert [r["win_pct"] for r in rows] == [0.5, 1.0]


def test_scoring_requires_a_complete_season_of_games(trends_client):
    client, _ = trends_client
    rows = client.get("/teams/history", params={"team_id": "BOS"}).json()
    assert "items" in rows
    assert rows["items"][0]["points_per_game"] == 100.0
    assert rows["items"][0]["opponent_points_per_game"] == 100.0
    assert rows["items"][1]["points_per_game"] is None
    assert rows["items"][1]["game_records"] == 1


def test_team_cache_does_not_mix_teams(trends_client):
    client, _ = trends_client
    for _ in range(2):
        for team in ["BOS", "NYK", "GSW"]:
            response = client.get("/teams/history", params={"team_id": team})
            assert response.status_code == 200
            assert all(r["team_id"] == team for r in response.json()["items"])


@pytest.mark.parametrize("params,status", [({"team_id": "UNKNOWN"}, 404), ({}, 422), ({"team_id": ""}, 422)])
def test_invalid_team_queries(trends_client, params, status):
    client, _ = trends_client
    assert client.get("/teams/history", params=params).status_code == status
