"""Streamlit entry point for the team's shared NBA dashboard."""

import requests
import streamlit as st

if __package__:
    from .api_client import fetch_json
    from .comparison import render_comparison
    from .leaderboards import render_leaderboards
    from .standings import render_standings
else:
    from api_client import fetch_json
    from comparison import render_comparison
    from leaderboards import render_leaderboards
    from standings import render_standings

st.set_page_config(page_title="NBA Interactive Dashboard", page_icon="🏀")
st.title("🏀 NBA Interactive Dashboard")
st.space("small")

# One outer container spaces every block evenly: each feature gets its own
# bordered card, and the connection check sits below them at the same gap.
with st.container(gap="large"):
    for render_section in (render_comparison, render_standings, render_leaderboards):
        with st.container(border=True):
            render_section()

    with st.expander("Connection status"):
        if st.button("Check API and database connection"):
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
