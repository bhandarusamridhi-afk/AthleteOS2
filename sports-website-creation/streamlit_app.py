"""
Athlete Performance Intelligence Platform (APIP) — Streamlit mockup.

Entry point for Streamlit Community Cloud. Run locally with:
    streamlit run streamlit_app.py

This is a demonstration mockup built from the APIP PRD v1.0. All data is synthetic
and lives in st.session_state (mock data + session persistence). Authentication is
mocked — any password is accepted for the demo accounts.
"""

from __future__ import annotations

import streamlit as st

from utils.mock_data import credentials, generate_athletes, generate_history
from views import athlete as athlete_view
from views import coach as coach_view
from views import psychologist as psychologist_view

st.set_page_config(
    page_title="APIP — Athlete Performance Intelligence",
    page_icon="*",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Session bootstrap
# ---------------------------------------------------------------------------
def _init_state() -> None:
    if "athletes" not in st.session_state:
        st.session_state.athletes = generate_athletes()
    if "history" not in st.session_state:
        st.session_state.history = generate_history(st.session_state.athletes)
    if "user" not in st.session_state:
        st.session_state.user = None


def _logout() -> None:
    st.session_state.user = None
    st.rerun()


# ---------------------------------------------------------------------------
# US-01 Login (mocked)
# ---------------------------------------------------------------------------
def _login_screen() -> None:
    st.markdown(
        """
        <div style="text-align:center;padding:24px 0 8px;">
            <div style="font-size:2.4rem;font-weight:800;color:#e6e8eb;">APIP</div>
            <div style="color:#8b949e;font-size:1.05rem;">
                Athlete Performance Intelligence Platform
            </div>
            <div style="color:#6e7681;font-size:0.9rem;margin-top:4px;">
                Unifying physical and mental performance data
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    creds = credentials()
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        with st.form("login"):
            st.subheader("Sign in")
            username = st.text_input("Username", placeholder="alex, maria, or priya")
            st.text_input("Password", type="password", placeholder="any password works in the demo")
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)

        if submitted:
            key = username.strip().lower()
            if key in creds:
                st.session_state.user = {"username": key, **creds[key]}
                st.rerun()
            else:
                st.error("Unknown demo user. Try: alex, maria, or priya.")

        st.markdown("---")
        st.caption("Demo accounts (any password):")
        st.markdown(
            "- **alex** — Athlete view (Alex Rivera)\n"
            "- **maria** — Coach view (full squad)\n"
            "- **priya** — Psychologist view (read-only)"
        )


# ---------------------------------------------------------------------------
# Sidebar + routing
# ---------------------------------------------------------------------------
def _sidebar(user: dict) -> None:
    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding:8px 0 4px;">
                <div style="font-size:1.4rem;font-weight:800;color:#e6e8eb;">APIP</div>
                <div style="color:#8b949e;font-size:0.82rem;">Performance Intelligence</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()
        st.markdown(f"**{user['display']}**")
        st.caption(f"Role: {user['role']}")
        st.divider()
        if st.button("Sign out", use_container_width=True):
            _logout()
        st.divider()
        st.caption(
            "Mockup built from APIP PRD v1.0. Synthetic data; "
            "session changes reset on refresh."
        )


def main() -> None:
    _init_state()
    user = st.session_state.user

    if not user:
        _login_screen()
        return

    _sidebar(user)

    role = user["role"]
    if role == "Athlete":
        athlete_view.render(user["athlete_id"])
    elif role == "Coach":
        coach_view.render()
    elif role == "Psychologist":
        psychologist_view.render()
    else:
        st.error("Unknown role.")


if __name__ == "__main__":
    main()
