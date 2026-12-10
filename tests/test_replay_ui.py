"""Replay date navigation must update real chart/table records and playback state."""

import importlib.util
import json
from urllib.parse import urlparse

import pytest
import requests
from streamlit.testing.v1 import AppTest


def replay_page():
    from ui.replay import render_replay
    render_replay()


def reply(payload, status=200):
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps(payload).encode()
    return response


@pytest.fixture
def replay_requests(monkeypatch):
    calls = []
    dates = ["2024-10-22", "2024-10-23"]
    frames = []
    for i, day in enumerate(dates):
        frames.append({"date": day, "items": [
            {"team_id": "BOS", "team_name": "Boston", "conference": "East", "wins": i + 1, "losses": 0, "games_played": i + 1, "win_pct": 1.0, "rank": 1},
            {"team_id": "GSW", "team_name": "Golden State", "conference": "West", "wins": 0, "losses": i + 1, "games_played": i + 1, "win_pct": 0.0, "rank": 2},
        ]})

    def get(url, params=None, timeout=None):
        path = urlparse(url).path
        calls.append((path, params))
        if path == "/seasons":
            return reply({"items": ["2024-25", "2023-24"]})
        assert path == "/standings/history"
        return reply({"season": params["season"], "conference": params["conference"], "dates": dates, "frames": frames})

    monkeypatch.setattr(requests, "get", get)
    return calls


def run_page():
    assert importlib.util.find_spec("ui.replay") is not None, "Replay UI is not implemented"
    return AppTest.from_function(replay_page, default_timeout=15).run()


def test_date_slider_updates_cumulative_records_and_has_no_future_dates(replay_requests):
    page = run_page()
    assert not page.exception
    assert page.select_slider(key="replay_date").value == "2024-10-22"
    assert page.dataframe[0].value.iloc[0]["W"] == 1
    page.select_slider(key="replay_date").set_value("2024-10-23").run()
    assert not page.exception
    assert page.dataframe[0].value.iloc[0]["W"] == 2
    assert len(page.get("vega_lite_chart")) == 2


def test_play_pause_and_end_controls_keep_replay_date_valid(replay_requests):
    page = run_page()
    page.button(key="replay_play").click().run()
    assert not page.exception
    assert page.session_state["replay_running"] is True
    assert page.button(key="replay_play").label == "Pause"
    page.button(key="replay_play").click().run()
    assert page.session_state["replay_running"] is False
    page.button(key="replay_end").click().run()
    assert page.select_slider(key="replay_date").value == "2024-10-23"
    page.button(key="replay_start").click().run()
    assert page.select_slider(key="replay_date").value == "2024-10-22"


def test_filters_request_history_and_pause_playback(replay_requests):
    page = run_page()
    page.radio(key="replay_conference").set_value("East").run()
    assert replay_requests[-1] == ("/standings/history", {"season": "2024-25", "conference": "East"})
    page.selectbox(key="replay_season").set_value("2023-24").run()
    assert replay_requests[-1][1]["season"] == "2023-24"
    assert page.session_state["replay_running"] is False


def test_missing_replay_data_keeps_other_features_usable(monkeypatch):
    def get(url, **kwargs):
        if urlparse(url).path == "/seasons":
            return reply({"items": ["2024-25"]})
        return reply({"detail": "No game results"}, 404)
    monkeypatch.setattr(requests, "get", get)
    page = run_page()
    assert not page.exception
    assert page.info
    assert not page.error


def test_playback_advances_only_after_elapsed_time_and_stops_at_end(replay_requests, monkeypatch):
    import ui.replay as replay
    now = [100.0]
    monkeypatch.setattr(replay, "monotonic", lambda: now[0], raising=False)
    page = run_page()
    page.button(key="replay_play").click().run()
    assert page.select_slider(key="replay_date").value == "2024-10-22"
    page.multiselect(key="replay_teams").set_value(["BOS"]).run()
    assert page.select_slider(key="replay_date").value == "2024-10-22"
    now[0] = 101.1
    page.run()
    assert page.select_slider(key="replay_date").value == "2024-10-23"
    now[0] = 102.2
    page.run()
    assert not page.exception
    assert page.session_state["replay_running"] is False
    assert page.button(key="replay_play").label == "Play"
