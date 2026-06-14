"""
Sports psychologist experience:
  US-12 Psychologist Access Panel (read-only mental check-in history)
  US-10 Weekly report download (shared with coach)
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.reports import build_report
from utils.ui import metric_card, trend_chart


def render() -> None:
    st.title("Psychologist Panel")
    st.caption("Read-only mental check-in history for pre-session context. No edit access.")

    athletes = st.session_state.athletes
    history = st.session_state.history

    selected = st.selectbox("Select athlete", athletes["name"].tolist())
    ath = athletes[athletes["name"] == selected].iloc[0]
    aid = ath["athlete_id"]

    hist = history[history["athlete_id"] == aid].sort_values("date")
    checkins = hist[hist["checkin_completed"]]

    window = st.radio("History window", ["Last 30 days", "Last 60 days", "All"], horizontal=True)
    if window == "Last 30 days":
        view = hist.tail(30)
    elif window == "Last 60 days":
        view = hist.tail(60)
    else:
        view = hist

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Avg Stress", f"{checkins['stress'].mean():.1f}/10", color="#f85149")
    with c2:
        metric_card("Avg Focus", f"{checkins['focus'].mean():.1f}/10", color="#1f6feb")
    with c3:
        metric_card("Avg Confidence", f"{checkins['confidence'].mean():.1f}/10", color="#2ea043")
    with c4:
        metric_card("Avg Motivation", f"{checkins['motivation'].mean():.1f}/10", color="#a371f7")

    st.divider()
    st.subheader("Mental check-in trends")
    st.plotly_chart(
        trend_chart(
            view,
            {"stress": "Stress", "focus": "Focus", "confidence": "Confidence", "motivation": "Motivation"},
        ),
        use_container_width=True,
    )

    _confidence_watch(checkins, selected)

    st.divider()
    st.subheader("Check-in log (read-only)")
    log = view[view["checkin_completed"]][
        ["date", "stress", "focus", "confidence", "motivation"]
    ].rename(
        columns={
            "date": "Date",
            "stress": "Stress",
            "focus": "Focus",
            "confidence": "Confidence",
            "motivation": "Motivation",
        }
    )
    st.dataframe(log.iloc[::-1], use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Pre-session report")
    pdf_bytes = build_report(history, ath, "Weekly")
    st.download_button(
        "Download weekly report (PDF)",
        data=pdf_bytes,
        file_name=f"APIP_PreSession_{aid}.pdf",
        mime="application/pdf",
    )


def _confidence_watch(checkins: pd.DataFrame, name: str) -> None:
    """Flag confidence dips before competitions (Dr. Priya's core goal)."""
    recent = checkins.tail(7)["confidence"]
    baseline = checkins["confidence"].mean()
    if len(recent) >= 3 and recent.mean() < baseline - 1.0:
        st.warning(
            f"Confidence watch: {name}'s 7-day average confidence "
            f"({recent.mean():.1f}) is notably below their baseline ({baseline:.1f}). "
            "Worth raising in your next session."
        )
    else:
        st.success(f"{name}'s confidence is tracking at or above their personal baseline.")
