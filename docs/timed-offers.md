# Timed Offers Analytics

- **Generator:** `timed_offers.py`
- **HTML:** `timed_offers.html`
- **Data marker:** `<!-- TIMED_DATA_START -->…<!-- TIMED_DATA_END -->` — injects
  `const TO_DATA = {"month", "offers":[…]}`, then `const TO_LIST = TO_DATA.offers` and
  `const TO = TO_LIST[0]` (back-compat).
- **Offers:** from Nov 2026 **Odoo's deals** (POS Requests → Deals, `lib/odoo_deals.py`); before that
  `timed_offers_config.json` (kept as the record of the October 2026 offers)

> **Oct 2026:** bag categories come from `product_catalog.csv` only (no STOCK_LEVELS sheet fallback).

## What the page shows

**Each panel's Sort and Group by follow the reader** (19 Oct 2026): they pin at the top while their panel is on screen, for every offer on the page (`assets/sticky_controls.js`, docs/sticky-controls.md).


**Sidebar** ([page sidebar](README.md#page-sidebar)) — each offer numbered (named "KES 300 Off (CBD)" style so same-titled offers stay distinct), its panels as sub-items that fold away while another offer is on screen.

**Every** timed-offer **campaign** running in the month, **stacked** on one page (Kenya):
each shows per-bag sales over that campaign's exact date window, alongside the marketing
posting that ran with it. One `<template id="to-offer-tpl">` is cloned per offer and filled
by `renderOffer(TO, root)` (data hooks are `data-el="…"`, scoped to each offer's clone, so
several offers coexist without id clashes).

## Source: Odoo's deals (26 Nov 2026, user's call)

The offers are the ones recorded in Odoo's **POS Requests → Deals** screen (denriafrica.com/pos_requests/deals),
read by `lib/odoo_deals.py`:

- `pos_weekly_deal_request` (state `approved`) × `pos_weekly_deal_bag` — one request per till, `date_start`…`date_end`
  inclusive; a bag (or its request line) with `removed_on` set is out, and so is a bag whose deal price is not below
  its price before the deal (`deal_incl < was_incl` — 31 such lines in Nov sold at the normal price).
- `pos_monthly_offer` (state `active`) — a product or a whole family at one till, or at every till of that currency
  when `config_id` is empty (the 6 Nov 2026 offer).
- **CBD shared deals (from 25 Oct 2026, user's rule).** The Nairobi CBD shops — HILTON, STARMALL, KTDA SHOP,
  HAZINA — share one Deal of the Week set. Odoo often holds the request at one CBD till only, so `DEALS_SQL`
  (`_CBD_COPIES_SQL`) copies every Deal-of-the-Week row at a CBD till to the other three. Other deals (Bag of the
  Month, Final Takeover, monthly offers) are not copied. Denri-dashboard's Product Sales uses the same rule
  (`offer_status.dow_runs`).

**The on-offer rule** (the same on Bags on Offer): a till line is on offer when its **till** (`pos_config`), **product**
(`product_id`, the exact colour) and **Kenya-time day** (`date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi'`)
fall inside one of those deals, and it is a sale of its own (a combo's bag lines are priced by the combo).
`odoo_deals.deals_on()` in Python, `odoo_deals.on_offer_sql()` as an SQL condition. Keyed on ids, never names:
`Sierra` / `Cathy` on the old config never matched Odoo's `SIERRA HANDBAG …` / `CATHY HANDBAG …`.

**Campaigns** (`odoo_deals.campaigns`) — one card per campaign overlapping the month:

| Odoo | Campaign |
|---|---|
| label `Deals of the Week <region>` (from 22 Nov), or no label, several days, 5+ tills (25 Oct–7 Nov, 9–21 Nov) | **Deals of the Week** (all regions in one card; Bags on Offer counts these as Deal of the Week) |
| label or note `Bag of the Month` | **Bag of the Month** |
| other label (`Final Takeover`) | that label |
| `pos_monthly_offer` | **Monthly offer** |
| one day, no label | the request's note ("School bag offers", "The Friday Fever Offers") or "*weekday* deals", with the date |
| several days, no label, under 5 tills | **Shop deal *till*** (a shop's own request, e.g. Starmall 31 Oct–13 Nov) |

A campaign's **bags** are its product families (Odoo `product_family`), its **prices** each family's most common
`was_incl` → `deal_incl`, its **shops** its tills. Sold = only the lines on its deals. Its "before" figures (lift,
baseline, price before) are **the same products at the same tills on days they were on no deal at all**.

**Config fallback.** A month before Nov 2026 (`odoo_deals.FROM`) still reads `timed_offers_config.json`. The file now
holds the October offers again (restored from git — month-end used to wipe them), so their days stay out of later
baselines; its November entries are no longer read here (Odoo has them; the "18 Nov" one was Odoo's 17 Nov deal).
Nothing clears the file any more: `month_end.py` no longer touches it and just rebuilds this page for the new month.
A file that isn't valid JSON **stops the build** with the parse error (it used to read as "no offers"); an offer whose
`bagsFrom` file is missing shows as an error at the top of the page (it used to fall back to an August school list).

**Counting** (both pages): **net of returns** (`pl.qty <> 0`) from the offer's start date, Kenya-time days.
**A failed Odoo read stops the build** and leaves the last good page (it used to publish zeros as "live").

## Data sources

- **Sales:** LIVE from Odoo POS for the **exact** `startDate…endDate` (Kenya-time days,
  inclusive), Kenya market (every till except Sinza/Dar/Uganda), per bag type, net of returns; an Odoo campaign only
  its deal lines (above). Excludes
  combo wrappers / delivery / customisation / straps / samples / POS-category lines (same
  rules as the Total Sales figure).
- **Posting:** Kenya posts per bag type from marketing's daily posting sheets (`lib/marketing_posts`) over the
  **offer day(s) plus the 3 days before** (`POST_LEAD_DAYS`, user 16 Nov 2026), shown as `postWindowLabel`. It used to be
  "last week", which gave an offer the posts of whatever week had just closed (a 6 Nov offer got 8–14 Nov's posts).
- **Config** (`timed_offers_config.json`, months before Nov 2026 only): `{"month": "YYYY-MM", "offers": [offer, …]}`.
  Each **offer**: `name`, `market`, `shops[]` (limit sales to those POS tills — e.g. Nairobi
  CBD = Hazina/Hilton/Starmall/KTDA Shop; empty = whole market), `startDate`, `endDate`,
  `bags[]` (required — an empty list is an error), `prices{}`
  (`{BAG: {was, now}}` — config prices win over Odoo's pricelist for a manual cut like "300
  off"). A legacy single-offer file (top-level `name`/`bags`/`startDate`) is still read and
  auto-wrapped into a one-item `offers` list.
- **`bagsFrom`** (optional, per offer): a repo CSV filename whose **`BAG TYPE`** column supplies
  the bag list, overriding inline `bags[]`. Keeps a tracker in sync with that list instead of
  hand-copying it. Used by the **Kitengela Rejects** campaign → `reject_stock.csv` (all reject
  bag types), so editing the reject stock updates the tracker automatically.
- **`stockFrom`** (optional, per offer): source the **In-stock** figure from a repo CSV's
  **`UNITS`** column (summed per `BAG TYPE`) instead of live Odoo on-hand — the Kitengela tracker
  uses `reject_stock.csv`, so In-stock = the physical reject pile (599 units), not Odoo's Kenya
  on-hand of those bag types. `kenya_stock_by_bag` reads `CFG["stockFrom"]`.
- **`nameLike`** (optional, per offer): a product-name substring filter (`ILIKE '%…%'`) applied
  to every sales query via `_name_sql` → `_NAME_SQL`. The **exact** way to isolate a tagged
  range — the Kitengela rejects are distinct Odoo products with **`[REJECT]`** in the name, so
  `nameLike: "[REJECT]"` counts precisely those (Postgres LIKE treats only `%`/`_` as special, so
  `[ ]` are literal).
- **`minPrice` / `maxPrice`** (optional, per offer): a unit-price band (`pl.price_unit`) via
  `_price_sql` → `_PRICE_SQL`. A cruder isolation than `nameLike` (superseded for Kitengela once
  the `[REJECT]` tag was found), still available for price-banded offers.

## Kitengela Rejects tracker

Tracks the **Kitengela reject clearance** as a timed offer: `shops: ["KITENGELA"]` (the Kitengela
POS till — the dormant "REJECTS" till is unused), **`nameLike: "[REJECT]"`** (the rejects are
distinct Odoo products tagged `[REJECT]` in the name — the exact filter; **166 net units** in Sept
(175 gross − 9 refunds/returns; see the net note below), all
at KITENGELA, bucketed to ~163 in the per-bag table), `bagsFrom: reject_stock.csv` (bag universe
for the per-bag breakdown), the month window, **`stockFrom: reject_stock.csv`** (In-stock = the
physical reject pile, 599 units, not Odoo on-hand), and **no fixed prices** (`prices: {}`). An
earlier `maxPrice: 1600` price-band proxy was replaced by the precise `[REJECT]` name filter.

**Performance:** the per-bag SQL fetches all bag products in scope and **buckets in Python**
(`_bucket`) instead of OR-ing 60–70+ `ILIKE` patterns (~3× faster on a month of Kenya sales), and
respects the offer's shop/price/name scope. The Streamlit refresh subprocess budget was raised to
**`SCRIPT_TIMEOUT = 600s`** (from 240s) in `streamlit_app.py` for the Odoo-heavy chain.

**TTL disk-cache (`lib/db.run_query_cached`).** The slow Odoo lookups are cached to disk
(`.odoo_cache/`, gitignored) keyed by exact SQL+params: POS sales scans at `ODOO_CACHE_MIN`
(30 min), the per-bag list/pricelist metadata loops at `META_CACHE_MIN` (12 h, since they were
77 round-trips of near-static data). A **manual Refresh** sets `DENRI_FORCE_FRESH=1` (via
`run_scripts(..., force_fresh=True)`) to bypass the read and repopulate; auto-refresh/page-load
reuse the cache within TTL; if Odoo is unreachable a stale cached copy is returned. Measured:
cold ~251s → warm ~62s. Reusable for any generator's slow query — swap `run_query` →
`run_query_cached(sql, params, ttl_min=…)`.

**"Why these bags?" table — reject-only + totals.** The per-bag table (Bag · Sold · In stock ·
Price was · Price now · Discount · Sales lift · Category) drops zero rows (so for the Kitengela
offer only the reject bags with sales/stock show). The **TOTAL row is pinned on top** (in a sticky
`thead`, above the column header) carrying a **hover** — units sold, stock remaining, **% of the
clearance sold** (`sold ÷ (sold+stock)`), revenue was→now, and discount given. Revenue-now is
capped at was per bag so a stray pricelist value can't inflate the total. The body **scrolls**
(`.why-scroll`, ~first 10 rows visible) while the TOTAL and header stay fixed. A **Sort** control
above the table re-orders the rows client-side (Sold / In stock / Discount, largest↔smallest); the
catch-all **Other rejects** row always sinks to the bottom.

**Corporate / bulk orders in the lift (always flagged).** Any single POS line of
**`BULK_LINE_QTY` = `lib/pos_lines.BULK_UNITS` (10)+ units** of an offer bag is a bulk / corporate order (`odoo_bulk_lines`,
1st of the offer month → offer end, same scope filters). It still counts in **Sold**, but:
- the bag's **Sales lift** cell keeps the raw figure, adds a **⚠** with a hover naming each order
  (qty × product, order ref, till, date, KES, before/during the offer), and shows a second line
  **"X% without corporate order"** (`bagLiftExBulk` — same windows, bulk units removed);
- a **"Corporate order"** insight under the table explains why the lift looks off and how the bag
  did without it;
- the **"Did the offer lift sales?"** panel adds a **Without corporate orders** card
  (`lift.liftPctExBulk`, `basePerDayExBulk → offerPerDayExBulk`).
The Monthly Report's copy of the table carries the same ⚠ + ex-bulk line. Origin: Oct 2026 —
one **440 × Fabela Grey** order (HILTON/99665, 5 Oct, KES 1.01M) inflated Fabela's pre-offer pace
to 71/day, so the 9–10 Oct offer read **−61%**; walk-in pace actually went 16.1 → 27.5/day (**+71%**).

**"Other rejects" catch-all (accurate totals).** `_bucket` maps an Odoo product to a listed bag by
longest-prefix, so a `[REJECT]` unit whose product name doesn't match a listed reject bag —
colour/condition or plural/variant spellings (**Moon Bag …** vs the sheet's **Moon Bags**, **Mega
…** vs **Mega Bagpack**, **Standard Travel …** vs **Travel**) — used to be silently dropped,
under-counting the reject total (165 shown vs the true count in Sept). Those unbucketed matches
are now collected under a single **`Other rejects`** row (`_OTHER_REJECTS`), added only when a
`nameLike` filter is active, so the headline **TOTAL sold** and the table both equal every reject
sold. The row is flagged `isOther` (italic, with a hover explaining it) and carries no
price/stock (category "Other / variant names"). To itemise those units, align the Odoo product
name or `reject_stock.csv`'s `BAG TYPE` spelling.

**Net of refunds — matches Current Performance.** The queries use `pl.qty <> 0` (`_QTY_SQL`; every
offer since 26 Nov 2026, the reject tracker always) so refunds/returns net out —
Sept is **175 gross − 9 reject refunds = 166 net**. This matches the Monthly Sales /
Current-Performance reject figure (166, `reject_bags_sold.sql` also uses `qty <> 0`), whose Sales
total is likewise net, so "166 rejects of 10,594" is a true subset.

**In-stock is reject-only.** The In-stock column comes from `stockFrom: reject_stock.csv`
(`_stock_from_file`, summed per `BAG TYPE` = 599 units) — the physical reject pile, never Odoo's
Kitengela on-hand of all bag types.

**Per-variant table + Colour/Category/Product/Bag Type filter.** For a name-filtered offer
(`nameLike`, i.e. the reject tracker) `reject_variants()` emits `why.variants` — one row per Odoo
`[REJECT]` **product** (Product · Colour · Bag Type · Sold · In stock · Price was · Price now ·
Discount · Category). Sold and realised price come live from Odoo; stock is merged from
`reject_stock.csv` per (bag, colour); colour is parsed via a primary-colour vocabulary and bag via
singular-token matching (best-effort, but the totals still sum to the true **166 net sold / 599
stock**). Stock-only variants (in the pile, nothing sold in the window) are appended. The table
renders these rows behind a **`DenriTableFilter`** bar (Colour / Category / Product / Bag Type);
the pinned TOTAL row and % cleared **recompute on every filter**, and the Sort control orders the
filtered rows. The two CBD offers (no `nameLike`) keep the per-bag table and hide the filter bar.

**Reusable filter widget (`window.DenriTableFilter`).** A self-contained script (defined once at
the top of the `<script>` region, injects its own `.dtf-bar` CSS): `DenriTableFilter.attach({bar,
rows, dims, onChange})` populates a dropdown per dim from the rows' unique values (skipping a dim
with no data), and calls `onChange(filteredRows)` on every change/reset. Drop-in for any page's
table — the same component is used across the dashboard's tables.

It reuses the same per-bag sales + posting view as every
other offer. Because it has no configured price cuts, the page shows the **neutral "Tracking
live" verdict** (not the back-to-school narrative — that only fires when every bag has a real
cut), and the **lift** reads `n/a` when the window starts on the 1st (no pre-offer days). The
scope label is no longer hardcoded "Nairobi CBD": it shows that only for the CBD shop set,
otherwise `market · shops` (e.g. `Kenya · KITENGELA`) or just the market.

## Clearance start split + clearance-rate chart (Kitengela)

- **`clearanceStart`** (optional, per offer): the day a clearance actually began when it's partway
  through the window (the window may span the whole month for counting every unit). The **"Did the
  offer lift sales?"** panel then splits **before vs during at that date** — e.g. Kitengela
  `clearanceStart: "2026-09-18"` compares Sep 1–17 (before, ~0/day) against the clearance days
  (Sep 18→). The "during" per-day divides by **elapsed** days only (`_oe_eff = min(endDate,
  today)`), so a still-running window isn't diluted across future days (fixed a case showing
  12.1/day that should read ~39/day). Empty = split at the offer start as before.
- **Clearance-rate chart** (`clearance-panel`, reject offers only): a horizontal bar chart of
  **% cleared = sold ÷ (sold + stock)** per group, with a **Bag type ↔ Category** toggle
  (`clearance-mode`). Bag type aggregates all colours (e.g. every Prime colour as one). Built
  client-side from `why.variants`; bars are colour-coded green ≥80 / amber ≥50 / red below.
- **Bags Sold revenue hover**: the Bags-Sold KPI shows a hover with the actual realised revenue
  (`sum(variant.rev)`, incl-tax) — e.g. Kitengela 166 sold → KES 231,500.

## Offers compared (26 Oct 2026, user's call)

At the **top of the page**, before the stacked offers: how the month's offers did against each other, which bags
respond best, and a check for the next offer. Built by `generators/timed_offers.py` (`TO_DATA.compare`); clearance
trackers (`nameLike` / `clearanceStart`, e.g. Kitengela rejects) are left out — they are not a timed price offer.

**One clean baseline per offer.** The per-offer panels below compare against the 1st of the month → the day before
the offer, which for a later offer includes the earlier offers' days. Here each offer's baseline is **the same bags,
same tills and hours, over the 28 days before it, leaving out the days of any other offer** — the config offers' days
(October's included) for every bag, and **each day a bag was on any Odoo deal at the campaign's tills, for that bag**
(its normal days = the window minus those; the offer's "a day before" adds each bag's units ÷ its own normal days).
An Odoo campaign's offer days count only its deal lines; its baseline only sales on no deal. Every figure is
**walk-in** (POS lines of 10+ units — bulk / corporate — taken out of both windows; the units with them are shown
too). Till lines through `POS_LINES` (combo refunds fixed), via the DuckDB snapshot (`db.run_query_snap`).

**Offers compared** — one column per offer, the best per row marked:

| Row | Rule |
|---|---|
| Days run | offer days elapsed (today included) |
| Bags on offer | bag types in the offer |
| Units sold | all units of the offer bags in the window (bulk included), and walk-in units |
| Units a day vs before | walk-in units a day in the offer ÷ the clean baseline a day → **lift %** |
| Revenue, revenue a day | KES of the offer bags' own sale lines (combo contents carry KES 0 on their line and are left out of money) |
| Avg selling price vs normal | revenue ÷ units on priced lines, against the list price ("was", config / Odoo) → **real discount %** = 1 − revenue ÷ (was × units) |
| Discount given away | Σ (was × units − revenue) on the offer bags |
| Extra units, extra revenue | walk-in units (revenue) in the offer − the baseline a day × offer days |
| Sell-through | units sold in the offer ÷ the offer bags' Kenya shop stock at the offer start. Stock at start = shop stock now − net units moved into the Kenya shops since the start (Odoo stock moves: deliveries in, sales and transfers out) |
| After the offer | walk-in units a day in the up to 7 days after the offer (full days only, other offers' days left out) vs the baseline — a dip means the offer pulled sales forward; shown with the days counted, "—" until a day has passed |
| Share of Kenya bag sales | the offer bags' units ÷ all Kenya bag units in the offer days, beside the same share in the baseline |

**Best bags** — every bag that was on at least one offer: offers it was in, units, walk-in lift (average over its
offers), average selling price vs normal, sell-through. Top 5 and bottom 5 by lift (a bag selling under 0.5 a day
before has no lift — "too little before" — and is ranked by units instead).

**Next offer check** — pick bags, a discount % and the number of days. Per bag:
- base a day = its walk-in rate over the last 28 days (offer days left out);
- lift = its own average lift over the offers it was in, moved to the chosen discount with the **lift per discount
  point** fitted across the month's offers (least squares, never below 0); with no offer history, its category's
  average, else all offers' average. Each bag's lift is kept between −80 % and +300 % (tiny baselines give wild
  percentages). The basis (own n offers / category / all offers) is shown per bag;
- predicted units a day = base × (1 + lift); revenue = units × normal price × (1 − discount); discount given away =
  units × normal price × discount; extra revenue = predicted revenue − base units × normal price.
- **Verdict:** *likely okay* (lift ≥ 20 % and extra revenue > 0) · *marginal* (lift above 0 but extra revenue ≤ 0, or
  lift under 20 %) · *weak* (lift ≤ 0). With only the month's few offers behind it, the fit is **indicative** — the
  page says how many offers back each estimate.

## "Why" notes wording (2 Nov 2026, user's call)

The notes under each campaign (On offer? · Discount vs demand · Stock · Season · Corporate order · verdict) were
written for August's 6-bag Back to School campaign and repeated "All six" and "back-to-school" for every campaign.
Now: the **real bag count** ("All 10 were genuinely on offer"); **back-to-school / school wording only when the
campaign's name contains "school"** — otherwise Season just lists the categories and the zero-post sellers; the
verdict says the deepest cut "sold least" only when it really sold the fewest, else "sold only N".

## Editing a campaign

From Nov 2026: in Odoo (POS Requests → Deals) — approve, change or remove the deal there and refresh.
A month before that: edit `timed_offers_config.json` (`offers[]`: dates + shops + bag list + prices) and
regenerate; each window is literal. There is no page control for it (the old `/api/timed-offers-config` was removed).

## Regenerate

```
python generators/timed_offers.py            # DENRI_LAUNCHER=1 to skip the browser tab
```
It writes nothing but the page (no snapshot). `scripts/month_end.py` re-runs it after the month-end archive.
