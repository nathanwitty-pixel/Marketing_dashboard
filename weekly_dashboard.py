"""weekly_dashboard.py — the Weekly Dashboard: the same app as streamlit_app.py, with only the pages listed in
dashboard_pages.json › views.weekly (Weekly Report, Current Performance, Product Performance, New Products,
Timed Offers, Self-made vs Running Combos, Bags On vs Off Offer).

Run it like streamlit_app.py (VS Code ▶, double-click, or `streamlit run weekly_dashboard.py`). On Streamlit Cloud,
deploy a second app from this repo with weekly_dashboard.py as the main file and the same secrets.
"""
import os
import runpy

os.environ["DASH_VIEW"] = "weekly"   # also reaches streamlit_app's own `streamlit run` re-launch (child process)
try:                                 # started locally (not yet under Streamlit): its own port, beside the full dashboard
    from streamlit.runtime import exists as _under_streamlit
except ImportError:
    _under_streamlit = lambda: False  # noqa: E731
if not _under_streamlit():
    os.environ.setdefault("STREAMLIT_SERVER_PORT", "8502")   # the full dashboard keeps 8501; Cloud sets its own
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "streamlit_app.py"), run_name="__main__")
