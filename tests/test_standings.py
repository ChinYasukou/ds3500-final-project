"""Team standings requests against a small, hand-checkable SQLite fixture."""

import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from api.cache import response_cache
from api.main import app
from api.storage import initialize_database

# Real 2024-25 records for a subset of teams, inserted out of order on purpose.
# DEN, LAC, and LAL are all 50-32, so the West has a three-way tie at .610.
TEAMS = [
    ("2024-25", "LAL", "Los Angeles Lakers", "West", 50, 32),
    ("2024-25", "MIA", "Miami Heat", "East", 37, 45),
    ("2024-25", "OKC", "Oklahoma City Thunder", "West", 68, 14),
    ("2024-25", "BOS", "Boston Celtics", "East", 61, 21),
    ("2024-25", "UTA", "Utah Jazz", "West", 17, 65),
    ("2024-25", "LAC", "LA Clippers", "West", 50, 32),
    ("2024-25", "IND", "Indiana Pacers", "East", 50, 32),
    ("2024-25", "DEN", "Denver Nuggets", "West", 50, 32),
    ("2024-25", "CLE", "Cleveland Cavaliers", "East", 64, 18),
    # A second season, which must never leak into 2024-25 results.
    ("2023-24", "BOS", "Boston Celtics", "East", 64, 18),
]


@pytest.fixture
def standings_client(tmp_path, monkeypatch):
    database = tmp_path / "nba.sqlite3"
    initialize_database(database)
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.executemany("INSERT INTO teams VALUES (?, ?, ?, ?, ?, ?)", TEAMS)
    monkeypatch.setenv("NBA_DB_PATH", str(database))
    response_cache.clear()
    with TestClient(app) as client:
        yield client, database
    response_cache.clear()


def test_conference_filter_percentages_and_tie_order(standings_client):
    """Sebastian's feature test: filter by conference, check win %, check tie order.

    Request /standings for 2024-25 with conference=West, then assert:
      1. The response is 200 and echoes season "2024-25" and conference "West".
      2. Only West teams come back (no BOS/CLE/IND/MIA), and the 2023-24 row is absent.
      3. Each team's win_pct equals wins / (wins + losses), e.g. OKC is 68 / 82.
      4. The order is OKC, DEN, LAC, LAL, UTA: highest win % first, and the
         three teams tied at 50-32 are listed alphabetically by team name.
    Use pytest.approx when comparing floating-point percentages.
    """
    pytest.skip("Sebastian writes this test; see the docstring for the cases to check.")


def test_all_conferences_is_default_and_merges_both_conferences(standings_client):
    client, _ = standings_client
    default = client.get("/standings", params={"season": "2024-25"})
    explicit = client.get("/standings", params={"season": "2024-25", "conference": "All"})
    assert default.status_code == explicit.status_code == 200
    assert default.json() == explicit.json()
    body = default.json()
    assert body["conference"] == "All"
    assert [team["team_id"] for team in body["items"]] == [
        "OKC", "CLE", "BOS", "DEN", "IND", "LAC", "LAL", "MIA", "UTA",
    ]
    assert {team["conference"] for team in body["items"]} == {"East", "West"}


def test_standings_rows_have_the_agreed_fields(standings_client):
    client, _ = standings_client
    body = client.get("/standings", params={"season": "2024-25", "conference": "East"}).json()
    assert body["items"][0] == {
        "team_id": "CLE", "team_name": "Cleveland Cavaliers", "conference": "East",
        "wins": 64, "losses": 18, "win_pct": pytest.approx(64 / 82),
    }


def test_valid_filter_with_no_teams_returns_empty_items(standings_client):
    client, _ = standings_client
    response = client.get("/standings", params={"season": "2023-24", "conference": "West"})
    assert response.status_code == 200
    assert response.json() == {"season": "2023-24", "conference": "West", "items": []}


@pytest.mark.parametrize("params", [
    {},
    {"season": "2024"},
    {"season": "2024-25", "conference": "east"},
    {"season": "2024-25", "conference": "Central"},
])
def test_invalid_standings_parameters_return_422(standings_client, params):
    client, _ = standings_client
    assert client.get("/standings", params=params).status_code == 422


def test_unknown_season_returns_404(standings_client):
    client, _ = standings_client
    response = client.get("/standings", params={"season": "2019-20"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Season not found"}


def test_standings_cache_is_keyed_by_conference(standings_client):
    client, database = standings_client
    first_east = client.get("/standings", params={"season": "2024-25", "conference": "East"}).json()
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("UPDATE teams SET wins = 82, losses = 0 WHERE team_id = 'UTA'")
    # East was cached before the change, so it is served unchanged.
    assert client.get(
        "/standings", params={"season": "2024-25", "conference": "East"}
    ).json() == first_east
    # West has its own cache key, so it is calculated fresh and sees the update.
    west = client.get("/standings", params={"season": "2024-25", "conference": "West"}).json()
    assert west["items"][0]["team_id"] == "UTA"
    response_cache.clear()
    all_after_clear = client.get(
        "/standings", params={"season": "2024-25", "conference": "All"}
    ).json()
    assert all_after_clear["items"][0]["team_id"] == "UTA"


def test_missing_database_returns_503(tmp_path, monkeypatch):
    monkeypatch.setenv("NBA_DB_PATH", str(tmp_path / "missing.sqlite3"))
    response_cache.clear()
    response = TestClient(app).get("/standings", params={"season": "2024-25"})
    assert response.status_code == 503
    response_cache.clear()
