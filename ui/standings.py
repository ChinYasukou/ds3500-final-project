"""Streamlit conference filter, win-percentage chart, and table for team standings."""

import altair as alt
import pandas as pd
import requests
import streamlit as st

if __package__:
    from .api_client import fetch_json
    from .data_info import source_caption
else:
    from api_client import fetch_json
    from data_info import source_caption

CONFERENCES = ["All", "East", "West"]
COLORS = {"East": "#2D6CDF", "West": "#E89B38"}


def standings_chart(frame: pd.DataFrame) -> alt.Chart:
    """Horizontal win-percentage bars in the API's order, each labeled with its value,
    plus a dashed .500 line."""
    base = alt.Chart(frame).encode(
        x=alt.X("win_pct:Q", title="Win percentage", scale=alt.Scale(domain=[0, 1])),
        # Pin the current order so live Vega updates cannot retain an older domain.
        y=alt.Y("team_name:N", sort=frame["team_name"].tolist(), title=None,
                axis=alt.Axis(labelLimit=0, labelOverlap=False, labelFontSize=12)),
        # Bars and value labels share the conference color, which stays readable
        # on both Streamlit's light and dark backgrounds.
        color=alt.Color(
            "conference:N",
            scale=alt.Scale(domain=list(COLORS), range=list(COLORS.values())),
            legend=alt.Legend(title=None, orient="top"),
        ),
    )
    bars = base.mark_bar().encode(
        tooltip=[
            alt.Tooltip("team_name:N", title="Team"),
            alt.Tooltip("wins:Q", title="Wins"),
            alt.Tooltip("losses:Q", title="Losses"),
            alt.Tooltip("win_pct:Q", title="Win %", format=".3f"),
        ],
    )
    # The value printed just past the end of each bar, so no hover is needed.
    labels = base.mark_text(align="left", dx=4).encode(
        text=alt.Text("win_pct:Q", format=".3f")
    )
    even = alt.Chart(pd.DataFrame({"win_pct": [0.5]})).mark_rule(
        strokeDash=[4, 4], color="gray"
    ).encode(x="win_pct:Q")
    # Layers draw in order, so the labels go last and sit on top of the dashed line.
    return (bars + even + labels).properties(height=max(300, 28 * len(frame)), padding={"right": 32})


def render_standings() -> None:
    st.subheader("Team standings")
    st.caption("Compare team records by win percentage, across the league or within a conference.")
    try:
        seasons = fetch_json("/seasons")["items"]
        if not seasons:
            st.info("No seasons available. Import the shared dataset and refresh the page.")
            return
        with st.container(border=True):
            season_column, conference_column = st.columns([1, 2], vertical_alignment="bottom")
            with season_column:
                season = st.selectbox("Season", seasons, key="standings_season")
            with conference_column:
                conference = st.radio(
                    "Conference", CONFERENCES, horizontal=True, key="standings_conference"
                )
        result = fetch_json("/standings", {"season": season, "conference": conference})
        if not result["items"]:
            st.info(f"No team records found for {conference} in {season}.")
            return

        frame = pd.DataFrame(result["items"])
        st.altair_chart(standings_chart(frame), width="stretch")
        table = pd.DataFrame({
            "Team": frame["team_name"],
            "Conf": frame["conference"],
            "W": frame["wins"],
            "L": frame["losses"],
            "Win %": frame["win_pct"].map("{:.3f}".format),
        })
        st.dataframe(table, hide_index=True, width="stretch")

        st.caption("Win percentage = wins ÷ (wins + losses). The dashed line marks 0.500.")
        if frame["win_pct"].duplicated().any():
            st.caption(
                "Teams with equal win percentages are listed alphabetically. This is a "
                "statistical ordering, not the NBA's official tiebreaker."
            )
        st.caption(source_caption(season))
    except requests.Timeout:
        st.error("The standings request timed out. Check that the API is running, then refresh the page.")
    except requests.HTTPError as error:
        response = error.response
        status = response.status_code if response is not None else "unknown"
        detail = "No error details were returned."
        if response is not None:
            try:
                payload = response.json()
                api_detail = payload.get("detail") if isinstance(payload, dict) else None
                if isinstance(api_detail, str) and api_detail:
                    detail = api_detail
                elif isinstance(api_detail, list):
                    messages = [
                        str(item["msg"]) for item in api_detail
                        if isinstance(item, dict) and item.get("msg")
                    ]
                    detail = "; ".join(messages) or detail
            except ValueError:
                pass
        st.error(f"The API rejected the standings request (HTTP {status}). {detail}")
    except requests.RequestException:
        st.error("Could not load team standings. Check that the API is running, then refresh the page.")
    except (KeyError, TypeError, ValueError):
        st.error("The API returned unexpected standings data. Check the API response and refresh the page.")
