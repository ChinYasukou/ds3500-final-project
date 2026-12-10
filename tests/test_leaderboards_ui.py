"""Exercise the Streamlit leaderboard controls, chart, table, and error states.

The section is rendered on its own with AppTest.from_function, so these tests keep
working when other features change ui/app.py.
"""

import json
from urllib.parse import urlparse

import pytest
import requests
from streamlit.testing.v1 import AppTest

PLAYERS = [
    {"player_id": "p02", "player_name": "Player B", "games_played": 70,
     "points_per_game": 30.04, "rebounds_per_game": 8.0, "assists_per_game": 6.0},
    {"player_id": "p03", "player_name": "Player C", "games_played": 65,
     "points_per_game": 29.0, "rebounds_per_game": 12.0, "assists_per_game": 3.0},
    {"player_id": "p04", "player_name": "Player D", "games_played": 60,
     "points_per_game": 28.0, "rebounds_per_game": 4.0, "assists_per_game": 11.0},
]


def leaderboards_page():
    from ui.leaderboards import render_leaderboards

    render_leaderboards()


def response_for(payload, status=200):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(payload).encode("utf-8")
    return response


def fake_leaderboard(params):
    """Rank the fixture players the same way the API does."""
    metric = params["metric"]
    qualified = [p for p in PLAYERS if p["games_played"] >= params["min_games"]]
    ranked = sorted(qualified, key=lambda p: (-p[metric], p["player_id"]))[:10]
    items = [
        {"player_id": p["player_id"], "player_name": p["player_name"],
         "games_played": p["games_played"], metric: p[metric]}
        for p in ranked
    ]
    return {"season": params["season"], "metric": metric,
            "min_games": params["min_games"], "items": items}


@pytest.fixture
def api_calls(monkeypatch):
    calls = []

    def get(url, params=None, timeout=None):
        endpoint = urlparse(url).path
        calls.append((endpoint, params, timeout))
        if endpoint == "/seasons":
            return response_for({"items": ["2024-25"]})
        if endpoint == "/leaderboards":
            return response_for(fake_leaderboard(params))
        raise AssertionError(f"Unexpected endpoint {endpoint}")

    monkeypatch.setattr(requests, "get", get)
    return calls


def run_page():
    return AppTest.from_function(leaderboards_page, default_timeout=10).run()


def test_leaderboard_page_displays_chart_and_table(api_calls):
    page = run_page()
    assert not page.exception
    assert page.selectbox[1].value == "points_per_game"
    assert page.slider[0].value == 20
    charts = page.get("vega_lite_chart")
    assert len(charts) == 1
    layers = json.loads(charts[0].proto.spec)["layer"]
    labels = [layer for layer in layers if layer["mark"]["type"] == "text"]
    assert labels[0]["encoding"]["text"] == {"field": "points_per_game", "format": ".1f", "type": "quantitative"}
    table = page.dataframe[0].value
    assert list(table.columns) == ["Rank", "Player", "Games", "Points per game"]
    assert table.iloc[0].tolist() == [1, "Player B", 70, "30.0"]
    assert table["Player"].tolist() == ["Player B", "Player C", "Player D"]
    leaderboard_calls = [call for call in api_calls if call[0] == "/leaderboards"]
    assert leaderboard_calls[-1][1] == {"season": "2024-25", "metric": "points_per_game", "min_games": 20}
    assert leaderboard_calls[-1][2] == 5


def test_changing_metric_and_min_games_updates_request_and_results(api_calls):
    page = run_page()
    page.selectbox[1].set_value("assists_per_game").run()
    page.slider[0].set_value(62).run()
    assert not page.exception
    table = page.dataframe[0].value
    assert list(table.columns) == ["Rank", "Player", "Games", "Assists per game"]
    assert table["Player"].tolist() == ["Player B", "Player C"]
    assert table["Assists per game"].tolist() == ["6.0", "3.0"]
    leaderboard_calls = [call for call in api_calls if call[0] == "/leaderboards"]
    assert leaderboard_calls[-1][1] == {"season": "2024-25", "metric": "assists_per_game", "min_games": 62}


def test_leaderboard_page_explains_empty_results(monkeypatch):
    def get(url, params=None, timeout=None):
        if urlparse(url).path == "/seasons":
            return response_for({"items": ["2024-25"]})
        return response_for({"season": "2024-25", "metric": "points_per_game", "min_games": 20, "items": []})

    monkeypatch.setattr(requests, "get", get)
    page = run_page()
    assert not page.exception
    assert "No players played at least 20 games" in page.info[0].value
    assert not page.dataframe


def test_leaderboard_page_handles_empty_seasons(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: response_for({"items": []}))
    page = run_page()
    assert not page.exception
    assert "No seasons available" in page.info[0].value
    assert not page.slider


@pytest.mark.parametrize("failure, message", [
    (requests.ConnectionError("unavailable"), "Check that the API is running"),
    (requests.Timeout("slow"), "timed out"),
])
def test_leaderboard_page_handles_connection_problems(monkeypatch, failure, message):
    def get(*args, **kwargs):
        raise failure

    monkeypatch.setattr(requests, "get", get)
    page = run_page()
    assert not page.exception
    assert message in page.error[0].value
    assert not page.dataframe


@pytest.mark.parametrize("status, detail, expected", [
    (404, "Season not found", "Season not found"),
    (422, [{"loc": ["query", "min_games"], "msg": "Must be at least 1"}], "Must be at least 1"),
    (503, "Database unavailable", "Database unavailable"),
])
def test_leaderboard_page_reports_api_errors(api_calls, monkeypatch, status, detail, expected):
    get = requests.get

    def failing_leaderboards(url, **kwargs):
        if urlparse(url).path == "/leaderboards":
            return response_for({"detail": detail}, status=status)
        return get(url, **kwargs)

    monkeypatch.setattr(requests, "get", failing_leaderboards)
    page = run_page()
    assert not page.exception
    assert f"rejected the leaderboard request (HTTP {status})" in page.error[0].value
    assert expected in page.error[0].value
    assert "Re-import" not in page.error[0].value
    assert not page.dataframe


def test_leaderboard_page_reports_unexpected_response(monkeypatch):
    def get(url, params=None, timeout=None):
        if urlparse(url).path == "/seasons":
            return response_for({"items": ["2024-25"]})
        return response_for({"season": "2024-25", "players": []})

    monkeypatch.setattr(requests, "get", get)
    page = run_page()
    assert not page.exception
    assert "unexpected leaderboard data" in page.error[0].value


def test_leaderboard_page_handles_non_json_http_error(monkeypatch):
    response = requests.Response()
    response.status_code = 502
    response._content = b"<html>Bad gateway</html>"
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: response)
    page = run_page()
    assert not page.exception
    assert "HTTP 502" in page.error[0].value
    assert "No error details were returned" in page.error[0].value
    assert "<html>" not in page.error[0].value


def test_leaderboard_chart_explicitly_keeps_current_rank_order(api_calls):
    page = run_page()
    chart = json.loads(page.get("vega_lite_chart")[0].proto.spec)
    assert chart["layer"][0]["encoding"]["y"]["sort"] == page.dataframe[0].value["Player"].tolist()
