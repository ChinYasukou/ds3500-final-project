"""Small visual adjustments around Streamlit's accessible native controls."""

import streamlit as st


def apply_style() -> None:
    st.html("""
    <style>
    .stMainBlockContainer {max-width: 1160px; padding-top: 2rem;}
    .stMain h1 {letter-spacing: -0.035em;}
    .stMain h3 {letter-spacing: -0.02em;}
    .st-key-player-a-card {border-top: 4px solid #2D6CDF;}
    .st-key-player-b-card {border-top: 4px solid #E89B38;}
    .st-key-player-a-card [data-testid="stMetricValue"],
    .st-key-player-b-card [data-testid="stMetricValue"] {
        font-size: 1.85rem; font-variant-numeric: tabular-nums;
    }
    .st-key-player-a-card [data-testid="stMetricDelta"],
    .st-key-player-b-card [data-testid="stMetricDelta"] {font-size: 0.75rem;}
    @media (max-width: 640px) {
        .stMainBlockContainer {padding-top: 1rem; padding-left: 1rem; padding-right: 1rem;}
    }
    </style>
    """)
