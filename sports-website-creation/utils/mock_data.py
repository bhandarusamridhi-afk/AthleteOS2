"""
Synthetic data generation for the Athlete Performance Intelligence Platform (APIP).

All data here is fake / generated. It powers the mockup so the app works instantly
on Streamlit Community Cloud with no external database. During a session, users can
append training logs and mental check-ins; those live in st.session_state and are
reset on a full page refresh (per the chosen "mock data + session persistence" mode).
"""

from __future__ import annotations

import random
from datetime import date, timedelta

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Static reference data
# ---------------------------------------------------------------------------

SPORTS = ["Sprint", "Distance Running", "Swimming", "Cycling", "Rowing", "Football"]
TRAINING_TYPES = ["Endurance", "Strength", "Speed", "Recovery", "Technical", "Mobility"]
WEARABLES = ["Garmin Forerunner", "Apple Watch", "Whoop 4.0", "Polar Vantage"]

ATHLETE_SEED = [
    {"name": "Alex Rivera", "sport": "Sprint", "age": 24},
    {"name": "Jordan Blake", "sport": "Distance Running", "age": 27},
    {"name": "Sam Okafor", "sport": "Swimming", "age": 22},
    {"name": "Mia Chen", "sport": "Cycling", "age": 25},
    {"name": "Liam Novak", "sport": "Rowing", "age": 29},
    {"name": "Ava Santos", "sport": "Football", "age": 21},
]

# Number of days of history to seed
HISTORY_DAYS = 90


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------

def _athlete_id(name: str) -> str:
    return name.lower().replace(" ", "_")


def generate_athletes() -> pd.DataFrame:
    """Build the athlete roster managed by Coach Maria."""
    rows = []
    rng = random.Random(42)
    for seed in ATHLETE_SEED:
        rows.append(
            {
                "athlete_id": _athlete_id(seed["name"]),
                "name": seed["name"],
                "sport": seed["sport"],
                "age": seed["age"],
                "wearable": rng.choice(WEARABLES),
                "wearable_connected": rng.random() > 0.25,
                "coach": "Coach Maria",
            }
        )
    return pd.DataFrame(rows)


def _build_daily_history(athlete_id: str, seed: int) -> pd.DataFrame:
    """Generate a correlated physical + mental daily history for one athlete."""
    rng = np.random.default_rng(seed)
    start = date.today() - timedelta(days=HISTORY_DAYS - 1)

    records = []
    # Baselines per athlete so dashboards differ
    base_rhr = rng.integers(44, 56)
    base_hrv = rng.integers(55, 85)
    fatigue = 0.0  # accumulates with load, decays with recovery

    for d in range(HISTORY_DAYS):
        day = start + timedelta(days=d)
        is_rest = (day.weekday() == 6) or (rng.random() < 0.12)

        # --- Training load ---
        if is_rest:
            volume = round(float(rng.uniform(0, 0.6)), 1)
            intensity = int(rng.integers(1, 3))
            ttype = "Recovery"
        else:
            volume = round(float(rng.uniform(0.8, 2.8)), 1)  # hours
            intensity = int(rng.integers(3, 10))  # RPE 1-10
            ttype = random.Random(seed + d).choice(TRAINING_TYPES)

        load = round(volume * intensity * 10, 1)  # session load (TRIMP-like)
        fatigue = max(0.0, fatigue * 0.82 + load * 0.012)

        # --- Sleep & biometrics (degrade with fatigue) ---
        sleep_hours = float(np.clip(rng.normal(7.6 - fatigue * 0.18, 0.6), 4.5, 9.5))
        sleep_quality = float(np.clip(rng.normal(78 - fatigue * 3, 8), 30, 100))
        resting_hr = float(np.clip(rng.normal(base_rhr + fatigue * 1.4, 2), 40, 75))
        hrv = float(np.clip(rng.normal(base_hrv - fatigue * 4, 6), 25, 110))
        resp_rate = float(np.clip(rng.normal(14 + fatigue * 0.4, 1.0), 11, 20))

        # --- Recovery score (0-100): high HRV, good sleep, low RHR => high ---
        recovery = float(
            np.clip(
                0.4 * sleep_quality
                + 0.3 * (hrv / 110 * 100)
                + 0.3 * (1 - (resting_hr - 40) / 35) * 100
                - fatigue * 2,
                0,
                100,
            )
        )

        # --- Mental check-in (1-10 scales), inversely tied to fatigue + poor sleep ---
        stress = float(np.clip(rng.normal(4 + fatigue * 0.5, 1.4), 1, 10))
        focus = float(np.clip(rng.normal(7 - fatigue * 0.35 + (sleep_quality - 70) / 30, 1.3), 1, 10))
        confidence = float(np.clip(rng.normal(7 - fatigue * 0.25, 1.3), 1, 10))
        motivation = float(np.clip(rng.normal(7.2 - fatigue * 0.4, 1.4), 1, 10))

        # Not every day has a check-in (compliance ~80%)
        has_checkin = rng.random() < 0.8

        records.append(
            {
                "athlete_id": athlete_id,
                "date": pd.Timestamp(day),
                "training_type": ttype,
                "volume_hours": round(volume, 1),
                "intensity_rpe": intensity,
                "session_load": load,
                "sleep_hours": round(sleep_hours, 1),
                "sleep_quality": round(sleep_quality, 1),
                "resting_hr": round(resting_hr, 1),
                "hrv": round(hrv, 1),
                "resp_rate": round(resp_rate, 1),
                "recovery_score": round(recovery, 1),
                "stress": round(stress, 1) if has_checkin else np.nan,
                "focus": round(focus, 1) if has_checkin else np.nan,
                "confidence": round(confidence, 1) if has_checkin else np.nan,
                "motivation": round(motivation, 1) if has_checkin else np.nan,
                "checkin_completed": has_checkin,
            }
        )

    return pd.DataFrame(records)


def generate_history(athletes: pd.DataFrame) -> pd.DataFrame:
    """Concatenate daily history for every athlete."""
    frames = []
    for i, row in athletes.reset_index(drop=True).iterrows():
        frames.append(_build_daily_history(row["athlete_id"], seed=100 + i))
    df = pd.concat(frames, ignore_index=True)
    return df


def credentials() -> dict:
    """
    Mock login credentials. Any password is accepted in the UI, but these are the
    "known" demo accounts shown on the login screen.
    """
    return {
        "alex": {"role": "Athlete", "athlete_id": "alex_rivera", "display": "Alex Rivera"},
        "maria": {"role": "Coach", "athlete_id": None, "display": "Coach Maria"},
        "priya": {"role": "Psychologist", "athlete_id": None, "display": "Dr. Priya"},
    }
