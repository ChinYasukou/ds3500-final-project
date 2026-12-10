"""Streamlit controls and charts for comparing two NBA players."""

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


def render_comparison() -> None:
    st.subheader("Player comparison")
    st.caption("Choose two players from the same season. Values below are per game.")
    try:
        seasons = fetch_json("/seasons")["items"]
        if not seasons:
            st.info("No seasons available. Import the shared dataset and refresh the page.")
            return
        with st.container(border=True):
            season_column, note_column = st.columns([1, 2], vertical_alignment="bottom")
            with season_column:
                season = st.selectbox("Season", seasons, key="comparison_season")
            with note_column:
                st.caption("Completed regular seasons · Both players use the selected season.")
        players = fetch_json("/players", {"season": season})["items"]
        if len(players) < 2:
            st.info("At least two players are needed to compare this season.")
            return
        names = {player["player_id"]: player["player_name"] for player in players}
        player_ids = list(names)
        default_a = next((key for key in player_ids if names[key] == "LeBron James"), player_ids[0])
        left, right = st.columns(2)
        with left:
            player_a = st.selectbox(
                "First player", player_ids, index=player_ids.index(default_a),
                format_func=names.get, key="comparison_player_a",
            )
        other_ids = [key for key in player_ids if key != player_a]
        default_b = next((key for key in other_ids if names[key] == "Stephen Curry"), other_ids[0])
        with right:
            player_b = st.selectbox(
                "Second player", other_ids, index=other_ids.index(default_b),
                format_func=names.get, key="comparison_player_b",
            )
        result = fetch_json(
            "/comparison", {"season": season, "player_a": player_a, "player_b": player_b}
        )
        compared = result["players"]
        for index, column in enumerate(st.columns(2, gap="medium")):
            player, opponent = compared[index], compared[1 - index]
            with column, st.container(border=True, key=f"player-{'a' if index == 0 else 'b'}-card"):
                st.subheader(player["player_name"])
                st.caption(f"{season} · {player['games_played']} games played")
                for metric_column, (field, label) in zip(st.columns(3), METRICS.items()):
                    difference = round(player[field] - opponent[field], 1)
                    # Avoid displaying a negative zero after rounding small differences.
                    if difference == 0:
                        difference = 0.0
                    with metric_column:
                        st.metric(
                            label.replace(" per game", ""), f"{player[field]:.1f}",
                            f"{difference:+.1f} vs {opponent['player_name']}",
                            delta_color="off", delta_arrow="off",
                            help=f"{label}. Difference is this player minus the other selected player.",
                        )
        st.caption("Differences show each player minus the other player; they are not a rating of overall ability.")
        chart_rows = []
        table_data = {"Statistic": [*METRICS.values(), "Games played"]}
        for player in compared:
            table_data[player["player_name"]] = [f"{player[field]:.1f}" for field in METRICS]
            table_data[player["player_name"]].append(str(player["games_played"]))
            for field, label in METRICS.items():
                chart_rows.append({
                    "Player": player["player_name"], "Statistic": label,
                    "Average": player[field], "Games played": player["games_played"],
                })
        selected_names = [player["player_name"] for player in compared]
        base = alt.Chart(pd.DataFrame(chart_rows)).encode(
            x=alt.X("Statistic:N", sort=list(METRICS.values()), title=None, axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("Player:N", sort=selected_names),
            y=alt.Y("Average:Q", title="Per game", scale=alt.Scale(zero=True)),
            color=alt.Color(
                "Player:N", scale=alt.Scale(domain=selected_names, range=["#2D6CDF", "#E89B38"]),
                legend=alt.Legend(title=None, orient="top", columns=2, labelLimit=0),
            ),
            tooltip=["Player:N", "Statistic:N", alt.Tooltip("Average:Q", format=".1f"), "Games played:Q"],
        )
        bars = base.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        labels = base.mark_text(dy=-9, fontSize=12, fontWeight=600).encode(
            text=alt.Text("Average:Q", format=".1f")
        )
        chart = (bars + labels).properties(height=300, padding={"top": 20, "right": 16})
        st.altair_chart(chart, width="stretch")
        st.dataframe(pd.DataFrame(table_data), hide_index=True, width="stretch")
        st.caption("Per-game averages do not adjust for playing time, role, or pace.")
        st.caption(source_caption(season))
    except requests.Timeout:
        st.error("The player comparison request timed out. Please try again in a moment.")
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
        st.error(f"The API rejected the player comparison request (HTTP {status}). {detail}")
    except requests.RequestException:
        st.error("Could not load player comparisons. Check that the API is running, then refresh the page.")
    except (KeyError, TypeError, ValueError):
        st.error("The API returned unexpected comparison data. Check the API response and refresh the page.")
