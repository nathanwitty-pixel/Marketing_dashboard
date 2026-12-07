# Graph Report - Marketing_dashboard  (2026-12-07)

## Corpus Check
- 263 files · ~1,409,237 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 24 file(s) not represented in the graph (top: .csv 17, (none) 2, .toml 1)

## Summary
- 3258 nodes · 6609 edges · 212 communities (171 shown, 41 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 211 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1085f22f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- month_extras.py
- laya.py
- lib/receipt_combos.py
- oos_chip.js
- chart_switcher.js
- he
- Kitengela Rejects tracker (timed offer)
- bag_quant.py
- Denri Africa Dashboard Design System (skill)
- v5_theme.js
- name_match.py
- bare_minimum setting (weekly target floor)
- test_offers_odoo.py
- product_performance.py
- _q
- fetch_posting_data
- run_query
- le
- Ps
- history.py
- sticky_controls.js
- runway_bags.py
- _fetch_monthly_kenya
- _read_deals
- ls
- vs
- anime.umd.min.js
- Dashboard Menu Docs (spec index)
- push_planner.py
- si
- type_fn
- timed_offers.py
- streamlit_app.py
- lib
- monthly_report.py
- report_month.py
- chronos_train.py
- new_products.py
- build_payload
- Shops Efficiency Tracking spec doc
- push_rules.py
- weekly_newproducts.py
- build
- page_sidebar.js
- weekly_report.py
- Combos & Power Deals by Shop panel (#combo-shop)
- actions.py
- lib/db.py (Supabase session pooler DB access)
- CLAUDE.md
- history.py (read months back)
- je
- datetime
- marketing_posts.py
- product_targets.py
- algorithmic-art skill
- dataviz-charts skill
- scripts/test_receipt_combos.py
- weekly_products.py
- beats.py
- High-End Visual Design skill
- safe_int
- Stock record accuracy (NEGATIVE FIX LOG) — progress
- _dead_stock_region
- daydream skill (Vault Daydream)
- shop_requests.py
- Shop Stock Levels — min / max per shop, stocks report and next-month preparedness
- lib/weekly_sales.py
- Bags on offer vs not on offer
- TTL disk-cache rationale (.odoo_cache/)
- welcome_screen.js
- _bucket
- forward_projections.py
- marketing_dashboard.sql
- reject_variants
- _alignment_region
- shop_birthdays.py
- kpi_anim.js
- _enrich_deals
- test_fixC_sql.py
- why_moved.js
- theme.py
- push_laya.py
- offer_check.py
- test_push_planner.py
- self_made_combos.py
- db.py
- weekly_combos.py
- F
- _apply_receipt_offers
- test_stockout_demand.py
- README.md
- Laya
- build
- shops_dispatch.py
- Dashboard Architecture (static HTML + Python generator + injected data block)
- negative_fixes.py
- custom_range.py
- shop_launch.py
- generators/bag_signals.py
- Bag Signals — quant view of each bag (posting · stock · selling)
- test_perf_fixes.py
- current_performance.html
- attach
- Fix merge conflicts (two-machine workflow)
- snapshot.py
- Pricing rule — two tiers (BAND cost cutoff) + hand pins
- why_moved.py
- ns
- Ralph task — only three sheet tabs left
- Product Performance slides (23 Nov 2026, user's call)
- Bag targets October 2026_3acbad00.md
- weekly_foot.py
- build_offer
- write_atomic
- posting_yields.py
- reject_sales_export_302c9b30.md
- PROFILE_README.md
- previous_snapshot.json
- reject_from_db() function
- explain
- data
- os
- fetch
- What the page shows
- test_pp_combo_money.py
- build
- publish.py
- _offer_compare
- parse_sheet
- negative_fixes_report.py
- start_server
- stock.py
- foot_traffic.py
- csv
- contextlib
- _load_source
- denri_mkt_timed_offer* Supabase tables
- timed_offers.py (generator)
- Self-made combos vs running combos (doc)
- bag_tracking.py
- .week
- scripts/receipt_combos.py
- Bag signals — quant finance applied to product sales
- Shop Launch
- total_for
- Shop Stock Levels — November finish (Ralph loop, started 18 Oct 2026)
- Menu 1 Current Performance in the 3-beat layout (preview)
- Footfall and Marketing (21 Oct 2026, user's call)
- shop_breakdown
- Sticky controls — filter bar follows the reader (Ralph loop, started 19 Oct 2026)
- Push Planner (`push_planner.py` → `push_planner.html`, `PP`)
- Product Performance — Shop breakdown: progress
- follower_test.py
- Footfall and Marketing — progress (brief: notes/footfall_ralph_prompt.md)
- followup
- Weekly Report
- is_bulk
- re
- odoo_tabs.py
- _reveal_page
- Out-of-stock demand — people, not requests
- Ralph loop brief — Footfall and Marketing page
- offer_data.py
- oos_callbacks.py
- ambiguous_python_import_17686b6faac5
- Offers
- Bag Tracking
- shops_efficiency.py
- shop_stock_levels.py
- offer_picking.py
- Combos from receipts — running vs self-made
- render
- _load_combos_by_shop
- reject_sales.py
- _seasonality
- Offers vs Odoo (offer check)
- Look and exports (23 Nov 2026, user's call: trial until approved)
- Odoo marketing data audit
- ODOO_MARKETING_AUDIT.md
- load_catalog
- Slide 2: Did new followers sell bags? (Kenya)
- base_name
- main.py
- bags_on_offer.py
- colours.py
- _read_offers
- load_posts
- _combo_norm_option
- test_combos_fixes.py
- _combo_button_usage

## God Nodes (most connected - your core abstractions)
1. `run_query()` - 92 edges
2. `fetch()` - 48 edges
3. `data()` - 43 edges
4. `fetch_posting_data()` - 39 edges
5. `build_payload()` - 35 edges
6. `le` - 31 edges
7. `excluded_products()` - 28 edges
8. `ls` - 26 edges
9. `get_gspread_client()` - 26 edges
10. `build_offer()` - 24 edges

## Surprising Connections (you probably didn't know these)
- `What the page shows (per period)` --references--> `_market_records()`  [INFERRED]
  docs/bags-on-offer.md → generators/bags_on_offer.py
- `The split — by each bag's share of recent sales` --references--> `bag_classifier()`  [INFERRED]
  docs/product-targets.md → generators/self_made_combos.py
- `Inputs (read only — nothing is written to Odoo or the sheet)` --references--> `bag_classifier()`  [INFERRED]
  docs/push-planner.md → generators/self_made_combos.py
- `Sales pace to month end (19 Oct 2026)` --references--> `month_end_lift()`  [INFERRED]
  docs/shop-stock-levels.md → generators/shop_stock_levels.py
- `Kenya: insight and recommendation read the band with the chart (23 Nov 2026, user's call)` --references--> `summary()`  [INFERRED]
  docs/weekly-report.md → lib/foot_traffic.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Multiple menus share product-matching.md as the canonical name-matching reference** — docs_product_matching_doc, docs_self_made_combos_doc, docs_new_products_doc, docs_offer_picking_doc [EXTRACTED 0.95]

## Communities (212 total, 41 thin omitted)

### Community 0 - "month_extras.py"
Cohesion: 0.07
Nodes (50): Corporate orders the shops handle (Odoo Sales quotes paid at the tills) for the…, shop_corporate_from_db(), load_pages(), bag_of(), Posting (PA) + Self-made combos (SMC) + new products, per market and bag type.…, _bags_on_offer(), _block(), build_extras() (+42 more)

### Community 1 - "laya.py"
Cohesion: 0.13
Nodes (20): add_laya(), Laya's second opinion (lib/push_laya) when the model is on this PC; else a…, Answer, _ask(), ask_choice(), ask_yes_no(), available(), _cache_get() (+12 more)

### Community 2 - "lib/receipt_combos.py"
Cohesion: 0.06
Nodes (67): collections, _fill_units(), _infer(), _power_products(), lib/offer_units.py — units moved per listed offer for a month, from Odoo…, The month's Power Deal products from deals_kenya.csv — Month AND Year (a row…, units(), bag_key() (+59 more)

### Community 3 - "oos_chip.js"
Cohesion: 0.08
Nodes (38): attach(), close(), esc(), form(), go(), iso(), mountPanel(), open() (+30 more)

### Community 4 - "chart_switcher.js"
Cohesion: 0.12
Nodes (35): alpha(), apply(), attach(), axisOpts(), build(), changeTxt(), Chart(), clone() (+27 more)

### Community 5 - "he"
Cohesion: 0.09
Nodes (4): cs, er, get(), he()

### Community 6 - "Kitengela Rejects tracker (timed offer)"
Cohesion: 0.07
Nodes (28): bom_costs.json (offline fallback mirror), build() function (writes xlsx export), _CAT_KEYWORDS fallback rule, offer_picking._read_bom_costs (BOM reader), offer_picking._read_offers (category source), Offline fallback pattern (mirror sheet data to local JSON), Reject Sale (doc: reject_sales.py -> reject_sales.html, RJ), reject_sales_export.csv (fallback export) (+20 more)

### Community 7 - "bag_quant.py"
Cohesion: 0.09
Nodes (35): action(), _mean(), _phi(), posting_beta(), bag_signals.py — quant signals per product from daily sales + stock (skill:…, The first rule that fits (docs/bag-signals.md › Action)., Pure. daily = {bag: [units per day, oldest first]} over the window (None = not…, Slope of weekly sales on weekly posts for a bag from bag_posts_history.json… (+27 more)

### Community 8 - "Denri Africa Dashboard Design System (skill)"
Cohesion: 0.08
Nodes (28): Card component (base building block), Card entrance animation via CSS @keyframes + animation-fill-mode: both, dashboard-insights (related skill), Data Injection Block pattern (SECTION_DATA_START/END markers), Denri Africa Dashboard Design System (skill), design-taste-frontend (related skill), Design Tokens (colors, typography, spacing), Signature Element — Flowing Border (achievement cards) (+20 more)

### Community 9 - "v5_theme.js"
Cohesion: 0.19
Nodes (25): apply(), contrastOnCanvas(), cutColor(), ensureLink(), fixChipText(), hsl(), hslToRgb(), luminance() (+17 more)

### Community 10 - "name_match.py"
Cohesion: 0.16
Nodes (16): combo_list_slots(), _combo_norm_option(), combo_till_slots(), match_offer(), opt_close(), name_match.py — match a till's combo product name to a combo on the offer list…, One combo slot-option → its distinctive bag token(s), colours/category words…, Offer-list label "AMAYA/ELYSE+MOON/NIZANA" → [ {AMAYA,ELYSE}, {MOON,NIZANA} ]. (+8 more)

### Community 12 - "test_offers_odoo.py"
Cohesion: 0.09
Nodes (28): _odoo_dow(), The month's Deals of the Week from Odoo (lib/odoo_deals; label 'Deals of the…, campaigns(), _day(), deals(), deals_on(), index(), ke_date() (+20 more)

### Community 13 - "product_performance.py"
Cohesion: 0.29
Nodes (10): _d(), load_lines(), _market(), _num(), product_performance.py — the Product Performance page: % share of the top-…, Give each combo's till money to its bags, one receipt at a time. wrappers:…, ({mkt: {BAG: now}}, {mkt: {BAG: {date: end-of-day level}}}, {mkt: {BAG: {date:…, float, with None / NaN as 0. (+2 more)

### Community 14 - "_q"
Cohesion: 0.19
Nodes (14): odoo_bag_daily_value(), odoo_bag_prices(), odoo_bulk_lines(), odoo_daily_kenya(), odoo_window_sales(), _ok(), _q(), Does this row count for the current offer? An Odoo campaign: its own till ×… (+6 more)

### Community 15 - "fetch_posting_data"
Cohesion: 0.13
Nodes (13): _bt_on_offer(), _dead_clear(), fetch_posting_data(), _clear(), _yield(), load_dead_thresholds(), _post_yield(), Marketing & Sales Alignment — posting yield, measured the way marketing… (+5 more)

### Community 16 - "run_query"
Cohesion: 0.10
Nodes (26): Engine, bags_between(), corporate_from_db(), BAGS_SOLD_TOTAL for start..end (Nairobi days), or None when Postgres can't be…, Current month's corporate bags, live from Odoo invoices. 0 when the DB isn't…, Average POS bags per weekday (0 = Mon) over s..e (bags_sold_daily.sql). None if…, _weekday_base(), main() (+18 more)

### Community 17 - "le"
Cohesion: 0.09
Nodes (3): Ht, le, Ut

### Community 19 - "history.py"
Cohesion: 0.13
Nodes (21): dotenv, fetch_months(), bucket(), inject(), main(), _num(), history.py — build the dashboard History page from Supabase. Reads the…, psycopg2 numerics come back as Decimal — make them JSON-friendly. Whole numbers… (+13 more)

### Community 20 - "sticky_controls.js"
Cohesion: 0.20
Nodes (15): bind(), embedHost(), headerOf(), init(), initSections(), injectCss(), place(), setPinned() (+7 more)

### Community 21 - "runway_bags.py"
Cohesion: 0.19
Nodes (16): New Products slides (23 Nov 2026, user's call), names(), Upper-cased bag types from new_products.txt in file order ([] = no new…, build(), lib/runway_bags.py — RUNWAY BAGS: bag types first created in Odoo in the last…, {TYPE: {"kes", "shops": {SHOP: {"n", "kes"}}}} for the runway types over…, ({TYPE: Kenya shop on-hand}, {TYPE: Sinza + Uganda on-hand}) — live Odoo., The NP.runway payload: {days, bags: [{name, created, category, stockKe,… (+8 more)

### Community 22 - "_fetch_monthly_kenya"
Cohesion: 0.17
Nodes (16): _analyze_region(), _fetch_monthly_kenya(), _fetch_sinza_monthly(), _fetch_uganda_monthly(), _mmp_key(), _ms_key(), Monthly Kenya figures for the S1 KPI cards. MONTHLY_MARKETING_POST: sum col E…, MONTHLY_SALES: colour=A(0), product_name=B(1) (+8 more)

### Community 23 - "_read_deals"
Cohesion: 0.12
Nodes (14): _local_deal_rows(), Sheet-shaped rows ([header] + [Tier, Month, Product, Location, Type, Original,…, Power Deals & Deal of the Week for the given month (Kenya sheet). Columns: A…, _read_deals(), Blocker counter, Deals from posters (RALPH_DEALS.md) — 2026-10-04, Final summary, Log (+6 more)

### Community 26 - "anime.umd.min.js"
Cohesion: 0.15
Nodes (8): ce(), de(), Me, Oe(), rs, St(), ts(), Ye

### Community 27 - "Dashboard Menu Docs (spec index)"
Cohesion: 0.13
Nodes (17): Menu 1: Current Performance, Menu 7: Dashboard Insights, Dashboard Menu Docs (spec index), domharness.js verification shim, google_auth.py (Sheets auth), Rule: correct the .md spec first, then make the code match it, Menu 8: Monthly Report, Menu 2: New Products Analytics (+9 more)

### Community 28 - "push_planner.py"
Cohesion: 0.12
Nodes (24): build_actions(), build_facts(), build_reasons(), _categories(), inject(), _kenya_target(), load_data(), main() (+16 more)

### Community 29 - "si"
Cohesion: 0.24
Nodes (3): ii(), ri, si

### Community 30 - "type_fn"
Cohesion: 0.16
Nodes (15): generator(), Product name → bag type (see the module docstring)., type_fn(), _gen(), _kenya(), Sinza / Uganda from receipts (lib/receipt_combos): {running, self, power(listed…, {running, self, power: {wk: units}}, {..._kes: total}, tops — Kenya., _receipts() (+7 more)

### Community 31 - "timed_offers.py"
Cohesion: 0.16
Nodes (16): _bags_from_file(), _campaign_offer(), _day(), _deal_flags(), _derive_month(), load_config(), month_offers(), _norm_offer() (+8 more)

### Community 32 - "streamlit_app.py"
Cohesion: 0.07
Nodes (30): cache_resource, SCRIPT_TIMEOUT = 600s config, fragment, hashlib, html, streamlit, _bg_done_msg(), _bg_jobs() (+22 more)

### Community 33 - "lib"
Cohesion: 0.07
Nodes (28): month_window(), date, monthly_sales.py — the current month's real bags sold, from Postgres. The…, First → last calendar day of the LIVE month (today's month; see…, lib, lib/bag_gender.py — who a bag is for (Male / Female / Unisex), from…, lib/paths.py — where every kind of file lives. Use these instead of building…, master_products() (+20 more)

### Community 34 - "monthly_report.py"
Cohesion: 0.05
Nodes (40): _bag_stock(), _cause(), _collect_comments(), _combo_bags(), esc(), fmt(), _garr_line(), gnum() (+32 more)

### Community 35 - "report_month.py"
Cohesion: 0.14
Nodes (23): anchor(), is_pinned(), live_anchor(), live_month_key(), month_key(), month_name(), month_window(), _pinned() (+15 more)

### Community 36 - "chronos_train.py"
Cohesion: 0.13
Nodes (27): daily_bags(), inject(), inject_train(), main(), forecast(), chronos_preview.py…, Put `data` into the page as `const <name>` between the <marker>_START/END…, The latest chronos_train.py results, if it has been run. (+19 more)

### Community 37 - "new_products.py"
Cohesion: 0.10
Nodes (27): fetch_new_products_data(), _apply_stock(), _bag_post_rows(), _post_lookup(), _key(), _keyed(), _np_perfect_week_index(), _np_week_bags() (+19 more)

### Community 38 - "build_payload"
Cohesion: 0.10
Nodes (22): _self_made_combos(), _attr_bag_names(), build_payload(), _anchor_sunday(), _combo_bags(), _fill_from_odoo(), _groups(), _match_bag() (+14 more)

### Community 39 - "Shops Efficiency Tracking spec doc"
Cohesion: 0.20
Nodes (10): Market Split convention (Kenya vs Sinza vs Uganda), Menu 6: Shops Efficiency Tracking, combos_by_shop.json 15-minute reuse cache, Shops Efficiency Tracking spec doc, KENYA_SHOPS list (16 Kenya shops), _load_combos_by_shop() function, shops_dispatch.py generator (Odoo dispatch/receiving/sold JSON), shops_efficiency.html page (+2 more)

### Community 40 - "push_rules.py"
Cohesion: 0.08
Nodes (26): Actions (one per bag × market, then ranked), _cover_txt(), _kind(), moves(), _n(), not_moving(), posting_median(), rank() (+18 more)

### Community 41 - "weekly_newproducts.py"
Cohesion: 0.22
Nodes (13): html(), _d(), _fmt(), _np_fields(), _pct(), date, lib/weekly_newproducts.py — the Weekly Report's New Products slides (all…, _signed() (+5 more)

### Community 42 - "build"
Cohesion: 0.18
Nodes (10): build(), categories(), posts_between(), fn(), {BAG: category} — the bag type's usual catalogue category, else its Odoo…, fn(start, end) → {BAG: {"KE", "TZ", "UG": posts}} from marketing's daily…, (start, end) → {bag: {"clicks", …}} website WhatsApp taps, one Odoo pull per…, shade() (+2 more)

### Community 43 - "page_sidebar.js"
Cohesion: 0.35
Nodes (12): behaviour(), embedHost(), esc(), init(), injectCss(), parentScroller(), pin(), refresh() (+4 more)

### Community 44 - "weekly_report.py"
Cohesion: 0.08
Nodes (21): field(), fmt(), _ft_band(), kes_m(), month_weeks(), n(), other(), proj_field() (+13 more)

### Community 45 - "Combos & Power Deals by Shop panel (#combo-shop)"
Cohesion: 0.29
Nodes (7): Combos & Power Deals by Shop panel (#combo-shop), compute_period() function (emits pushDetail per period), Deal of the Week — Tier 2 (latest 2-week window) shop-scoped view, DenriTableFilter reusable filter bar component, DOW_MIRROR expansion (Starmall to Hazina/Hilton/KTDA), odoo_stock_levels() function, Push via filter (None / power deal / deal of the week tag)

### Community 46 - "actions.py"
Cohesion: 0.09
Nodes (42): _audit(), available(), carried_over(), _connect(), followups(), get_setting(), _jsonable(), date (+34 more)

### Community 47 - "lib/db.py (Supabase session pooler DB access)"
Cohesion: 0.40
Nodes (5): lib/db.py (Supabase session pooler DB access), lib/db.run_query (shared connection reuse per subprocess), offer_data.build (batched Sheets range fetch), Refresh Performance (shared connection reuse, batched Sheets reads), Supabase session pooler host rule (direct host is IPv6-only)

### Community 49 - "history.py (read months back)"
Cohesion: 0.33
Nodes (7): denri_mkt_* Supabase tables, history.html page, history.py (read months back), month_end.py (freezes a month), push_to_supabase.py (write months), Resilience fallback: history.py leaves existing page data untouched if Supabase unreachable, supabase_migration.py (schema)

### Community 51 - "datetime"
Cohesion: 0.21
Nodes (12): allocate(), available_days(), share_targets.py — split a period's total target across products by recent…, Pure. {bag: set(dates in [start, end] the bag had stock in a shop or sold)}.…, Pure split. sold = {bag: {YYYY-MM: units}}, launch = {bag: date of first sale},…, Tests for share_targets.py — python -m pytest scripts -q, test_available_days_rebuilt_backwards_from_today(), test_min_days_stops_a_brand_new_bag_inflating() (+4 more)

### Community 52 - "marketing_posts.py"
Cohesion: 0.16
Nodes (21): _bag_category(), _category(), daily(), _date(), is_bag_level(), _load_backup(), _num(), parse() (+13 more)

### Community 53 - "product_targets.py"
Cohesion: 0.06
Nodes (43): fetch_monthly_target(), (bag target, sheet sales, targets found). Column C = the month's bag targets…, fetch_target(), (bag target, sheet sales, targets found) — column C = the month's bag targets…, tally(), allocate(), available_days(), key() (+35 more)

### Community 54 - "algorithmic-art skill"
Cohesion: 0.47
Nodes (6): Algorithmic Philosophy (Step 1 - named computational aesthetic movement), Flow Field Particle pattern (Organic Turbulence), p5.js library, Seeded Randomness pattern (randomSeed/noiseSeed for reproducibility), algorithmic-art skill, Voronoi/Crystallization relaxation pattern

### Community 55 - "dataviz-charts skill"
Cohesion: 0.29
Nodes (7): Chart.js 4.4.0 (CDN), Chart Recipes (bar, line/area, donut, sparkline, grouped bar), dataviz-charts skill, THEME JS design-system color object, For Dark Dashboards guidance (surface palette, contrast rules), theme-factory skill, 10 Pre-set Themes (Ocean Depths, Sunset Boulevard, etc.)

### Community 56 - "scripts/test_receipt_combos.py"
Cohesion: 0.32
Nodes (15): classify(), lines: [{receipt, d, product, qty, amount}] → per-market summary: {running:…, infer(), L(), Tests for receipt_combos.py + name_match.py — python -m pytest scripts -q, test_alternatives_and_singles(), test_bulk_receipts_are_not_combos(), test_four_bags_at_two_prices_are_two_combos() (+7 more)

### Community 57 - "weekly_products.py"
Cohesion: 0.19
Nodes (17): gender(), _buyer_slide(), _d(), _explained_rec(), _fmt(), _gender_split(), _market_slides(), _pct() (+9 more)

### Community 58 - "beats.py"
Cohesion: 0.29
Nodes (10): _n(), projections(), Three beats for each Current Performance card (docs/current-performance.md ›…, Forward Projections cards: bags and revenue together, and what the gap between…, The strip at the top of the page: where the month will land and what it takes…, Weekly Performance card: the last complete week against the one before (per…, summary(), _tone_for() (+2 more)

### Community 59 - "High-End Visual Design skill"
Cohesion: 0.40
Nodes (5): Creative Variance Engine (vibe/layout archetypes), Double-Bezel Card Architecture, Glassmorphism recipe, Motion Requirements (custom cubic-bezier, GPU-safe transforms), High-End Visual Design skill

### Community 60 - "safe_int"
Cohesion: 0.17
Nodes (20): _bag_level_bags(), _build_no_convert(), _fetch_sinza_weekly(), _fetch_uganda_weekly(), _fetch_weekly_kenya(), _fetch_weekly_region(), fmt_int(), _is_checked() (+12 more)

### Community 61 - "Stock record accuracy (NEGATIVE FIX LOG) — progress"
Cohesion: 0.17
Nodes (11): _negfix(), Stock record accuracy per shop for every period (docs/shops-efficiency.md ›…, 1. Spec — DONE, 2. Library — DONE, 3. Script — DONE, 4. Generator and data — DONE, 5. Page section — DONE, 6. Visual check — DONE (+3 more)

### Community 62 - "_dead_stock_region"
Cohesion: 0.29
Nodes (7): _dead_stock_region(), pct(), summarise(), _dead(), True only for a genuine MONTHLY_MARKETING_POST product row (colour A, name C)., Dead Stock Accountability for one region, one period (month or week). Dead…, _real_mmp()

### Community 63 - "daydream skill (Vault Daydream)"
Cohesion: 0.50
Nodes (4): Daydream Architecture (orchestrator + Sonnet synthesis + Haiku critique), Gwern's LLM Daydreaming (inspiration source), history.json dedup tracking file, daydream skill (Vault Daydream)

### Community 64 - "shop_requests.py"
Cohesion: 0.14
Nodes (21): _onoff(), Shop requests vs received (this month · last month) and the production approved…, requests_block(), _d(), _f(), _match(), _offer_label(), _offers() (+13 more)

### Community 65 - "Shop Stock Levels — min / max per shop, stocks report and next-month preparedness"
Cohesion: 0.11
Nodes (18): Bag health (by bag, 18 Oct 2026), Data, Each shop's monthly need per bag ("the way we did the targets"), Min / Max (per shop, per bag — colours folded; colours on hover), Next month (preparedness) — from the 15th, November preparedness — shops only vs with CBD + VLD (buffer stock, 18 Oct 2026), Page, Product rating and core 5 vs other 13 categories (18 Oct 2026) (+10 more)

### Community 66 - "lib/weekly_sales.py"
Cohesion: 0.06
Nodes (45): dataclasses, active(), _d(), from_argv(), full_week(), load(), make(), Period (+37 more)

### Community 67 - "Bags on offer vs not on offer"
Cohesion: 0.12
Nodes (14): Bag of month row and Odoo monthly offers (6 Dec 2026, user's call), Bags on offer vs not on offer, Corporate-lead till orders, Laptop sleeves are bags (27 Sep 2026), Layout (laptop / tablet / phone), Period selector (Monthly / Weekly / Last week / Custom), Shop birthdays, Shop metrics (vs the Odoo revenue target) (+6 more)

### Community 68 - "TTL disk-cache rationale (.odoo_cache/)"
Cohesion: 0.67
Nodes (3): DENRI_FORCE_FRESH=1 env var, lib/db.run_query_cached() TTL disk cache, TTL disk-cache rationale (.odoo_cache/)

### Community 70 - "_bucket"
Cohesion: 0.22
Nodes (10): _bucket(), _kenya_net_moves_since(), kenya_stock_by_bag(), Which configured bag (if any) an Odoo/​sheet product name belongs to, by…, {BAG_UPPER: category} — the bag's category label only, from the product…, {BAG_UPPER: units} — physical stock summed per BAG TYPE from a repo CSV's UNITS…, {BAG_UPPER: {stock, category}} for the configured bags. STOCK is LIVE Kenya…, {BAG_UPPER: net units moved INTO the Kenya shops on/after `since`} (done stock… (+2 more)

### Community 71 - "forward_projections.py"
Cohesion: 0.09
Nodes (25): _bag_revenue(), _bag_revenue_range(), _corporate_bags(), _corporate_failed(), _corporate_lines(), count_complete_weeks_in_month(), _floor_for(), fmt_opt_pct() (+17 more)

### Community 72 - "marketing_dashboard.sql"
Cohesion: 0.32
Nodes (11): denri_mkt_combo_requests, denri_mkt_combo_sales, denri_mkt_monthly, denri_mkt_new_products, denri_mkt_offers, denri_mkt_self_made_summary, denri_mkt_timed_offer_bags, denri_mkt_timed_offer_days (+3 more)

### Community 73 - "reject_variants"
Cohesion: 0.33
Nodes (7): _parse_colour(), First primary colour token found in a name (longest-first), Title-cased; '' if…, Word tokens, plural 's' trimmed, so 'MOON BAGS' and 'Moon Bag Black' share…, Per-[REJECT]-product variant rows for a name-filtered offer, for the filterable…, reject_variants(), _match_bag(), _singular_tokens()

### Community 74 - "_alignment_region"
Cohesion: 0.43
Nodes (7): _alignment_region(), _for(), _sold(), _stk(), _units(), _align(), Marketing–Sales alignment (posted × sold) over ALL bags, one region/period.…

### Community 75 - "shop_birthdays.py"
Cohesion: 0.14
Nodes (24): by_shop(), _entry(), for_shop(), in_month(), _key(), load(), next_up(), _on() (+16 more)

### Community 76 - "kpi_anim.js"
Cohesion: 0.60
Nodes (5): count(), fmt(), key(), parse(), scan()

### Community 77 - "_enrich_deals"
Cohesion: 0.12
Nodes (15): _as_day(), dow_tier_weeks(), _enrich_deals(), _match(), _full(), _full_of(), _tdigit(), _tier_agg() (+7 more)

### Community 78 - "test_fixC_sql.py"
Cohesion: 0.28
Nodes (11): pytest, _bind(), _corp_db(), _dist_db(), Fix batch C (Nov 2026): SQL rules run on fake rows in DuckDB (no Odoo needed)…, _read(), test_combined_distribution_keeps_identical_moves_but_collapses_two_sources(), test_corporate_bags_instalments_add_up_to_whole_invoice() (+3 more)

### Community 79 - "why_moved.js"
Cohesion: 0.36
Nodes (12): bestWeek(), bestWeeks(), build(), fillWeeks(), getW(), hasKey(), mark(), onClick() (+4 more)

### Community 80 - "theme.py"
Cohesion: 0.20
Nodes (9): css_variables(), gradient_css(), hex_to_rgba(), product_swatch(), lib/theme.py ─────────────────────────────────────────────────────────────────…, Return the display hex for a product colour NAME (case-insensitive)., #1e2130', 0.5 -> 'rgba(30, 33, 48, 0.5)'., gradient_css('green') -> 'linear-gradient(90deg, #10b981, #06b6d4)'. (+1 more)

### Community 81 - "push_laya.py"
Cohesion: 0.13
Nodes (20): baseline(), main_reason(), offer_check(), lib/push_laya.py — Laya's second opinion on the Push Planner (spec: docs/push-…, The bag's facts as short plain sentences — what Laya reads., agrees when yes ≥ max(0.5, baseline + 0.25); disagrees when yes ≤ baseline -…, Mean 'yes' Laya gives `statement` for up to n bags that are fine (None if it…, {"code", "label", "confidence", "verdict"} or None. Choice among the bag's own… (+12 more)

### Community 82 - "offer_check.py"
Cohesion: 0.14
Nodes (29): _botm(), _check_combo(), _check_single(), _dates(), _day(), _fmt(), _key(), _matches() (+21 more)

### Community 83 - "test_push_planner.py"
Cohesion: 0.18
Nodes (18): add_peers(), _days_back(), facts(), The facts for one bag in one market. daily {iso date: units} over the last…, Adds peerPerDay / peerPrice / peerCount to every row: the median pace and price…, day(), Tests for lib/push_rules.py (the Push Planner's pure logic). Run: python -m…, ISO date n days before END (0 = END). (+10 more)

### Community 84 - "self_made_combos.py"
Cohesion: 0.08
Nodes (36): Buckets, Counted by how it was sold, Regenerate, Per-shop combo-button chips (red when < half best-in-region), Shop -> Region table, _add_noffer_posts(), per_bag(), _add_oos() (+28 more)

### Community 85 - "db.py"
Cohesion: 0.15
Nodes (12): One-off: restore August's Offer Type figures into monthly_report_history.json…, json, _cache_path(), _drop_shared_conn(), _env(), lib/db.py — Postgres access for the marketing dashboard. Deliberately the SAME…, Build a SQLAlchemy URL from the environment, or None if unset. Accepts…, _url() (+4 more)

### Community 86 - "weekly_combos.py"
Cohesion: 0.15
Nodes (25): functools, rates(), lib/fx.py: Tanzania and Uganda shillings per KES, from Odoo (user's call, 26…, {"TZ": TZS per KES, "UG": UGX per KES}: Odoo's latest rate, the fallback when…, _add_rank(), _d(), _deal_slides(), _fmt() (+17 more)

### Community 87 - "F"
Cohesion: 0.15
Nodes (24): action(), context(), (code, plain sentence, units at stake, confidence 0..1) for one bag × market.…, What the reasons need beyond one row: Kenya pace per bag, the on-offer sellers…, Every reason that applies to a not-moving bag, each {code, label, text} with…, reasons(), codes(), F() (+16 more)

### Community 88 - "_apply_receipt_offers"
Cohesion: 0.20
Nodes (8): _apply_receipt_offers(), _fx_per_ksh(), {"TSh": TZS per KES, "USh": UGX per KES} — Odoo's rates (lib/fx); Sinza /…, Kenya's combosGoal for a Sinza / Uganda market, from receipts: last month's…, {prev, cur}: the till's Odoo monthly target (KES + bags) vs what it sold (bags;…, Sinza & Uganda: when offers_monthly.csv lists the month's offers, the region…, _region_goal(), _till_targets()

### Community 89 - "test_stockout_demand.py"
Cohesion: 0.14
Nodes (23): aggregate(), attach_stock(), collect(), _in(), stockout_demand.py — distinct people who asked for each product while it was…, Add each shop's on-hand to an aggregate() block, in place: [shop, people]…, {period: (start, end)} for the dated periods. month_window = (first, last day)…, {period: {key: {shop: set(person)}}}. key_fn(product) → the page's bag key, or… (+15 more)

### Community 90 - "README.md"
Cohesion: 0.17
Nodes (7): Agent skills — retail analytics, Test a skill, Use in another project, Deliver, Sales-share targets per product, Steps, Tests

### Community 91 - "Laya"
Cohesion: 0.27
Nodes (6): _bucket(), _clamp(), Laya, Probabilities over `options` for each state (one batch)., One loaded model. Use the module functions below (they share one instance)., softmax()

### Community 92 - "build"
Cohesion: 0.08
Nodes (33): actions(), build(), agg(), week_tot(), num(), pearson(), footfall_marketing.py — Footfall and Marketing page (spec: docs/footfall-…, What we can do' — by rule (docs/footfall-marketing.md › Actions). Each names a… (+25 more)

### Community 93 - "shops_dispatch.py"
Cohesion: 0.21
Nodes (15): build_period(), distributed_in(), main(), q(), month_window(), _num(), shops_dispatch.py — live dispatch & receiving for Shops Efficiency, from Odoo.…, Per-shop bags SOLD from Odoo POS, Kenya shops only. (+7 more)

### Community 94 - "Dashboard Architecture (static HTML + Python generator + injected data block)"
Cohesion: 0.40
Nodes (5): DATA_START/DATA_END comment marker injection pattern, build_all.py (rebakes every page), Dashboard Architecture (static HTML + Python generator + injected data block), .github/workflows/refresh.yml CI workflow, shell.html (sidebar nav frame, loads each page into an iframe)

### Community 95 - "negative_fixes.py"
Cohesion: 0.17
Nodes (19): block(), by_shop(), _date(), _int(), label(), _month_end(), _month_start(), periods() (+11 more)

### Community 96 - "custom_range.py"
Cohesion: 0.17
Nodes (15): calendar, block(), from_argv(), label(), load(), month_share(), path(), Per-page Custom period: the From – To dates a page was last built for. Each… (+7 more)

### Community 97 - "shop_launch.py"
Cohesion: 0.12
Nodes (26): build(), _add(), launch_curve(), _cfg(), _day_expr(), first_sale(), kenya_posts(), load_categories() (+18 more)

### Community 98 - "generators/bag_signals.py"
Cohesion: 0.11
Nodes (25): build(), _posts(), bag_signals.py — the Bag Signals page: drift, volatility, reliability, trend,…, MONTHLY / WEEKLY_MARKETING_POST rows, or ([], []) if the sheet can't be read., Append last week's posts + sales per bag (one row per Sun–Sat week) — feeds the…, _save_history(), _odoo_post_check(), bag_posts() (+17 more)

### Community 99 - "Bag Signals — quant view of each bag (posting · stock · selling)"
Cohesion: 0.40
Nodes (4): Action (first rule that fits), Bag Signals — quant view of each bag (posting · stock · selling), Page, Per bag

### Community 100 - "test_perf_fixes.py"
Cohesion: 0.21
Nodes (7): glob, _fake_targets(), Current Performance audit fixes (26 Nov 2026): month split of the Sun–Sat week,…, test_total_for_qty_wins_and_no_target_is_none(), test_total_for_uses_target_amount_when_qty_is_zero(), test_total_for_walks_back_past_kes_only_months(), weekly_sales

### Community 101 - "current_performance.html"
Cohesion: 0.67
Nodes (3): current_performance.html, monthly_report_history.json, Sales-card reject split line ("N POS + C corporate · R rejects")

### Community 102 - "attach"
Cohesion: 0.43
Nodes (5): attach(), page(), behaviour(), injectCss(), reveal()

### Community 103 - "Fix merge conflicts (two-machine workflow)"
Cohesion: 0.40
Nodes (4): Fix merge conflicts (two-machine workflow), Preventing it, Steps, The rule

### Community 104 - "snapshot.py"
Cohesion: 0.16
Nodes (18): _age_min(), _cleanup(), fresh_meta(), _meta(), _p(), query(), lib/snapshot.py — local DuckDB snapshot of the tills (docs/README.md › DuckDB…, The snapshot to read, refreshing it first when it's too old; None if there's… (+10 more)

### Community 105 - "Pricing rule — two tiers (BAND cost cutoff) + hand pins"
Cohesion: 0.33
Nodes (6): "Below cost" flag, "No BOM" flag, "Pinned" flag, Pricing rule — two tiers (BAND cost cutoff) + hand pins, reject_overrides.json (hand-pinned prices), "Thin" margin flag

### Community 106 - "why_moved.py"
Cohesion: 0.09
Nodes (35): why_moved(), _load_shop_regions(), Shop → Region from docs/shop-regions.md (lib/shop_regions); the built-in…, doc(), day_for(), load(), lib/sales_date_fix.py — sales keyed in late, moved back to the day they…, [{"till", "shop", "from", "to", "asDate"}] — datetimes / dates parsed; [] if… (+27 more)

### Community 108 - "Ralph task — only three sheet tabs left"
Cohesion: 0.40
Nodes (4): Added mid-task (user), Monthly inputs (user uploads), Ralph task — only three sheet tabs left, Steps (verify each)

### Community 109 - "Product Performance slides (23 Nov 2026, user's call)"
Cohesion: 0.22
Nodes (9): The total, A. Bag of the Month: week by week vs the whole month, B. Top-selling bags: the top 10 moving and the 5 stuck, C. Top 5 categories: best and weakest bags, D. Male vs female bags (23 Nov 2026, user's call), E. Who buys: women vs men (23 Nov 2026, user's call), Product Performance slides (23 Nov 2026, user's call), corporate() (+1 more)

### Community 110 - "Bag targets October 2026_3acbad00.md"
Cohesion: 0.50
Nodes (3): Sheet: Bag targets, Sheet: Inputs, Sheet: Method

### Community 111 - "weekly_foot.py"
Cohesion: 0.33
Nodes (7): _fmt(), date, Weekly report: walk-ins and WhatsApp week by week, Week 1 of the month to the…, Sun-to-Sat weeks of the month, Week 1 starting on the 1st, the last one ending…, _row(), slide(), _weeks()

### Community 112 - "build_offer"
Cohesion: 0.10
Nodes (16): build_offer(), _name_sql(), odoo_list_price(), odoo_offer_price(), offer_kenya_posts(), post_window(), _price_sql(), Window label: "6 Nov 2026", "17–21 Aug 2026", "25 Oct – 07 Nov 2026". (+8 more)

### Community 113 - "write_atomic"
Cohesion: 0.29
Nodes (7): inject(), _inject(), inject(), inject(), inject(), Write text to path so a reader never sees a half-written file: write a temp…, write_atomic()

### Community 114 - "posting_yields.py"
Cohesion: 0.14
Nodes (14): count_complete_weeks_in_month(), _fold_bag_level(), _mkt_perfect_week_index(), _mkt_week_label(), _offer_bagtypes_by_region(), posting_yields.py…, Bags whose posts marketing logs only per BAG (the posting sheet's TOTAL row,…, Ordinal of d's Sun–Sat week within the month, counting every week that has at… (+6 more)

### Community 119 - "explain"
Cohesion: 0.29
Nodes (7): explain(), _fmt_d(), offer_days(), Start-of-week stock, units dispatched in, biggest delivery, days in stock for…, {period: {BAG: {...}}} — for EVERY bag sold in Kenya in the period: Kenya walk-…, {lw, pw, lwNb, pwNb, head, lines:[[group, dir, text]]} for bag b in market mkt…, week_stock()

### Community 120 - "data"
Cohesion: 0.07
Nodes (30): corporate_clients_from_db(), _corporate_failed(), corporate_target_from_db(), _db_count(), last_week_from_db(), monthly_from_db(), _months(), current_performance.py… (+22 more)

### Community 121 - "os"
Cohesion: 0.43
Nodes (5): get_gspread_client(), Shared Google Sheets authentication for every dashboard generator. Two modes,…, os, main(), One-command Google re-authorization. python scripts/reauth.py Deletes any stale…

### Community 122 - "fetch"
Cohesion: 0.12
Nodes (27): _archived_source(), _as_date(), fetch(), cat_tier(), classify(), classify_for(), combo_slots(), make_classifier() (+19 more)

### Community 123 - "What the page shows"
Cohesion: 0.15
Nodes (13): 1. Bag of the Week / Month, 2. Top-selling bags — % share, 2b. Shop breakdown (22 Oct 2026, user's call), 3. Categories — % share, 3b. Top 5 categories — best & weakest bags (16 Oct 2026, user's call), 4. Colours — % share, Bulk orders, Data (+5 more)

### Community 124 - "test_pp_combo_money.py"
Cohesion: 0.38
Nodes (5): product_performance, _lines(), Product Performance: a combo's till money goes to its own bags, matched by…, test_refund_lists_bags_before_the_combo(), test_single_bag_between_combo_and_its_bags()

### Community 125 - "build"
Cohesion: 0.15
Nodes (18): _alt_cost(), _apply_alias(), build(), _combo_cost(), _combo_slots(), _monthly_bag_sales(), Parse `const SMC = {…}` out of self_made_combos.html (no DB round-trip)., One combo alternative (e.g. 'Amaya Handbag') → its BOM production cost. (+10 more)

### Community 126 - "publish.py"
Cohesion: 0.12
Nodes (24): fnmatch, action_js(), main(), node_check(), Run the sticky-controls checks on every wired page and print the markdown…, edge_dump(), embedded(), inline_local() (+16 more)

### Community 127 - "_offer_compare"
Cohesion: 0.21
Nodes (10): _acc(), build_compare(), _cmp_lines(), _days(), _deal_days(), _offer_compare(), [(iso day, product, in combo, bulk line, units, KES, deal, pair, anydeal)] for…, {BAG_UP: {iso day}} — the days each current bag was on an Odoo deal over [lo,… (+2 more)

### Community 128 - "parse_sheet"
Cohesion: 0.40
Nodes (3): parse_sheet(), Return (data, meta) for the Kenya shops, locating columns by header name…, safe_int()

### Community 129 - "negative_fixes_report.py"
Cohesion: 0.50
Nodes (3): argparse, main(), negative_fixes_report.py — rank the shops on stock-record accuracy from the…

### Community 130 - "start_server"
Cohesion: 0.27
Nodes (9): start_server(), copyfile(), do_GET(), end_headers(), finish(), handle_one_request(), _handle_refresh(), _run_ref() (+1 more)

### Community 131 - "stock.py"
Cohesion: 0.24
Nodes (13): _codes_for(), _inlist(), odoo_stock_at_location(), odoo_stock_by_product(), odoo_stock_by_shop_code(), _ok(), _qty(), lib/stock.py — live Odoo on-hand stock, per product / market / shop. Single… (+5 more)

### Community 132 - "foot_traffic.py"
Cohesion: 0.27
Nodes (10): market(), _pct(), DataFrame, date, lib/foot_traffic.py — the Denri dashboard's Foot Traffic page figures, per…, Sinza → TZ, Uganda → UG, every other shop → KE (footfall Location or WhatsApp…, One row per shop-day: visitors (NaN = not counted) beside the order types, with…, The Foot Traffic page's three KPI rows for each market over [start, end]. (+2 more)

### Community 133 - "csv"
Cohesion: 0.39
Nodes (8): csv, audit(), _expected(), main(), _period(), _range(), scripts/odoo_marketing_audit.py — how complete and up to date each marketing…, _step()

### Community 138 - "_load_source"
Cohesion: 0.50
Nodes (4): _has_deals(), _load_source(), True when the on-offer source carries any Power Deal / Deal of the Week — a…, bags_offer_source.json if written in the last 15 min for this month (and it has…

### Community 145 - "timed_offers.py (generator)"
Cohesion: 0.09
Nodes (22): month_end.py (rollover archiver), monthly_report_history.json, monthly_report.py._read_timed_offers(), renderOffer(TO, root) function, Timed Offers Analytics (doc), timed_offers_config.json (config), timed_offers.html (output), timed_offers.py (generator) (+14 more)

### Community 153 - "Self-made combos vs running combos (doc)"
Cohesion: 0.05
Nodes (48): Data Sources table (PERF/PROJ, NP, OA, PA), Dashboard Insights skill, Insight Categories & Thresholds (velocity_factor distortion, WoW decline), Chart type switcher (every chart, every menu), Layout rules, Skipped charts, Types offered (only when the data suits them), Week change (9 Oct 2026) (+40 more)

### Community 156 - "bag_tracking.py"
Cohesion: 0.27
Nodes (10): build(), _cfg(), _colour(), _folder(), canon(), _moves(), generators/bag_tracking.py — Bag Tracking: the chosen bags' Kenya shop stock at…, Odoo product name → the dashboard's bag name (Offer Picking's _build_catalog… (+2 more)

### Community 158 - ".week"
Cohesion: 0.33
Nodes (6): _month_end(), _month_start(), periods(), {period: (cur start, cur end, prev start, prev end, label)} — each compared…, {power, combo:[labels], dow:[{tier, shops}], timed:[{name, s, e, was, now}]}…, _sunday()

### Community 159 - "scripts/receipt_combos.py"
Cohesion: 0.29
Nodes (6): bag_key(), _fits(), receipt_combos.py — find combos in till receipts that ring every item as its…, Catalogue bag type of a POS product (None = not a bag). Any sleeve → '*SLEEVE'., Bag types fill the offer's slots one-to-one in some order (alternatives per…, itertools

### Community 160 - "Bag signals — quant finance applied to product sales"
Cohesion: 0.33
Nodes (6): Action — first rule that fits, Bag signals — quant finance applied to product sales, How to deliver it, Inputs you must build from the project's data, Maths (per product), Tests

### Community 161 - "Shop Launch"
Cohesion: 0.18
Nodes (10): Outputs to show, Config, Launch day, Marketing posts, Race lines, sales by day, product performance, folding (9 Nov 2026, user's call), Sales, Sales keyed in late (9 Nov 2026, user's call), Shop Launch (+2 more)

### Community 162 - "total_for"
Cohesion: 0.20
Nodes (11): A month with only a KES target in Odoo (November 2026), Estimated targets — the method without Odoo's total (16 Oct 2026, user's call), No target in Odoo yet (e.g. 1 December), No zero targets, Output columns, Product (bag) targets, The split — by each bag's share of recent sales, Used as the monthly bag target (from October 2026) (+3 more)

### Community 167 - "Menu 1 Current Performance in the 3-beat layout (preview)"
Cohesion: 0.15
Nodes (12): 0. New: an executive summary strip at the top of the page, 1. Sales, Weekly Sales and Remaining Target cards, 2. Followers & Reach, 3. Weekly Performance — Week 1 to Latest, 4. Why Did We Move?, 5. Sales vs Monthly Target, Week-over-Week, Bare Minimum, 6. Forward Projections (Standard and Forecasted), 7. Price per Bag, and On offer vs not on offer (+4 more)

### Community 169 - "Footfall and Marketing (21 Oct 2026, user's call)"
Cohesion: 0.20
Nodes (9): Actions (rules), Correlations ("Posts and ads vs visitors"), Data traps (said on the page), Definitions, Footfall and Marketing (21 Oct 2026, user's call), Regenerate, Shop mapping (`lib/footfall.SHOPS`), Sources (+1 more)

### Community 170 - "shop_breakdown"
Cohesion: 0.33
Nodes (6): corp(), corporate_period(), [(product, bags, kes)] — Corporate app bags paid in [s, e]…, {period: {market: {total, rev, shops: [...]}}} — units / revenue per shop…, shop_breakdown(), shop_name()

### Community 172 - "Push Planner (`push_planner.py` → `push_planner.html`, `PP`)"
Cohesion: 0.17
Nodes (12): Inputs (read only — nothing is written to Odoo or the sheet), Laya model (`lib/laya.py`), Laya's second opinion (`lib/push_laya.py`), Per bag × market: the facts (`push_rules.facts`, `add_peers`), Push Planner (`push_planner.py` → `push_planner.html`, `PP`), Regenerate, Shop birthdays, The page (+4 more)

### Community 174 - "Product Performance — Shop breakdown: progress"
Cohesion: 0.22
Nodes (8): 1. Spec — DONE, 2. Data — DONE, 3. Page section — DONE, 4. Sidebar and sticky bar — DONE, 5. Visual check — DONE, 6. Wrap-up — DONE, Product Performance — Shop breakdown: progress, Summary

### Community 177 - "follower_test.py"
Cohesion: 0.27
Nodes (9): _best(), _link(), DataFrame, _rank(), lib/follower_test.py — does a new follower become a sale? Pins new follows,…, Best Spearman score of x[t] vs y[t+lag] over lags 0..max_lag → (score, lag)., One link in plain words for the slide., run() (+1 more)

### Community 179 - "Footfall and Marketing — progress (brief: notes/footfall_ralph_prompt.md)"
Cohesion: 0.20
Nodes (9): 1. Spec — DONE, 2. SQL + library — DONE, 3. Generator — DONE, 4. Page — DONE, 5. Actions — DONE, 6. Visual check — DONE, 7. Wrap-up — DONE, Findings (16 weeks, 28 Jun – 17 Oct 2026; last fully counted week 11–17 Oct) (+1 more)

### Community 180 - "followup"
Cohesion: 0.18
Nodes (11): Did last week's calls work? (`push_rules.record_week`, `followup`), followup(), Sunday on/before `d` — the dashboard's Sun–Sat weeks., Store this week's top actions under its Sunday. Re-running in the same week…, The most recent PREVIOUS week's calls and what happened since: sold/day since…, record_week(), week_start(), test_followup_compares_since_week_start() (+3 more)

### Community 181 - "Weekly Report"
Cohesion: 0.15
Nodes (12): 7 Dec 2026 changes (user's calls), Colours for up and down, totals strips (23 Nov 2026, user's call), Combos and offers slides (23 Nov 2026, user's call), Data sources, Keep the last good slide, Kenya Insight: say what each change is against (23 Nov 2026), Period picker (24 Nov 2026), Regenerate (+4 more)

### Community 182 - "is_bulk"
Cohesion: 0.21
Nodes (10): Three countries, one page (9 Oct 2026), expand(), is_bulk(), lib/pos_lines.py — till lines with refunded combos fixed (docs/README.md ›…, Replace each POS_LINES(alias) with the fixed-lines subquery for that pos_order…, test_bulk_rule_is_pos_lines(), _line(), The one bulk rule (lib/pos_lines.is_bulk: one sales line of 10+ units) in… (+2 more)

### Community 183 - "re"
Cohesion: 0.14
Nodes (13): complete_weeks(), lib/new_products_list.py — which bag types count as this month's NEW PRODUCTS,…, Perfect weeks in ref's month: Sun–Sat weeks with 5+ days in it (the weekly…, _page_month_why(), The Product Performance page's why-it-moved for the slide's month: its "This…, re, New Products uses ONE month for every monthly figure — today's…, test_perfect_weeks() (+5 more)

### Community 184 - "odoo_tabs.py"
Cohesion: 0.10
Nodes (31): _aliases(), _build(), build_rows(), default_window(), _Deriver, _flag_cells(), _fmt(), get_rows() (+23 more)

### Community 185 - "_reveal_page"
Cohesion: 0.50
Nodes (4): Run script-only HTML in an invisible frame (same origin, so it can reach…, Fade the page area back in on a page that has no dashboard frame (password…, _reveal_page(), _run_js()

### Community 186 - "Out-of-stock demand — people, not requests"
Cohesion: 0.29
Nodes (7): Input rows — one per enquiry × product asked for, Keying, Out-of-stock demand — people, not requests, Output block, Periods, Show it as, Tests

### Community 187 - "Ralph loop brief — Footfall and Marketing page"
Cohesion: 0.25
Nodes (7): DATA FACTS (verified 21 Oct 2026), DONE, ESCAPE HATCH, PROJECT RULES (must hold every iteration), Ralph loop brief — Footfall and Marketing page, SELF-CORRECTION, SUB-GOALS (do in order; tick each in notes/footfall_progress.md with the command output that proved it)

### Community 189 - "offer_data.py"
Cohesion: 0.16
Nodes (17): build(), complete_weeks_remaining(), data_rows_count(), fetch_offer_data(), fmt_int(), is_checked(), month_rows(), month_year() (+9 more)

### Community 191 - "oos_callbacks.py"
Cohesion: 0.05
Nodes (66): Out of stock — call back, fixture, match_odoo_bags(), Sum Odoo bags whose product name is the new product's — matched by name prefix…, DataFrame, A till-sales query answered from the local DuckDB snapshot (lib/snapshot.py)…, run_query with a TTL disk cache. Identical to run_query for callers, but a…, run_query_cached() (+58 more)

### Community 193 - "Offers"
Cohesion: 0.32
Nodes (4): _load_json(), Offers, Kenya offers per day (each day reads its own month's bags_offer_source file) +…, {mkt: {BAG: [text]}} for Sinza / Uganda from offers_monthly.csv.

### Community 194 - "Bag Tracking"
Cohesion: 0.33
Nodes (5): Bag Tracking, Page, Prices, Stock, The bags

### Community 198 - "shops_efficiency.py"
Cohesion: 0.09
Nodes (20): apply_odoo(), apply_walkins(), compute_period(), compute_regions(), fmt_pct(), load(), _metric(), metric_byshop() (+12 more)

### Community 200 - "shop_stock_levels.py"
Cohesion: 0.09
Nodes (42): bag_categories(), buffer_stock(), build(), _clamp(), dispatch_shop(), fit(), grand_total(), leads() (+34 more)

### Community 203 - "offer_picking.py"
Cohesion: 0.17
Nodes (15): _build_catalog(), _is_full_price(), _next_month(), bag(), offer_picking.py…, Letters and digits only, so 'CODE3' meets 'CODE 3' and 'FANNYPACK(N)' meets…, {_staff_key(catalogue bag type): staff price} from staff_prices.json (a 0 = no…, {BAG (upper): official full price} from bag_original_prices.json (fallback). (+7 more)

### Community 204 - "Combos from receipts — running vs self-made"
Cohesion: 0.50
Nodes (4): Combos from receipts — running vs self-made, Inputs, Receipt rule (per receipt), Tests

### Community 205 - "render"
Cohesion: 0.60
Nodes (5): growthData(), render(), drawGrowth(), table(), wf()

### Community 207 - "_load_combos_by_shop"
Cohesion: 0.67
Nodes (4): _load_combos_by_shop(), _from_file(), _nonempty(), Per-shop combo / power-deal view for the panel — built **live from Odoo** via…

### Community 208 - "reject_sales.py"
Cohesion: 0.18
Nodes (14): _assign_price(), _bom_costs(), build(), _category_of(), _norm_cat(), reject_stock.csv → {BAG (upper): {units, colours:{COLOUR: units}}}., (price, flag) from BOM cost — two tiers. flag ∈ {'', 'thin', 'below', 'nobom'}., Write an Excel (xlsx, or CSV fallback) of EVERYTHING on the pricing board —… (+6 more)

### Community 209 - "_seasonality"
Cohesion: 0.33
Nodes (7): Per combo in the 2025 monthly calendar: planned months, actual sales by…, _region_of(), _seasonality(), best_match(), price_of(), _combo_odoo_slots(), Odoo name "Amaya Handbag or Elyse Handbag + Moon Bag or Nizana" → the same…

### Community 212 - "Offers vs Odoo (offer check)"
Cohesion: 0.12
Nodes (15): Bag of the Month (added 6 Dec 2026, user's call), Combos sales (6 Dec 2026), December 2026 result (first run, 6 Dec), December 2026 result (fixed check, 6 Dec evening), Every offer this month, sold or not (6 Dec 2026, user's call), Matching rules, Offers vs Odoo (offer check), Supabase (+7 more)

### Community 213 - "Look and exports (23 Nov 2026, user's call: trial until approved)"
Cohesion: 0.15
Nodes (13): Complete sentences (23 Nov 2026, user's call), Denri brand (23 Nov 2026, user's call), Every offer/combo/post suggestion says what drives it (23 Nov 2026, user's call), Exports: one set of slide pictures, three files (23 Nov 2026, user's call), Kenya Insight explained (23 Nov 2026, user's call), Look and exports (23 Nov 2026, user's call: trial until approved), Offers working, counted in full (23 Nov 2026), Walk-ins and WhatsApp, week by week (23 Nov 2026, user's call) (+5 more)

### Community 216 - "load_catalog"
Cohesion: 0.50
Nodes (4): catalog_rows(), load_catalog(), [{colour, category, name, bag}] in sheet order, from product_catalog.csv., [header] + [[COLOUR, CATEGORY, PRODUCT NAME, BAG TYPE], …] — the label columns…

### Community 218 - "Slide 2: Did new followers sell bags? (Kenya)"
Cohesion: 0.29
Nodes (7): Follower test: does a new follower become a sale? (23 Nov 2026, user's call), Foot traffic band (22 Nov 2026, user's call), Kenya: insight and recommendation read the band with the chart (23 Nov 2026, user's call), Slide 2: Did new followers sell bags? (Kenya), Slide 2b: Followers vs sales, Sinza and Uganda (23 Nov 2026, user's call), What it found first (22 Nov 2026), WhatsApp buyers by source (23 Nov 2026, user's call)

### Community 219 - "base_name"
Cohesion: 0.25
Nodes (9): base_name(), dispatch_by_product_shop(), _num(), The catalogue key for an Odoo product name: norm() without the "[REJECT]" tag…, {NORM(product): {SHOP: bags}} of POS bag sales in [start, end]; None if DB…, {NORM(product): {SHOP: bags distributed in}} from combined_distribution.sql's…, {NORM(product): {SHOP: on-hand}} live, Kenya shops + Sinza (DAR) + Uganda (UG)., sales_by_product_shop() (+1 more)

### Community 221 - "main.py"
Cohesion: 0.09
Nodes (23): http_server, lib — shared data-access for the marketing dashboard (Postgres migration).…, ensure_firewall_rule(), free_port(), get_lan_ip(), _is_quota_error(), _is_transient(), A one-off network hiccup worth an immediate retry — a Google Sheets read… (+15 more)

### Community 224 - "bags_on_offer.py"
Cohesion: 0.08
Nodes (26): _bag_tiers(), _base_windows(), _build_period(), _custom_range(), fmt(), inject(), main(), _new_products() (+18 more)

### Community 225 - "colours.py"
Cohesion: 0.36
Nodes (7): ({BAG: units}, {BAG: {colour: units}}) at CBD/Stock., warehouse_stock(), family(), _load(), _norm(), lib/colours.py — colour FAMILY of a product (Brown, Black, Red, Beige, Grey,…, Colour family for a product name (Odoo or sheet spelling; "[REJECT]" ignored).…

### Community 232 - "_read_offers"
Cohesion: 0.40
Nodes (5): Offer type summary (matrix), Load the downloaded copy: ({BAG: {category, price, offer}}, locked?)., {BAG (upper): {category, price, offer}} → (offers, source), from…, _read_offers(), _read_offers_cache()

### Community 240 - "load_posts"
Cohesion: 0.67
Nodes (4): load_posts(), num(), tally(), ({BAG: [kenya, outside]} last week, {BAG: [kenya, outside]} this month) from…

### Community 241 - "_combo_norm_option"
Cohesion: 0.15
Nodes (14): _build_sheet_slots(), _combo_norm_option(), _combo_sheet_slots(), combos_by_shop(), _norm(), _tokmatch(), _cur_tier(), _month_slots() (+6 more)

### Community 245 - "test_combos_fixes.py"
Cohesion: 0.17
Nodes (4): self_made_combos, Self-made combos page fixes (docs/self-made-combos.md). Run: python -m pytest…, Tests for the poster-sourced deals (deals_kenya.csv →…, test_month_not_in_csv_has_no_deals_and_no_sheet_read()

### Community 246 - "_combo_button_usage"
Cohesion: 0.14
Nodes (11): _combo_button_usage(), _matches_sheet(), _opt_close(), Two normalised slot options name the same bag, loosely: equal ignoring spaces…, Same slot count and every slot overlaps under SOME pairing (any order: the…, The sheet label this Odoo combo maps to, or None if it isn't on the sheet.…, Per running combo: units rung through the combo button (Odoo) vs the sheet's…, _slots_fit() (+3 more)

## Knowledge Gaps
- **283 isolated node(s):** `The rule`, `Steps`, `Preventing it`, `graphify`, `Python environment` (+278 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1290 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **41 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `run_query()` connect `run_query` to `month_extras.py`, `lib/receipt_combos.py`, `stock.py`, `foot_traffic.py`, `csv`, `test_offers_odoo.py`, `product_performance.py`, `fetch_posting_data`, `runway_bags.py`, `bag_tracking.py`, `type_fn`, `lib`, `chronos_train.py`, `new_products.py`, `build_payload`, `shop_breakdown`, `weekly_report.py`, `product_targets.py`, `is_bulk`, `oos_callbacks.py`, `shop_requests.py`, `lib/weekly_sales.py`, `shops_efficiency.py`, `forward_projections.py`, `shop_stock_levels.py`, `_enrich_deals`, `_seasonality`, `offer_check.py`, `self_made_combos.py`, `db.py`, `weekly_combos.py`, `build`, `shop_launch.py`, `generators/bag_signals.py`, `snapshot.py`, `why_moved.py`, `_combo_button_usage`, `data`, `fetch`, `build`?**
  _High betweenness centrality (0.051) - this node is a cross-community bridge._
- **Why does `Shops & Regions (doc — source of truth)` connect `Bags on offer vs not on offer` to `Denri Africa Dashboard Design System (skill)`, `Self-made combos vs running combos (doc)`, `self_made_combos.py`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Why does `Monthly Report (doc)` connect `Self-made combos vs running combos (doc)` to `Bags on offer vs not on offer`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **What connects `The rule`, `Steps`, `Preventing it` to the rest of the system?**
  _283 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `month_extras.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0707070707070707 - nodes in this community are weakly interconnected._
- **Should `laya.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12666666666666668 - nodes in this community are weakly interconnected._
- **Should `lib/receipt_combos.py` be split into smaller, more focused modules?**
  _Cohesion score 0.058126619770455384 - nodes in this community are weakly interconnected._