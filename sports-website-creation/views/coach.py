"""
Coach experience:
  US-06 Coach Dashboard (squad view)
  US-07 Recovery & Overtraining Alerts
  US-08 Correlation Analytics Engine
  US-09 AI Recommendations (per athlete)
  US-10 Weekly Performance Reports
  US-11 Monthly Trend Reports
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils.analytics import (
    acute_chronic_ratio,
    ai_recommendations,
    build_alerts,
    compute_readiness,
    correlation_matrix,
    key_correlations,
    latest_day,
    readiness_band,
)
from utils.reports import build_report
from utils.ui import heatmap, metric_card, severity_color, trend_chart


def render() -> None:
    st.title("Coach Dashboard")
    st.caption("One view across the whole squad — no more twelve tabs.")

    tab_squad, tab_alerts, tab_corr, tab_reports = st.tabs(
        ["Squad Overview", "Alerts", "Correlation Analytics", "Reports"]
    )
    with tab_squad:
        _squad()
    with tab_alerts:
        _alerts()
    with tab_corr:
        _correlations()
    with tab_reports:
        _reports()


# ---------------------------------------------------------------------------
# US-06 Squad overview + US-07 alert summary
# ---------------------------------------------------------------------------
def _squad() -> None:
    athletes = st.session_state.athletes
    history = st.session_state.history
    alerts = build_alerts(history, athletes)

    rows = []
    for _, ath in athletes.iterrows():
        last = latest_day(history, ath["athlete_id"])
        readiness = compute_readiness(last)
        label, _ = readiness_band(readiness)
        rows.append(
            {
                "athlete_id": ath["athlete_id"],
                "Athlete": ath["name"],
                "Sport": ath["sport"],
                "Readiness": round(readiness, 0),
                "Status": label,
                "Recovery": round(last["recovery_score"], 0),
                "ACWR": acute_chronic_ratio(history, ath["athlete_id"]),
                "Alerts": int((alerts["athlete_id"] == ath["athlete_id"]).sum()) if not alerts.empty else 0,
            }
        )
    table = pd.DataFrame(rows)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("Squad Size", str(len(table)))
    with c2:
        avg = table["Readiness"].mean()
        metric_card("Avg Readiness", f"{avg:.0f}", "team average")
    with c3:
        at_risk = int((table["Readiness"] < 55).sum())
        metric_card("At Risk", str(at_risk), "readiness < 55", "#f85149" if at_risk else "#2ea043")
    with c4:
        metric_card("Active Alerts", str(int(table["Alerts"].sum())), color="#d29922")

    st.divider()
    st.subheader("Athlete readiness")

    def _color_status(val):
        colors = {"Optimal": "#2ea043", "Moderate": "#d29922", "Compromised": "#f85149"}
        return f"color: {colors.get(val, '#e6e8eb')}; font-weight:600;"

    def _readiness_bg(val):
        # No matplotlib needed: map 0-100 onto red->amber->green backgrounds.
        try:
            v = float(val)
        except (TypeError, ValueError):
            return ""
        if v < 55:
            return "background-color: rgba(248,81,73,0.20);"
        if v < 75:
            return "background-color: rgba(210,153,34,0.20);"
        return "background-color: rgba(46,160,67,0.22);"

    show = table.drop(columns=["athlete_id"])
    styled = (
        show.style.map(_color_status, subset=["Status"])
        .map(_readiness_bg, subset=["Readiness"])
        .format({"Readiness": "{:.0f}", "Recovery": "{:.0f}", "ACWR": "{:.2f}"})
    )
    st.dataframe(styled, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Drill into an athlete")
    names = table["Athlete"].tolist()
    selected = st.selectbox("Select athlete", names)
    aid = athletes[athletes["name"] == selected].iloc[0]["athlete_id"]
    _athlete_detail(aid)


def _athlete_detail(athlete_id: str) -> None:
    history = st.session_state.history
    recent = history[history["athlete_id"] == athlete_id].sort_values("date").tail(30)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Recovery & Load**")
        st.plotly_chart(
            trend_chart(recent, {"recovery_score": "Recovery", "session_load": "Load"}),
            use_container_width=True,
        )
    with c2:
        st.markdown("**Stress & Focus**")
        st.plotly_chart(
            trend_chart(recent, {"stress": "Stress", "focus": "Focus"}),
            use_container_width=True,
        )

    st.markdown("**AI recommendations for this athlete**")
    for r in ai_recommendations(history, athlete_id):
        st.markdown(f"- **{r['title']}** — {r['body']}")


# ---------------------------------------------------------------------------
# US-07 Alerts
# ---------------------------------------------------------------------------
def _alerts() -> None:
    st.subheader("Recovery & overtraining alerts")
    alerts = build_alerts(st.session_state.history, st.session_state.athletes)

    if alerts.empty:
        st.success("No active alerts. The whole squad is within safe thresholds.")
        return

    order = {"High": 0, "Medium": 1, "Low": 2}
    alerts = alerts.sort_values(by="severity", key=lambda s: s.map(order))

    for _, a in alerts.iterrows():
        color = severity_color(a["severity"])
        st.markdown(
            f"""
            <div style="background:#1a1d29;border:1px solid rgba(255,255,255,0.08);
                        border-left:4px solid {color};border-radius:8px;
                        padding:12px 16px;margin-bottom:8px;">
                <div style="display:flex;justify-content:space-between;">
                    <span style="color:#e6e8eb;font-weight:600;">{a['athlete']} — {a['type']}</span>
                    <span style="color:{color};font-size:0.8rem;font-weight:600;">{a['severity']}</span>
                </div>
                <div style="color:#8b949e;font-size:0.88rem;margin-top:2px;">{a['detail']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.caption("Acting on an alert within 24h is logged against hypothesis H2 (coach retention).")


# ---------------------------------------------------------------------------
# US-08 Correlation analytics
# ---------------------------------------------------------------------------
def _correlations() -> None:
    st.subheader("Correlation analytics engine")
    st.caption("How do mental metrics move with physical output for each athlete?")

    athletes = st.session_state.athletes
    selected = st.selectbox("Athlete", athletes["name"].tolist(), key="corr_athlete")
    aid = athletes[athletes["name"] == selected].iloc[0]["athlete_id"]

    corr = correlation_matrix(st.session_state.history, aid)
    if corr.empty:
        st.info("Not enough data to compute correlations yet.")
        return

    c1, c2 = st.columns([3, 2])
    with c1:
        st.plotly_chart(heatmap(corr), use_container_width=True)
    with c2:
        st.markdown("**Plain-language insights**")
        for c in key_correlations(st.session_state.history, aid):
            r = c["r"]
            strength = "strong" if abs(r) >= 0.5 else "moderate" if abs(r) >= 0.3 else "weak"
            direction = "positive" if r >= 0 else "negative"
            st.markdown(f"- **{c['pair']}**: r = {r:.2f} ({strength} {direction})")


# ---------------------------------------------------------------------------
# US-10 / US-11 Reports
# ---------------------------------------------------------------------------
def _reports() -> None:
    st.subheader("Performance reports")
    st.caption("Download structured PDF reports per athlete (US-10 weekly, US-11 monthly).")

    athletes = st.session_state.athletes
    c1, c2 = st.columns(2)
    with c1:
        selected = st.selectbox("Athlete", athletes["name"].tolist(), key="report_athlete")
    with c2:
        period = st.radio("Period", ["Weekly", "Monthly"], horizontal=True)

    ath = athletes[athletes["name"] == selected].iloc[0]
    pdf_bytes = build_report(st.session_state.history, ath, period)

    st.download_button(
        label=f"Download {period.lower()} report for {selected}",
        data=pdf_bytes,
        file_name=f"APIP_{period}_{ath['athlete_id']}.pdf",
        mime="application/pdf",
        type="primary",
    )
    st.caption("Reports use synthetic demo data and are illustrative only.")
