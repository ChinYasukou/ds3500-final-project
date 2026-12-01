"""Player leaderboard requests against a small, hand-checkable SQLite fixture."""

import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from api.cache import response_cache
from api.main import app
from api.storage import initialize_database

# Made-up players with round numbers, inserted out of order on purpose.
# p01 has the highest scoring average but played only 10 games.
# p11 and p12 are tied at 21.0 points, so player_id decides which one is 10th.
PLAYERS = [
    ("2024-25", "p07", "Player G", 45, 25.0, 3.0, 9.0),
    ("2024-25", "p01", "Short Stint", 10, 40.0, 2.0, 1.0),
    ("2024-25", "p12", "Player L", 20, 21.0, 2.0, 10.0),
    ("2024-25", "p03", "Player C", 65, 29.0, 12.0, 3.0),
    ("2024-25", "p10", "Player J", 30, 22.0, 7.0, 5.0),
    ("2024-25", "p05", "Player E", 55, 27.0, 6.0, 7.0),
    ("2024-25", "p13", "Player M", 82, 20.0, 1.0, 12.0),
    ("2024-25", "p02", "Player B", 70, 30.0, 8.0, 6.0),
    ("2024-25", "p09", "Player I", 35, 23.0, 5.0, 8.0),
    ("2024-25", "p11", "Player K", 25, 21.0, 11.0, 1.0),
    ("2024-25", "p06", "Player F", 50, 26.0, 10.0, 2.0),
    ("2024-25", "p04", "Player D", 60, 28.0, 4.0, 11.0),
    ("2024-25", "p08", "Player H", 40, 24.0, 9.0, 4.0),
    # A different season, which must never appear in 2024-25 results.
    ("2023-24", "p99", "Last Season Star", 82, 50.0, 20.0, 15.0),
]
POINTS_20 = {"season": "2024-25", "metric": "points_per_game", "min_games": 20}


@pytest.fixture
def leaderboards_client(tmp_path, monkeypatch):
    database = tmp_path / "nba.sqlite3"
    initialize_database(database)
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executemany("INSERT INTO players VALUES (?, ?, ?, ?, ?, ?, ?)", PLAYERS)
    monkeypatch.setenv("NBA_DB_PATH", str(database))
    response_cache.clear()
    with TestClient(app) as client:
        yield client, database
    response_cache.clear()


def test_games_threshold_excludes_low_game_scorer_and_orders_top_10(leaderboards_client):
    """With min_games=20, p01 (40.0 points but only 10 games) must not be ranked.

    The other 12 players qualify. Only the top 10 by points come back, from
    highest to lowest. p11 and p12 are tied at 21.0, and the player_id
    tie-breaker puts p11 in 10th place, so p12 is left out.
    """
    client, _ = leaderboards_client
    response = client.get("/leaderboards", params=POINTS_20)
    assert response.status_code == 200
    items = response.json()["items"]
    ids = [player["player_id"] for player in items]
    assert "p01" not in ids
    assert ids == ["p02", "p03", "p04", "p05", "p06", "p07", "p08", "p09", "p10", "p11"]
    points = [player["points_per_game"] for player in items]
    assert points == sorted(points, reverse=True)


def test_lowering_the_threshold_lets_the_low_game_scorer_lead(leaderboards_client):
    client, _ = leaderboards_client
    body = client.get("/leaderboards", params={**POINTS_20, "min_games": 1}).json()
    assert [player["player_id"] for player in body["items"]] == [
        "p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08", "p09", "p10",
    ]


def test_threshold_includes_players_with_exactly_min_games(leaderboards_client):
    client, _ = leaderboards_client
    body = client.get("/leaderboards", params={**POINTS_20, "min_games": 10}).json()
    assert body["items"][0]["player_id"] == "p01"


@pytest.mark.parametrize("metric, expected", [
    ("rebounds_per_game", ["p03", "p11", "p06", "p08", "p02", "p10", "p05", "p09", "p04", "p07"]),
    ("assists_per_game", ["p13", "p04", "p12", "p07", "p09", "p05", "p02", "p10", "p08", "p03"]),
])
def test_each_metric_ranks_by_its_own_column(leaderboards_client, metric, expected):
    client, _ = leaderboards_client
    body = client.get("/leaderboards", params={**POINTS_20, "metric": metric}).json()
    assert body["metric"] == metric
    assert [player["player_id"] for player in body["items"]] == expected
    assert set(body["items"][0]) == {"player_id", "player_name", "games_played", metric}


def test_leaderboard_rows_have_the_agreed_fields(leaderboards_client):
    client, _ = leaderboards_client
    body = client.get("/leaderboards", params=POINTS_20).json()
    assert {key: body[key] for key in ("season", "metric", "min_games")} == POINTS_20
    assert body["items"][0] == {
        "player_id": "p02", "player_name": "Player B", "games_played": 70, "points_per_game": 30.0,
    }


def test_valid_filter_with_no_players_returns_empty_items(leaderboards_client):
    client, _ = leaderboards_client
    response = client.get("/leaderboards", params={**POINTS_20, "min_games": 83})
    assert response.status_code == 200
    assert response.json() == {**POINTS_20, "min_games": 83, "items": []}


@pytest.mark.parametrize("params", [
    {},
    {"season": "2024"},
    {"season": "2024-25", "metric": "steals"},
    {"season": "2024-25", "metric": "Points_per_game"},
    {"season": "2024-25", "min_games": 0},
    {"season": "2024-25", "min_games": "ten"},
])
def test_invalid_leaderboard_parameters_return_422(leaderboards_client, params):
    client, _ = leaderboards_client
    assert client.get("/leaderboards", params=params).status_code == 422


def test_unknown_season_returns_404(leaderboards_client):
    client, _ = leaderboards_client
    response = client.get("/leaderboards", params={"season": "2019-20"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Season not found"}


def test_leaderboard_cache_is_keyed_by_min_games(leaderboards_client):
    client, database = leaderboards_client
    first = client.get("/leaderboards", params=POINTS_20).json()
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("UPDATE players SET points_per_game = 50.0 WHERE player_id = 'p13'")
    # The 20-game result was cached before the change, so it is served unchanged.
    assert client.get("/leaderboards", params=POINTS_20).json() == first
    # A 25-game threshold has its own cache key, so it is calculated fresh and sees the update.
    fresh = client.get("/leaderboards", params={**POINTS_20, "min_games": 25}).json()
    assert fresh["items"][0]["player_id"] == "p13"


def test_missing_database_returns_503(tmp_path, monkeypatch):
    monkeypatch.setenv("NBA_DB_PATH", str(tmp_path / "missing.sqlite3"))
    response_cache.clear()
    response = TestClient(app).get("/leaderboards", params={"season": "2024-25"})
    assert response.status_code == 503
    response_cache.clear()
