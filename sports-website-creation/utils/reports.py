"""
PDF report generation for APIP (US-10 weekly, US-11 monthly).

Uses fpdf2 (pure Python, no system deps) so it works on Streamlit Community Cloud.
Returns raw bytes that Streamlit can offer via st.download_button.
"""

from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
from fpdf import FPDF

from utils.analytics import (
    acute_chronic_ratio,
    compute_readiness,
    key_correlations,
    latest_day,
)

PRIMARY = (31, 111, 235)
DARK = (33, 38, 45)
GREY = (110, 118, 129)


class _Report(FPDF):
    def header(self):
        self.set_fill_color(*PRIMARY)
        self.rect(0, 0, 210, 22, "F")
        self.set_y(6)
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(255, 255, 255)
        self.cell(0, 10, "APIP Performance Report", align="L")
        self.ln(18)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(*GREY)
        self.cell(0, 10, f"Athlete Performance Intelligence Platform  -  Page {self.page_no()}", align="C")


def _section(pdf: _Report, title: str) -> None:
    pdf.ln(2)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*PRIMARY)
    pdf.cell(0, 8, title, new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*PRIMARY)
    pdf.line(pdf.l_margin, pdf.get_y(), 210 - pdf.r_margin, pdf.get_y())
    pdf.ln(3)


def _kv(pdf: _Report, label: str, value: str) -> None:
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_text_color(*DARK)
    pdf.cell(55, 7, label)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*GREY)
    pdf.cell(0, 7, value, new_x="LMARGIN", new_y="NEXT")


def _window(history: pd.DataFrame, athlete_id: str, days: int) -> pd.DataFrame:
    sub = history[history["athlete_id"] == athlete_id].sort_values("date")
    return sub.tail(days)


def build_report(
    history: pd.DataFrame,
    athlete_row: pd.Series,
    period: str = "Weekly",
) -> bytes:
    """
    Build a PDF report for one athlete.

    period: "Weekly" (7 days) or "Monthly" (30 days).
    """
    days = 7 if period == "Weekly" else 30
    aid = athlete_row["athlete_id"]
    win = _window(history, aid, days)
    last = latest_day(history, aid)

    readiness = compute_readiness(last)
    acwr = acute_chronic_ratio(history, aid)

    pdf = _Report()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Title block
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*DARK)
    pdf.cell(0, 10, f"{athlete_row['name']}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(*GREY)
    pdf.cell(
        0,
        7,
        f"{period} Report  |  {athlete_row['sport']}  |  Generated {date.today():%d %b %Y}",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(4)

    # Summary
    _section(pdf, "Performance Summary")
    _kv(pdf, "Current Readiness", f"{readiness:.0f} / 100")
    _kv(pdf, "Avg Recovery Score", f"{win['recovery_score'].mean():.0f} / 100")
    _kv(pdf, "Acute:Chronic Load Ratio", f"{acwr:.2f}")
    _kv(pdf, "Total Training Volume", f"{win['volume_hours'].sum():.1f} hrs")
    _kv(pdf, "Avg Sleep", f"{win['sleep_hours'].mean():.1f} hrs/night")
    checkins = int(win["checkin_completed"].sum())
    _kv(pdf, "Check-in Compliance", f"{checkins}/{len(win)} days ({checkins / len(win) * 100:.0f}%)")

    # Mental state
    _section(pdf, "Mental State (avg over period)")
    for metric in ["stress", "focus", "confidence", "motivation"]:
        val = win[metric].mean(skipna=True)
        val_str = f"{val:.1f} / 10" if not np.isnan(val) else "No check-ins logged"
        _kv(pdf, metric.title(), val_str)

    # Correlations
    corrs = key_correlations(history, aid)
    if corrs:
        _section(pdf, "Notable Correlations")
        for c in corrs[:4]:
            strength = "strong" if abs(c["r"]) >= 0.5 else "moderate" if abs(c["r"]) >= 0.3 else "weak"
            direction = "positive" if c["r"] >= 0 else "negative"
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(*DARK)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(
                0,
                6,
                f"- {c['pair']}: r = {c['r']:.2f} ({strength} {direction})",
                new_x="LMARGIN",
                new_y="NEXT",
            )

    # Disclaimer
    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*GREY)
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(
        0,
        5,
        "This report is generated from synthetic demonstration data within the APIP mockup. "
        "Figures are illustrative and not intended for clinical or medical decision-making.",
    )

    out = pdf.output()
    return bytes(out)
