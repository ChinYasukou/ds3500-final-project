"""Team and season controls must update trends without fabricating missing scores."""

import importlib.util
import json
from urllib.parse import urlparse

import pytest
import requests
from streamlit.testing.v1 import AppTest


def trends_page():
    from ui.team_trends import render_team_trends
    render_team_trends()


@pytest.fixture
def trends_requests(monkeypatch):
    calls = []
    def get(url, params=None, **kwargs):
        path = urlparse(url).path
        calls.append((path, params))
        if path == "/teams":
            payload = {"items": [{"team_id": "BOS", "team_name": "Boston"}, {"team_id": "NYK", "team_name": "New York"}]}
        else:
            assert path == "/teams/history"
            payload = {"items": [
                {"season": season, "team_id": params["team_id"], "team_name": "Boston" if params["team_id"] == "BOS" else "New York", "conference": "East", "wins": wins, "losses": 82 - wins, "games_played": 82, "win_pct": wins / 82, "league_rank": rank, "league_size": 30, "game_records": 82 if i == 0 else 0, "points_per_game": 110.0 if i == 0 else None, "opponent_points_per_game": 105.0 if i == 0 else None}
                for i, (season, wins, rank) in enumerate([("2023-24", 64, 1), ("2024-25", 61, 2)])
            ]}
        response = requests.Response()
        response.status_code = 200
        response._content = json.dumps(payload).encode()
        return response
    monkeypatch.setattr(requests, "get", get)
    return calls


def run_page():
    assert importlib.util.find_spec("ui.team_trends") is not None, "Team trends UI is missing"
    return AppTest.from_function(trends_page, default_timeout=15).run()


def test_team_and_season_selection_update_displayed_records(trends_requests):
    page = run_page()
    assert not page.exception
    assert len(page.dataframe[0].value) == 2
    page.selectbox(key="trends_team").set_value("NYK").run()
    assert trends_requests[-1] == ("/teams/history", {"team_id": "NYK"})
    page.multiselect(key="trends_seasons").set_value(["2023-24"]).run()
    assert not page.exception
    assert page.dataframe[0].value["Season"].tolist() == ["2023-24"]
    assert page.metric[0].value == "64–18"


def test_missing_scoring_is_not_displayed_as_zero(trends_requests):
    page = run_page()
    page.radio(key="trends_metric").set_value("Points per game").run()
    assert not page.exception
    assert page.metric[2].value == "—"
    assert page.info
    assert page.dataframe[0].value["Points / game"].tolist() == ["110.0", "—"]


def test_empty_season_selection_requests_selection(trends_requests):
    page = run_page()
    page.multiselect(key="trends_seasons").set_value([]).run()
    assert not page.exception
    assert page.info
    assert not page.dataframe


def test_connection_failure_has_actionable_message(monkeypatch):
    def get(*args, **kwargs):
        raise requests.ConnectionError()
    monkeypatch.setattr(requests, "get", get)
    page = run_page()
    assert not page.exception
    assert page.error
    assert "API" in page.error[0].value
