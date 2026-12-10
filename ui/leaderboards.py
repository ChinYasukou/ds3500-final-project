"""Streamlit statistic and games-played controls with a top 10 chart and table."""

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

METRICS = {
    "points_per_game": "Points per game",
    "rebounds_per_game": "Rebounds per game",
    "assists_per_game": "Assists per game",
}
BAR_COLOR = "#2D6CDF"
DEFAULT_MIN_GAMES = 20
MAX_GAMES = 82


def leaderboard_chart(frame: pd.DataFrame, metric: str) -> alt.Chart:
    """Horizontal bars in the API's ranking order, each labeled with its value."""
    title = METRICS[metric]
    base = alt.Chart(frame).encode(
        x=alt.X(f"{metric}:Q", title=title),
        # Pin the current ranking even when the chart reuses an earlier data domain.
        y=alt.Y("player_name:N", sort=frame["player_name"].tolist(), title=None,
                axis=alt.Axis(labelLimit=0, labelOverlap=False, labelFontSize=12)),
    )
    bars = base.mark_bar(color=BAR_COLOR).encode(
        tooltip=[
            alt.Tooltip("player_name:N", title="Player"),
            alt.Tooltip("games_played:Q", title="Games"),
            alt.Tooltip(f"{metric}:Q", title=title, format=".1f"),
        ],
    )
    # Labels use the bar color so they stay readable on light and dark backgrounds.
    labels = base.mark_text(align="left", dx=4, color=BAR_COLOR).encode(
        text=alt.Text(f"{metric}:Q", format=".1f")
    )
    return (bars + labels).properties(height=max(300, 32 * len(frame)), padding={"right": 32})


def render_leaderboards() -> None:
    st.subheader("Player leaderboards")
    st.caption("Find the top 10 players in a statistic, with a minimum-games filter.")
    try:
        seasons = fetch_json("/seasons")["items"]
        if not seasons:
            st.info("No seasons available. Import the shared dataset and refresh the page.")
            return
        with st.container(border=True):
            season_column, metric_column = st.columns([1, 2])
            with season_column:
                season = st.selectbox("Season", seasons, key="leaderboards_season")
            with metric_column:
                metric = st.selectbox(
                    "Statistic", list(METRICS), format_func=METRICS.get, key="leaderboards_metric"
                )
            min_games = st.slider(
                "Minimum games played", 1, MAX_GAMES, DEFAULT_MIN_GAMES, key="leaderboards_min_games"
            )
        result = fetch_json(
            "/leaderboards", {"season": season, "metric": metric, "min_games": min_games}
        )
        if not result["items"]:
            st.info(f"No players played at least {min_games} games in {season}.")
            return

        frame = pd.DataFrame(result["items"])
        st.altair_chart(leaderboard_chart(frame, metric), width="stretch")
        table = pd.DataFrame({
            "Rank": range(1, len(frame) + 1),
            "Player": frame["player_name"],
            "Games": frame["games_played"],
            METRICS[metric]: frame[metric].map("{:.1f}".format),
        })
        st.dataframe(table, hide_index=True, width="stretch")

        st.caption(
            f"Only players with at least {min_games} games are ranked, so a high average "
            "from only a few games cannot take a top-10 spot."
        )
        if frame[metric].duplicated().any():
            st.caption("Players with equal values are listed by player ID.")
        st.caption(source_caption(season))
    except requests.Timeout:
        st.error("The leaderboard request timed out. Check that the API is running, then refresh the page.")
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
        st.error(f"The API rejected the leaderboard request (HTTP {status}). {detail}")
    except requests.RequestException:
        st.error("Could not load the player leaderboard. Check that the API is running, then refresh the page.")
    except (KeyError, TypeError, ValueError):
        st.error("The API returned unexpected leaderboard data. Check the API response and refresh the page.")
