"""Compare one team's completed regular seasons with independent metric scales."""

import altair as alt
import pandas as pd
import requests
import streamlit as st

if __package__:
    from .api_client import fetch_json
    from .data_info import MANIFEST
else:
    from api_client import fetch_json
    from data_info import MANIFEST

METRICS = {
    "Win percentage": "win_pct",
    "Points per game": "points_per_game",
    "Opponent points per game": "opponent_points_per_game",
    "League rank": "league_rank",
}


def render_team_trends() -> None:
    st.subheader("Team season trends")
    st.caption("Follow one team's regular-season results across completed seasons.")
    try:
        catalog = fetch_json("/teams")["items"]
        if not catalog:
            st.info("No teams available. Import the shared dataset and refresh the page.")
            return
        names = {row["team_id"]: row["team_name"] for row in catalog}
        with st.container(border=True):
            team = st.selectbox("Team", list(names), format_func=names.get, key="trends_team")
        rows = fetch_json("/teams/history", {"team_id": team})["items"]
        if not rows:
            st.info("No season records available for this team.")
            return
        available = sorted(row["season"] for row in rows)
        # A franchise may not be present in every season of a custom dataset.
        if "trends_seasons" in st.session_state:
            st.session_state["trends_seasons"] = [s for s in st.session_state["trends_seasons"] if s in available]
        selected = st.multiselect("Seasons to compare", available, default=available, key="trends_seasons")
        if not selected:
            st.info("Select at least one season to compare.")
            return
        frame = pd.DataFrame([row for row in rows if row["season"] in selected]).sort_values("season")
        latest = frame.iloc[-1]
        st.caption(f"Latest selected season · {latest['season']} · {latest['team_name']}")
        cards = st.columns(4)
        cards[0].metric("Record", f"{latest['wins']}–{latest['losses']}")
        cards[1].metric("Win percentage", "—" if pd.isna(latest["win_pct"]) else f"{latest['win_pct']:.1%}")
        cards[2].metric("Points per game", "—" if pd.isna(latest["points_per_game"]) else f"{latest['points_per_game']:.1f}")
        cards[3].metric("League rank", "—" if pd.isna(latest["league_rank"]) else f"{int(latest['league_rank'])} / {latest['league_size']}")

        metric = st.radio("Trend metric", list(METRICS), horizontal=True, key="trends_metric")
        field = METRICS[metric]
        if frame[field].isna().any():
            st.info("Some seasons have no complete data for this metric. Missing values appear as — and are not plotted.")
        y_options = {"scale": alt.Scale(domain=[0, 1])} if field == "win_pct" else {}
        if field == "league_rank":
            y_options = {"scale": alt.Scale(domain=[1, int(frame["league_size"].max())], reverse=True), "axis": alt.Axis(tickMinStep=1)}
        fmt = ".1%" if field == "win_pct" else ".0f" if field == "league_rank" else ".1f"
        chart = alt.Chart(frame).mark_line(
            point=True, strokeWidth=3, color="#2D6CDF", invalid="break-paths-show-domains"
        ).encode(
            x=alt.X("season:O", sort=frame["season"].tolist(), title="Regular season", axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{field}:Q", title=metric, **y_options),
            tooltip=[alt.Tooltip("season:O", title="Season"), alt.Tooltip(f"{field}:Q", title=metric, format=fmt),
                     alt.Tooltip("wins:Q", title="Wins"), alt.Tooltip("losses:Q", title="Losses")],
        ).properties(height=330)
        st.altair_chart(chart, width="stretch")
        if field == "league_rank":
            st.caption("Higher on the chart means a better rank. Rank 1 is the highest win percentage in that season's league.")
        table = pd.DataFrame({
            "Season": frame["season"], "W": frame["wins"], "L": frame["losses"],
            "Win %": frame["win_pct"].map(lambda v: "—" if pd.isna(v) else f"{v:.1%}"),
            "Points / game": frame["points_per_game"].map(lambda v: "—" if pd.isna(v) else f"{v:.1f}"),
            "Opponent points / game": frame["opponent_points_per_game"].map(lambda v: "—" if pd.isna(v) else f"{v:.1f}"),
            "League rank": frame["league_rank"].map(lambda v: "—" if pd.isna(v) else str(int(v))),
            "Teams in league": frame["league_size"],
        })
        st.dataframe(table, hide_index=True, width="stretch")
        st.download_button("Download selected seasons (CSV)", table.to_csv(index=False),
                           file_name=f"{team}-season-trends.csv", mime="text/csv", key="trends_download")
        st.caption("Ranks use win percentage, with alphabetical ordering for ties; they do not reproduce official NBA tiebreakers. Scoring averages require all games for that team-season. Playoffs are excluded.")
        st.caption(f"Season records: BoxScore Lab · retrieved {MANIFEST['retrieved_date']}. Scoring uses the imported game results.")
    except requests.RequestException:
        st.error("Could not load team trends. Check that the API is running and the team data is imported, then refresh the page.")
    except (KeyError, TypeError, ValueError):
        st.error("The API returned unexpected team trend data. Check the API logs and refresh the page.")
