"""Streamlit conference filter, win-percentage chart, and table for team standings."""

from itertools import groupby

import altair as alt
import pandas as pd
import requests
import streamlit as st

if __package__:
    from .api_client import fetch_json
else:
    from api_client import fetch_json

CONFERENCES = ["All", "East", "West"]
CONFERENCE_COLORS = {"East": "#2D6CDF", "West": "#E89B38"}


def format_pct(value: float) -> str:
    """Show win percentage the way NBA standings do, e.g. 0.6097 -> .610."""
    text = f"{value:.3f}"
    return text[1:] if text.startswith("0") else text


def tie_groups(teams: list[dict]) -> list[list[dict]]:
    """Return runs of consecutive teams that share an identical win percentage."""
    runs = [list(run) for _, run in groupby(teams, key=lambda team: team["win_pct"])]
    return [run for run in runs if len(run) > 1]


def standings_chart(teams: list[dict]) -> alt.Chart:
    frame = pd.DataFrame(teams).assign(
        record=lambda df: df["wins"].astype(str) + "-" + df["losses"].astype(str)
    )
    shown = [name for name in CONFERENCE_COLORS if name in set(frame["conference"])]
    bars = alt.Chart(frame).mark_bar().encode(
        x=alt.X("win_pct:Q", title="Win percentage", scale=alt.Scale(domain=[0, 1]),
                axis=alt.Axis(format=".3f")),
        y=alt.Y("team_name:N", sort=list(frame["team_name"]), title=None,
                axis=alt.Axis(labelLimit=220, labelOverlap=False)),
        color=alt.Color(
            "conference:N",
            scale=alt.Scale(domain=shown, range=[CONFERENCE_COLORS[name] for name in shown]),
            legend=alt.Legend(title=None, orient="top") if len(shown) > 1 else None,
        ),
        tooltip=[
            alt.Tooltip("team_name:N", title="Team"),
            alt.Tooltip("conference:N", title="Conference"),
            alt.Tooltip("record:N", title="Record"),
            alt.Tooltip("win_pct:Q", title="Win %", format=".3f"),
        ],
    )
    even = alt.Chart(pd.DataFrame({"win_pct": [0.5]})).mark_rule(
        strokeDash=[4, 4], color="gray"
    ).encode(x="win_pct:Q")
    return (bars + even).properties(height=max(200, 26 * len(frame)))


def render_standings() -> None:
    st.subheader("Team standings")
    try:
        seasons = fetch_json("/seasons")["items"]
        if not seasons:
            st.info("No seasons available. Import the shared dataset and refresh the page.")
            return
        season = st.selectbox("Season", seasons, key="standings_season")
        conference = st.radio(
            "Conference", CONFERENCES, horizontal=True, key="standings_conference"
        )
        result = fetch_json("/standings", {"season": season, "conference": conference})
        teams = result["items"]
        if not teams:
            st.info(f"No team records found for {conference} in {season}.")
            return

        st.altair_chart(standings_chart(teams), width="stretch")
        table = pd.DataFrame({
            "Team": [team["team_name"] for team in teams],
            "Conf": [team["conference"] for team in teams],
            "W": [team["wins"] for team in teams],
            "L": [team["losses"] for team in teams],
            "Win %": [format_pct(team["win_pct"]) for team in teams],
        })
        st.dataframe(table, hide_index=True, width="stretch")

        st.caption("Win percentage = wins ÷ (wins + losses). The dashed line marks .500.")
        ties = tie_groups(teams)
        if ties:
            shared = "; ".join(
                f"{', '.join(team['team_id'] for team in run)} share {format_pct(run[0]['win_pct'])}"
                for run in ties
            )
            st.caption(
                f"{shared}. Tied teams are listed alphabetically. This is a statistical "
                "ordering, not the NBA's official tiebreaker."
            )
        st.caption(
            f"{season} regular season · Data from [BoxScore Lab](https://boxscorelab.com/downloads/) "
            "and NBA Stats."
        )
    except requests.Timeout:
        st.error("The standings request timed out. Check that the API is running, then refresh the page.")
    except requests.HTTPError as error:
        status = error.response.status_code if error.response is not None else None
        if status == 404:
            st.error("That season was not found. Re-import the shared dataset and refresh the page.")
        elif status == 422:
            st.error("The API rejected the standings filters. Choose a listed season and conference.")
        else:
            st.error("Could not load team standings. Check the API logs, then refresh the page.")
    except requests.RequestException:
        st.error("Could not load team standings. Check that the API is running, then refresh the page.")
    except (KeyError, TypeError, ValueError):
        st.error("The API returned unexpected standings data. Check the API response and refresh the page.")
