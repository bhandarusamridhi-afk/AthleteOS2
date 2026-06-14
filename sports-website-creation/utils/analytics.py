"""
Analytics for APIP: readiness scoring, overtraining alerts, correlation analysis,
and rule-based ("mock AI") recommendations.

No external services or API keys are used. Everything is computed from the synthetic
data so the mockup runs offline on Streamlit Community Cloud.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Thresholds used for overtraining / recovery alerts (US-07)
RECOVERY_ALERT_THRESHOLD = 45.0      # recovery score below this => concern
STRESS_ALERT_THRESHOLD = 7.0         # stress at/above this => concern
ACWR_HIGH = 1.5                      # acute:chronic workload ratio danger zone
ACWR_LOW = 0.8                       # undertraining / detraining


def latest_day(history: pd.DataFrame, athlete_id: str) -> pd.Series:
    """Most recent daily record for an athlete."""
    sub = history[history["athlete_id"] == athlete_id].sort_values("date")
    return sub.iloc[-1]


def compute_readiness(row: pd.Series) -> float:
    """
    Composite readiness score (0-100) blending physical recovery and mental state.

    Physical: recovery score + sleep quality.
    Mental:   low stress, high focus/confidence/motivation.
    """
    recovery = row.get("recovery_score", np.nan)
    sleep_q = row.get("sleep_quality", np.nan)

    # Mental components may be missing if no check-in that day.
    stress = row.get("stress", np.nan)
    focus = row.get("focus", np.nan)
    confidence = row.get("confidence", np.nan)
    motivation = row.get("motivation", np.nan)

    physical = np.nanmean([recovery, sleep_q])

    mental_parts = []
    if not pd.isna(stress):
        mental_parts.append((10 - stress) / 10 * 100)  # invert stress
    for v in (focus, confidence, motivation):
        if not pd.isna(v):
            mental_parts.append(v / 10 * 100)
    mental = np.mean(mental_parts) if mental_parts else physical

    readiness = 0.6 * physical + 0.4 * mental
    return float(np.clip(readiness, 0, 100))


def readiness_band(score: float) -> tuple[str, str]:
    """Return (label, color) for a readiness score."""
    if score >= 75:
        return "Optimal", "#2ea043"
    if score >= 55:
        return "Moderate", "#d29922"
    return "Compromised", "#f85149"


def acute_chronic_ratio(history: pd.DataFrame, athlete_id: str) -> float:
    """Acute (7d) : Chronic (28d) workload ratio — a classic overtraining signal."""
    sub = history[history["athlete_id"] == athlete_id].sort_values("date")
    acute = sub.tail(7)["session_load"].mean()
    chronic = sub.tail(28)["session_load"].mean()
    if not chronic or np.isnan(chronic) or chronic == 0:
        return 0.0
    return float(round(acute / chronic, 2))


def build_alerts(history: pd.DataFrame, athletes: pd.DataFrame) -> pd.DataFrame:
    """
    Generate overtraining / recovery alerts across the squad (US-07).
    Returns one row per (athlete, triggered rule).
    """
    alerts = []
    for _, ath in athletes.iterrows():
        aid = ath["athlete_id"]
        row = latest_day(history, aid)
        acwr = acute_chronic_ratio(history, aid)

        if row["recovery_score"] < RECOVERY_ALERT_THRESHOLD:
            alerts.append(
                {
                    "athlete": ath["name"],
                    "athlete_id": aid,
                    "severity": "High",
                    "type": "Low Recovery",
                    "detail": f"Recovery score {row['recovery_score']:.0f} is below {RECOVERY_ALERT_THRESHOLD:.0f}.",
                    "date": row["date"],
                }
            )
        if not pd.isna(row["stress"]) and row["stress"] >= STRESS_ALERT_THRESHOLD:
            alerts.append(
                {
                    "athlete": ath["name"],
                    "athlete_id": aid,
                    "severity": "Medium",
                    "type": "Elevated Stress",
                    "detail": f"Reported stress {row['stress']:.0f}/10 at or above threshold {STRESS_ALERT_THRESHOLD:.0f}.",
                    "date": row["date"],
                }
            )
        if acwr >= ACWR_HIGH:
            alerts.append(
                {
                    "athlete": ath["name"],
                    "athlete_id": aid,
                    "severity": "High",
                    "type": "Spike in Workload",
                    "detail": f"Acute:Chronic workload ratio {acwr:.2f} exceeds {ACWR_HIGH:.1f} (injury risk).",
                    "date": row["date"],
                }
            )
        elif 0 < acwr <= ACWR_LOW:
            alerts.append(
                {
                    "athlete": ath["name"],
                    "athlete_id": aid,
                    "severity": "Low",
                    "type": "Detraining Risk",
                    "detail": f"Acute:Chronic workload ratio {acwr:.2f} below {ACWR_LOW:.1f}.",
                    "date": row["date"],
                }
            )

    cols = ["athlete", "athlete_id", "severity", "type", "detail", "date"]
    if not alerts:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(alerts)[cols]


def correlation_matrix(history: pd.DataFrame, athlete_id: str) -> pd.DataFrame:
    """Correlation between mental metrics and physical output (US-08)."""
    sub = history[history["athlete_id"] == athlete_id].copy()
    cols = [
        "session_load",
        "recovery_score",
        "sleep_quality",
        "hrv",
        "stress",
        "focus",
        "confidence",
        "motivation",
    ]
    sub = sub[cols].dropna()
    if len(sub) < 5:
        return pd.DataFrame()
    return sub.corr().round(2)


def key_correlations(history: pd.DataFrame, athlete_id: str) -> list[dict]:
    """Extract notable mental<->physical correlations for plain-language insights."""
    corr = correlation_matrix(history, athlete_id)
    if corr.empty:
        return []

    pairs = [
        ("sleep_quality", "focus"),
        ("stress", "recovery_score"),
        ("hrv", "confidence"),
        ("session_load", "stress"),
        ("recovery_score", "motivation"),
    ]
    out = []
    for a, b in pairs:
        if a in corr.columns and b in corr.columns:
            r = corr.loc[a, b]
            out.append({"pair": f"{_label(a)} vs {_label(b)}", "r": float(r)})
    out.sort(key=lambda x: abs(x["r"]), reverse=True)
    return out


def _label(col: str) -> str:
    return {
        "session_load": "Training Load",
        "recovery_score": "Recovery",
        "sleep_quality": "Sleep Quality",
        "hrv": "HRV",
        "stress": "Stress",
        "focus": "Focus",
        "confidence": "Confidence",
        "motivation": "Motivation",
    }.get(col, col.title())


def ai_recommendations(history: pd.DataFrame, athlete_id: str) -> list[dict]:
    """
    Rule-based "AI" recommendations driven by the current readiness picture (US-09).
    Returns a list of {title, body, tag} dicts.
    """
    row = latest_day(history, athlete_id)
    readiness = compute_readiness(row)
    acwr = acute_chronic_ratio(history, athlete_id)
    recs: list[dict] = []

    if readiness < 55:
        recs.append(
            {
                "tag": "Recovery",
                "title": "Prioritise an active recovery day",
                "body": (
                    f"Readiness is {readiness:.0f}/100. Replace today's high-intensity work with "
                    "Zone 2 aerobic work or mobility. Re-test readiness tomorrow before progressing load."
                ),
            }
        )
    elif readiness < 75:
        recs.append(
            {
                "tag": "Load",
                "title": "Maintain — hold intensity steady",
                "body": (
                    f"Readiness is {readiness:.0f}/100 (moderate). Keep planned volume but cap RPE at 7 and "
                    "avoid adding new high-intensity stimulus until recovery trends up."
                ),
            }
        )
    else:
        recs.append(
            {
                "tag": "Load",
                "title": "Green light for a quality session",
                "body": (
                    f"Readiness is {readiness:.0f}/100 (optimal). This is a good window for a key "
                    "high-intensity or threshold session. Progress load conservatively (<10% week-on-week)."
                ),
            }
        )

    if acwr >= ACWR_HIGH:
        recs.append(
            {
                "tag": "Injury Risk",
                "title": "Pull back acute workload",
                "body": (
                    f"Acute:Chronic workload ratio is {acwr:.2f} (>1.5). Reduce this week's load by 15-20% "
                    "to bring the ratio back toward the 0.8-1.3 sweet spot and lower injury risk."
                ),
            }
        )

    if not pd.isna(row["sleep_hours"]) and row["sleep_hours"] < 6.5:
        recs.append(
            {
                "tag": "Sleep",
                "title": "Protect sleep tonight",
                "body": (
                    f"Last logged sleep was {row['sleep_hours']:.1f}h. Aim for 8h+ with a consistent "
                    "wind-down; sleep is the strongest lever on tomorrow's recovery score."
                ),
            }
        )

    if not pd.isna(row["stress"]) and row["stress"] >= STRESS_ALERT_THRESHOLD:
        recs.append(
            {
                "tag": "Mental",
                "title": "Add a down-regulation block",
                "body": (
                    f"Stress is {row['stress']:.0f}/10. Insert 10 minutes of breathing / parasympathetic "
                    "work post-session and flag for a psychologist check-in if it persists 3+ days."
                ),
            }
        )

    return recs
