"""Exercise the Streamlit standings controls, chart, table, and error states.

The page is rendered on its own with AppTest.from_function, so these tests keep
working when the other features are added to ui/app.py.
"""

import json
from urllib.parse import urlparse

import pytest
import requests
from streamlit.testing.v1 import AppTest

TEAMS = [
    {"team_id": "OKC", "team_name": "Oklahoma City Thunder", "conference": "West",
     "wins": 68, "losses": 14, "win_pct": 68 / 82},
    {"team_id": "CLE", "team_name": "Cleveland Cavaliers", "conference": "East",
     "wins": 64, "losses": 18, "win_pct": 64 / 82},
    {"team_id": "DEN", "team_name": "Denver Nuggets", "conference": "West",
     "wins": 50, "losses": 32, "win_pct": 50 / 82},
    {"team_id": "IND", "team_name": "Indiana Pacers", "conference": "East",
     "wins": 50, "losses": 32, "win_pct": 50 / 82},
    {"team_id": "MIA", "team_name": "Miami Heat", "conference": "East",
     "wins": 37, "losses": 45, "win_pct": 37 / 82},
]


def standings_page():
    from ui.standings import render_standings

    render_standings()


def response_for(payload, status=200):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(payload).encode("utf-8")
    return response


@pytest.fixture
def api_calls(monkeypatch):
    calls = []

    def get(url, params=None, timeout=None):
        endpoint = urlparse(url).path
        calls.append((endpoint, params, timeout))
        if endpoint == "/seasons":
            return response_for({"items": ["2024-25"]})
        if endpoint == "/standings":
            conference = params["conference"]
            items = [t for t in TEAMS if conference == "All" or t["conference"] == conference]
            return response_for({"season": params["season"], "conference": conference, "items": items})
        raise AssertionError(f"Unexpected endpoint {endpoint}")

    monkeypatch.setattr(requests, "get", get)
    return calls


def run_page():
    return AppTest.from_function(standings_page, default_timeout=10).run()


def test_standings_page_displays_chart_table_and_tie_note(api_calls):
    page = run_page()
    assert not page.exception
    assert page.radio[0].value == "All"
    charts = page.get("vega_lite_chart")
    assert len(charts) == 1
    layers = json.loads(charts[0].proto.spec)["layer"]
    labels = [layer for layer in layers if layer["mark"]["type"] == "text"]
    assert labels[0]["encoding"]["text"] == {"field": "win_pct", "format": ".3f", "type": "quantitative"}
    table = page.dataframe[0].value
    assert list(table.columns) == ["Team", "Conf", "W", "L", "Win %"]
    assert table.iloc[0].tolist() == ["Oklahoma City Thunder", "West", 68, 14, "0.829"]
    assert table["Team"].tolist() == [team["team_name"] for team in TEAMS]
    captions = " ".join(caption.value for caption in page.caption)
    assert "listed alphabetically" in captions
    assert "not the NBA's official tiebreaker" in captions
    standings_calls = [call for call in api_calls if call[0] == "/standings"]
    assert standings_calls[-1][1] == {"season": "2024-25", "conference": "All"}
    assert standings_calls[-1][2] == 5


def test_changing_conference_updates_request_and_results(api_calls):
    page = run_page()
    page.radio[0].set_value("East").run()
    assert not page.exception
    table = page.dataframe[0].value
    assert table["Conf"].unique().tolist() == ["East"]
    assert table["Team"].tolist() == ["Cleveland Cavaliers", "Indiana Pacers", "Miami Heat"]
    captions = " ".join(caption.value for caption in page.caption)
    assert "tiebreaker" not in captions
    standings_calls = [call for call in api_calls if call[0] == "/standings"]
    assert standings_calls[-1][1] == {"season": "2024-25", "conference": "East"}


def test_standings_page_explains_empty_results(monkeypatch):
    def get(url, params=None, timeout=None):
        if urlparse(url).path == "/seasons":
            return response_for({"items": ["2024-25"]})
        return response_for({"season": "2024-25", "conference": "All", "items": []})

    monkeypatch.setattr(requests, "get", get)
    page = run_page()
    assert not page.exception
    assert "No team records found" in page.info[0].value
    assert not page.dataframe


def test_standings_page_handles_empty_seasons(monkeypatch):
    monkeypatch.setattr(requests, "get", lambda *args, **kwargs: response_for({"items": []}))
    page = run_page()
    assert not page.exception
    assert "No seasons available" in page.info[0].value
    assert not page.radio


@pytest.mark.parametrize("failure, message", [
    (requests.ConnectionError("unavailable"), "Check that the API is running"),
    (requests.Timeout("slow"), "timed out"),
])
def test_standings_page_handles_connection_problems(monkeypatch, failure, message):
    def get(*args, **kwargs):
        raise failure

    monkeypatch.setattr(requests, "get", get)
    page = run_page()
    assert not page.exception
    assert message in page.error[0].value
    assert not page.dataframe


@pytest.mark.parametrize("status", [404, 422, 503])
def test_standings_page_reports_api_errors(api_calls, monkeypatch, status):
    get = requests.get

    def failing_standings(url, **kwargs):
        if urlparse(url).path == "/standings":
            return response_for({"detail": "error"}, status=status)
        return get(url, **kwargs)

    monkeypatch.setattr(requests, "get", failing_standings)
    page = run_page()
    assert not page.exception
    assert f"rejected the standings request (HTTP {status})" in page.error[0].value
    assert not page.dataframe


def test_standings_page_reports_unexpected_response(monkeypatch):
    def get(url, params=None, timeout=None):
        if urlparse(url).path == "/seasons":
            return response_for({"items": ["2024-25"]})
        return response_for({"season": "2024-25", "teams": []})

    monkeypatch.setattr(requests, "get", get)
    page = run_page()
    assert not page.exception
    assert "unexpected standings data" in page.error[0].value


@pytest.mark.parametrize("payload, status, expected", [
    ({"detail": "Season not found"}, 404, "Season not found"),
    ({"detail": [{"msg": "Invalid conference"}]}, 422, "Invalid conference"),
    (None, 502, "No error details were returned."),
])
def test_standings_displays_api_detail_or_safe_fallback(api_calls, monkeypatch, payload, status, expected):
    get = requests.get

    def fail(url, **kwargs):
        if urlparse(url).path == "/standings":
            response = response_for(payload, status)
            if payload is None:
                response._content = b"<html>Bad gateway</html>"
            return response
        return get(url, **kwargs)

    monkeypatch.setattr(requests, "get", fail)
    page = run_page()
    assert not page.exception
    assert f"HTTP {status}" in page.error[0].value
    assert expected in page.error[0].value
    assert "<html>" not in page.error[0].value


def test_standings_handles_http_error_without_response(monkeypatch):
    def fail(*args, **kwargs):
        raise requests.HTTPError("No response")

    monkeypatch.setattr(requests, "get", fail)
    page = run_page()
    assert not page.exception
    assert "HTTP unknown" in page.error[0].value
    assert "No error details were returned." in page.error[0].value


def test_standings_chart_explicitly_keeps_current_rank_order(api_calls):
    page = run_page()
    chart = json.loads(page.get("vega_lite_chart")[0].proto.spec)
    assert chart["layer"][0]["encoding"]["y"]["sort"] == [t["team_name"] for t in TEAMS]
