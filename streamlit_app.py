"""
streamlit_app.py — Denri Marketing Dashboard on Streamlit.

Serves the existing dashboard HTML pages inside a Streamlit shell (grouped icon
nav, like the old shell), and — because Streamlit is a live Python server — the
Refresh button re-runs that page's generators against Odoo/Sheets and re-renders
instantly. No GitHub Actions, no redeploys, nothing generated has to be committed.

Deploy: Streamlit Community Cloud → repo, main file = streamlit_app.py.
Secrets (Cloud → Settings → Secrets), TOML — see .streamlit/secrets.toml.example.
"""
import os
import re
import sys
import time
import subprocess
import threading
import datetime
from urllib.parse import quote

# ── Auto-launch ───────────────────────────────────────────────
# Run this file directly — `python streamlit_app.py`, VS Code's Run button or a double-click —
# and it re-launches itself via `streamlit run`, under the Python set in DASHBOARD_PYTHON if any.
# >>> it-export: drop (this PC's Python locations; the IT copy uses DASHBOARD_PYTHON or the Python that started it)
# If the Python that opened it has no Streamlit (e.g. the Windows Store python), it hands over to the project's
# Python: DASHBOARD_PYTHON if set, else a conda env named "denri" in the user's own home folder, else Anaconda base.
_PROJECT_PYTHON = os.environ.get("DASHBOARD_PYTHON") or os.path.join(os.path.expanduser("~"), ".conda", "envs", "denri",
                                                                      "python.exe")
_FALLBACK_PYTHON = _PROJECT_PYTHON if os.path.exists(_PROJECT_PYTHON) else r"C:\ProgramData\anaconda3\python.exe"
# <<< it-export
# it-export: use _FALLBACK_PYTHON = os.environ.get("DASHBOARD_PYTHON", "")
try:
    import streamlit as st
except ImportError:
    if os.path.exists(_FALLBACK_PYTHON) and os.path.normcase(sys.executable) != os.path.normcase(_FALLBACK_PYTHON):
        sys.exit(subprocess.run([_FALLBACK_PYTHON, "-m", "streamlit", "run",
                                 os.path.abspath(__file__), *sys.argv[1:]]).returncode)
    print("Streamlit isn't installed for " + sys.executable + " — run: pip install -r requirements.txt")
    input("Press Enter to close...")
    sys.exit(1)

# If this file is run with plain `python streamlit_app.py` (or double-clicked),
# re-launch it properly via `streamlit run` instead of just printing the
# "missing ScriptRunContext" warnings. Under `streamlit run` (and on Streamlit
# Community Cloud) the runtime already exists, so this block is skipped.
def _under_streamlit():
    try:
        from streamlit.runtime import exists
        return exists()
    except Exception:
        try:
            from streamlit.runtime.scriptrunner import get_script_run_ctx
            return get_script_run_ctx() is not None
        except Exception:
            return False

if not _under_streamlit():
    _py = _FALLBACK_PYTHON if os.path.exists(_FALLBACK_PYTHON) else sys.executable
    subprocess.run([_py, "-m", "streamlit", "run", os.path.abspath(__file__), *sys.argv[1:]])
    sys.exit(0)

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from lib import paths   # noqa: E402  (generators/, html/, assets/, data/ — see lib/paths.py)

# Older Streamlit (< st.iframe, e.g. the local Anaconda 1.51) — fall back to components.html,
# which renders an HTML string in a same-origin srcdoc frame just the same.
if not hasattr(st, "iframe"):
    import streamlit.components.v1 as _components
    st.iframe = lambda html, height=None: _components.html(html, height=height)


# ── Secrets → environment, so lib/db.py and lib/google_auth.py work unchanged ──
def _load_secrets_into_env():
    try:
        secrets = st.secrets
    except Exception:
        secrets = {}
    for key in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD",
                "DATABASE_URL", "SUPABASE_DB_URL", "SERVICE_ACCOUNT_JSON"):
        try:
            if key in secrets and secrets[key] not in (None, ""):
                os.environ[key] = str(secrets[key])
        except Exception:
            pass

    # Robust Google service-account handling. A raw-JSON string in secrets is easy to
    # break (pasting with """ mangles the private key's \n). If SERVICE_ACCOUNT_JSON is
    # missing OR doesn't parse, fall back to a standard TOML table — [gcp_service_account]
    # or [service_account] — and rebuild valid JSON from it (this round-trips the key
    # newlines correctly regardless of quoting).
    import json as _json
    import base64 as _b64

    def _valid_json(s):
        try:
            _json.loads(s)
            return True
        except Exception:
            return False

    # (1) SERVICE_ACCOUNT_B64 takes PRIORITY — the whole service_account.json,
    # base64-encoded. A single ASCII blob, immune to the newline/quote/smart-character
    # corruption that breaks a hand-pasted PEM key. It overrides any SERVICE_ACCOUNT_JSON
    # string, which can parse as JSON yet still hold a corrupted key.
    blob = ""
    try:
        if "SERVICE_ACCOUNT_B64" in secrets and secrets["SERVICE_ACCOUNT_B64"]:
            blob = str(secrets["SERVICE_ACCOUNT_B64"])
    except Exception:
        pass
    blob = blob or os.environ.get("SERVICE_ACCOUNT_B64", "")
    if blob:
        try:
            decoded = _b64.b64decode(blob).decode("utf-8")
            if _valid_json(decoded):
                os.environ["SERVICE_ACCOUNT_JSON"] = decoded
        except Exception:
            pass

    # (2) TOML table [gcp_service_account]/[service_account] → rebuild JSON.
    if not _valid_json(os.environ.get("SERVICE_ACCOUNT_JSON", "")):
        for tkey in ("gcp_service_account", "service_account"):
            try:
                if tkey in secrets:
                    os.environ["SERVICE_ACCOUNT_JSON"] = _json.dumps(dict(secrets[tkey]))
                    break
            except Exception:
                pass

    os.environ.setdefault("DENRI_LAUNCHER", "1")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    # The SQL counts days in Nairobi time; make Python's "today" agree (Streamlit Cloud's clock is UTC, so from
    # 00:00 to 03:00 Nairobi it was still yesterday). Linux only: Windows doesn't understand TZ=Africa/Nairobi,
    # and a Windows PC in Kenya is already on Nairobi time.
    if hasattr(time, "tzset"):
        os.environ.setdefault("TZ", "Africa/Nairobi")
        time.tzset()

_load_secrets_into_env()


# ── Nav: section → [(label, html_file, generator_scripts, material_icon)] ──
# Built from dashboard_pages.json — the ONE page list (shell.html reads the same file).
# Add / rename / reorder pages there, not here.
import json as _json
with open(os.path.join(BASE, "dashboard_pages.json"), encoding="utf-8") as _mf:
    MANIFEST = _json.load(_mf)
OWNER = MANIFEST.get("owner", {})
# A second dashboard (weekly_dashboard.py): DASH_VIEW=<name> keeps only the pages that view lists in
# dashboard_pages.json › views. Every menu, refresh and link below reads MANIFEST["pages"], so this one filter is enough.
VIEW = MANIFEST.get("views", {}).get(os.environ.get("DASH_VIEW", "").strip()) or {}
if VIEW.get("pages"):
    MANIFEST["pages"] = [p for p in MANIFEST["pages"] if p["label"] in VIEW["pages"]]

# >>> it-export: drop (password-locked pages; the IT copy has no login — scripts/export_it.py removes this block)
# ── Password-locked pages ("password_secret": "<SECRET NAME>" in dashboard_pages.json) ──
# Everyone sees the tab (with a lock); opening it asks for that page's own password, read from the
# named Streamlit secret. A correct password opens the page at once and is remembered in the
# browser's localStorage for 30 days: on a later visit the locked page hands the saved token back
# once (?unlock=, removed straight away), so reloads and tab clicks don't ask again — until the
# password is changed in Secrets. Running locally never asks.
import hashlib as _hashlib


def _secret(name):
    """A Streamlit secret by name — top level, or pasted by mistake under a [table] (TOML puts it there)."""
    try:
        secrets = st.secrets
        if name in secrets and str(secrets[name]).strip():
            return str(secrets[name]).strip()
        for _v in secrets.values():
            if hasattr(_v, "get") and str(_v.get(name) or "").strip():
                return str(_v[name]).strip()
    except Exception:
        pass
    return os.environ.get(name, "").strip()


def _pw_key(lbl):
    return "dw_pw_" + re.sub(r"[^a-z0-9]+", "_", lbl.lower()).strip("_")


def _pw_token(lbl, pw):
    return _hashlib.sha256(("dw-page:" + lbl + ":" + pw).encode()).hexdigest()


try:
    _host = (st.context.headers.get("Host") or "").split(":")[0]
except Exception:
    _host = ""
IS_LOCAL = _host in ("localhost", "127.0.0.1")
_unlocked = st.session_state.setdefault("pw_unlocked", {})   # label → token unlocked in this session
_qp_unlock = st.query_params.get("unlock")
if _qp_unlock is not None:
    del st.query_params["unlock"]        # don't leave the token in the address bar
PW_TOKEN_TRIED = _qp_unlock is not None   # this load came from a saved token (no auto-retry → no loop)
PAGE_PASSWORD = {}   # label → password ("" = page locked but no password set up yet)
LOCKED = set()       # labels this browser hasn't unlocked
for _p in MANIFEST["pages"]:
    if _p.get("password_secret"):
        _lbl = _p["label"]
        _pw = _secret(_p["password_secret"])
        PAGE_PASSWORD[_lbl] = _pw
        _tok = _pw_token(_lbl, _pw) if _pw else None
        if _tok and _qp_unlock == _tok:
            _unlocked[_lbl] = _tok
        if not IS_LOCAL and not (_tok and _unlocked.get(_lbl) == _tok):
            LOCKED.add(_lbl)
# <<< it-export

NAV = []
for _p in sorted(MANIFEST["pages"], key=lambda p: p["order"]):
    if not NAV or NAV[-1][0] != _p["section"]:
        NAV.append((_p["section"], []))
    NAV[-1][1].append((_p["label"], _p["html"], _p["scripts"], _p["icon"]))
ALL_ITEMS = [it for _, items in NAV for it in items]

st.set_page_config(page_title=VIEW.get("title", "Denri · Marketing Dashboard"),
                   page_icon="📊", layout="wide",
                   # "auto": open on desktop, closed on phones — where an open sidebar
                   # covers the page (and the phone icon bar is the nav instead).
                   initial_sidebar_state="collapsed")

# A Python without the project's packages can't refresh pages (each page script runs on this same Python):
# say so once, at the top, with the exact command — instead of one odd error per page.
_missing = []
for _m in ("gspread", "psycopg2", "sqlalchemy", "google.oauth2"):
    try:
        __import__(_m)
    except ImportError:
        _missing.append(_m)
if _missing:
    st.error(f"This Python ({sys.executable}) is missing {', '.join(_missing)}, so pages can't refresh from "
             f"Odoo / Google Sheets. Fix: `& \"{sys.executable}\" -m pip install -r requirements.txt`, then restart "
             "the app.", icon=":material/error:")

# ── Theme: "Dashboard V5" — light by default, dark on request ──
# Kept in session state and mirrored to ?theme= so a reload / shared link keeps it.
_qp_theme = st.query_params.get("theme")
if _qp_theme in ("light", "dark"):
    st.session_state.theme = _qp_theme
if "theme" not in st.session_state:
    st.session_state.theme = "light"
THEME = st.session_state.theme

# Palette for the Streamlit chrome (the embedded pages are themed by v5_theme.js).
_V5 = {
    "light": dict(bg="#e9ebf0", bar="#f9fafb", raised="#f9fafb", border="#d9dde5",
                  hi="#0f172a", mid="#334155", lo="#475569", track="#14161f"),
    "dark":  dict(bg="#0b0d14", bar="#11131c", raised="#1a1d2b", border="#232738",
                  hi="#f1f5f9", mid="#aab4c3", lo="#8a97a8", track="#1c1f2d"),
}[THEME]

# One-line purpose under the page title (from dashboard_pages.json).
PURPOSE = {_p["label"]: _p.get("purpose", "") for _p in MANIFEST["pages"]}

# ── Styling: hide Streamlit chrome, V5 header, pill nav, pill buttons ──
st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
  :root {{ --v5-bg:{_V5['bg']}; --v5-bar:{_V5['bar']}; --v5-raised:{_V5['raised']}; --v5-border:{_V5['border']};
           --v5-hi:{_V5['hi']}; --v5-mid:{_V5['mid']}; --v5-lo:{_V5['lo']}; --v5-track:{_V5['track']};
           --v5-indigo:#4f46e5; --v5-indigo-hi:#6366f1; }}

  /* Keep Streamlit's header (it holds the sidebar open/close arrow) — just hide the ⋮ menu +
     footer, and make it transparent. Never hide the whole header, or the control that opens the
     side menu on narrow screens disappears. */
  #MainMenu, footer {{visibility: hidden;}}
  header[data-testid="stHeader"] {{background: transparent;}}
  .block-container {{padding: 3.2rem 1.25rem 0 1.25rem; max-width: 100%;}}

  .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{background: var(--v5-bg) !important;}}
  /* Inter everywhere except Streamlit's Material icon glyphs (they're ligatures in their own font) */
  .stApp, .stApp p, .stApp label, .stApp span:not([data-testid="stIconMaterial"]) {{
    font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;}}
  .st-key-themepill [data-testid="stIconMaterial"], .st-key-refresh_btn [data-testid="stIconMaterial"],
  .st-key-rj_export_btn [data-testid="stIconMaterial"] {{font-size: 1rem !important;}}
  .stApp .stMarkdown, .stApp .stMarkdown p {{color: var(--v5-hi);}}
  [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{color: var(--v5-lo) !important;}}
  [data-testid="stSpinner"], [data-testid="stSpinner"] * {{color: var(--v5-mid) !important;}}
  [data-testid="stAlert"] p, [data-testid="stAlertContentSuccess"] p, [data-testid="stAlertContentWarning"] p
      {{color: var(--v5-hi) !important;}}

  /* ── Sidebar: brand · theme switch · grouped nav · user ── */
  section[data-testid="stSidebar"] {{background: var(--v5-bar); border-right: 1px solid var(--v5-border);}}
  section[data-testid="stSidebar"] > div {{padding-top: 0.6rem;}}
  .v5-brand {{display:flex; align-items:center; gap:0.6rem; padding:0.2rem 0.4rem 0.8rem;}}
  .v5-brand .mark {{width:40px; height:40px; border-radius:12px; flex-shrink:0;
    background:linear-gradient(135deg,#4f46e5,#06b6d4); color:#fff; font-weight:800; font-size:0.82rem;
    display:flex; align-items:center; justify-content:center; letter-spacing:0.04em;
    box-shadow:0 4px 12px rgba(79,70,229,0.35);}}
  .v5-brand .nm {{font-weight:800; color:var(--v5-hi); line-height:1.15; font-size:0.95rem;}}
  .v5-brand .sb {{font-size:0.62rem; color:var(--v5-lo); letter-spacing:0.03em;}}
  .nav-sec {{font-size:0.64rem; font-weight:700; letter-spacing:0.13em; text-transform:uppercase;
    color:var(--v5-lo); margin:0.9rem 0 0.15rem 0.35rem;}}

  /* nav buttons: tight, left-aligned, ghost; active = V5 indigo pill */
  section[data-testid="stSidebar"] .stButton {{margin-bottom:-0.55rem;}}
  /* a button with a tooltip (help=) sits inside a hover-target wrapper — let it fill the row */
  section[data-testid="stSidebar"] .stButton [data-testid="stTooltipHoverTarget"] {{width:100%; display:block;}}
  section[data-testid="stSidebar"] .st-key-themepill .stButton [data-testid="stTooltipHoverTarget"],
  section[data-testid="stSidebar"] .st-key-nav_toggle .stButton [data-testid="stTooltipHoverTarget"] {{width:auto;}}
  section[data-testid="stSidebar"] .stButton button {{
    width:100%; justify-content:flex-start; text-align:left; gap:0.6rem;
    background:transparent; border:none; box-shadow:none; color:var(--v5-mid); font-weight:600;
    padding:0.42rem 0.7rem; border-radius:12px;
    transition: background .2s cubic-bezier(.16,1,.3,1), color .2s cubic-bezier(.16,1,.3,1);}}
  section[data-testid="stSidebar"] .stButton button p {{font-size:0.84rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}}
  section[data-testid="stSidebar"] .stButton button:hover {{background:rgba(79,70,229,0.08); color:var(--v5-hi);}}
  section[data-testid="stSidebar"] .stButton button[kind="primary"],
  section[data-testid="stSidebar"] .stButton button[data-testid="stBaseButton-primary"],
  section[data-testid="stSidebar"] .stButton button[data-testid="baseButton-primary"] {{
    background:var(--v5-indigo); color:#ffffff; font-weight:700; box-shadow:0 4px 14px rgba(79,70,229,0.35);}}
  section[data-testid="stSidebar"] .stButton button[kind="primary"] p {{color:#ffffff;}}

  /* Theme switch — a small dark pill (V5), under the brand */
  .st-key-themepill {{background: var(--v5-track); border-radius: 999px; padding: 3px !important; gap: 2px !important;
    width: fit-content !important; margin: 0 0 0.3rem 0.35rem; flex-wrap: nowrap !important;}}
  section[data-testid="stSidebar"] .st-key-themepill .stButton {{margin-bottom: 0;}}
  section[data-testid="stSidebar"] .st-key-themepill .stButton button {{
    width:auto; background: transparent; color: #a1a7bb; border-radius: 999px; padding: 0.3rem 0.7rem;
    min-height: 0; box-shadow: none;}}
  section[data-testid="stSidebar"] .st-key-themepill .stButton button p {{font-size: 0.72rem; color: inherit;}}
  section[data-testid="stSidebar"] .st-key-themepill .stButton button:hover {{color:#fff; background: rgba(255,255,255,0.07);}}
  section[data-testid="stSidebar"] .st-key-themepill .stButton button[kind="primary"] {{background: var(--v5-indigo); color: #fff;}}

  /* User card — title row, right-aligned, directly above the clock pill */
  .v5-user {{display:flex; align-items:center; justify-content:flex-end; gap:0.55rem; margin:0 0 -0.35rem;
    text-align:left;}}
  @media (max-width: 640px) {{ .v5-user .rl {{display:none;}} }}
  .v5-user .av {{width:32px; height:32px; border-radius:50%; flex-shrink:0;
    background:linear-gradient(135deg,#1e1b4b,#4f46e5); color:#fff; font-size:0.68rem; font-weight:700;
    display:flex; align-items:center; justify-content:center;}}
  .v5-user .nm {{font-size:0.78rem; font-weight:700; color:var(--v5-hi); line-height:1.2;}}
  .v5-user .rl {{font-size:0.62rem; color:var(--v5-lo);}}

  /* ── Title row ── */
  .v5-title h1 {{font-size: 1.3rem !important; font-weight: 800 !important; letter-spacing: -0.02em;
    color: var(--v5-hi) !important; margin: 0 !important; padding: 0 !important; line-height: 1.25;}}
  .v5-title .pp {{font-size: 0.76rem; color: var(--v5-lo); margin-top: 2px;}}
  /* Title row = one compact strip under the top bar */
  [data-testid="stHorizontalBlock"]:has(.v5-title) {{background: var(--v5-bar); border: 1px solid var(--v5-border);
    border-radius: 14px; padding: 0.45rem 0.6rem 0.45rem 1rem; margin: 0.15rem 0 0.1rem; gap: 0.6rem;
    box-shadow: 0 4px 14px rgba(16,24,40,0.05);}}
  [data-testid="stHorizontalBlock"]:has(.v5-title) .v5-title h1 {{font-size: 1.08rem !important;}}
  .st-key-refresh_btn button {{min-height: 36px !important; padding: 0 0.9rem !important;}}
  /* Primary action: solid indigo pill; secondary (Excel): ghost pill */
  .st-key-refresh_btn button, .st-key-rj_export_btn button {{
    border-radius: 999px !important; font-weight: 600 !important; min-height: 38px;
    transition: transform .16s cubic-bezier(.16,1,.3,1), background .16s;}}
  .st-key-refresh_btn button {{background: var(--v5-indigo) !important; border: 1px solid var(--v5-indigo) !important;
    color: #fff !important; box-shadow: 0 6px 16px rgba(79,70,229,0.35);}}
  .st-key-refresh_btn button:hover {{background: var(--v5-indigo-hi) !important; transform: translateY(-1px);}}
  .st-key-refresh_btn button p {{color: #fff !important; font-size: 0.8rem !important; font-weight: 600 !important;}}
  .st-key-rj_export_btn button {{background: var(--v5-raised) !important; border: 1px solid var(--v5-border) !important;
    color: var(--v5-mid) !important;}}
  .st-key-rj_export_btn button:hover {{border-color: var(--v5-indigo) !important; color: var(--v5-indigo) !important;}}
  .st-key-rj_export_btn button p {{color: inherit !important;}}
</style>
""", unsafe_allow_html=True)

# ?page=<label> in the URL selects the page, so a reload / shared link opens the same page.
_qp_page = st.query_params.get("page")
if _qp_page and any(it[0] == _qp_page for it in ALL_ITEMS):
    st.session_state.page = _qp_page
if "page" not in st.session_state:
    st.session_state.page = ALL_ITEMS[0][0]

# ── Top bar look (like shell.html's header) + owner credit ─────────────────────────────
# There is no sidebar: one sticky bar holds the brand, every page as a pill tab (the track scrolls
# left ↔ right — top_nav.js), the theme switch, contact and the owner. Colours follow the V5 tokens.
_look_css = """<style>
  @import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,500,0,0&display=block');
  section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"],
  [data-testid="stSidebarCollapseButton"], header[data-testid="stHeader"] {display:none !important;}
  .block-container {padding-top:0.6rem !important;}
  /* Invisible helpers (style-only blocks, zero-height components) must not add the 16px row gap each */
  [data-testid="stElementContainer"][height="0px"],
  [data-testid="stElementContainer"]:has([data-testid="stMarkdownContainer"] > style:only-child) {display:none !important;}
  /* Narrow screens: Refresh becomes an icon button instead of wrapping its label */
  @media (max-width: 900px) {.st-key-refresh_btn button p {display:none !important;} .st-key-refresh_btn button {min-width:44px;}}
  [data-testid="stElementContainer"]:has(.tn-bar), .element-container:has(.tn-bar) {position:sticky; top:0; z-index:999;}
  /* Let the page frame's holder grow with the frame (EMBED_FIX stretches it), so the column is as tall as
     the page and the sticky bar stays pinned all the way down */
  [data-testid="stElementContainer"]:has(> iframe[data-dash-page]) {height:auto !important;}
  .tn-bar {display:flex; align-items:center; gap:1rem; padding:0.6rem 0.9rem; margin:0 0 0.2rem; min-width:0;
    background:var(--v5-bar); border:1px solid var(--v5-border); border-radius:16px; box-shadow:0 6px 18px rgba(16,24,40,0.06);}
  .tn-brand {display:flex; align-items:center; gap:0.6rem; flex-shrink:0;}
  .tn-mark {width:36px; height:36px; border-radius:11px; flex-shrink:0; display:flex; align-items:center; justify-content:center;
    background:linear-gradient(135deg,#4f46e5,#06b6d4); color:#fff; font-weight:800; font-size:0.78rem; box-shadow:0 4px 12px rgba(79,70,229,0.35);}
  .tn-nm {font-weight:800; font-size:0.92rem; color:var(--v5-hi); line-height:1.15;}
  .tn-sb {font-size:0.64rem; color:var(--v5-lo);}
  .tn-scroller {flex:1; min-width:0; display:flex; justify-content:center;}
  .tn-frame {display:flex; min-width:0; max-width:100%; border-radius:999px;}   /* hugs the pill; carries the glow + arrows */
  .tn-track {display:flex; align-items:center; gap:2px; max-width:100%; padding:4px; border-radius:999px; overflow-x:auto;
    background:var(--v5-track); box-shadow:0 6px 18px rgba(16,24,40,0.12);}
  .tn-item {display:inline-flex; align-items:center; gap:0.4rem; padding:0.46rem 0.85rem; border-radius:999px; flex-shrink:0;
    font-size:0.74rem; font-weight:600; white-space:nowrap; color:#a1a7bb !important; text-decoration:none !important;
    transition:background .2s, color .2s;}
  .tn-item:hover {color:#fff !important; background:rgba(255,255,255,0.07);}
  .tn-item.on {background:var(--v5-indigo); color:#fff !important; box-shadow:0 4px 14px rgba(79,70,229,0.5);}
  .tn-ic {font-family:'Material Symbols Rounded' !important; font-size:16px; line-height:1; font-weight:normal; font-style:normal;
    letter-spacing:normal; text-transform:none; white-space:nowrap; -webkit-font-feature-settings:'liga'; font-feature-settings:'liga';}
  .tn-sep {width:1px; height:16px; margin:0 3px; flex-shrink:0; background:rgba(255,255,255,0.12);}
  .tn-right {display:flex; align-items:center; gap:0.6rem; flex-shrink:0;}
  .tn-theme {display:inline-flex; padding:3px; border-radius:999px; background:var(--v5-track);}
  .tn-th {display:inline-flex; align-items:center; gap:0.3rem; padding:0.36rem 0.7rem; border-radius:999px;
    font-size:0.7rem; font-weight:600; color:#a1a7bb !important; text-decoration:none !important;}
  .tn-th:hover {color:#fff !important;}
  .tn-th.on {background:var(--v5-indigo); color:#fff !important;}
  .tn-icon {width:36px; height:36px; border-radius:11px; display:inline-flex; align-items:center; justify-content:center;
    background:var(--v5-raised); border:1px solid var(--v5-border); color:var(--v5-mid) !important; text-decoration:none !important;}
  .tn-icon:hover {border-color:var(--v5-indigo); color:var(--v5-indigo) !important;}
  .tn-bar .v5-user {margin:0; justify-content:flex-start;}
  .tn-item:focus-visible, .tn-th:focus-visible, .tn-icon:focus-visible {outline:2px solid #818cf8; outline-offset:2px;}
  /* Narrower screens: the tabs drop to their own full-width row (still scrolling sideways) */
  @media (max-width: 1340px) {.tn-bar {flex-wrap:wrap; row-gap:0.55rem;} .tn-scroller {order:3; flex-basis:100%;}
    .tn-right {margin-left:auto;}}
  @media (max-width: 640px) {.tn-sb, .tn-th .lbl, .tn-bar .v5-user .rl {display:none;} .tn-bar {padding:0.5rem 0.6rem; gap:0.6rem;}
    .tn-item {min-height:40px;}}

  /* Owner credit — the person behind the dashboard (dashboard_pages.json › owner) */
  @property --own-spin {syntax:'<angle>'; initial-value:0deg; inherits:false;}
  .v5-user {--own-a:__own_a__; --own-b:__own_b__; --own-c:__own_c__;}
  .v5-user .av.owner-avatar {position:relative; isolation:isolate; box-shadow:0 0 0 2px __ring_gap__, 0 0 16px __glow__;}
  .v5-user .av.owner-avatar::before {content:''; position:absolute; inset:-4px; border-radius:50%; z-index:-1;
    background:conic-gradient(from var(--own-spin), var(--own-a), var(--own-b), var(--own-c), var(--own-a));
    animation:ownSpin 6s linear infinite;}
  .v5-user .nm.owner-name {font-weight:800; background:linear-gradient(90deg,var(--own-a),var(--own-b),var(--own-c),var(--own-b),var(--own-a));
    background-size:200% auto; -webkit-background-clip:text; background-clip:text; color:transparent !important;
    animation:ownShimmer 6s linear infinite;}
  .v5-user .owner-spark {display:inline-block; margin-left:0.3rem; font-size:0.9em; color:#f59e0b; -webkit-text-fill-color:#f59e0b;
    animation:ownTwinkle 2.4s ease-in-out infinite;}
  .v5-user .rl.owner-role {display:inline-block; margin-top:3px; padding:0.12rem 0.5rem; border-radius:999px; font-weight:700;
    color:var(--v5-mid) !important; border:1px solid transparent;
    background:linear-gradient(var(--v5-raised),var(--v5-raised)) padding-box, linear-gradient(90deg,var(--own-a),var(--own-b),var(--own-c)) border-box;}
  @keyframes ownSpin {to {--own-spin:360deg;}}
  @keyframes ownShimmer {to {background-position:200% center;}}
  @keyframes ownTwinkle {0%,100% {opacity:0.6; transform:scale(0.85) rotate(0deg);}
    50% {opacity:1; transform:scale(1.15) rotate(20deg); text-shadow:0 0 8px rgba(245,158,11,0.75);}}
  @media (prefers-reduced-motion: reduce) {.v5-user .av.owner-avatar::before, .v5-user .nm.owner-name, .v5-user .owner-spark {animation:none !important;}}
</style>"""
_OWN = {"light": dict(own_a="#4f46e5", own_b="#0e7490", own_c="#047857", glow="rgba(79,70,229,0.28)", ring_gap="#ffffff"),
        "dark": dict(own_a="#818cf8", own_b="#22d3ee", own_c="#34d399", glow="rgba(99,102,241,0.45)", ring_gap="#11131c")}[THEME]
for _k, _v in _OWN.items():
    _look_css = _look_css.replace("__" + _k + "__", _v)
st.markdown(_look_css, unsafe_allow_html=True)


# resolve the selected page
label, html_file, scripts, icon = next(it for it in ALL_ITEMS if it[0] == st.session_state.page)

def _run_js(html):
    """Run script-only HTML in an invisible frame (same origin, so it can reach window.parent).
    st.iframe has no height=0, so the frame is 1px and hides its own holder as soon as it loads."""
    st.iframe("<script>try{var c=window.frameElement.closest('[data-testid=\"stElementContainer\"],.element-container');"
              "if(c){c.style.display='none';}}catch(e){}</script>" + html, height=1)


# ── Welcome / loading card + Dark Reader lock (welcome_screen.js) ──
# An invisible frame: the script draws into the Streamlit page itself (same origin). It locks
# out the Dark Reader extension every run and shows the welcome card once per browser session.
try:
    with open(paths.asset("welcome_screen.js"), encoding="utf-8") as _fh:
        _welcome_js = _fh.read().replace("</script", "<\\/script")
    _dw_cfg = {"theme": THEME, "page": label, "owner": OWNER,
               "jumps": [l for l in ("Insights", "Monthly Report", "History") if any(it[0] == l for it in ALL_ITEMS)]}
    _run_js("<script>window.DW_CONFIG = " + _json.dumps(_dw_cfg).replace("</", "<\\/") + ";</script>"
            "<script>" + _welcome_js + "</script>")
except OSError:
    pass

# ── Top bar: brand · pill tabs (scroll left ↔ right) · theme · contact · owner ──
# Every page from dashboard_pages.json as a pill; each is a ?page= link (the theme rides along),
# so a reload / shared link opens the same page. top_nav.js adds wheel / drag / arrow scrolling
# and keeps the current tab in view.
from html import escape as _esc
_pmeta = {p["label"]: p for p in MANIFEST["pages"]}
_nav_idx = {it[0]: _i for _i, it in enumerate(ALL_ITEMS)}   # tab → its hidden nav button (below)
_tabs = []
for _i, (_sec, _items) in enumerate(NAV):
    if _i:
        _tabs.append("<span class='tn-sep' aria-hidden='true'></span>")
    for _lbl, _f, _s, _ic in _items:
        _pm, _on = _pmeta.get(_lbl, {}), _lbl == label
        # >>> it-export: drop
        if _lbl in LOCKED:
            _ic = "lock"
        # <<< it-export
        _tabs.append(f"<a class='tn-item{' on' if _on else ''}' href='?page={quote(_lbl)}&amp;theme={THEME}' target='_self'"
                     f" data-nav='{_nav_idx[_lbl]}' data-page='{_esc(_lbl, quote=True)}'"
                     f"{' aria-current=\"page\"' if _on else ''} title='{_esc(_pm.get('purpose', ''), quote=True)}'>"
                     f"<span class='tn-ic' aria-hidden='true'>{_ic}</span>{_esc(_pm.get('short') or _lbl)}</a>")
_themes = "".join(
    f"<a class='tn-th{' on' if THEME == _m else ''}' href='?page={quote(label)}&amp;theme={_m}' target='_self' "
    f"aria-label='{_l} theme'><span class='tn-ic' aria-hidden='true'>{_ic}</span><span class='lbl'>{_l}</span></a>"
    for _m, _l, _ic in (("light", "Light", "light_mode"), ("dark", "Dark", "dark_mode")))
# The owner card (top right) only when dashboard_pages.json names an owner; the IT copy has none.
_owner_html = "" if not OWNER.get("name") else ("<div class='v5-user' title='Built and maintained by " + _esc(OWNER.get("name", ""), quote=True) + ", "
               + _esc(OWNER.get("title", ""), quote=True) + "'>"
               "<div class='av owner-avatar'>" + _esc(OWNER.get("initials", "JO")) + "</div><div>"
               "<div class='nm owner-name'>" + _esc(OWNER.get("name", "")) + "<span class='owner-spark' aria-hidden='true'>✦</span></div>"
               "<div class='rl owner-role'>" + _esc(OWNER.get("title", "")) + "</div></div></div>")
_mail = (f"<a class='tn-icon' href='mailto:{_esc(OWNER.get('email', ''), quote=True)}' title='Contact &amp; help' "
         "aria-label='Contact the dashboard owner by email'><span class='tn-ic' aria-hidden='true'>mail</span></a>"
         if OWNER.get("email") else "")
st.markdown(
    "<div class='tn-bar'>"
    "<div class='tn-brand'><div class='tn-mark'>DA</div><div><div class='tn-nm'>Denri Africa</div>"
    "<div class='tn-sb'>" + _esc(VIEW.get("subtitle", "Marketing Analytics")) + "</div></div></div>"
    "<div class='tn-scroller'><div class='tn-frame tn-glow'><nav class='tn-track' aria-label='Dashboards'>" + "".join(_tabs) + "</nav></div></div>"
    "<div class='tn-right'><div class='tn-theme' role='group' aria-label='Colour theme'>" + _themes + "</div>"
    + _mail + _owner_html + "</div></div>",
    unsafe_allow_html=True)
# ── Menu clicks swap the page in place — no browser reload ──
# A tab is still a real ?page= link (new tab / copy link / shared link work), but a plain click is caught
# below and presses that page's hidden button instead: Streamlit reruns over the open connection, so the
# app never goes blank. While the server builds the next page the current one stays up, gently dimmed;
# when its frame is swapped the area hides, and it fades + rises in once the new page has drawn
# (EMBED_FIX calls __dashReveal; pages with no frame call it via _reveal_page()).
def _go_page(lbl):
    st.session_state.page = lbl
    st.query_params["page"] = lbl          # keeps the address bar / reload / sharing in step


for _lbl, _i in _nav_idx.items():
    st.button(_lbl, key=f"pgnav_{_i}", on_click=_go_page, args=(_lbl,))

st.markdown("""<style>
  [data-testid="stElementContainer"]:has(> [class*="st-key-pgnav_"]), [class*="st-key-pgnav_"] {display:none !important;}
  /* Streamlit's own grey-out of the old page during a rerun — the dim below replaces it */
  [data-stale="true"], .stale-element {opacity:1 !important; transition:none !important;}
  /* Page area (everything under the top bar): fades + rises in when revealed … */
  [data-testid="stMain"] :is([data-testid="stElementContainer"], [data-testid="stHorizontalBlock"]):not(:has(.tn-bar)) {
    transition:opacity .32s cubic-bezier(.16,1,.3,1), transform .32s cubic-bezier(.16,1,.3,1);}
  /* … dims while the next page is being built … */
  html.dash-leaving [data-testid="stMain"] :is([data-testid="stElementContainer"], [data-testid="stHorizontalBlock"]):not(:has(.tn-bar)) {
    opacity:.55; pointer-events:none; transition:opacity .4s ease;}
  /* … and is hidden while the new page draws in its frame */
  html.dash-swapping [data-testid="stMain"] :is([data-testid="stElementContainer"], [data-testid="stHorizontalBlock"]):not(:has(.tn-bar)) {
    opacity:0; transform:translateY(10px); pointer-events:none; transition:opacity .12s ease;}
  @media (prefers-reduced-motion: reduce) {
    [data-testid="stMain"] :is([data-testid="stElementContainer"], [data-testid="stHorizontalBlock"]) {transition:none !important; transform:none !important;}}
</style>""", unsafe_allow_html=True)

_run_js("""<script>(function(){var P=window.parent,D;try{D=P.document;}catch(e){return;}
  if(P.__dashNav)return; P.__dashNav=1;                    // once per browser tab; the listener outlives reruns
  var R=D.documentElement,t=null;
  // Saved views of each menu (docs/README.md › Menu clicks show the last view at once)
  P.__dashSnaps=P.__dashSnaps||{};var db=null;
  try{var rq=P.indexedDB.open('denri-dash',2);          // v2: views keyed by page name (v1 keys were tab positions)
    rq.onupgradeneeded=function(){var d=rq.result;try{d.deleteObjectStore('snaps');}catch(e){}d.createObjectStore('snaps');};
    rq.onsuccess=function(){db=rq.result;try{var cur=db.transaction('snaps').objectStore('snaps').openCursor();
      cur.onsuccess=function(e){var c=e.target.result;if(c){if(!P.__dashSnaps[c.key])P.__dashSnaps[c.key]=c.value;c.continue();}};}catch(e){}};
  }catch(e){}
  P.__dashSnapSave=function(k,h){P.__dashSnaps[k]=h;try{if(db)db.transaction('snaps','readwrite').objectStore('snaps').put(h,k);}catch(e){}};
  function hideSnap(){var o=D.getElementById('dash-snap');if(!o)return;o.style.opacity='0';setTimeout(function(){o.remove();},260);}
  function showSnap(k,frameRect,name){var h=P.__dashSnaps[k];
    var old=D.getElementById('dash-snap');if(old)old.remove();
    var bar=D.querySelector('.tn-bar'),top=bar?bar.getBoundingClientRect().bottom:0;
    var r=frameRect||{left:0,width:P.innerWidth,top:top};
    var o=D.createElement('div');o.id='dash-snap';
    o.style.cssText='position:fixed;z-index:999990;bottom:0;transition:opacity .25s ease;opacity:1;overflow:hidden;background:var(--v5-bg,#0b0d14);'
      +'left:'+r.left+'px;width:'+r.width+'px;top:'+top+'px;';   // from the menu bar down: no strip of the old menu shows
    // The saved view scrolls (wheel / touch) while the live page builds; links and buttons in it do nothing
    // (sandbox: no scripts, no navigation). No saved view: a plain cover, so the old menu never shows under the new tab.
    if(h){var f=D.createElement('iframe');f.setAttribute('sandbox','allow-same-origin');f.tabIndex=-1;
      f.setAttribute('srcdoc',h.replace('</head>','<style>html,body{overflow:auto!important;height:auto!important;min-height:100%}'
        +'a,button,select,input,summary,[onclick]{pointer-events:none!important}</style></head>'));
      f.style.cssText='width:100%;height:100%;border:0;display:block;';o.appendChild(f);}
    var b=D.createElement('div');b.textContent=h?'Last view, updating\u2026':'Loading '+(name||'page')+'\u2026';
    b.style.cssText='position:absolute;top:8px;right:12px;font:600 12px Segoe UI,system-ui,sans-serif;color:#fff;background:rgba(79,70,229,.92);'
      +'padding:4px 10px;border-radius:999px;box-shadow:0 2px 8px rgba(0,0,0,.25);';
    if(!h){b.style.top='40%';b.style.right='auto';b.style.left='50%';b.style.transform='translateX(-50%)';}
    o.appendChild(b);D.body.appendChild(o);return !!h;}
  P.__dashReveal=function(){clearTimeout(t);R.classList.remove('dash-leaving','dash-swapping');hideSnap();};
  // A dashboard frame gets new content (same iframe, new srcdoc — or a fresh iframe): hide the area until
  // the new page has drawn. Dashboard frames are the ones carrying EMBED_FIX (id st-embed-fix).
  function isPage(n){return n&&n.tagName==='IFRAME'&&(n.getAttribute('srcdoc')||'').indexOf('st-embed-fix')>=0;}
  new MutationObserver(function(ms){
    if(!R.classList.contains('dash-leaving'))return;
    for(var i=0;i<ms.length;i++){var m=ms[i];
      if(m.type==='attributes'?isPage(m.target):[].some.call(m.addedNodes,function(n){
          return isPage(n)||(n.querySelectorAll&&[].some.call(n.querySelectorAll('iframe'),isPage));})){
        R.classList.add('dash-swapping');return;}}
  }).observe(D.body,{subtree:true,childList:true,attributes:true,attributeFilter:['srcdoc']});
  D.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('a.tn-item[data-nav]');
    if(!a||e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;   // new-tab clicks: normal link
    var b=D.querySelector('.st-key-pgnav_'+a.getAttribute('data-nav')+' button');
    if(!b)return;                                          // no button (yet): fall back to the normal link
    e.preventDefault();
    if(a.classList.contains('on'))return;
    D.querySelectorAll('a.tn-item.on').forEach(function(x){x.classList.remove('on');x.removeAttribute('aria-current');});
    a.classList.add('on');a.setAttribute('aria-current','page');
    // save the page being left, then show the chosen menu's saved view at once (if there is one)
    var cf=D.querySelector('iframe[data-dash-page]'),key=null,rect=null;
    try{if(cf){var cw=cf.contentWindow;cw.__dashSnapSave&&cw.__dashSnapSave();key=cw.__dashKey||null;
      var rr=cf.getBoundingClientRect();rect={left:rr.left,width:rr.width,top:rr.top};}}catch(err){}
    var theme=key?String(key).split('|').pop():(new URL(P.location.href).searchParams.get('theme')||'');
    var nm=a.getAttribute('data-page')||'',lb=a.cloneNode(true),ic=lb.querySelector('.tn-ic');if(ic)ic.remove();
    showSnap(nm+'|'+theme,rect,(lb.textContent||'').trim()||nm);
    R.classList.remove('dash-swapping');R.classList.add('dash-leaving');
    [D.scrollingElement,D.querySelector('[data-testid="stMain"]'),D.querySelector('[data-testid="stAppViewContainer"]')]
      .forEach(function(el){if(el&&el.scrollTop>0)el.scrollTo({top:0,behavior:'smooth'});});
    clearTimeout(t);t=setTimeout(P.__dashReveal,30000);    // never leave the page hidden (30 s: slow pages keep the cover, not the old menu)
    b.click();
  });})();</script>""")


def _reveal_page():
    """Fade the page area back in on a page that has no dashboard frame (a gate or a page not built yet)."""
    _run_js("<script>/* " + _esc(label) + " */try{window.parent.__dashReveal&&window.parent.__dashReveal();}catch(e){}</script>")


# Sideways scrolling for the tab track: load top_nav.js into the Streamlit page (once) and attach it.
try:
    with open(paths.asset("top_nav.js"), encoding="utf-8") as _fh:
        _topnav_js = _fh.read()
    _run_js(
        "<script>(function(){var P=window.parent,D;try{D=P.document;}catch(e){return;}"
        "if(!P.TopNav){var s=D.createElement('script');s.textContent=" + _json.dumps(_topnav_js).replace("</", "<\\/") +
        ";D.head.appendChild(s);}"
        "if(P.TopNav&&P.TopNav.injectCss){P.TopNav.injectCss(D);}"
        "var n=0;(function go(){var t=D.querySelector('.tn-track');"
        "if(t&&P.TopNav){P.TopNav.attach(t);}else if(n++<100){setTimeout(go,100);}})();})();</script>")
except OSError:
    pass

html_path = paths.html(html_file)

# >>> it-export: drop (password gate)
# Just unlocked: save the token in this browser so later visits open without asking.
_pw_save = st.session_state.pop("pw_save", None)
if _pw_save:
    _run_js("<script>try{window.parent.localStorage.setItem(" + _json.dumps(_pw_key(_pw_save[0])) + ","
            + _json.dumps(_json.dumps({"tok": _pw_save[1], "exp": int(time.time() + 30 * 86400) * 1000}))
            + ");}catch(e){}</script>")

# ── Password gate for locked pages — nothing of the page is built or shown until it's unlocked ──
if label in LOCKED:
    _pw_need = PAGE_PASSWORD.get(label, "")
    _k = _json.dumps(_pw_key(label))
    if _pw_need and not PW_TOKEN_TRIED:
        # A token saved on this browser? Hand it back once (the server checks it), else show the form.
        _run_js("<script>try{var P=window.parent,v=JSON.parse(P.localStorage.getItem(" + _k + ")||'null');"
                "if(v&&v.tok&&v.exp>Date.now()){var u=new URL(P.location.href);"
                "u.searchParams.set('page'," + _json.dumps(label) + ");u.searchParams.set('unlock',v.tok);"
                "P.location.replace(u.toString());}}catch(e){}</script>")
    elif PW_TOKEN_TRIED:
        # The saved token no longer matches (password changed) — forget it.
        _run_js("<script>try{window.parent.localStorage.removeItem(" + _k + ");}catch(e){}</script>")
    st.markdown("<div class='v5-title'><h1>" + _esc(label) + "</h1>"
                "<div class='pp'>" + _esc(PURPOSE.get(label, "")) + "</div></div>", unsafe_allow_html=True)
    _, _gate, _ = st.columns([1, 1.2, 1])
    with _gate:
        if not _pw_need:
            st.warning("This page is locked and has no password set up yet. Add "
                       f"`{_pmeta[label]['password_secret']}` in the app's Secrets.", icon=":material/lock:")
        else:
            with st.form("pw_gate_" + _pw_key(label), border=True):
                st.markdown(f"**:material/lock: {_esc(label)} is password protected**")
                _pw_try = st.text_input("Password", type="password", placeholder="Enter the password for this page")
                _pw_ok = st.form_submit_button("Unlock", type="primary", icon=":material/lock_open:",
                                               use_container_width=True)
            if _pw_ok:
                if _pw_try.strip() == _pw_need:
                    _unlocked[label] = _pw_token(label, _pw_need)
                    st.session_state.pw_save = (label, _unlocked[label])
                    st.rerun()
                else:
                    st.error("Wrong password.", icon=":material/error:")
    _reveal_page()
    st.stop()
# <<< it-export


# Per-generator subprocess budget. Odoo-heavy pages (e.g. timed_offers with many bags across
# all Kenya) can take a few minutes on a slow DB, so give them room rather than failing at 240s.
SCRIPT_TIMEOUT = 600


def run_scripts(script_list, force_fresh=False, on_step=None):
    # force_fresh (a manual Refresh) bypasses the Odoo TTL disk-cache and repopulates it;
    # auto-refresh / page-load leaves it unset so cached lookups are reused within their TTL.
    # on_step(i) is called before script i starts (the progress bar's "step i+1 of n").
    env = {**os.environ, "DENRI_LAUNCHER": "1", "PYTHONIOENCODING": "utf-8"}
    if force_fresh:
        env["DENRI_FORCE_FRESH"] = "1"
    logs = []
    for i, s in enumerate(script_list):
        if on_step:
            on_step(i)
        try:
            r = subprocess.run([sys.executable, paths.generator(s)], cwd=BASE, env=env,
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=SCRIPT_TIMEOUT)
            logs.append((s, r.returncode, (r.stderr or r.stdout or "").strip()[-600:]))
            _log_build(s, r.returncode, (r.stdout or "") + "\n" + (r.stderr or ""))
        except subprocess.TimeoutExpired:
            logs.append((s, -1, f"timed out after {SCRIPT_TIMEOUT}s"))
            _log_build(s, -1, f"timed out after {SCRIPT_TIMEOUT}s")
        except Exception as e:                                    # noqa: BLE001
            logs.append((s, -1, str(e)))
            _log_build(s, -1, str(e))
    return logs


# Every rebuild's warnings, so an empty slide or page can be traced to the query that failed
# (a printed WARNING was lost before). Kept to ~1 MB: the older half moves to build.log.1.
BUILD_LOG = os.path.join(BASE, "build.log")
_LOG_WORDS = re.compile(r"WARNING|NOTE:|ERROR|Traceback|failed|unavailable|skipped|timed out", re.I)


def _log_build(script, code, out):
    """Append one generator run's warning lines (or, when it failed, the end of its output) to build.log."""
    lines = [ln.rstrip() for ln in out.splitlines() if _LOG_WORDS.search(ln)]
    if code != 0:
        lines = out.strip().splitlines()[-40:]
    if not lines:
        return
    try:
        if os.path.exists(BUILD_LOG) and os.path.getsize(BUILD_LOG) > 1_000_000:
            os.replace(BUILD_LOG, BUILD_LOG + ".1")
        with open(BUILD_LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {script} exit {code}\n"
                    + "".join(f"    {ln}\n" for ln in lines))
    except OSError:
        pass


# ── Background rebuilds: auto-refresh, the Refresh button and custom ranges ──
# Every rebuild runs in a background thread, so the last-built page stays on screen; a
# watcher above it shows a progress bar and reruns the app when the rebuild ends, which
# swaps the new page in. One job per page across all sessions. The hourly auto-refresh
# uses the generated HTML's mtime as the shared freshness clock and tries at most once per
# interval (so a failed build doesn't loop); a JS timer in the header reloads an idle tab
# so the check keeps firing even with no clicks. Spec: docs/README.md › Refreshing.
AUTO_REFRESH_MIN = 60
_AUTO_SECS = AUTO_REFRESH_MIN * 60
# DASH_NO_AUTOREFRESH=1 (testing / previews): never rebuild pages from Odoo on a page view and
# never reload idle tabs. The manual "Refresh this page" button still works.
NO_AUTOREFRESH = os.environ.get("DASH_NO_AUTOREFRESH") == "1"
# How long each page's last good rebuild took ("<label>|<kind>" → seconds) — the progress estimate.
REBUILD_TIMES = os.path.join(BASE, ".rebuild_times.json")


def _page_age_secs(path):
    try:
        return time.time() - os.path.getmtime(path)
    except OSError:
        return float("inf")


def _rebuild_secs(lbl, kind):
    """Seconds the last good `kind` rebuild of `lbl` took (any kind as a fallback), else None."""
    try:
        with open(REBUILD_TIMES, encoding="utf-8") as fh:
            times = _json.load(fh)
    except (OSError, ValueError):
        return None
    return times.get(f"{lbl}|{kind}") or next((v for k, v in times.items() if k.startswith(lbl + "|")), None)


def _save_rebuild_secs(lbl, kind, secs):
    try:
        with open(REBUILD_TIMES, encoding="utf-8") as fh:
            times = _json.load(fh)
    except (OSError, ValueError):
        times = {}
    times[f"{lbl}|{kind}"] = round(secs, 1)
    try:
        paths.write_json(REBUILD_TIMES, times, indent=1)
    except OSError:
        pass


@st.cache_resource
def _bg_jobs():
    """Background rebuilds shared by every session: label → job (see _bg_rebuild)."""
    return {"lock": threading.Lock(), "jobs": {}, "run": threading.Lock()}


def _bg_rebuild(lbl, script_list, kind="auto", title=""):
    """Rebuild `lbl` in the background. kind: "auto" (skipped if a rebuild was tried this
    interval), "manual" (Refresh — bypasses the Odoo cache) or "range" (custom period Apply /
    Clear). While one is running, a manual / range request is queued to run straight after it."""
    if _month_end_running(_prev_month_key()):
        return                                   # month-end owns the pages until it finishes (banner says so)
    reg = _bg_jobs()
    with reg["lock"]:
        job = reg["jobs"].get(lbl)
        if job and job["ended"] is None:
            if kind != "auto":
                job["next"] = (script_list, kind, title)
            return
        if kind == "auto" and job and time.time() - job["started"] < _AUTO_SECS:
            return
        job = {"id": time.time_ns(), "started": time.time(), "ended": None, "logs": [],
               "kind": kind, "title": title, "next": (script_list, kind, title),
               "pass_started": time.time(), "steps": len(script_list), "step": 0,
               "expected": _rebuild_secs(lbl, kind)}
        reg["jobs"][lbl] = job

    def work():
        try:
            while True:
                with reg["lock"]:
                    nxt, job["next"] = job["next"], None
                    if not nxt:
                        job["ended"] = time.time()
                        return
                sl, k, t = nxt
                job.update(kind=k, title=t, steps=len(sl), step=0, pass_started=time.time(),
                           expected=_rebuild_secs(lbl, k))
                # One rebuild runs at a time across all pages: pages share generators (self_made_combos.py is
                # in three pages' lists) and each generator rewrites its own page, so two at once could blank it.
                job["waiting"] = True
                with reg.setdefault("run", threading.Lock()):
                    reg["holder"] = lbl                  # the page others' "Waiting for …" banner names
                    job.update(pass_started=time.time(), waiting=False)
                    try:
                        job["logs"] = run_scripts(sl, force_fresh=(k == "manual"),
                                                  on_step=lambda i: job.update(step=i))
                    finally:
                        reg["holder"] = None
                if all(rc == 0 for _, rc, _ in job["logs"]):
                    _save_rebuild_secs(lbl, k, time.time() - job["pass_started"])
        finally:
            if job["ended"] is None:
                job["ended"] = time.time()

    threading.Thread(target=work, name=f"rebuild:{lbl}", daemon=True).start()


# ── Month-end catch-up: archive last month to Supabase (History) automatically ──
# month_end.py freezes a finished month (numbers + report comments) into Supabase. It used to
# rely on being run by hand, so a month could be missed. Now the first page view of a new month
# checks Supabase and, if last month isn't there, starts month_end.py in the background, pinned
# to last month. A lock file stops other viewers / reruns starting it twice. Spec: notes/MONTH_END.md.
MONTH_END_LOCK = os.path.join(BASE, ".month_end.lock")
MONTH_END_LOG = os.path.join(BASE, "month_end.log")


def _prev_month_key():
    last = datetime.date.today().replace(day=1) - datetime.timedelta(days=1)
    return f"{last.year}-{last.month:02d}"


@st.cache_data(ttl=1800, show_spinner=False)
def _month_archived(key):
    """True when `key` is in Supabase (falls back to monthly_report_history.json). If neither
    can be read, say True — never start a heavy archive run blind."""
    url = os.environ.get("SUPABASE_DB_URL")
    if url:
        try:
            import psycopg2
            conn = psycopg2.connect(url, connect_timeout=10)
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1 FROM denri_mkt_monthly WHERE month_key = %s", (key,))
                    return cur.fetchone() is not None
            finally:
                conn.close()
        except Exception:                                        # noqa: BLE001
            pass
    try:
        with open(paths.data("monthly_report_history.json"), encoding="utf-8") as _fh:
            return key in _json.load(_fh)
    except (OSError, ValueError):
        return True


def _month_end_running(key):
    """A month_end run for `key` started in the last 3 hours (the lock holds 'key|epoch')."""
    try:
        with open(MONTH_END_LOCK, encoding="utf-8") as _fh:
            k, t = _fh.read().strip().split("|")
        return k == key and time.time() - float(t) < 3 * 3600
    except (OSError, ValueError):
        return False


def _claim_month_end(key):
    """Take the month-end lock for `key`. Only one caller wins, also when both dashboards (:8501 and
    :8502) start at the same moment: the file is created with "x" (fails if it exists). A lock for
    another month, or one older than 3 hours, is stale and is taken over."""
    stamp = f"{key}|{time.time()}"
    try:
        with open(MONTH_END_LOCK, "x", encoding="utf-8") as _fh:
            _fh.write(stamp)
        return True
    except FileExistsError:
        if _month_end_running(key):
            return False
        paths.write_atomic(MONTH_END_LOCK, stamp)
        return True
    except OSError:
        return False


# The month-end archive needs scripts/month_end.py (it rebuilds every page); a copy without it skips this.
if not NO_AUTOREFRESH and os.path.exists(paths.script("month_end.py")):
    _pm = _prev_month_key()
    if _month_end_running(_pm):
        st.info(f"Archiving {datetime.datetime.strptime(_pm, '%Y-%m'):%B %Y} to History in the background — "
                "the pages refresh themselves when it finishes.", icon=":material/inventory:")
    elif not _month_archived(_pm) and _claim_month_end(_pm):
        _env = {**os.environ, "DENRI_REPORT_MONTH": _pm, "DENRI_MONTH_END_AUTO": "1",
                "DENRI_LAUNCHER": "1", "PYTHONIOENCODING": "utf-8"}
        with open(MONTH_END_LOG, "a", encoding="utf-8") as _log:
            subprocess.Popen([sys.executable, paths.script("month_end.py")], cwd=BASE, env=_env,
                             stdout=_log, stderr=subprocess.STDOUT)
        _month_archived.clear()                                  # re-check once it has had time to finish
        st.info(f"{datetime.datetime.strptime(_pm, '%Y-%m'):%B %Y} wasn't in History yet — archiving it "
                "to Supabase now, in the background.", icon=":material/inventory:")


# ── Title row: page title + purpose (left) · live clock pill · Refresh (right) ──
# The clock is a tiny component (it needs JS to tick); it also reloads an idle tab every
# AUTO_REFRESH_MIN minutes so the auto-refresh check keeps firing with no clicks.
CLOCK_HTML = """
<div class="pill" title="Live clock with the week of the year (Sunday to Saturday weeks), and when this page's data was last rebuilt from Odoo"><span class="dot"></span><span id="clk"></span><span class="sep"></span><span class="upd">__AGO__</span></div>
<style>
  body{margin:0;background:transparent;font-family:'Inter','Segoe UI',system-ui,sans-serif;
       display:flex;justify-content:flex-end;align-items:center;height:100vh}
  .pill{position:relative;display:inline-flex;align-items:center;gap:0.45rem;padding:0.5rem 0.85rem;border-radius:999px;
        background:__RAISED__;border:1px solid __BORDER__;white-space:nowrap}
  /* the date pill's travelling purple → pink light (same as the KPI tiles and the nav bar) */
  @property --g{syntax:'<angle>';initial-value:0deg;inherits:false}
  .pill::after{content:'';position:absolute;inset:-1px;border-radius:inherit;padding:1.5px;pointer-events:none;
    background:conic-gradient(from var(--g),transparent 0deg 30deg,#a855f7 60deg,#ec4899 80deg,transparent 100deg 210deg,#a855f7 240deg,#ec4899 260deg,transparent 280deg);
    -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;
    mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);mask-composite:exclude;animation:gspin 5s linear infinite}
  @keyframes gspin{to{--g:360deg}}
  .dot{width:8px;height:8px;border-radius:50%;background:#10b981;display:inline-block;animation:pulse 1.8s ease-out infinite}
  #clk{font-size:0.74rem;color:__MID__;font-weight:600;font-variant-numeric:tabular-nums}
  .sep{width:1px;height:14px;background:__BORDER__}
  .upd{font-size:0.7rem;color:__LO__;font-weight:500}
  @media (max-width:330px){.sep,.upd{display:none}}
  @keyframes pulse{0%{box-shadow:0 0 0 0 rgba(16,185,129,0.5)}70%{box-shadow:0 0 0 7px rgba(16,185,129,0)}100%{box-shadow:0 0 0 0 rgba(16,185,129,0)}}
  @media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>
<script>
  function tick(){
    var n=new Date();
    var d=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
    var m=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    var p=function(x){return String(x).padStart(2,'0')};
    var w=weekOf(n);
    document.getElementById('clk').textContent =
      d[n.getDay()]+' '+n.getDate()+' '+m[n.getMonth()]+', Week '+w[0]+' of '+w[1]+', '+
      p(n.getHours())+':'+p(n.getMinutes())+':'+p(n.getSeconds());
  }
  // Sunday to Saturday weeks (the dashboard's weeks): week 1 holds 1 January (docs/README.md \u203a Title row clock).
  function week1(y){ var j=new Date(y,0,1); return new Date(y,0,1-j.getDay()); }
  function weekOf(n){
    var t=new Date(n.getFullYear(),n.getMonth(),n.getDate()), y=t.getFullYear();
    if (t>=week1(y+1)) y++;                       // late-December days in next year's week 1
    var day=864e5, s=week1(y), e=week1(y+1);
    return [Math.floor(Math.round((t-s)/day)/7)+1, Math.round((e-s)/day/7)];
  }
  tick(); setInterval(tick,1000);
  setTimeout(function(){ try{ (window.top||window.parent||window).location.reload(); }catch(e){ location.reload(); } }, __RELOAD_MS__);
</script>
"""
CLOCK_HTML = (CLOCK_HTML.replace("__RAISED__", _V5["raised"]).replace("__BORDER__", _V5["border"])
              .replace("__MID__", _V5["mid"]).replace("__LO__", _V5["lo"])
              .replace("__RELOAD_MS__", str(_AUTO_SECS * 1000)))
if NO_AUTOREFRESH:   # no idle-tab reload either
    CLOCK_HTML = re.sub(r"\n  setTimeout\(function\(\)\{ try\{ \(window\.top.*?\n", "\n", CLOCK_HTML)

# Pages with an Excel export button: Reject Sale (bags · units · sale price) and
# Self-made vs Running Combos (the Deal of the Week table), DoW: Region vs Shop. Page label -> (data file stem, download name).
_EXPORTS = {"Reject Sale": ("reject_sales_export", "reject_sales"),
            "Self-made vs Running Combos": ("deals_of_week_export", "deals_of_the_week"),
            "Deal of the Week": ("deals_of_week_export", "deals_of_the_week"),
            "DoW: Region vs Shop": ("dow_region_vs_shop_export", "dow_region_vs_shop")}
_ex_stem, _ex_name = _EXPORTS.get(label, ("", ""))
_rj_export = paths.data(_ex_stem + ".xlsx") if _ex_stem else ""
_rj_export_csv = paths.data(_ex_stem + ".csv") if _ex_stem else ""
_show_export = bool(_ex_stem) and (os.path.exists(_rj_export) or os.path.exists(_rj_export_csv))
# How long ago this page's data was rebuilt — shown inside the clock chip (no separate caption line).
if os.path.exists(html_path):
    _age_min = int(_page_age_secs(html_path) // 60)
    _ago = "just now" if _age_min < 1 else (f"{_age_min} min ago" if _age_min < 60
            else f"{_age_min // 60}h {_age_min % 60}m ago")
    _fresh = f"Updated {_ago}, auto {AUTO_REFRESH_MIN} min"
else:
    _fresh = "Not built yet"
CLOCK_HTML = CLOCK_HTML.replace("__AGO__", _fresh)
_title_html = ("<div class='v5-title'><h1>" + label + "</h1>"
               "<div class='pp'>" + PURPOSE.get(label, "") + "</div></div>")
if _show_export:
    _tt, _ck, _ex, _rc = st.columns([0.5, 0.24, 0.13, 0.13], vertical_alignment="center")
    with _ex:
        if os.path.exists(_rj_export):
            with open(_rj_export, "rb") as _fh:
                st.download_button("Excel", _fh.read(), file_name=_ex_name + ".xlsx", icon=":material/download:",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                   use_container_width=True, key="rj_export_btn")
        else:
            with open(_rj_export_csv, "rb") as _fh:
                st.download_button("CSV", _fh.read(), file_name=_ex_name + ".csv", icon=":material/download:",
                                   mime="text/csv", use_container_width=True, key="rj_export_btn")
else:
    _tt, _ck, _rc = st.columns([0.55, 0.34, 0.11], vertical_alignment="center")
with _tt:
    st.markdown(_title_html, unsafe_allow_html=True)
with _ck:
    st.iframe(CLOCK_HTML, height=44)
with _rc:
    _run_job = _bg_jobs()["jobs"].get(label)
    # Disabled only while a manual Refresh is running or already queued. During an auto rebuild a
    # click still queues a fresh (Odoo-cache-bypassing) pass straight after it (see _bg_rebuild).
    _busy = bool(_run_job and _run_job["ended"] is None and (
        _run_job.get("kind") == "manual" or (_run_job.get("next") or (None, None))[1] == "manual"))
    _do_refresh = st.button("Refreshing…" if _busy else "Refresh",
                            icon=":material/progress_activity:" if _busy else ":material/refresh:",
                            use_container_width=True, type="primary", key="refresh_btn", disabled=_busy)
if _do_refresh:
    if _month_end_running(_prev_month_key()):
        st.warning("Refresh is paused until the month-end archive finishes — the pages rebuild themselves after it.",
                   icon=":material/inventory:")
    else:
        _bg_rebuild(label, scripts, "manual")      # bypass the Odoo cache, pull fresh + repopulate
        st.rerun()                                 # redraw the button as "Refreshing…" straight away

# Persistent refresh feedback (shown after the rerun re-reads the regenerated page)
_rm = st.session_state.pop("refresh_msg", None)
if _rm:
    if _rm["fails"]:
        for s, out in _rm["fails"]:
            # Show the LAST line of the traceback — that's the actual exception,
            # e.g. "JSONDecodeError: ..." or "ValueError: Could not deserialize key".
            _lines = [ln for ln in (out or "").splitlines() if ln.strip()]
            _msg = _lines[-1] if _lines else "error"
            st.warning(f"⚠ {s}: {_msg[:300]}")
    elif _rm["unreachable"]:
        st.warning("⚠ Couldn’t reach Odoo / Google Sheets — showing the last data. "
                   "On the deployed app this means the DB secrets are missing or the "
                   "database is refusing the connection.")
    else:
        st.success(f"✓ {_rm.get('how', 'Refreshed')} at {_rm['when']}")

# ── Custom period (per page), picked in the page's own Period dropdown ──
# "Custom range…" in a Period dropdown (custom_range.js) reloads the app with ?page=<label>&crange=<key>:<from>:<to>
# (or <key>:clear). Here the dates go to that page's range file and the page is rebuilt from Odoo for them in the
# background; its dropdowns then show "Custom (dd Mon – dd Mon)". Specs: docs/README.md › Custom range.
CUSTOM_RANGE_KEYS = {
    "boo": ("boo_custom_range.json", ["bags_on_offer.py"]),
    "np":  ("np_custom_range.json", ["new_products.py"]),
    "py":  ("py_custom_range.json", ["posting_yields.py"]),
    # Weekly Report's Period dropdown (lib/report_period.py): crange=wr:<preset>:<from>:<to>, handled below
    "wr":  ("wr_period.json", ["weekly_report.py"]),
}
_qp_cr = st.query_params.get("crange")
if _qp_cr and str(_qp_cr).startswith("wr:"):
    del st.query_params["crange"]
    from lib import report_period as _rp
    _k, _a, _b = (str(_qp_cr).split(":") + ["", "", ""])[1:4]
    if _k in _rp.NAMES:
        try:
            _da = datetime.date.fromisoformat(_a) if _a else None
            _db = datetime.date.fromisoformat(_b) if _b else None
        except ValueError:
            _da = _db = None
        if _k != "custom" or (_da and _db):
            _rp.save(_k, _da, _db)
            _bg_rebuild(label, ["weekly_report.py"], "range", f"Building the report for {_rp.NAMES[_k]}"
                        + (f" ({_da:%d %b} – {_db:%d %b})" if _k == "custom" else ""))
    _qp_cr = None
if _qp_cr:
    del st.query_params["crange"]                       # one-shot: a reload must not rebuild again
    _parts = str(_qp_cr).split(":")
    _cfg = CUSTOM_RANGE_KEYS.get(_parts[0])
    _cr_ok = None
    if _cfg and len(_parts) == 3:
        try:
            _a, _b = sorted((datetime.date.fromisoformat(_parts[1]), datetime.date.fromisoformat(_parts[2])))
            _cr_ok = (_a, min(_b, datetime.date.today()))
        except ValueError:
            _cr_ok = None
    if _cfg and _cr_ok:
        paths.write_json(paths.data(_cfg[0]), {"from": _cr_ok[0].isoformat(), "to": _cr_ok[1].isoformat()})
        _bg_rebuild(label, _cfg[1], "range", f"Building {_cr_ok[0]:%d %b} – {_cr_ok[1]:%d %b}")
    elif _cfg and _parts[1:] == ["clear"]:
        try:
            os.remove(paths.data(_cfg[0]))
        except OSError:
            pass
        _bg_rebuild(label, _cfg[1], "range", "Going back to the default period")

# Hourly auto-refresh: a stale page starts a background rebuild (no-op if one is running).
if not NO_AUTOREFRESH and os.path.exists(html_path) and _page_age_secs(html_path) >= _AUTO_SECS:
    # The range file is shared by every viewer, so a custom period only lasts until this hourly rebuild.
    for _rf, _rs in CUSTOM_RANGE_KEYS.values():
        if set(_rs) & set(scripts) and not _month_end_running(_prev_month_key()):
            try:
                os.remove(paths.data(_rf))
            except OSError:
                pass
    _bg_rebuild(label, scripts)


def _fmt_secs(s):
    s = int(max(s, 0))
    return f"{s}s" if s < 60 else f"{s // 60}m {s % 60:02d}s"


def _bg_done_msg(job):
    """The refresh_msg for a finished background rebuild (None: the job vanished)."""
    logs = job["logs"] if job else []
    return {
        "when": datetime.datetime.fromtimestamp((job or {}).get("ended") or time.time()).strftime("%H:%M:%S"),
        "fails": [(s, out) for s, rc, out in logs if rc != 0],
        "unreachable": any(("not reachable" in (out or "").lower())
                           or ("unreachable" in (out or "").lower())
                           for _, _, out in logs),
        "how": {"auto": "Auto-refreshed", "range": "Custom period built"}.get((job or {}).get("kind"), "Refreshed"),
    }


# Background rebuild in progress: a progress bar above the last build, and a rerun of the app
# the moment it ends so the frame below picks up the regenerated page (its cache token is the
# file's mtime). The % is elapsed ÷ how long this page's last good rebuild took.
@st.fragment(run_every=2)
def _bg_watch(lbl, job_id):
    job = _bg_jobs()["jobs"].get(lbl)
    if not job or job["id"] != job_id or job["ended"] is not None:
        st.session_state.pop("bg_watching", None)
        st.session_state.refresh_msg = _bg_done_msg(job)
        st.rerun(scope="app")
    if job.get("waiting"):                         # another page holds the one-rebuild-at-a-time lock
        other = _bg_jobs().get("holder") or "another page"
        queued = " Another rebuild of this page is queued." if job.get("next") else ""
        st.progress(0.0, text=f"⟳ Waiting for {other} to finish rebuilding — this page starts right after "
                              f"· showing the last build until it's ready.{queued}")
        return
    kind = job.get("kind", "auto")
    what = job.get("title") or {"manual": "Refreshing"}.get(kind, "Updating")
    el = time.time() - job.get("pass_started", job["started"])
    exp = job.get("expected")
    if exp:
        pct = min(el / exp, 0.97)
        how_far = (f"{pct:.0%} · about {_fmt_secs(exp - el)} left" if el < exp
                   else f"{pct:.0%} · almost done ({_fmt_secs(el)})")
    else:
        pct = el / (el + 45)                           # no estimate yet: creep towards full
        how_far = f"{_fmt_secs(el)} so far (first run, no time estimate yet)"
    steps = job.get("steps", 1)
    step = f" · step {job.get('step', 0) + 1} of {steps}" if steps > 1 else ""
    if job.get("next"):
        step += " · another rebuild queued"
    st.progress(pct, text=f"⟳ {what} — {how_far}{step} · showing the last build until it's ready")


_bg_job = _bg_jobs()["jobs"].get(label)
if _bg_job and _bg_job["ended"] is None:
    st.session_state.bg_watching = (label, _bg_job["id"])
    _bg_watch(label, _bg_job["id"])
elif st.session_state.get("bg_watching") == (label, _bg_job and _bg_job["id"]):
    # The rebuild this session was watching ended between watcher ticks — still say how it went.
    st.session_state.pop("bg_watching")
    st.session_state.refresh_msg = _bg_done_msg(_bg_job)
    st.rerun()

# ── Render the selected page ──
# Injected into each embedded page so it (a) doesn't force a full-viewport black
# body inside the iframe, and (b) auto-sizes the iframe to its real content height
# — which makes it fit correctly on both mobile and desktop with no dead space.
EMBED_FIX = """
<style id="st-embed-fix">
  /* Kill viewport-height rules inside the frame so the page is only as tall as its
     real content — otherwise min-height:100vh leaves empty scroll below the info. */
  html, body { min-height:0 !important; height:auto !important; overflow-y:visible !important;
               overflow-x:hidden !important; max-width:100% !important; }
  .wrap, .container, .app-body, main, [class*="-wrap"] { min-height:0 !important; }
  /* Smooth scrolling: the frame is stretched to the full page height, so the fixed "aura" layers
     (filter: blur 58–126px + mix-blend) and every frosted card / sidebar (backdrop-filter) become
     page-tall GPU layers re-composited on each scroll — long pages (Combos) stuttered. The gradients
     are already soft, so drop the blur / blend here; cards keep their see-through background. */
  .aura-layer-1, .aura-layer-2, .aura-layer-3 { filter:none !important; mix-blend-mode:normal !important;
               will-change:auto !important; transform:none !important; }
  .card, .panel, .kpi, .sec, .exec, .mini, .hsb { backdrop-filter:none !important; -webkit-backdrop-filter:none !important; }
  .psb-embedded .hsb { background-color:rgba(20,24,36,0.94) !important; }
  /* While the page is scrolling (script below): no hover — popovers don't open as rows pass
     under the mouse, and the wheel keeps scrolling the page instead of catching in a table box. */
  html.st-scrolling body { pointer-events:none !important; }
  /* Mobile: fit the content to the phone width (no side cut-off), trim big padding. */
  @media (max-width: 640px){
    body { padding-left:0.6rem !important; padding-right:0.6rem !important; }
    .wrap, .container { max-width:100% !important; }
  }
</style>
<script>
(function(){
  var last = 0, pend = null, shown = false;
  function fit(){
    try{
      var h = document.body ? document.body.scrollHeight
                            : document.documentElement.scrollHeight;
      if (window.frameElement && h && Math.abs(h - last) > 2){
        last = h;
        window.frameElement.setAttribute('data-dash-page', '');   // lets the holder grow (CSS below)
        window.frameElement.style.height = h + 'px';
        window.frameElement.style.minHeight = h + 'px';
      }
      // Sized and drawn: fade the page area back in after a menu click (streamlit_app.py › Menu clicks)
      if (!shown && h){
        shown = true;
        requestAnimationFrame(function(){ try{ parent.__dashReveal && parent.__dashReveal(); }catch(e){} });
      }
    }catch(e){}
  }
  // Debounce: coalesce bursts of events into one measure, so we never re-fit on every
  // single mutation (chart animations fire hundreds) — that thrashed layout and made
  // the big pages feel sluggish, especially on phones.
  function schedule(){ if(pend) return; pend = setTimeout(function(){ pend=null; fit(); }, 120); }
  window.addEventListener('load', fit);
  window.addEventListener('resize', schedule);
  document.addEventListener('change', schedule, true);   // period dropdowns change chart heights
  document.addEventListener('click',  schedule, true);   // toggles / sort buttons
  [150, 500, 1200, 2500].forEach(function(t){ setTimeout(fit, t); });
  // Observe inserted/removed content only — NOT attribute mutations, which fire
  // constantly while charts animate and were the main source of the jank.
  try { new MutationObserver(schedule)
        .observe(document.documentElement, {subtree:true, childList:true}); } catch(e){}
  // Scrolling flag: set on the wheel / parent scroll, cleared 200 ms after the last one.
  var sT = null, H = document.documentElement;
  function scrolling(){ if(!H.classList.contains('st-scrolling')) H.classList.add('st-scrolling');
    clearTimeout(sT); sT = setTimeout(function(){ H.classList.remove('st-scrolling'); }, 200); }
  window.addEventListener('wheel', scrolling, {passive:true});
  try { parent.document.addEventListener('scroll', scrolling, {capture:true, passive:true}); } catch(e){}
  // Saved view (docs/README.md › Menu clicks show the last view at once): the drawn page with every chart turned
  // into a picture and no scripts, shown at once the next time someone clicks this menu.
  window.__dashSnap = function(){
    try{
      var src = document.documentElement, cl = src.cloneNode(true);
      var oc = src.querySelectorAll('canvas'), cc = cl.querySelectorAll('canvas');
      for (var i = 0; i < oc.length && i < cc.length; i++){
        var c = oc[i], im = document.createElement('img');
        try { im.src = c.toDataURL('image/webp', 0.82); } catch(e) { continue; }
        im.style.width = c.clientWidth + 'px'; im.style.height = c.clientHeight + 'px'; im.style.display = 'block';
        cc[i].parentNode.replaceChild(im, cc[i]);
      }
      [].forEach.call(cl.querySelectorAll('script, iframe'), function(n){ n.remove(); });
      var fx = cl.querySelector('#st-embed-fix'); if (fx) fx.id = 'st-embed-saved';   // not taken for a live page
      cl.classList.remove('st-scrolling');
      return '<!doctype html>' + cl.outerHTML;
    }catch(e){ return null; }
  };
  window.__dashSnapSave = function(){
    try{ if (window.__dashKey && parent.__dashSnapSave){ var h = window.__dashSnap(); if (h) parent.__dashSnapSave(window.__dashKey, h); } }catch(e){}
  };
  window.addEventListener('load', function(){ setTimeout(window.__dashSnapSave, 2500); });
})();
</script>
"""

if os.path.exists(html_path):
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    # Preconnect to the chart CDN in the <head> so Chart.js starts downloading a beat
    # sooner (saves the DNS/TLS handshake before the blocking <script> that loads it).
    _preconnect = ('<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>'
                   '<link rel="dns-prefetch" href="https://cdn.jsdelivr.net">')
    if "<head>" in html:
        html = html.replace("<head>", "<head>" + _preconnect, 1)
    else:
        html = _preconnect + html
    # Dashboard V5 theme: inline v5_theme.css + v5_theme.js (local files can't be fetched from
    # inside the component frame) and apply the chosen theme once the page has built its charts.
    _v5_block, _v5_mtimes = "", []
    try:
        with open(paths.asset("v5_theme.css"), encoding="utf-8") as _fh:
            _v5_css = _fh.read()
        with open(paths.asset("v5_theme.js"), encoding="utf-8") as _fh:
            _v5_js = _fh.read().replace("</script", "<\\/script")
        _v5_mtimes = [int(os.path.getmtime(paths.asset(f))) for f in ("v5_theme.css", "v5_theme.js")]
        _v5_block = ('<style id="v5-css" data-v5>' + _v5_css + '</style>'
                     '<script>/* v5_theme.js */\n' + _v5_js + '\n</script>'
                     '<script>(function(){var m="' + THEME + '";'
                     'function go(){try{window.V5Theme&&V5Theme.apply(document,m);}catch(e){console.error("V5 theme",e);}}'
                     'if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",go);else go();'
                     'window.addEventListener("load",go);})();</script>')
    except OSError:
        pass
    # Drag-to-reorder for every KPI, chart and panel (kpi_drag.js), on every page.
    try:
        with open(paths.asset("kpi_drag.js"), encoding="utf-8") as _fh:
            _v5_block += '<script>/* kpi_drag.js */\n' + _fh.read().replace("</script", "<\\/script") + '\n</script>'
        _v5_mtimes.append(int(os.path.getmtime(paths.asset("kpi_drag.js"))))
    except OSError:
        pass
    # KPI tiles fade up and their numbers count up (Anime.js 4, MIT, vendored — no CDN; kpi_anim.js).
    try:
        _anim_files = ("vendor/anime.umd.min.js", "kpi_anim.js")
        for _f in _anim_files:
            with open(paths.asset(*_f.split("/")), encoding="utf-8") as _fh:
                _v5_block += "<script>/* " + _f + " */\n" + _fh.read().replace("</script", "<\\/script") + "\n</script>"
        _v5_mtimes += [int(os.path.getmtime(paths.asset(*_f.split("/")))) for _f in _anim_files]
    except OSError:
        pass
    # keyed by the page NAME (6 Dec 2026): tab-position keys showed another menu's view after the menu list changed
    _snap_key = '<script>window.__dashKey=' + _json.dumps(f"{label}|{THEME}") + ';</script>'
    # A menu entry with "open": "dow" (Deal of the Week) shows the combos page on its Deals view,
    # scrolled to the Deal of the Week table — one page, two doors.
    if _pmeta.get(label, {}).get("open") == "dow":
        _snap_key += ("<script>addEventListener('load',function(){var s=document.getElementById('smc-view-select');"
                      "if(s&&s.value!=='deals'){s.value='deals';s.dispatchEvent(new Event('change',{bubbles:true}));}"
                      "setTimeout(function(){var t=document.getElementById('smc-dow-tier-seg');"
                      "if(t){(t.closest('.panel')||t).scrollIntoView({block:'start'});}},400);});</script>")
    if "</body>" in html:
        html = html.replace("</body>", _v5_block + _snap_key + EMBED_FIX + "</body>", 1)
    else:
        html += _v5_block + _snap_key + EMBED_FIX
    # st.iframe() renders the page in a frame with no URL, so a LOCAL
    # <script src="chart_switcher.js"> has nothing to resolve against (Streamlit answers
    # it with its own index page). Inline every local script file instead.
    _inlined_mtimes = []

    def _inline_local_script(m):
        src = m.group(1)
        path = os.path.join(os.path.dirname(os.path.abspath(html_path)), src)
        if "://" in src or src.startswith("//") or not os.path.isfile(path):
            return m.group(0)
        try:
            with open(path, encoding="utf-8") as _js:
                code = _js.read().replace("</script", "<\\/script")
            _inlined_mtimes.append(int(os.path.getmtime(path)))
        except OSError:
            return m.group(0)
        return "<script>/* " + src + " */\n" + code + "\n</script>"

    html = re.sub(r'<script\s+src="([^"]+\.js)"\s*>\s*</script>', _inline_local_script, html)
    # Cache token keyed to the file's last-modified time — NOT a fresh timestamp each run.
    # The embedded content string then only changes when the page is actually regenerated
    # (a Refresh rewrites the file → new mtime → the frame rebuilds and shows new data),
    # so plain navigation and reruns reuse the cached iframe instead of re-rendering the
    # whole ~600 KB page every time.
    try:
        _ver = int(os.path.getmtime(html_path))
    except OSError:
        _ver = 0
    _ver = max([_ver] + _inlined_mtimes + _v5_mtimes)   # an edited shared script also refreshes the frame
    html += "\n<!-- v:" + str(_ver) + " theme:" + THEME + " -->"   # switching theme rebuilds the frame
    # Data-app panel: act on what the page says (tasks, weekly minimum, quote follow-ups), saved to
    # Supabase. Current Performance only for now. Spec: docs/current-performance.md › Acting on the page.
    if label == "Current Performance":
        try:
            from lib import actions_ui
            actions_ui.render(html, lambda: _bg_rebuild(label, ["current_performance.py", "forward_projections.py"], "settings"))
        except Exception as _ae:                                     # noqa: BLE001 — never block the page
            st.caption(f"Actions panel unavailable: {_ae.__class__.__name__}: {_ae}")
    # Initial height is a fallback only; the script sizes the frame to the EXACT content
    # height so the scroll ends at the last info, with no endless empty space.
    st.iframe(html, height=700)
else:
    st.warning(f"“{html_file}” hasn't been generated yet. Click **Refresh this page** to build it.")
    _reveal_page()
