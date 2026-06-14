# APIP — Athlete Performance Intelligence Platform (Streamlit Mockup)

A clickable mockup of the **Athlete Performance Intelligence Platform** described in
the APIP PRD v1.0. It unifies an athlete's **physical** and **mental** performance data
into role-based dashboards for athletes, coaches, and sports psychologists.

> This is a demonstration build. All data is **synthetic** and generated in-app — there
> is no real database, no real wearable connection, and authentication is mocked.

---

## Features (mapped to PRD user stories)

| Story | Feature | Where |
|-------|---------|-------|
| US-01 | Registration & mock login | Login screen |
| US-02 | Training load logging | Athlete → Log Training |
| US-03 | Wearable device sync (mock) | Athlete → Wearable |
| US-04 | 60-second daily mental check-in | Athlete → Mental Check-in |
| US-05 | Unified athlete dashboard | Athlete → Dashboard |
| US-06 | Coach squad dashboard | Coach → Squad Overview |
| US-07 | Recovery & overtraining alerts | Coach → Alerts |
| US-08 | Correlation analytics engine | Coach → Correlation Analytics |
| US-09 | AI recommendations (rule-based) | Athlete → AI Coach / Coach detail |
| US-10 | Weekly PDF reports | Coach → Reports / Psychologist |
| US-11 | Monthly trend reports | Coach → Reports (Monthly) |
| US-12 | Psychologist read-only panel | Psychologist view |

Out of scope per the PRD's negative scope: social feed (US-14), custom metric builder
(US-13), video analysis, EHR integration.

---

## Demo accounts

Any password is accepted. Username determines the role:

| Username | Role | View |
|----------|------|------|
| `alex` | Athlete | Alex Rivera's personal dashboard |
| `maria` | Coach | Full squad, alerts, analytics, reports |
| `priya` | Psychologist | Read-only mental check-in history |

---

## Run locally

Requires Python 3.9+.

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The app opens at `http://localhost:8501`.

---

## Deploy on GitHub Codespaces

1. Push this repo to GitHub (see below).
2. On the repo page click **Code → Codespaces → Create codespace on main**.
3. In the Codespace terminal:
   ```bash
   pip install -r requirements.txt
   streamlit run streamlit_app.py
   ```
4. Codespaces forwards port **8501** automatically — click the popup to open the app in your browser.

---

## Deploy on Streamlit Community Cloud (hosting)

1. **Push to GitHub** (public or private repo):
   ```bash
   git add .
   git commit -m "APIP Streamlit mockup"
   git push origin main
   ```
2. Go to **https://share.streamlit.io** and sign in with GitHub.
3. Click **New app** → **Deploy from existing repo**.
4. Set:
   - **Repository**: your repo
   - **Branch**: `main`
   - **Main file path**: `streamlit_app.py`
5. Click **Deploy**. Streamlit installs `requirements.txt` and launches the app at a public URL.

No secrets or environment variables are required — the mockup runs fully offline.

---

## Project structure

```
streamlit_app.py        # Entry point: login + routing
requirements.txt        # Python dependencies
.streamlit/config.toml  # Theme + server config
utils/
  mock_data.py          # Synthetic athletes + 90-day history
  analytics.py          # Readiness, alerts, correlations, rule-based AI
  reports.py            # Weekly/monthly PDF generation (fpdf2)
  ui.py                 # Metric cards, gauges, charts (Plotly)
views/
  athlete.py            # US-02..05, US-09
  coach.py              # US-06..11
  psychologist.py       # US-12, US-10
```

---

## Notes & limitations

- **Session persistence**: training logs and check-ins you add are stored in
  `st.session_state` and reset on a full page refresh. This is intentional for the mockup.
- **AI recommendations** are a transparent rule-based engine keyed off readiness,
  workload (acute:chronic ratio), sleep, and stress — no external LLM or API key.
- Figures are illustrative and **not** for clinical or medical decision-making.
