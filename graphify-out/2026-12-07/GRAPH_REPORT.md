# Graph Report - Marketing_dashboard  (2026-12-07)

## Corpus Check
- 263 files · ~1,415,814 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 24 file(s) not represented in the graph (top: .csv 17, (none) 2, .toml 1)

## Summary
- 3269 nodes · 6634 edges · 214 communities (170 shown, 44 thin omitted)
- Extraction: 97% EXTRACTED · 3% INFERRED · 0% AMBIGUOUS · INFERRED: 213 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `45649d52`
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
- signals
- Denri Africa Dashboard Design System (skill)
- v5_theme.js
- name_match.py
- bare_minimum setting (weekly target floor)
- test_offers_odoo.py
- product_performance.py
- _read_offer_analysis
- fetch_posting_data
- push_planner.py
- Ut
- le
- history.py
- sticky_controls.js
- publish.py
- norm
- New Products Analytics (doc)
- ls
- vs
- rs
- Dashboard Menu Docs (spec index)
- oos_callbacks.py
- anime.umd.min.js
- report_period.py
- timed_offers.py
- streamlit_app.py
- datetime
- monthly_report.py
- report_month.py
- chronos_train.py
- fetch_new_products_data
- build_payload
- Shops Efficiency Tracking spec doc
- lib/weekly_sales.py
- test_fixC_sql.py
- bag_key_fn
- page_sidebar.js
- weekly_report.py
- Combos & Power Deals by Shop panel (#combo-shop)
- Laya
- lib/db.py (Supabase session pooler DB access)
- CLAUDE.md
- history.py (read months back)
- je
- marketing_posts.py
- shop_launch.py
- monthly_target_rows
- algorithmic-art skill
- dataviz-charts skill
- scripts/test_receipt_combos.py
- weekly_products.py
- Product / name matching (doc)
- High-End Visual Design skill
- _fetch_monthly_kenya
- _odoo_colour
- _dead_stock_region
- daydream skill (Vault Daydream)
- shop_requests.py
- Shop Stock Levels — min / max per shop, stocks report and next-month preparedness
- explain
- Bags on offer vs not on offer
- TTL disk-cache rationale (.odoo_cache/)
- welcome_screen.js
- reject_variants
- forward_projections.py
- marketing_dashboard.sql
- update_np_weekly_history
- _bucket
- shop_birthdays.py
- kpi_anim.js
- _enrich_deals
- run_query
- why_moved.js
- theme.py
- push_laya.py
- offer_check.py
- test_push_planner.py
- bag_classifier
- os
- weekly_combos.py
- F
- month_rows
- test_stockout_demand.py
- README.md
- safe_int
- build
- signals
- Dashboard Architecture (static HTML + Python generator + injected data block)
- negative_fixes.py
- custom_range.py
- _combo_button_usage
- odoo_marketing.py
- Bag Signals — quant view of each bag (posting · stock · selling)
- test_perf_fixes.py
- current_performance.html
- attach
- Fix merge conflicts (two-machine workflow)
- snapshot.py
- Pricing rule — two tiers (BAND cost cutoff) + hand pins
- why_moved.py
- push_rules.py
- Ralph task — only three sheet tabs left
- Product Performance slides (23 Nov 2026, user's call)
- Bag targets October 2026_3acbad00.md
- main
- build_offer
- Offers
- _analyze_region
- reject_sales_export_302c9b30.md
- PROFILE_README.md
- previous_snapshot.json
- reject_from_db() function
- test_snapshot.py
- actions.py
- fetch
- What the page shows
- _build_sheet_slots
- _q
- month_end.py
- deals
- Product (bag) targets
- start_server
- stock.py
- foot_traffic.py
- data
- contextlib
- denri_mkt_timed_offer* Supabase tables
- timed_offers.py (generator)
- Self-made combos vs running combos (doc)
- beats.py
- .week
- scripts/receipt_combos.py
- Bag signals — quant finance applied to product sales
- Shop Launch
- Shop Stock Levels — November finish (Ralph loop, started 18 Oct 2026)
- Menu 1 Current Performance in the 3-beat layout (preview)
- build
- Footfall and Marketing (21 Oct 2026, user's call)
- Sticky controls — filter bar follows the reader (Ralph loop, started 19 Oct 2026)
- Push Planner (`push_planner.py` → `push_planner.html`, `PP`)
- run.py
- Product Performance — Shop breakdown: progress
- _post_yield
- pandas
- Footfall and Marketing — progress (brief: notes/footfall_ralph_prompt.md)
- followup
- Weekly Report
- is_bulk
- odoo_tabs.py
- _reveal_page
- Out-of-stock demand — people, not requests
- Ralph loop brief — Footfall and Marketing page
- Offer Picking (doc)
- offer_data.py
- test_oos_callbacks.py
- ambiguous_python_import_17686b6faac5
- run_query_cached
- Bag Tracking
- _ft_band
- Chart type switcher (every chart, every menu)
- compute_period
- shop_stock_levels.py
- Combos from receipts — running vs self-made
- render
- offer_picking.py
- weekly_foot.py
- Look and exports (23 Nov 2026, user's call: trial until approved)
- Odoo marketing data audit
- ODOO_MARKETING_AUDIT.md
- Slide 2: Did new followers sell bags? (Kenya)
- test_pp_combo_money.py
- Ralph task — "Out of stock — call back" demand per shop
- main.py
- bags_on_offer.py
- _alignment_region
- test_sheet_reads.py
- online
- master_products
- load_posts
- _combo_norm_option
- _Page
- _opt_close
- _bag_tiers
- current_performance.py
- get_engine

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
- `Buckets` --references--> `bag_classifier()`  [INFERRED]
  docs/bags-on-offer.md → generators/self_made_combos.py
- `The split — by each bag's share of recent sales` --references--> `bag_classifier()`  [INFERRED]
  docs/product-targets.md → generators/self_made_combos.py
- `Inputs (read only — nothing is written to Odoo or the sheet)` --references--> `bag_classifier()`  [INFERRED]
  docs/push-planner.md → generators/self_made_combos.py
- `Sales pace to month end (19 Oct 2026)` --references--> `month_end_lift()`  [INFERRED]
  docs/shop-stock-levels.md → generators/shop_stock_levels.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Multiple menus share product-matching.md as the canonical name-matching reference** — docs_product_matching_doc, docs_self_made_combos_doc, docs_new_products_doc, docs_offer_picking_doc [EXTRACTED 0.95]

## Communities (214 total, 44 thin omitted)

### Community 0 - "month_extras.py"
Cohesion: 0.07
Nodes (50): Corporate orders the shops handle (Odoo Sales quotes paid at the tills) for the…, shop_corporate_from_db(), load_pages(), bag_of(), Posting (PA) + Self-made combos (SMC) + new products, per market and bag type.…, _bags_on_offer(), _block(), build_extras() (+42 more)

### Community 1 - "laya.py"
Cohesion: 0.13
Nodes (20): add_laya(), Laya's second opinion (lib/push_laya) when the model is on this PC; else a…, Answer, _ask(), ask_choice(), ask_yes_no(), available(), _cache_get() (+12 more)

### Community 2 - "lib/receipt_combos.py"
Cohesion: 0.05
Nodes (70): _market_records(), Tanzania (Sinza) & Uganda till receipts → sales in KES (Odoo's rate, lib/fx)…, _fill_units(), _infer(), _power_products(), lib/offer_units.py — units moved per listed offer for a month, from Odoo…, The month's Power Deal products from deals_kenya.csv — Month AND Year (a row…, units() (+62 more)

### Community 3 - "oos_chip.js"
Cohesion: 0.08
Nodes (38): attach(), close(), esc(), form(), go(), iso(), mountPanel(), open() (+30 more)

### Community 4 - "chart_switcher.js"
Cohesion: 0.12
Nodes (35): alpha(), apply(), attach(), axisOpts(), build(), changeTxt(), Chart(), clone() (+27 more)

### Community 5 - "he"
Cohesion: 0.09
Nodes (7): cs, de(), er, get(), he(), Oe(), Ye

### Community 6 - "Kitengela Rejects tracker (timed offer)"
Cohesion: 0.07
Nodes (28): bom_costs.json (offline fallback mirror), build() function (writes xlsx export), _CAT_KEYWORDS fallback rule, offer_picking._read_bom_costs (BOM reader), offer_picking._read_offers (category source), Offline fallback pattern (mirror sheet data to local JSON), Reject Sale (doc: reject_sales.py -> reject_sales.html, RJ), reject_sales_export.csv (fallback export) (+20 more)

### Community 7 - "signals"
Cohesion: 0.09
Nodes (29): action(), _mean(), _phi(), posting_beta(), bag_signals.py — quant signals per product from daily sales + stock (skill:…, The first rule that fits (docs/bag-signals.md › Action)., Pure. daily = {bag: [units per day, oldest first]} over the window (None = not…, Slope of weekly sales on weekly posts for a bag from bag_posts_history.json… (+21 more)

### Community 8 - "Denri Africa Dashboard Design System (skill)"
Cohesion: 0.05
Nodes (41): Card component (base building block), Card entrance animation via CSS @keyframes + animation-fill-mode: both, dashboard-insights (related skill), Data Injection Block pattern (SECTION_DATA_START/END markers), Denri Africa Dashboard Design System (skill), design-taste-frontend (related skill), Design Tokens (colors, typography, spacing), Signature Element — Flowing Border (achievement cards) (+33 more)

### Community 9 - "v5_theme.js"
Cohesion: 0.19
Nodes (25): apply(), contrastOnCanvas(), cutColor(), ensureLink(), fixChipText(), hsl(), hslToRgb(), luminance() (+17 more)

### Community 10 - "name_match.py"
Cohesion: 0.16
Nodes (16): combo_list_slots(), _combo_norm_option(), combo_till_slots(), match_offer(), opt_close(), name_match.py — match a till's combo product name to a combo on the offer list…, One combo slot-option → its distinctive bag token(s), colours/category words…, Offer-list label "AMAYA/ELYSE+MOON/NIZANA" → [ {AMAYA,ELYSE}, {MOON,NIZANA} ]. (+8 more)

### Community 12 - "test_offers_odoo.py"
Cohesion: 0.10
Nodes (21): deals_on(), index(), ke_date(), on_offer_sql(), SQL condition (use it ANDed into a WHERE — Postgres makes it a hash semi-join;…, {(config_id, product_id): [(date_start, date_end, src)]} — deal rows from…, The rule in Python: the ids of the deals that till had that product on that day…, _deal_sales() (+13 more)

### Community 13 - "product_performance.py"
Cohesion: 0.15
Nodes (20): build(), corp(), categories(), corporate_period(), _d(), load_lines(), _market(), _num() (+12 more)

### Community 15 - "fetch_posting_data"
Cohesion: 0.16
Nodes (10): _dead_clear(), fetch_posting_data(), _clear(), _fold_bag_level(), load_dead_thresholds(), Bags whose posts marketing logs only per BAG (the posting sheet's TOTAL row,…, {catalogue name: net units moved INTO the region's shops on/after `since`} from…, Dead-stock clearance for ONE region and ONE period, posted vs not posted × on… (+2 more)

### Community 16 - "push_planner.py"
Cohesion: 0.12
Nodes (24): build_actions(), build_facts(), build_reasons(), _categories(), inject(), _kenya_target(), load_data(), main() (+16 more)

### Community 19 - "history.py"
Cohesion: 0.13
Nodes (21): dotenv, fetch_months(), bucket(), inject(), main(), _num(), history.py — build the dashboard History page from Supabase. Reads the…, psycopg2 numerics come back as Decimal — make them JSON-friendly. Whole numbers… (+13 more)

### Community 20 - "sticky_controls.js"
Cohesion: 0.20
Nodes (15): bind(), embedHost(), headerOf(), init(), initSections(), injectCss(), place(), setPinned() (+7 more)

### Community 21 - "publish.py"
Cohesion: 0.29
Nodes (11): fnmatch, py_compile, changed_files(), git(), group(), is_secret(), main(), publish.py — one-click, VERIFIED publish of the dashboard to GitHub (Streamlit… (+3 more)

### Community 22 - "norm"
Cohesion: 0.23
Nodes (10): build_rows(), _Deriver, _flag_cells(), _fmt(), norm(), _products(), Name key shared by the catalogue and Odoo: upper-case, '.'→space, collapsed…, Labels for an Odoo product the catalogue doesn't know yet, learnt from the… (+2 more)

### Community 23 - "New Products Analytics (doc)"
Cohesion: 0.22
Nodes (8): Monthly Report (doc), Finalized month pin (DENRI_REPORT_MONTH), Response-ladder tag (Update / New Timing / Acknowledge / Collaborate), New Products Analytics (doc), KPI card layout (one card-grid, primary Monthly Sales card), Weekly Performance chart (Week 1 to latest), Python dependencies list (requirements.txt), Postgres source-of-truth migration (off Google Sheets, weekly first)

### Community 27 - "Dashboard Menu Docs (spec index)"
Cohesion: 0.13
Nodes (17): Menu 1: Current Performance, Menu 7: Dashboard Insights, Dashboard Menu Docs (spec index), domharness.js verification shim, google_auth.py (Sheets auth), Rule: correct the .md spec first, then make the code match it, Menu 8: Monthly Report, Menu 2: New Products Analytics (+9 more)

### Community 28 - "oos_callbacks.py"
Cohesion: 0.13
Nodes (25): attach_stock(), in_stock(), stk(), collect(), _date(), _in(), is_combo_request(), load_rows() (+17 more)

### Community 29 - "anime.umd.min.js"
Cohesion: 0.13
Nodes (7): ce(), ii(), ns, ri, si, St(), ts()

### Community 30 - "report_period.py"
Cohesion: 0.11
Nodes (20): dataclasses, active(), _d(), from_argv(), full_week(), load(), make(), Period (+12 more)

### Community 31 - "timed_offers.py"
Cohesion: 0.17
Nodes (14): _bags_from_file(), _campaign_offer(), _day(), _deal_flags(), _derive_month(), load_config(), _norm_offer(), timed_offers.py… (+6 more)

### Community 32 - "streamlit_app.py"
Cohesion: 0.07
Nodes (29): cache_resource, SCRIPT_TIMEOUT = 600s config, fragment, hashlib, html, _bg_done_msg(), _bg_jobs(), _bg_rebuild() (+21 more)

### Community 33 - "datetime"
Cohesion: 0.07
Nodes (44): One-off: restore August's Offer Type figures into monthly_report_history.json…, calendar, collections, csv, datetime, Per-shop combo-button chips (red when < half best-in-region), Shop -> Region table, functools (+36 more)

### Community 34 - "monthly_report.py"
Cohesion: 0.05
Nodes (40): _bag_stock(), _cause(), _collect_comments(), _combo_bags(), esc(), fmt(), _garr_line(), gnum() (+32 more)

### Community 35 - "report_month.py"
Cohesion: 0.08
Nodes (37): count_complete_weeks_in_month(), month_window(), date, First → last calendar day of the LIVE month (today's month; see…, count_complete_weeks_in_month(), Count Mon–Sun weeks in the reporting month that have ≥5 days falling within it., load_targets(), {BAG: target units} for the month from product_targets_<YYYY-MM>.csv (built… (+29 more)

### Community 36 - "chronos_train.py"
Cohesion: 0.13
Nodes (27): daily_bags(), inject(), inject_train(), main(), forecast(), chronos_preview.py…, Put `data` into the page as `const <name>` between the <marker>_START/END…, The latest chronos_train.py results, if it has been run. (+19 more)

### Community 37 - "fetch_new_products_data"
Cohesion: 0.16
Nodes (16): fetch_new_products_data(), _apply_stock(), _bag_post_rows(), _post_lookup(), _key(), _keyed(), _np_week_bags(), odoo_product_bags() (+8 more)

### Community 38 - "build_payload"
Cohesion: 0.09
Nodes (24): _self_made_combos(), _attr_bag_names(), build_payload(), _anchor_sunday(), _combo_bags(), _fill_from_odoo(), _groups(), _match_bag() (+16 more)

### Community 39 - "Shops Efficiency Tracking spec doc"
Cohesion: 0.20
Nodes (10): Market Split convention (Kenya vs Sinza vs Uganda), Menu 6: Shops Efficiency Tracking, combos_by_shop.json 15-minute reuse cache, Shops Efficiency Tracking spec doc, KENYA_SHOPS list (16 Kenya shops), _load_combos_by_shop() function, shops_dispatch.py generator (Odoo dispatch/receiving/sold JSON), shops_efficiency.html page (+2 more)

### Community 40 - "lib/weekly_sales.py"
Cohesion: 0.15
Nodes (24): _bags_between(), _corporate(), _fmt(), _gone(), _kes(), _lw(), _n(), _pct() (+16 more)

### Community 41 - "test_fixC_sql.py"
Cohesion: 0.28
Nodes (11): pytest, _bind(), _corp_db(), _dist_db(), Fix batch C (Nov 2026): SQL rules run on fake rows in DuckDB (no Odoo needed)…, _read(), test_combined_distribution_keeps_identical_moves_but_collapses_two_sources(), test_corporate_bags_instalments_add_up_to_whole_invoice() (+3 more)

### Community 42 - "bag_key_fn"
Cohesion: 0.15
Nodes (17): build(), Append last week's posts + sales per bag (one row per Sun–Sat week) — feeds the…, _save_history(), _odoo_post_check(), (start, end) → {bag: {"clicks", …}} website WhatsApp taps, one Odoo pull per…, _wa_taps(), get(), bag_posts() (+9 more)

### Community 43 - "page_sidebar.js"
Cohesion: 0.35
Nodes (12): behaviour(), embedHost(), esc(), init(), injectCss(), parentScroller(), pin(), refresh() (+4 more)

### Community 44 - "weekly_report.py"
Cohesion: 0.12
Nodes (7): field(), kes_m(), proj_field(), weekly_report.py — the weekly marketing report as slides (Headline / Graph /…, KES 36,769,357 → 'KES 36.8M'., A one-line value from PERF / PROJ (` name: <json>,`); the first match (PERF…, Same as field() but from the PROJ block only.

### Community 45 - "Combos & Power Deals by Shop panel (#combo-shop)"
Cohesion: 0.29
Nodes (7): Combos & Power Deals by Shop panel (#combo-shop), compute_period() function (emits pushDetail per period), Deal of the Week — Tier 2 (latest 2-week window) shop-scoped view, DenriTableFilter reusable filter bar component, DOW_MIRROR expansion (Starmall to Hazina/Hilton/KTDA), odoo_stock_levels() function, Push via filter (None / power deal / deal of the week tag)

### Community 46 - "Laya"
Cohesion: 0.27
Nodes (6): _bucket(), _clamp(), Laya, Probabilities over `options` for each state (one batch)., One loaded model. Use the module functions below (they share one instance)., softmax()

### Community 47 - "lib/db.py (Supabase session pooler DB access)"
Cohesion: 0.40
Nodes (5): lib/db.py (Supabase session pooler DB access), lib/db.run_query (shared connection reuse per subprocess), offer_data.build (batched Sheets range fetch), Refresh Performance (shared connection reuse, batched Sheets reads), Supabase session pooler host rule (direct host is IPv6-only)

### Community 49 - "history.py (read months back)"
Cohesion: 0.33
Nodes (7): denri_mkt_* Supabase tables, history.html page, history.py (read months back), month_end.py (freezes a month), push_to_supabase.py (write months), Resilience fallback: history.py leaves existing page data untouched if Supabase unreachable, supabase_migration.py (schema)

### Community 51 - "marketing_posts.py"
Cohesion: 0.16
Nodes (21): _bag_category(), _category(), daily(), _date(), is_bag_level(), _load_backup(), _num(), parse() (+13 more)

### Community 52 - "shop_launch.py"
Cohesion: 0.12
Nodes (26): build(), _add(), launch_curve(), _cfg(), _day_expr(), first_sale(), kenya_posts(), load_categories() (+18 more)

### Community 53 - "monthly_target_rows"
Cohesion: 0.14
Nodes (13): fetch_monthly_target(), (bag target, sheet sales, targets found). Column C = the month's bag targets…, fetch_target(), (bag target, sheet sales, targets found) — column C = the month's bag targets…, monthly_target_rows(), monthly_target_sheet_rows(), MONTHLY_TARGET rows with column C = the bag's target from Odoo (docs/product-…, MONTHLY_TARGET rows from the sheet — or, when Google can't be read (no login on… (+5 more)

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
Cohesion: 0.05
Nodes (63): New Products slides (23 Nov 2026, user's call), _offer_bagtypes_by_region(), On-offer bag types per region, read from self_made_combos.html's SMC block:…, fn(), gender(), names(), Upper-cased bag types from new_products.txt in file order ([] = no new…, generator() (+55 more)

### Community 58 - "Product / name matching (doc)"
Cohesion: 0.25
Nodes (9): match_odoo_bags [S_0] internal-reference prefix fix, Combo component attribution (combo_product_attribute_values, ast.literal_eval), Deals matcher _match (_full/_rooted/_stock_match, DEAL_ALIASES), Product / name matching (doc), match_odoo_bags prefix matcher ([S_0] fix), Net returns rule (qty <> 0, subtract refunds), Normalisation rules (upper-case, strip ref prefix, exclude combos/non-sellable stock), Deal enrichment & name matching (_enrich_deals / _match) (+1 more)

### Community 59 - "High-End Visual Design skill"
Cohesion: 0.40
Nodes (5): Creative Variance Engine (vibe/layout archetypes), Double-Bezel Card Architecture, Glassmorphism recipe, Motion Requirements (custom cubic-bezier, GPU-safe transforms), High-End Visual Design skill

### Community 60 - "_fetch_monthly_kenya"
Cohesion: 0.23
Nodes (12): _fetch_monthly_kenya(), _fetch_sinza_monthly(), _fetch_uganda_monthly(), _mmp_key(), _ms_key(), Monthly Kenya figures for the S1 KPI cards. MONTHLY_MARKETING_POST: sum col E…, MONTHLY_SALES: colour=A(0), product_name=B(1), MONTHLY_MARKETING_POST: colour=A(0), product_name=C(2) (+4 more)

### Community 61 - "_odoo_colour"
Cohesion: 0.22
Nodes (9): _odoo_colour(), ({PRODUCT: {SHOP CODE: units}}, {PRODUCT: {SHOP CODE: [[colour, units], …]}})…, The colour as the product itself is named — the product name minus its bag…, shop_sales(), warn(), _aliases(), odoo_name(), {NORM(odoo name): NORM(sheet name)} from product_aliases.csv — products Odoo… (+1 more)

### Community 62 - "_dead_stock_region"
Cohesion: 0.29
Nodes (7): _dead_stock_region(), pct(), summarise(), _dead(), True only for a genuine MONTHLY_MARKETING_POST product row (colour A, name C)., Dead Stock Accountability for one region, one period (month or week). Dead…, _real_mmp()

### Community 63 - "daydream skill (Vault Daydream)"
Cohesion: 0.50
Nodes (4): Daydream Architecture (orchestrator + Sonnet synthesis + Haiku critique), Gwern's LLM Daydreaming (inspiration source), history.json dedup tracking file, daydream skill (Vault Daydream)

### Community 64 - "shop_requests.py"
Cohesion: 0.19
Nodes (16): _d(), _f(), _match(), _offers(), _pct(), production(), lib/shop_requests.py — what each shop REQUESTED in the Odoo dispatch module…, Offers lookup (Kenya) — or None when the offer data can't be loaded. (+8 more)

### Community 65 - "Shop Stock Levels — min / max per shop, stocks report and next-month preparedness"
Cohesion: 0.11
Nodes (18): Bag health (by bag, 18 Oct 2026), Data, Each shop's monthly need per bag ("the way we did the targets"), Min / Max (per shop, per bag — colours folded; colours on hover), Next month (preparedness) — from the 15th, November preparedness — shops only vs with CBD + VLD (buffer stock, 18 Oct 2026), Page, Product rating and core 5 vs other 13 categories (18 Oct 2026) (+10 more)

### Community 66 - "explain"
Cohesion: 0.29
Nodes (7): explain(), _fmt_d(), offer_days(), Start-of-week stock, units dispatched in, biggest delivery, days in stock for…, {period: {BAG: {...}}} — for EVERY bag sold in Kenya in the period: Kenya walk-…, {lw, pw, lwNb, pwNb, head, lines:[[group, dir, text]]} for bag b in market mkt…, week_stock()

### Community 67 - "Bags on offer vs not on offer"
Cohesion: 0.10
Nodes (20): Bag of month row and Odoo monthly offers (6 Dec 2026, user's call), Bags on offer vs not on offer, Buckets, Corporate-lead till orders, Counted by how it was sold, Laptop sleeves are bags (27 Sep 2026), Layout (laptop / tablet / phone), Period selector (Monthly / Weekly / Last week / Custom) (+12 more)

### Community 68 - "TTL disk-cache rationale (.odoo_cache/)"
Cohesion: 0.67
Nodes (3): DENRI_FORCE_FRESH=1 env var, lib/db.run_query_cached() TTL disk cache, TTL disk-cache rationale (.odoo_cache/)

### Community 70 - "reject_variants"
Cohesion: 0.17
Nodes (13): kenya_stock_by_bag(), _parse_colour(), {BAG_UPPER: category} — the bag's category label only, from the product…, {BAG_UPPER: units} — physical stock summed per BAG TYPE from a repo CSV's UNITS…, First primary colour token found in a name (longest-first), Title-cased; '' if…, Word tokens, plural 's' trimmed, so 'MOON BAGS' and 'Moon Bag Black' share…, Per-[REJECT]-product variant rows for a name-filtered offer, for the filterable…, {BAG_UPPER: {stock, category}} for the configured bags. STOCK is LIVE Kenya… (+5 more)

### Community 71 - "forward_projections.py"
Cohesion: 0.07
Nodes (28): inject(), _floor_for(), fmt_opt_pct(), fmt_pct(), _inject(), odoo_weekly_breakdown(), _orow(), forward_projections.py… (+20 more)

### Community 72 - "marketing_dashboard.sql"
Cohesion: 0.32
Nodes (11): denri_mkt_combo_requests, denri_mkt_combo_sales, denri_mkt_monthly, denri_mkt_new_products, denri_mkt_offers, denri_mkt_self_made_summary, denri_mkt_timed_offer_bags, denri_mkt_timed_offer_days (+3 more)

### Community 73 - "update_np_weekly_history"
Cohesion: 0.25
Nodes (8): _np_perfect_week_index(), _np_week_start(), Ordinal among the month's perfect weeks (>=5 days in month), so the first FULL…, Snapshot each Sun–Sat week (sales, Kenya/Outside posts) into…, update_np_weekly_history(), complete_weeks(), Perfect weeks in ref's month: Sun–Sat weeks with 5+ days in it (the weekly…, test_perfect_weeks()

### Community 74 - "_bucket"
Cohesion: 0.17
Nodes (14): _acc(), _bucket(), build_compare(), _cmp_lines(), _days(), _deal_days(), _kenya_net_moves_since(), _offer_compare() (+6 more)

### Community 75 - "shop_birthdays.py"
Cohesion: 0.14
Nodes (24): by_shop(), _entry(), for_shop(), in_month(), _key(), load(), next_up(), _on() (+16 more)

### Community 76 - "kpi_anim.js"
Cohesion: 0.60
Nodes (5): count(), fmt(), key(), parse(), scan()

### Community 77 - "_enrich_deals"
Cohesion: 0.06
Nodes (29): _as_day(), dow_tier_weeks(), _enrich_deals(), _match(), _full(), _full_of(), _tdigit(), _tier_agg() (+21 more)

### Community 78 - "run_query"
Cohesion: 0.10
Nodes (24): bags_between(), BAGS_SOLD_TOTAL for start..end (Nairobi days), or None when Postgres can't be…, _bag_revenue(), _bag_revenue_range(), _corporate_bags(), _corporate_failed(), _corporate_lines(), _range_totals() (+16 more)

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
Cohesion: 0.11
Nodes (35): Supabase, _botm(), _check_combo(), _check_single(), _dates(), _day(), _fmt(), _key() (+27 more)

### Community 83 - "test_push_planner.py"
Cohesion: 0.18
Nodes (18): add_peers(), _days_back(), facts(), The facts for one bag in one market. daily {iso date: units} over the last…, Adds peerPerDay / peerPrice / peerCount to every row: the median pace and price…, day(), Tests for lib/push_rules.py (the Push Planner's pure logic). Run: python -m…, ISO date n days before END (0 = END). (+10 more)

### Community 84 - "bag_classifier"
Cohesion: 0.13
Nodes (20): Regenerate, _add_noffer_posts(), per_bag(), _add_oos(), bag_classifier(), infer(), _norm(), _bags_not_on_offer() (+12 more)

### Community 85 - "os"
Cohesion: 0.06
Nodes (32): _posts(), MONTHLY / WEEKLY_MARKETING_POST rows, or ([], []) if the sheet can't be read., new_products.py — the New Products page (spec: docs/new-products.md). New…, _mkt_perfect_week_index(), _mkt_week_label(), posting_yields.py…, Ordinal of d's Sun–Sat week within the month, counting every week that has at…, vals = {kenya,sinza,uganda} %; sig = [kenya_posts, sinza_posts, uganda_posts]. (+24 more)

### Community 86 - "weekly_combos.py"
Cohesion: 0.09
Nodes (36): _apply_receipt_offers(), _fx_per_ksh(), {"TSh": TZS per KES, "USh": UGX per KES} — Odoo's rates (lib/fx); Sinza /…, Kenya's combosGoal for a Sinza / Uganda market, from receipts: last month's…, {prev, cur}: the till's Odoo monthly target (KES + bags) vs what it sold (bags;…, Sinza & Uganda: when offers_monthly.csv lists the month's offers, the region…, _region_goal(), _till_targets() (+28 more)

### Community 87 - "F"
Cohesion: 0.15
Nodes (24): action(), context(), (code, plain sentence, units at stake, confidence 0..1) for one bag × market.…, What the reasons need beyond one row: Kenya pace per bag, the on-offer sellers…, Every reason that applies to a not-moving bag, each {code, label, text} with…, reasons(), codes(), F() (+16 more)

### Community 88 - "month_rows"
Cohesion: 0.29
Nodes (7): month_rows(), month_year(), _offer_tables(), The year of the latest `month_name` on or before `ref` (default: the live…, The rows of an offers CSV (offers_monthly.csv / deals_kenya.csv) for that month…, The month's offer tables in the old COMBOS-sheet shape ([headers], [rows…,…, test_offer_csv_rows_match_the_year()

### Community 89 - "test_stockout_demand.py"
Cohesion: 0.14
Nodes (23): aggregate(), attach_stock(), collect(), _in(), stockout_demand.py — distinct people who asked for each product while it was…, Add each shop's on-hand to an aggregate() block, in place: [shop, people]…, {period: (start, end)} for the dated periods. month_window = (first, last day)…, {period: {key: {shop: set(person)}}}. key_fn(product) → the page's bag key, or… (+15 more)

### Community 90 - "README.md"
Cohesion: 0.17
Nodes (7): Agent skills — retail analytics, Test a skill, Use in another project, Deliver, Sales-share targets per product, Steps, Tests

### Community 91 - "safe_int"
Cohesion: 0.17
Nodes (20): _bag_level_bags(), _build_no_convert(), _fetch_sinza_weekly(), _fetch_uganda_weekly(), _fetch_weekly_kenya(), _fetch_weekly_region(), fmt_int(), _is_checked() (+12 more)

### Community 92 - "build"
Cohesion: 0.06
Nodes (41): actions(), build(), agg(), week_tot(), num(), pearson(), footfall_marketing.py — Footfall and Marketing page (spec: docs/footfall-…, What we can do' — by rule (docs/footfall-marketing.md › Actions). Each names a… (+33 more)

### Community 93 - "signals"
Cohesion: 0.17
Nodes (16): action(), _mean(), _phi(), posting_beta(), The first rule that fits (docs/bag-signals.md › Action)., Pure. daily = {bag: [units per day, oldest first]} over the window (None = not…, Slope of weekly sales on weekly posts for a bag from bag_posts_history.json…, _sd() (+8 more)

### Community 94 - "Dashboard Architecture (static HTML + Python generator + injected data block)"
Cohesion: 0.40
Nodes (5): DATA_START/DATA_END comment marker injection pattern, build_all.py (rebakes every page), Dashboard Architecture (static HTML + Python generator + injected data block), .github/workflows/refresh.yml CI workflow, shell.html (sidebar nav frame, loads each page into an iframe)

### Community 95 - "negative_fixes.py"
Cohesion: 0.08
Nodes (35): argparse, _negfix(), Stock record accuracy per shop for every period (docs/shops-efficiency.md ›…, bags_sold(), block(), by_shop(), _date(), _int() (+27 more)

### Community 96 - "custom_range.py"
Cohesion: 0.19
Nodes (14): block(), from_argv(), label(), load(), month_share(), path(), Per-page Custom period: the From – To dates a page was last built for. Each…, (from, to) dates for the page's Custom period, or None. Swapped if reversed;… (+6 more)

### Community 97 - "_combo_button_usage"
Cohesion: 0.29
Nodes (5): Three countries, one page (9 Oct 2026), _combo_button_usage(), _matches_sheet(), The sheet label this Odoo combo maps to, or None if it isn't on the sheet.…, Per running combo: units rung through the combo button (Odoo) vs the sheet's…

### Community 98 - "odoo_marketing.py"
Cohesion: 0.22
Nodes (12): followers_daily(), _q(), lib/odoo_marketing.py — marketing data the Odoo "Marketing OS" app keeps (spec:…, [{week (Monday), sessions, users, orders, revenue, carts, checkouts, abandoned,…, {week ISO: {"site": {orders, bags, kes}, "people": {…}}}., Shopify title → bag key, via the dashboard's bag key: the longest run of words…, ({bag: {"clicks", "visitors", "colours": {colour: clicks}}}, combo_clicks,…, [{market, platform, date, followers, newFollows, reach, views}] oldest first… (+4 more)

### Community 99 - "Bag Signals — quant view of each bag (posting · stock · selling)"
Cohesion: 0.40
Nodes (4): Action (first rule that fits), Bag Signals — quant view of each bag (posting · stock · selling), Page, Per bag

### Community 100 - "test_perf_fixes.py"
Cohesion: 0.17
Nodes (11): No target in Odoo yet (e.g. 1 December), _tgt(), glob, (total units, info) — the month's Odoo target units. When Odoo has only the KES…, total_for(), _fake_targets(), Current Performance audit fixes (26 Nov 2026): month split of the Sun–Sat week,…, test_total_for_qty_wins_and_no_target_is_none() (+3 more)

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
Cohesion: 0.23
Nodes (12): _age_min(), _cleanup(), fresh_meta(), _meta(), _p(), query(), lib/snapshot.py — local DuckDB snapshot of the tills (docs/README.md › DuckDB…, The snapshot to read, refreshing it first when it's too old; None if there's… (+4 more)

### Community 105 - "Pricing rule — two tiers (BAND cost cutoff) + hand pins"
Cohesion: 0.33
Nodes (6): "Below cost" flag, "No BOM" flag, "Pinned" flag, Pricing rule — two tiers (BAND cost cutoff) + hand pins, reject_overrides.json (hand-pinned prices), "Thin" margin flag

### Community 106 - "why_moved.py"
Cohesion: 0.06
Nodes (52): why_moved(), _load_shop_regions(), Shop → Region from docs/shop-regions.md (lib/shop_regions); the built-in…, build_period(), distributed_in(), main(), q(), month_window() (+44 more)

### Community 107 - "push_rules.py"
Cohesion: 0.08
Nodes (26): Actions (one per bag × market, then ranked), _cover_txt(), _kind(), moves(), _n(), not_moving(), posting_median(), rank() (+18 more)

### Community 108 - "Ralph task — only three sheet tabs left"
Cohesion: 0.40
Nodes (4): Added mid-task (user), Monthly inputs (user uploads), Ralph task — only three sheet tabs left, Steps (verify each)

### Community 109 - "Product Performance slides (23 Nov 2026, user's call)"
Cohesion: 0.22
Nodes (9): The total, A. Bag of the Month: week by week vs the whole month, B. Top-selling bags: the top 10 moving and the 5 stuck, C. Top 5 categories: best and weakest bags, D. Male vs female bags (23 Nov 2026, user's call), E. Who buys: women vs men (23 Nov 2026, user's call), Product Performance slides (23 Nov 2026, user's call), corporate() (+1 more)

### Community 110 - "Bag targets October 2026_3acbad00.md"
Cohesion: 0.50
Nodes (3): Sheet: Bag targets, Sheet: Inputs, Sheet: Method

### Community 111 - "main"
Cohesion: 0.40
Nodes (6): main(), month_split(), date, The Sun–Sat week containing `ref` (defaults to today) — matches the dashboard's…, This Sun–Sat week cut at the month change, through `today`: ((this month's…, week_window()

### Community 112 - "build_offer"
Cohesion: 0.10
Nodes (16): build_offer(), _name_sql(), odoo_list_price(), odoo_offer_price(), offer_kenya_posts(), post_window(), _price_sql(), Window label: "6 Nov 2026", "17–21 Aug 2026", "25 Oct – 07 Nov 2026". (+8 more)

### Community 113 - "Offers"
Cohesion: 0.24
Nodes (6): _load_json(), Offers, Kenya offers per day (each day reads its own month's bags_offer_source file) +…, {mkt: {BAG: [text]}} for Sinza / Uganda from offers_monthly.csv., {BAG: {"now", "full", "lines", "days"}} — the Kenya price a bag is selling at:…, selling_prices()

### Community 114 - "_analyze_region"
Cohesion: 0.50
Nodes (4): _analyze_region(), STOCK_LEVELS: colour=A(0), product_name=C(2), Runs all three posting sections for one region. sales_col – column index in…, _sl_key()

### Community 119 - "test_snapshot.py"
Cohesion: 0.60
Nodes (4): _live_up(), _norm(), lib/snapshot.py must give the same answers as live Postgres (docs/README.md ›…, test_snapshot_matches_live()

### Community 121 - "actions.py"
Cohesion: 0.09
Nodes (43): _audit(), available(), carried_over(), _connect(), followups(), get_setting(), _jsonable(), date (+35 more)

### Community 122 - "fetch"
Cohesion: 0.08
Nodes (34): _archived_source(), _as_date(), _build_period(), fetch(), cat_tier(), classify(), classify_for(), combo_slots() (+26 more)

### Community 123 - "What the page shows"
Cohesion: 0.15
Nodes (13): 1. Bag of the Week / Month, 2. Top-selling bags — % share, 2b. Shop breakdown (22 Oct 2026, user's call), 3. Categories — % share, 3b. Top 5 categories — best & weakest bags (16 Oct 2026, user's call), 4. Colours — % share, Bulk orders, Data (+5 more)

### Community 124 - "_build_sheet_slots"
Cohesion: 0.50
Nodes (4): _build_sheet_slots(), _month_slots(), [(label, slots)] for each running combo on the offer sheet (skips the TOTAL…, [(label, slots)] for that month's Kenya running combos (offers_monthly.csv, no…

### Community 125 - "_q"
Cohesion: 0.19
Nodes (14): odoo_bag_daily_value(), odoo_bag_prices(), odoo_bulk_lines(), odoo_daily_kenya(), odoo_window_sales(), _ok(), _q(), Does this row count for the current offer? An Odoo campaign: its own till ×… (+6 more)

### Community 126 - "month_end.py"
Cohesion: 0.21
Nodes (10): main(), node_check(), Run the sticky-controls checks on every wired page and print the markdown…, main(), month_end.py — the end-of-month archival routine.…, YYYY-MM to archive. Explicit DENRI_REPORT_MONTH wins; otherwise the month that…, run(), target_month() (+2 more)

### Community 127 - "deals"
Cohesion: 0.20
Nodes (12): {BAG: {"days": [{d, name, was, now, units, today}], "offerDays", "offerUnits",…, _timed_offer_history(), canon(), _odoo_dow(), The month's Deals of the Week from Odoo (lib/odoo_deals; label 'Deals of the…, month_offers(), The month's offers: Odoo's deals from odoo_deals.FROM (Nov 2026), else the…, campaigns() (+4 more)

### Community 128 - "Product (bag) targets"
Cohesion: 0.29
Nodes (7): A month with only a KES target in Odoo (November 2026), Estimated targets — the method without Odoo's total (16 Oct 2026, user's call), No zero targets, Output columns, Product (bag) targets, The split — by each bag's share of recent sales, Used as the monthly bag target (from October 2026)

### Community 130 - "start_server"
Cohesion: 0.33
Nodes (6): start_server(), copyfile(), end_headers(), finish(), handle_one_request(), _json()

### Community 131 - "stock.py"
Cohesion: 0.13
Nodes (22): build(), _cfg(), _colour(), _folder(), canon(), _moves(), Odoo product name → the dashboard's bag name (Offer Picking's _build_catalog…, odoo_stock_levels() (+14 more)

### Community 132 - "foot_traffic.py"
Cohesion: 0.24
Nodes (12): _day_list(), market(), _pct(), DataFrame, date, lib/foot_traffic.py — the Denri dashboard's Foot Traffic page figures, per…, Sinza → TZ, Uganda → UG, every other shop → KE (footfall Location or WhatsApp…, One row per shop-day: visitors (NaN = not counted) beside the order types, with… (+4 more)

### Community 133 - "data"
Cohesion: 0.17
Nodes (16): _live_bags(), {BAG (upper): official full price} from bag_original_prices.json (fallback)., _read_bag_prices(), _load_combos_by_shop(), _from_file(), _nonempty(), load_dispatch(), Per-shop combo / power-deal view for the panel — built **live from Odoo** via… (+8 more)

### Community 145 - "timed_offers.py (generator)"
Cohesion: 0.09
Nodes (22): month_end.py (rollover archiver), monthly_report_history.json, monthly_report.py._read_timed_offers(), renderOffer(TO, root) function, Timed Offers Analytics (doc), timed_offers_config.json (config), timed_offers.html (output), timed_offers.py (generator) (+14 more)

### Community 153 - "Self-made combos vs running combos (doc)"
Cohesion: 0.16
Nodes (15): Data Sources table (PERF/PROJ, NP, OA, PA), Dashboard Insights skill, Insight Categories & Thresholds (velocity_factor distortion, WoW decline), Alignment universe (sold ∪ stock ∪ posted, region-present bags), Posting - Sales Yields from Accurate Posting (doc), On-offer definition per region (from SMC block), Bags not on offer per market (Kenya/Sinza/Uganda), Self-made combos vs running combos (doc) (+7 more)

### Community 155 - "beats.py"
Cohesion: 0.29
Nodes (10): _n(), projections(), Three beats for each Current Performance card (docs/current-performance.md ›…, Forward Projections cards: bags and revenue together, and what the gap between…, The strip at the top of the page: where the month will land and what it takes…, Weekly Performance card: the last complete week against the one before (per…, summary(), _tone_for() (+2 more)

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

### Community 167 - "Menu 1 Current Performance in the 3-beat layout (preview)"
Cohesion: 0.15
Nodes (12): 0. New: an executive summary strip at the top of the page, 1. Sales, Weekly Sales and Remaining Target cards, 2. Followers & Reach, 3. Weekly Performance — Week 1 to Latest, 4. Why Did We Move?, 5. Sales vs Monthly Target, Week-over-Week, Bare Minimum, 6. Forward Projections (Standard and Forecasted), 7. Price per Bag, and On offer vs not on offer (+4 more)

### Community 168 - "build"
Cohesion: 0.15
Nodes (17): allocate(), available_days(), base_period(), build(), The three complete months before month_start → (start, end)., Pure. {bag: set(dates in [start, end] the bag had stock in a shop or sold)}.…, Pure split. sold = {bag: {YYYY-MM: units}}, launch = {bag: date of first sale},…, (rows, total, base start, base end) for the month, from Odoo. (+9 more)

### Community 169 - "Footfall and Marketing (21 Oct 2026, user's call)"
Cohesion: 0.20
Nodes (9): Actions (rules), Correlations ("Posts and ads vs visitors"), Data traps (said on the page), Definitions, Footfall and Marketing (21 Oct 2026, user's call), Regenerate, Shop mapping (`lib/footfall.SHOPS`), Sources (+1 more)

### Community 172 - "Push Planner (`push_planner.py` → `push_planner.html`, `PP`)"
Cohesion: 0.17
Nodes (12): Inputs (read only — nothing is written to Odoo or the sheet), Laya model (`lib/laya.py`), Laya's second opinion (`lib/push_laya.py`), Per bag × market: the facts (`push_rules.facts`, `add_peers`), Push Planner (`push_planner.py` → `push_planner.html`, `PP`), Regenerate, Shop birthdays, The page (+4 more)

### Community 173 - "run.py"
Cohesion: 0.36
Nodes (9): action_js(), edge_dump(), embedded(), inline_local(), js_str(), main(), Sticky-controls checks (docs/sticky-controls.md › Checks). python…, JS act(d, cb): optionally set a <select> (setv = "SEL=VALUE", fires change),… (+1 more)

### Community 174 - "Product Performance — Shop breakdown: progress"
Cohesion: 0.22
Nodes (8): 1. Spec — DONE, 2. Data — DONE, 3. Page section — DONE, 4. Sidebar and sticky bar — DONE, 5. Visual check — DONE, 6. Wrap-up — DONE, Product Performance — Shop breakdown: progress, Summary

### Community 175 - "_post_yield"
Cohesion: 0.20
Nodes (8): _onoff(), _bt_on_offer(), _yield(), _post_yield(), Marketing & Sales Alignment — posting yield, measured the way marketing…, Is this bag type on offer, matched against the Self-Made-Combos offer set with…, _offer_label(), offer()

### Community 177 - "pandas"
Cohesion: 0.24
Nodes (10): _best(), _link(), DataFrame, _rank(), lib/follower_test.py — does a new follower become a sale? Pins new follows,…, Best Spearman score of x[t] vs y[t+lag] over lags 0..max_lag → (score, lag)., One link in plain words for the slide., run() (+2 more)

### Community 179 - "Footfall and Marketing — progress (brief: notes/footfall_ralph_prompt.md)"
Cohesion: 0.20
Nodes (9): 1. Spec — DONE, 2. SQL + library — DONE, 3. Generator — DONE, 4. Page — DONE, 5. Actions — DONE, 6. Visual check — DONE, 7. Wrap-up — DONE, Findings (16 weeks, 28 Jun – 17 Oct 2026; last fully counted week 11–17 Oct) (+1 more)

### Community 180 - "followup"
Cohesion: 0.18
Nodes (11): Did last week's calls work? (`push_rules.record_week`, `followup`), followup(), Sunday on/before `d` — the dashboard's Sun–Sat weeks., Store this week's top actions under its Sunday. Re-running in the same week…, The most recent PREVIOUS week's calls and what happened since: sold/day since…, record_week(), week_start(), test_followup_compares_since_week_start() (+3 more)

### Community 181 - "Weekly Report"
Cohesion: 0.17
Nodes (11): Colours for up and down, totals strips (23 Nov 2026, user's call), Combos and offers slides (23 Nov 2026, user's call), Data sources, Keep the last good slide, Kenya Insight: say what each change is against (23 Nov 2026), Period picker (24 Nov 2026), Regenerate, Slide 1: Sales this month (the Sales card and its hover) (+3 more)

### Community 182 - "is_bulk"
Cohesion: 0.24
Nodes (9): expand(), is_bulk(), lib/pos_lines.py — till lines with refunded combos fixed (docs/README.md ›…, Replace each POS_LINES(alias) with the fixed-lines subquery for that pos_order…, product_performance, _line(), The one bulk rule (lib/pos_lines.is_bulk: one sales line of 10+ units) in…, test_is_bulk() (+1 more)

### Community 184 - "odoo_tabs.py"
Cohesion: 0.09
Nodes (31): load(), base_name(), _build(), catalog_rows(), default_window(), dispatch_by_product_shop(), get_rows(), last_complete_week() (+23 more)

### Community 185 - "_reveal_page"
Cohesion: 0.50
Nodes (4): Run script-only HTML in an invisible frame (same origin, so it can reach…, Fade the page area back in on a page that has no dashboard frame (password…, _reveal_page(), _run_js()

### Community 186 - "Out-of-stock demand — people, not requests"
Cohesion: 0.29
Nodes (7): Input rows — one per enquiry × product asked for, Keying, Out-of-stock demand — people, not requests, Output block, Periods, Show it as, Tests

### Community 187 - "Ralph loop brief — Footfall and Marketing page"
Cohesion: 0.25
Nodes (7): DATA FACTS (verified 21 Oct 2026), DONE, ESCAPE HATCH, PROJECT RULES (must hold every iteration), Ralph loop brief — Footfall and Marketing page, SELF-CORRECTION, SUB-GOALS (do in order; tick each in notes/footfall_progress.md with the command output that proved it)

### Community 188 - "Offer Picking (doc)"
Cohesion: 0.25
Nodes (9): Baseline forecast (frozen snapshot), Offer Picking (doc), Forecast (picked combos) — PICK/PRODUCE tiers, offers_prices.json downloaded copy & offline fallback / lock override, WAS vs NOW pricing (offers sheet, FULL_PRICE_BAGS), Profit computation (cost/price/margin), Seasonality (2025 combo calendar x POS sales), Bag-type matching for combo components (_match_bag / BAG_ALIASES) (+1 more)

### Community 189 - "offer_data.py"
Cohesion: 0.29
Nodes (10): build(), complete_weeks_remaining(), data_rows_count(), fetch_offer_data(), fmt_int(), is_checked(), offer_data.py ─────────────────────────────────────────────────────────────────…, Count product rows, excluding the appended TOTAL row. (+2 more)

### Community 191 - "test_oos_callbacks.py"
Cohesion: 0.15
Nodes (22): aggregate(), flat(), split(), {shop: set(person)} → (distinct people, [[shop, people], …] high → low)., The page block: {period: {key: {"total": people, "shops": [[shop, people],…, _shops(), parametrize, _base_sql() (+14 more)

### Community 193 - "run_query_cached"
Cohesion: 0.24
Nodes (12): _clamp(), ({SHOP: {BAG: units a week}}, {SHOP: {"recent", "season", "growth"}}) — recent…, realistic_rates(), growth(), season(), tot(), _cache_path(), DataFrame (+4 more)

### Community 194 - "Bag Tracking"
Cohesion: 0.33
Nodes (5): Bag Tracking, Page, Prices, Stock, The bags

### Community 195 - "_ft_band"
Cohesion: 0.21
Nodes (12): 7 Dec 2026 changes (user's calls), Not counted / Undercounted: which shop and day (7 Dec 2026), WhatsApp walk-ins tile, "Came in" (7 Dec 2026), fmt(), _ft_band(), day_(), full_(), tile_() (+4 more)

### Community 197 - "Chart type switcher (every chart, every menu)"
Cohesion: 0.22
Nodes (7): Chart type switcher (every chart, every menu), Layout rules, Skipped charts, Types offered (only when the data suits them), Week change (9 Oct 2026), What it does, Current Performance (doc)

### Community 198 - "compute_period"
Cohesion: 0.12
Nodes (11): apply_odoo(), compute_period(), compute_regions(), fmt_pct(), _metric(), pct(), Total per location across all bag rows (Kenya shops by default)., Build every per-shop metric + the summary rows for one period. (+3 more)

### Community 200 - "shop_stock_levels.py"
Cohesion: 0.08
Nodes (44): bag_categories(), buffer_stock(), build(), dispatch_shop(), fit(), grand_total(), leads(), month_end_lift() (+36 more)

### Community 204 - "Combos from receipts — running vs self-made"
Cohesion: 0.50
Nodes (4): Combos from receipts — running vs self-made, Inputs, Receipt rule (per receipt), Tests

### Community 205 - "render"
Cohesion: 0.60
Nodes (5): growthData(), render(), drawGrowth(), table(), wf()

### Community 208 - "offer_picking.py"
Cohesion: 0.06
Nodes (58): Offer type summary (matrix), _alt_cost(), _apply_alias(), build(), _build_catalog(), _combo_cost(), _combo_slots(), _is_full_price() (+50 more)

### Community 211 - "weekly_foot.py"
Cohesion: 0.33
Nodes (7): _fmt(), date, Weekly report: walk-ins and WhatsApp week by week, Week 1 of the month to the…, Sun-to-Sat weeks of the month, Week 1 starting on the 1st, the last one ending…, _row(), slide(), _weeks()

### Community 213 - "Look and exports (23 Nov 2026, user's call: trial until approved)"
Cohesion: 0.15
Nodes (13): Complete sentences (23 Nov 2026, user's call), Denri brand (23 Nov 2026, user's call), Every offer/combo/post suggestion says what drives it (23 Nov 2026, user's call), Exports: one set of slide pictures, three files (23 Nov 2026, user's call), Kenya Insight explained (23 Nov 2026, user's call), Look and exports (23 Nov 2026, user's call: trial until approved), Offers working, counted in full (23 Nov 2026), Walk-ins and WhatsApp, week by week (23 Nov 2026, user's call) (+5 more)

### Community 218 - "Slide 2: Did new followers sell bags? (Kenya)"
Cohesion: 0.29
Nodes (7): Follower test: does a new follower become a sale? (23 Nov 2026, user's call), Foot traffic band (22 Nov 2026, user's call), Kenya: insight and recommendation read the band with the chart (23 Nov 2026, user's call), Slide 2: Did new followers sell bags? (Kenya), Slide 2b: Followers vs sales, Sinza and Uganda (23 Nov 2026, user's call), What it found first (22 Nov 2026), WhatsApp buyers by source (23 Nov 2026, user's call)

### Community 219 - "test_pp_combo_money.py"
Cohesion: 0.47
Nodes (4): _lines(), Product Performance: a combo's till money goes to its own bags, matched by…, test_refund_lists_bags_before_the_combo(), test_single_bag_between_combo_and_its_bags()

### Community 220 - "Ralph task — "Out of stock — call back" demand per shop"
Cohesion: 0.25
Nodes (7): match_odoo_bags(), Sum Odoo bags whose product name is the new product's — matched by name prefix…, Established facts (do not re-investigate), Every iteration, Periods (dates in Africa/Nairobi), Ralph task — "Out of stock — call back" demand per shop, Stopping

### Community 221 - "main.py"
Cohesion: 0.10
Nodes (24): http_server, lib — shared data-access for the marketing dashboard (Postgres migration).…, ensure_firewall_rule(), free_port(), get_lan_ip(), _is_quota_error(), _is_transient(), A one-off network hiccup worth an immediate retry — a Google Sheets read… (+16 more)

### Community 224 - "bags_on_offer.py"
Cohesion: 0.26
Nodes (11): _base_windows(), _custom_range(), fmt(), inject(), main(), bags_on_offer.py…, (from, to) dates from boo_custom_range.json — the Custom period — or None., Write (or with a=None, delete) the Custom period's dates. (+3 more)

### Community 225 - "_alignment_region"
Cohesion: 0.43
Nodes (7): _alignment_region(), _for(), _sold(), _stk(), _units(), _align(), Marketing–Sales alignment (posted × sold) over ALL bags, one region/period.…

### Community 233 - "test_sheet_reads.py"
Cohesion: 0.47
Nodes (4): Guard: the dashboard reads ONLY three Google-Sheet tabs — MONTHLY_TARGET,…, _sources(), test_only_the_main_spreadsheet(), test_only_three_tabs_are_read()

### Community 235 - "online"
Cohesion: 0.40
Nodes (5): Out of stock — call back, fixture, live(), online(), Lifetime {product: {shop: people}} from the WhatsApp channel only —…

### Community 239 - "master_products"
Cohesion: 0.50
Nodes (4): master_products(), _norm_name(), Match the SQL normalisation: lower-case, '.'→space, collapse whitespace., Normalised, de-duplicated master catalogue names (master_products.txt), for the…

### Community 240 - "load_posts"
Cohesion: 0.67
Nodes (4): load_posts(), num(), tally(), ({BAG: [kenya, outside]} last week, {BAG: [kenya, outside]} this month) from…

### Community 241 - "_combo_norm_option"
Cohesion: 0.28
Nodes (8): _combo_norm_option(), combos_by_shop(), _norm(), _tokmatch(), _cur_tier(), The Deal-of-the-Week tier running now — same rule as smcCurTier on the page:…, Per-shop view for Shops Efficiency, keyed by shop-location label (e.g.…, One combo slot-option → its distinctive bag token(s), colours/category words…

### Community 246 - "_opt_close"
Cohesion: 0.25
Nodes (7): _opt_close(), Two normalised slot options name the same bag, loosely: equal ignoring spaces…, Same slot count and every slot overlaps under SOME pairing (any order: the…, _slots_fit(), Inputs (from the user, Oct 2026), Ralph task — Sinza & Uganda offers + receipt-based combo counting, Steps

### Community 247 - "_bag_tiers"
Cohesion: 0.50
Nodes (4): _bag_tiers(), _price_tier(), Tier of a bag from its price (KES): <= 2,000 Entry, 2,001-3,000 Core, > 3,000…, {BAG: (category, tier)} from bag_tiers.csv (editable; '#' lines are comments).…

### Community 253 - "current_performance.py"
Cohesion: 0.10
Nodes (22): corporate_clients_from_db(), _corporate_failed(), corporate_from_db(), corporate_target_from_db(), _db_count(), last_week_from_db(), monthly_from_db(), _months() (+14 more)

### Community 255 - "get_engine"
Cohesion: 0.29
Nodes (7): Engine, _env(), get_engine(), The process's reused connection (opened on first query). Every generator runs…, Build a SQLAlchemy URL from the environment, or None if unset. Accepts…, _shared_conn(), _url()

## Knowledge Gaps
- **284 isolated node(s):** `The rule`, `Steps`, `Preventing it`, `graphify`, `Python environment` (+279 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1293 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **44 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Shops & Regions (doc — source of truth)` connect `Denri Africa Dashboard Design System (skill)` to `datetime`, `Chart type switcher (every chart, every menu)`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Why does `run_query()` connect `run_query` to `month_extras.py`, `lib/receipt_combos.py`, `stock.py`, `get_engine`, `foot_traffic.py`, `data`, `test_offers_odoo.py`, `product_performance.py`, `fetch_posting_data`, `datetime`, `chronos_train.py`, `fetch_new_products_data`, `build_payload`, `build`, `lib/weekly_sales.py`, `bag_key_fn`, `shop_launch.py`, `is_bulk`, `weekly_products.py`, `_odoo_colour`, `test_oos_callbacks.py`, `shop_requests.py`, `run_query_cached`, `forward_projections.py`, `shop_stock_levels.py`, `_enrich_deals`, `offer_picking.py`, `offer_check.py`, `bag_classifier`, `os`, `weekly_combos.py`, `build`, `negative_fixes.py`, `_combo_button_usage`, `odoo_marketing.py`, `snapshot.py`, `why_moved.py`, `main`, `test_snapshot.py`, `fetch`, `current_performance.py`, `deals`?**
  _High betweenness centrality (0.045) - this node is a cross-community bridge._
- **Why does `Current Performance (doc)` connect `Chart type switcher (every chart, every menu)` to `Denri Africa Dashboard Design System (skill)`, `New Products Analytics (doc)`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **What connects `The rule`, `Steps`, `Preventing it` to the rest of the system?**
  _284 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `month_extras.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0707070707070707 - nodes in this community are weakly interconnected._
- **Should `laya.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12666666666666668 - nodes in this community are weakly interconnected._
- **Should `lib/receipt_combos.py` be split into smaller, more focused modules?**
  _Cohesion score 0.054945054945054944 - nodes in this community are weakly interconnected._