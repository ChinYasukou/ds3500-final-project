"""Exercise the committed four-season snapshot through HTTP and Streamlit."""

from contextlib import closing
from pathlib import Path
import sqlite3
from urllib.parse import urlparse

from fastapi.testclient import TestClient
import pytest
import requests
from streamlit.testing.v1 import AppTest

from api.cache import response_cache
from api.main import app
from scripts.import_data import import_data

ROOT = Path(__file__).resolve().parents[1]
SEASONS = ["2025-26", "2024-25", "2023-24", "2022-23"]


@pytest.fixture
def snapshot_client(tmp_path, monkeypatch):
    database = tmp_path / "nba.sqlite3"
    import_data(ROOT / "data/processed/teams.csv", ROOT / "data/processed/players.csv", database)
    monkeypatch.setenv("NBA_DB_PATH", str(database))
    response_cache.clear()
    with TestClient(app) as client:
        yield client, database
    response_cache.clear()


def test_each_season_returns_its_own_comparisons_standings_and_leaders(snapshot_client):
    client, database = snapshot_client
    assert client.get("/seasons").json()["items"] == SEASONS
    # Visit the seasons twice, so the second pass also verifies cache isolation.
    for season in SEASONS * 2:
        catalog = client.get("/players", params={"season": season}).json()["items"]
        names = {p["player_name"]: p["player_id"] for p in catalog}
        ids = [names["LeBron James"], names["Stephen Curry"]]
        compared = client.get("/comparison", params={"season": season, "player_a": ids[0], "player_b": ids[1]})
        assert compared.status_code == 200
        assert [p["player_id"] for p in compared.json()["players"]] == ids
        with closing(sqlite3.connect(database)) as connection:
            expected = connection.execute("SELECT points_per_game FROM players WHERE season = ? AND player_id = ?", (season, ids[0])).fetchone()[0]
            assert compared.json()["players"][0]["points_per_game"] == expected
        for conference, count in [("All", 30), ("East", 15), ("West", 15)]:
            standings = client.get("/standings", params={"season": season, "conference": conference})
            assert standings.status_code == 200
            assert len(standings.json()["items"]) == count
        for metric in ["points_per_game", "rebounds_per_game", "assists_per_game"]:
            leaders = client.get("/leaderboards", params={"season": season, "metric": metric, "min_games": 20})
            assert leaders.status_code == 200
            rows = leaders.json()["items"]
            assert len(rows) == 10
            with closing(sqlite3.connect(database)) as connection:
                expected = connection.execute(f"SELECT player_id, {metric} FROM players WHERE season = ? AND games_played >= 20 ORDER BY {metric} DESC, player_id LIMIT 10", (season,)).fetchall()
            assert [(r["player_id"], r[metric]) for r in rows] == expected
    assert client.get("/players", params={"season": "2026-27"}).status_code == 404


def test_all_three_ui_sections_switch_between_completed_seasons(snapshot_client, monkeypatch):
    client, _ = snapshot_client

    def get(url, params=None, timeout=None):
        reply = client.get(urlparse(url).path, params=params)
        response = requests.Response()
        response.status_code = reply.status_code
        response._content = reply.content
        return response

    monkeypatch.setattr(requests, "get", get)
    page = AppTest.from_file(ROOT / "ui/app.py", default_timeout=15).run()
    for season in SEASONS:
        for key in ["comparison_season", "standings_season", "leaderboards_season"]:
            assert page.selectbox(key).options == SEASONS
            page.selectbox(key).set_value(season).run()
            assert not page.exception
            assert not page.error
            assert len(page.get("vega_lite_chart")) == 4
            assert len(page.dataframe) == 4
        assert all("2026-12-08" in c.value for c in page.caption if "BoxScore Lab" in c.value)


@pytest.mark.parametrize("selector", ["comparison_player_a", "comparison_player_b"])
def test_switching_seasons_resets_players_missing_from_new_catalog(snapshot_client, monkeypatch, selector):
    client, _ = snapshot_client
    names = {p["player_name"]: p["player_id"] for p in client.get("/players", params={"season": "2025-26"}).json()["items"]}
    cooper = names["Cooper Flagg"]
    luka = names["Luka Dončić"]
    comparison_calls = []

    def get(url, params=None, timeout=None):
        path = urlparse(url).path
        if path == "/comparison":
            comparison_calls.append(dict(params))
        reply = client.get(path, params=params)
        response = requests.Response()
        response.status_code = reply.status_code
        response._content = reply.content
        return response

    monkeypatch.setattr(requests, "get", get)
    page = AppTest.from_file(ROOT / "ui/app.py", default_timeout=15).run()
    # Keep one player who exists in both seasons and one rookie who does not.
    other = "comparison_player_b" if selector.endswith("_a") else "comparison_player_a"
    page.selectbox(other).set_value(luka).run()
    page.selectbox(selector).set_value(cooper).run()
    assert not page.exception
    assert "Cooper Flagg" in page.dataframe[0].value.columns
    page.selectbox("comparison_season").set_value("2024-25").run()
    assert not page.exception
    assert not page.error
    assert "Cooper Flagg" not in page.selectbox(selector).options
    assert "Cooper Flagg" not in page.dataframe[0].value.columns
    catalog = {p["player_id"] for p in client.get("/players", params={"season": "2024-25"}).json()["items"]}
    latest = comparison_calls[-1]
    assert latest["season"] == "2024-25"
    assert latest["player_a"] in catalog and latest["player_b"] in catalog
    assert latest["player_a"] != latest["player_b"]
    assert cooper not in [latest["player_a"], latest["player_b"]]
    assert luka in [latest["player_a"], latest["player_b"]]
    assert page.selectbox("standings_season").value == "2025-26"
    assert page.selectbox("leaderboards_season").value == "2025-26"


def test_interface_tabs_keep_all_features_available_and_health_in_sidebar(snapshot_client, monkeypatch):
    client, _ = snapshot_client

    def get(url, params=None, timeout=None):
        reply = client.get(urlparse(url).path, params=params)
        response = requests.Response()
        response.status_code = reply.status_code
        response._content = reply.content
        return response

    monkeypatch.setattr(requests, "get", get)
    page = AppTest.from_file(ROOT / "ui/app.py", default_timeout=15).run()
    assert [tab.label for tab in page.tabs] == ["Player Comparison", "Team Standings", "Leaderboards", "Season Replay", "Team Trends"]
    assert len(page.tabs[0].metric) == 6
    assert len(page.tabs[1].radio) == 1
    assert len(page.tabs[2].slider) == 1
    page.sidebar.button[0].click().run()
    assert not page.exception
    assert any("Connected" in message.value for message in page.sidebar.success)
    assert len(page.get("vega_lite_chart")) == 4
