"""
Athlete experience:
  US-02 Training Load Logging
  US-03 Wearable Device Sync
  US-04 Daily Mental Check-in
  US-05 Athlete Dashboard
  US-09 AI Recommendations
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from utils.analytics import (
    ai_recommendations,
    compute_readiness,
    latest_day,
    readiness_band,
)
from utils.ui import load_bar, metric_card, readiness_gauge, trend_chart


def _athlete_history(athlete_id: str) -> pd.DataFrame:
    h = st.session_state.history
    return h[h["athlete_id"] == athlete_id].sort_values("date")


def render(athlete_id: str) -> None:
    athletes = st.session_state.athletes
    ath = athletes[athletes["athlete_id"] == athlete_id].iloc[0]

    st.title(f"Welcome back, {ath['name'].split()[0]}")
    st.caption(f"{ath['sport']} athlete  -  coached by {ath['coach']}")

    tab_dash, tab_log, tab_checkin, tab_ai, tab_device = st.tabs(
        ["Dashboard", "Log Training", "Mental Check-in", "AI Coach", "Wearable"]
    )

    with tab_dash:
        _dashboard(athlete_id)
    with tab_log:
        _training_log(athlete_id)
    with tab_checkin:
        _mental_checkin(athlete_id)
    with tab_ai:
        _ai_panel(athlete_id)
    with tab_device:
        _wearable(ath)


# ---------------------------------------------------------------------------
# US-05 Dashboard
# ---------------------------------------------------------------------------
def _dashboard(athlete_id: str) -> None:
    hist = _athlete_history(athlete_id)
    last = hist.iloc[-1]
    readiness = compute_readiness(last)
    label, color = readiness_band(readiness)

    left, right = st.columns([1, 2])
    with left:
        st.plotly_chart(readiness_gauge(readiness), use_container_width=True)
    with right:
        c1, c2 = st.columns(2)
        with c1:
            metric_card("Recovery Score", f"{last['recovery_score']:.0f}", "0-100", color)
            metric_card("Resting HR", f"{last['resting_hr']:.0f} bpm", "lower is better", "#2ea043")
        with c2:
            metric_card("HRV", f"{last['hrv']:.0f} ms", "higher is better", "#1f6feb")
            metric_card("Sleep", f"{last['sleep_hours']:.1f} h", f"quality {last['sleep_quality']:.0f}/100", "#a371f7")

    st.divider()
    st.subheader("Physical vs Mental — last 30 days")
    recent = hist.tail(30)

    cphys, cment = st.columns(2)
    with cphys:
        st.markdown("**Recovery & Sleep Quality**")
        st.plotly_chart(
            trend_chart(recent, {"recovery_score": "Recovery", "sleep_quality": "Sleep Quality"}),
            use_container_width=True,
        )
    with cment:
        st.markdown("**Mental Check-in Trends**")
        st.plotly_chart(
            trend_chart(
                recent,
                {"focus": "Focus", "confidence": "Confidence", "motivation": "Motivation", "stress": "Stress"},
            ),
            use_container_width=True,
        )

    st.markdown("**Daily Training Load**")
    st.plotly_chart(load_bar(recent), use_container_width=True)


# ---------------------------------------------------------------------------
# US-02 Training Load Logging
# ---------------------------------------------------------------------------
def _training_log(athlete_id: str) -> None:
    st.subheader("Log today's training")
    st.caption("Capture volume, intensity and session type. Saved for this session.")

    from utils.mock_data import TRAINING_TYPES

    with st.form("training_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            ttype = st.selectbox("Type", TRAINING_TYPES)
        with c2:
            volume = st.number_input("Volume (hours)", 0.0, 6.0, 1.5, 0.1)
        with c3:
            intensity = st.slider("Intensity (RPE)", 1, 10, 6)
        submitted = st.form_submit_button("Save session", type="primary")

    if submitted:
        _append_training(athlete_id, ttype, volume, intensity)
        st.success(f"Logged {volume:.1f}h of {ttype} at RPE {intensity} (load {volume * intensity * 10:.0f}).")

    st.divider()
    st.subheader("Recent sessions")
    hist = _athlete_history(athlete_id).tail(14)[
        ["date", "training_type", "volume_hours", "intensity_rpe", "session_load"]
    ]
    hist = hist.rename(
        columns={
            "date": "Date",
            "training_type": "Type",
            "volume_hours": "Volume (h)",
            "intensity_rpe": "RPE",
            "session_load": "Load",
        }
    )
    st.dataframe(hist.iloc[::-1], use_container_width=True, hide_index=True)


def _append_training(athlete_id, ttype, volume, intensity) -> None:
    hist = st.session_state.history
    today = pd.Timestamp(datetime.now().date())
    load = round(volume * intensity * 10, 1)
    mask = (hist["athlete_id"] == athlete_id) & (hist["date"] == today)
    if mask.any():
        idx = hist[mask].index[0]
        hist.loc[idx, ["training_type", "volume_hours", "intensity_rpe", "session_load"]] = [
            ttype,
            volume,
            intensity,
            load,
        ]
    else:
        prev = latest_day(hist, athlete_id)
        new = prev.copy()
        new["date"] = today
        new["training_type"] = ttype
        new["volume_hours"] = volume
        new["intensity_rpe"] = intensity
        new["session_load"] = load
        st.session_state.history = pd.concat([hist, pd.DataFrame([new])], ignore_index=True)


# ---------------------------------------------------------------------------
# US-04 Daily Mental Check-in (< 60s)
# ---------------------------------------------------------------------------
def _mental_checkin(athlete_id: str) -> None:
    st.subheader("60-second mental check-in")
    st.caption("Four quick sliders. Honest input drives better recommendations.")

    with st.form("checkin_form", clear_on_submit=False):
        stress = st.slider("Stress", 1, 10, 4, help="1 = totally relaxed, 10 = overwhelmed")
        focus = st.slider("Focus", 1, 10, 7)
        confidence = st.slider("Confidence", 1, 10, 7)
        motivation = st.slider("Motivation", 1, 10, 7)
        anon = st.checkbox("Submit anonymously to coach (reduces social-desirability bias)")
        submitted = st.form_submit_button("Complete check-in", type="primary")

    if submitted:
        _append_checkin(athlete_id, stress, focus, confidence, motivation)
        st.success("Check-in saved. Your readiness score has been updated.")
        if anon:
            st.info("This entry will appear without your name in the coach's aggregate view.")

    hist = _athlete_history(athlete_id)
    streak = _streak(hist)
    st.metric("Current check-in streak", f"{streak} days")


def _append_checkin(athlete_id, stress, focus, confidence, motivation) -> None:
    hist = st.session_state.history
    today = pd.Timestamp(datetime.now().date())
    mask = (hist["athlete_id"] == athlete_id) & (hist["date"] == today)
    if mask.any():
        idx = hist[mask].index[0]
        hist.loc[idx, ["stress", "focus", "confidence", "motivation", "checkin_completed"]] = [
            stress,
            focus,
            confidence,
            motivation,
            True,
        ]
    else:
        prev = latest_day(hist, athlete_id)
        new = prev.copy()
        new["date"] = today
        new[["stress", "focus", "confidence", "motivation", "checkin_completed"]] = [
            stress,
            focus,
            confidence,
            motivation,
            True,
        ]
        st.session_state.history = pd.concat([hist, pd.DataFrame([new])], ignore_index=True)


def _streak(hist: pd.DataFrame) -> int:
    done = hist.sort_values("date")["checkin_completed"].tolist()
    streak = 0
    for v in reversed(done):
        if v:
            streak += 1
        else:
            break
    return streak


# ---------------------------------------------------------------------------
# US-09 AI Recommendations (rule-based)
# ---------------------------------------------------------------------------
def _ai_panel(athlete_id: str) -> None:
    st.subheader("AI training recommendations")
    st.caption("Generated from your current readiness, workload and sleep. (Rule-based demo engine.)")

    recs = ai_recommendations(st.session_state.history, athlete_id)
    if not recs:
        st.info("No recommendations right now — keep logging to get personalised guidance.")
        return

    for r in recs:
        st.markdown(
            f"""
            <div style="background:#1a1d29;border:1px solid rgba(255,255,255,0.08);
                        border-radius:10px;padding:14px 16px;margin-bottom:10px;">
                <span style="background:#1f6feb22;color:#58a6ff;font-size:0.72rem;
                             padding:2px 8px;border-radius:20px;">{r['tag']}</span>
                <div style="color:#e6e8eb;font-weight:600;margin-top:6px;">{r['title']}</div>
                <div style="color:#8b949e;font-size:0.9rem;margin-top:2px;">{r['body']}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# US-03 Wearable Sync
# ---------------------------------------------------------------------------
def _wearable(ath: pd.Series) -> None:
    st.subheader("Wearable device")
    connected_key = f"wearable_{ath['athlete_id']}"
    if connected_key not in st.session_state:
        st.session_state[connected_key] = bool(ath["wearable_connected"])

    device = ath["wearable"]
    if st.session_state[connected_key]:
        st.success(f"{device} connected — biometrics syncing automatically.")
        c1, c2, c3 = st.columns(3)
        last = latest_day(st.session_state.history, ath["athlete_id"])
        with c1:
            metric_card("Resting HR", f"{last['resting_hr']:.0f} bpm")
        with c2:
            metric_card("HRV", f"{last['hrv']:.0f} ms")
        with c3:
            metric_card("Resp. Rate", f"{last['resp_rate']:.1f} /min")
        if st.button("Disconnect device"):
            st.session_state[connected_key] = False
            st.rerun()
    else:
        st.warning(f"No wearable connected. Connect your {device} to stream biometrics.")
        if st.button(f"Connect {device}", type="primary"):
            st.session_state[connected_key] = True
            st.success("Device connected. Syncing the last 90 days of data...")
            st.rerun()
