# Marketing Dashboard — Google Sheets access & setup

The dashboard reads one Google Spreadsheet and bakes the numbers into the HTML
pages. All authentication lives in **`google_auth.py`** (shared by every
generator script). It supports two modes, tried in this order:

1. **Service account** (`service_account.json`) — *recommended, permanent.*
2. **OAuth desktop login** (`google_credentials.json` + `google_token.json`) — interactive fallback.

---

## Symptom: "invalid_grant: Token has been expired or revoked"

This means the OAuth token died. It happens on a schedule when the OAuth app is
in **Testing** mode (Google expires those tokens every ~7 days).

### Quick fix (re-login) — 30 seconds
```
python scripts/reauth.py        # opens a browser, sign in, saves a fresh token
python main.py          # dashboards refresh normally
```

### Stop it recurring
Google Cloud Console → **APIs & Services → OAuth consent screen → Publish app**
(move it from *Testing* to *In production*). That removes the 7-day expiry for
the login-based flow.

---

## Permanent, zero-maintenance fix — Service account (recommended)

A service account never expires and needs **no browser** — so it also makes the
in-dashboard **Refresh button** work (that runs the scripts server-side, where a
login flow can't open).

1. Google Cloud Console → your project → **APIs & Services → Credentials →
   Create credentials → Service account**. Name it (e.g. `dashboard-reader`) → Create → Done.
2. Open the service account → **Keys → Add key → Create new key → JSON** → download.
3. Save the downloaded file as **`service_account.json`** in this folder.
4. Copy the service account's **email** (e.g. `dashboard-reader@yourproject.iam.gserviceaccount.com`).
5. Open the Google Sheet → **Share** → paste that email → **Viewer** → Send.
6. Make sure **Google Sheets API** is enabled for the project.
7. Run `python main.py`. It auto-detects `service_account.json`. No login, no expiry.

No code changes are needed after adding the file.

---

## Running

```
python main.py          # refreshes every page, then serves the dashboard
```

---

## Timed Offers — where the offers come from

From November 2026 the offers are read from Odoo's **POS Requests → Deals**
(`lib/odoo_deals.py`; docs/timed-offers.md). Nothing to set on the page: approve a deal in
Odoo and the next rebuild shows it. `data/timed_offers_config.json` only holds the months before.

### Always-on option (records even when the dashboard is closed)
Use Windows **Task Scheduler** to run the generator once a day:

1. Task Scheduler → **Create Basic Task** → name it "Timed Offer Snapshot".
2. Trigger: **Daily**, pick a time (e.g. 8:00 pm).
3. Action: **Start a program** →
   - Program/script: `python`
   - Arguments: `timed_offers.py`
   - Start in: this folder's full path.
4. Finish. It now records a snapshot each day the PC is on, window permitting.

## Hosted version — Streamlit Cloud

`streamlit_app.py` is the deployed app. It reads its credentials from Streamlit
Cloud → **Settings → Secrets** (TOML) — the database `DB_*` values,
`SUPABASE_DB_URL` and the service account (`SERVICE_ACCOUNT_B64` or a
`[gcp_service_account]` table). See `.streamlit/secrets.toml.example`.

---

## Secrets — never commit / deploy these
`.env` (database settings), `google_credentials.json`, `google_token.json`,
`service_account.json` and `.streamlit/secrets.toml` are all in `.gitignore`.
Keep real keys only on the machine that runs the refresh (and in Streamlit's
Secrets); never paste them into code.
