"""Streamlit entry point with feature tabs and optional connection diagnostics."""

import requests
import streamlit as st

if __package__:
    from .api_client import fetch_json
    from .comparison import render_comparison
    from .data_info import MANIFEST
    from .leaderboards import render_leaderboards
    from .standings import render_standings
    from .style import apply_style
    from .replay import render_replay, GAME_SNAPSHOT
    from .team_trends import render_team_trends
else:
    from api_client import fetch_json
    from comparison import render_comparison
    from data_info import MANIFEST
    from leaderboards import render_leaderboards
    from standings import render_standings
    from style import apply_style
    from replay import render_replay, GAME_SNAPSHOT
    from team_trends import render_team_trends

st.set_page_config(page_title="NBA Interactive Dashboard", page_icon="🏀", layout="wide")
apply_style()
st.caption("NBA · REGULAR SEASON EXPLORER")
st.title("NBA Interactive Dashboard")
st.write("Compare players. Explore team records. Replay the season.")

with st.sidebar:
    st.subheader("About the data")
    st.write("Four completed regular seasons")
    st.caption("2022–23 · 2023–24 · 2024–25 · 2025–26")
    st.caption(f"Season totals retrieved {MANIFEST['retrieved_date']}. Playoffs are excluded.")
    st.caption(f"Game results retrieved {GAME_SNAPSHOT['retrieved_date']}.")
    st.divider()
    with st.expander("Connection status"):
        if st.button("Check API and database connection", key="check_connection"):
            try:
                status = fetch_json("/health")
                st.success("Connected to FastAPI and SQLite.")
                st.write(f"Team records: {status['teams']} · Player records: {status['players']}")
            except requests.RequestException:
                st.error(
                    "Start FastAPI, initialize the database, and check NBA_API_URL. "
                    "The connection check could not complete."
                )
            except (ValueError, KeyError, TypeError):
                st.error("The API returned an unexpected health response. Check the API logs.")

sections = st.tabs(["Player Comparison", "Team Standings", "Leaderboards", "Season Replay", "Team Trends"])
for tab, render_section in zip(sections, (render_comparison, render_standings, render_leaderboards, render_replay, render_team_trends)):
    with tab:
        st.space("small")
        render_section()
