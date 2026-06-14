"""Shared UI helpers: metric cards, gauges, and charts (Plotly)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils.analytics import readiness_band

PRIMARY = "#1f6feb"
GREEN = "#2ea043"
AMBER = "#d29922"
RED = "#f85149"
GRID = "rgba(255,255,255,0.08)"


def metric_card(label: str, value: str, sub: str = "", color: str = PRIMARY) -> None:
    """Render a styled metric card."""
    st.markdown(
        f"""
        <div style="
            background:#1a1d29;
            border:1px solid rgba(255,255,255,0.08);
            border-left:4px solid {color};
            border-radius:10px;
            padding:16px 18px;">
            <div style="color:#8b949e;font-size:0.78rem;text-transform:uppercase;
                        letter-spacing:0.06em;">{label}</div>
            <div style="color:#e6e8eb;font-size:1.8rem;font-weight:700;line-height:1.2;">{value}</div>
            <div style="color:#6e7681;font-size:0.8rem;">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def readiness_gauge(score: float) -> go.Figure:
    label, color = readiness_band(score)
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"font": {"size": 40, "color": "#e6e8eb"}},
            title={"text": f"Readiness — {label}", "font": {"size": 16, "color": "#8b949e"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#8b949e"},
                "bar": {"color": color},
                "bgcolor": "#0f1117",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 55], "color": "rgba(248,81,73,0.18)"},
                    {"range": [55, 75], "color": "rgba(210,153,34,0.18)"},
                    {"range": [75, 100], "color": "rgba(46,160,67,0.18)"},
                ],
            },
        )
    )
    fig.update_layout(
        height=260,
        margin=dict(l=20, r=20, t=50, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#e6e8eb"),
    )
    return fig


def _base_layout(fig: go.Figure, height: int = 320) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#c9d1d9"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def trend_chart(df: pd.DataFrame, metrics: dict[str, str]) -> go.Figure:
    """Line chart of one or more daily metrics. metrics maps column -> display label."""
    fig = go.Figure()
    palette = [PRIMARY, GREEN, AMBER, RED, "#a371f7"]
    for i, (col, label) in enumerate(metrics.items()):
        fig.add_trace(
            go.Scatter(
                x=df["date"],
                y=df[col],
                name=label,
                mode="lines",
                line=dict(color=palette[i % len(palette)], width=2),
                connectgaps=True,
            )
        )
    return _base_layout(fig)


def load_bar(df: pd.DataFrame) -> go.Figure:
    """Daily training load bar chart."""
    fig = go.Figure(
        go.Bar(x=df["date"], y=df["session_load"], marker_color=PRIMARY, name="Session Load")
    )
    return _base_layout(fig)


def heatmap(corr: pd.DataFrame) -> go.Figure:
    labels = {
        "session_load": "Load",
        "recovery_score": "Recovery",
        "sleep_quality": "Sleep",
        "hrv": "HRV",
        "stress": "Stress",
        "focus": "Focus",
        "confidence": "Confid.",
        "motivation": "Motiv.",
    }
    disp = [labels.get(c, c) for c in corr.columns]
    fig = go.Figure(
        go.Heatmap(
            z=corr.values,
            x=disp,
            y=disp,
            zmin=-1,
            zmax=1,
            colorscale="RdBu",
            reversescale=True,
            text=corr.values,
            texttemplate="%{text:.2f}",
            textfont={"size": 10},
            colorbar=dict(title="r"),
        )
    )
    fig.update_layout(
        height=420,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#c9d1d9"),
    )
    return fig


def severity_color(sev: str) -> str:
    return {"High": RED, "Medium": AMBER, "Low": PRIMARY}.get(sev, PRIMARY)
