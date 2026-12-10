"""Scrub and play cumulative regular-season standings without blocking sleeps."""

import json
from pathlib import Path
from time import monotonic

import altair as alt
import pandas as pd
import requests
import streamlit as st

if __package__:
    from .api_client import fetch_json
else:
    from api_client import fetch_json

GAME_SNAPSHOT = json.loads((Path(__file__).resolve().parents[1] / "data/game_manifest.json").read_text(encoding="utf-8"))


def pause_replay() -> None:
    st.session_state["replay_running"] = False


def reset_replay() -> None:
    st.session_state["replay_running"] = False
    st.session_state.pop("replay_date", None)


def jump_to(day: str) -> None:
    st.session_state["replay_running"] = False
    st.session_state["replay_date"] = day


def toggle_playback(dates: list[str]) -> None:
    running = not st.session_state.get("replay_running", False)
    if running and st.session_state.get("replay_date") == dates[-1]:
        st.session_state["replay_date"] = dates[0]
    st.session_state["replay_running"] = running
    st.session_state["replay_next_tick"] = monotonic() + 1.0


def render_replay() -> None:
    st.subheader("Season replay")
    st.caption("Follow the season one game date at a time. Records include only games played through that date.")
    st.session_state.setdefault("replay_running", False)
    try:
        seasons = fetch_json("/seasons")["items"]
        if not seasons:
            st.info("No completed seasons are available yet.")
            return
        with st.container(border=True):
            left, right = st.columns([1, 2], vertical_alignment="bottom")
            with left:
                season = st.selectbox("Season", seasons, key="replay_season", on_change=reset_replay)
            with right:
                conference = st.radio("Conference", ["All", "East", "West"], horizontal=True,
                                      key="replay_conference", on_change=reset_replay)
        history = fetch_json("/standings/history", {"season": season, "conference": conference})
        dates, frames = history["dates"], history["frames"]
        if not dates or not frames or not frames[-1]["items"]:
            st.info("No replay records match these filters.")
            return
        if st.session_state.get("replay_date") not in dates:
            st.session_state["replay_date"] = dates[0]
        names = {r["team_id"]: r["team_name"] for r in frames[-1]["items"]}
        teams = sorted(names, key=names.get)
        defaults = [team for team in ["BOS", "GSW", "NYK"] if team in names] or teams[:3]
        tracked = st.multiselect("Teams to follow in the rank history", teams, default=defaults,
                                 format_func=names.get, max_selections=6, key="replay_teams")
        play, start, end, note = st.columns([1, 1, 1, 3], vertical_alignment="bottom")
        with play:
            st.button("Pause" if st.session_state["replay_running"] else "Play", key="replay_play",
                      on_click=toggle_playback, args=(dates,), width="stretch", type="primary")
        with start:
            st.button("Start", key="replay_start", on_click=jump_to, args=(dates[0],), width="stretch")
        with end:
            st.button("End", key="replay_end", on_click=jump_to, args=(dates[-1],), width="stretch")
        with note:
            st.caption("One game date per second. Pause to inspect a date or drag the timeline.")

        interval = 1.0 if st.session_state["replay_running"] else None

        @st.fragment(run_every=interval)
        def timeline():
            if interval is not None and not st.session_state["replay_running"]:
                st.rerun()
            index = dates.index(st.session_state["replay_date"])
            now = monotonic()
            if st.session_state["replay_running"] and now >= st.session_state.get("replay_next_tick", now + 1.0):
                if index == len(dates) - 1:
                    st.session_state["replay_running"] = False
                    st.rerun()
                index += 1
                st.session_state["replay_date"] = dates[index]
                st.session_state["replay_next_tick"] = now + 1.0
            selected = st.select_slider("Game date", dates, key="replay_date", on_change=pause_replay)
            index = dates.index(selected)
            current = frames[index]["items"]
            played = [r for r in current if r["games_played"]]
            st.markdown(f"#### {selected}")
            st.caption(f"Game date {index + 1} of {len(dates)} · {conference} standings · Top 10 shown in the snapshot chart")
            chart_column, history_column = st.columns(2, gap="large")
            with chart_column:
                st.markdown("**Standings on this date**")
                if played:
                    frame = pd.DataFrame(played[:10])
                    frame["Record"] = frame["wins"].astype(str) + "–" + frame["losses"].astype(str)
                    base = alt.Chart(frame).encode(
                        x=alt.X("win_pct:Q", title="Win percentage", scale=alt.Scale(domain=[0, 1])),
                        y=alt.Y("team_name:N", title=None, sort=frame["team_name"].tolist(), axis=alt.Axis(labelLimit=0)),
                    )
                    bars = base.mark_bar(cornerRadiusEnd=3).encode(
                        color=alt.Color("conference:N", scale=alt.Scale(domain=["East", "West"], range=["#2D6CDF", "#E89B38"]), legend=None),
                        tooltip=[alt.Tooltip("team_name:N", title="Team"), "rank:Q", "Record:N", "games_played:Q", alt.Tooltip("win_pct:Q", format=".3f")],
                    )
                    labels = base.mark_text(align="left", dx=5).encode(text="Record:N")
                    st.altair_chart((bars + labels).properties(height=340, padding={"right": 40}), width="stretch")
                else:
                    st.info("No teams in this conference have played yet.")
            with history_column:
                st.markdown("**Rank history through this date**")
                rows = [{"date": f["date"], **row} for f in frames[:index + 1] for row in f["items"]
                        if row["team_id"] in tracked and row["rank"] is not None]
                if rows:
                    chart = alt.Chart(pd.DataFrame(rows)).mark_line(point=True).encode(
                        x=alt.X("date:T", title=None, axis=alt.Axis(format="%b %d")),
                        y=alt.Y("rank:Q", title="Statistical rank", scale=alt.Scale(domain=[max(2, len(names)), 1]), axis=alt.Axis(tickMinStep=1)),
                        color=alt.Color("team_name:N", title=None, legend=alt.Legend(orient="bottom", labelLimit=0)),
                        tooltip=[alt.Tooltip("date:T", title="Date"), alt.Tooltip("team_name:N", title="Team"), "rank:Q", "wins:Q", "losses:Q", "games_played:Q"],
                    ).properties(height=340)
                    st.altair_chart(chart, width="stretch")
                else:
                    st.info("Select teams above to follow their rank history.")
            table = pd.DataFrame({
                "Rank": [r["rank"] for r in current], "Team": [r["team_name"] for r in current],
                "W": [r["wins"] for r in current], "L": [r["losses"] for r in current],
                "Games": [r["games_played"] for r in current],
                "Win %": [f"{r['win_pct']:.3f}" if r["win_pct"] is not None else "—" for r in current],
            })
            with st.expander("Full standings on this date"):
                st.dataframe(table, hide_index=True, width="stretch",
                             column_config={"Rank": st.column_config.NumberColumn(format="%d")})
        timeline()
        st.caption("Ranks use win percentage, then team name alphabetically. These are statistical ranks, not official NBA tiebreakers. Teams with no games are unranked; unequal games played can affect early standings.")
        st.caption(f"{season} regular season · Team-game snapshot retrieved {GAME_SNAPSHOT['retrieved_date']} · [BoxScore Lab](https://boxscorelab.com/downloads/) / NBA Stats.")
    except requests.HTTPError as error:
        st.session_state["replay_running"] = False
        if error.response is not None and error.response.status_code == 404:
            st.info("Replay data is not available for this season yet. The other dashboard features remain available.")
        else:
            st.error("Could not load the replay. Check the API connection and try again.")
    except requests.RequestException:
        st.session_state["replay_running"] = False
        st.error("Could not connect to the replay service. Check the API connection and try again.")
    except (KeyError, ValueError, TypeError):
        st.session_state["replay_running"] = False
        st.error("The replay returned unexpected data. Try another season or check the API response.")
