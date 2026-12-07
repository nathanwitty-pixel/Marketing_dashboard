# Bags on offer vs not on offer

- **Generator:** `bags_on_offer.py` (reads `bags_offer_source.json`, written by `self_made_combos.py`)
- **HTML:** `bags_on_offer.html`
- **Data markers:** `<!-- BOO_DATA_START -->…<!-- BOO_DATA_END -->` (const `BOO`)
- **Offers vs Odoo panel** (HIDDEN since 7 Dec 2026; see docs/offer-check.md) (under the KPI tiles, 6 Dec 2026): the month's offer lists checked against Odoo, plus the
  Supabase archive; `BOO.offerCheck` from `lib/offer_check.py`. Spec: [offer-check.md](offer-check.md).
- **Scope:** **Kenya, Tanzania (Sinza) and Uganda on one page** (9 Oct 2026). Kenya = every till except
  `sinza`, `dar-es-alam`, `uganda`, plus Kenya corporate invoices. Tanzania and Uganda come from their till
  receipts (see *Three countries, one page*). The shops-vs-target table and the two bag tables stay Kenya.

A new metric **next to** Menu 4 — it does **not** replace anything there. The Self made combos
page keeps its Combos / Power Deals views and its own "Bags not on offer" panel unchanged.

## Three countries, one page (9 Oct 2026)

The Kenya | Sinza | Uganda switch is gone: every money figure on the page (KPIs, trend, *Where the on-offer
money comes from*, Offer type summary) covers all three countries, Tanzania and Uganda converted to KES
at Odoo's rate (26 Nov 2026, user's call: SQL divides by the order's `pos_order.currency_rate`, receipts use
`lib/fx.rates()` — 25 TSh, 34.48 USh = 1 KES; it was a fixed 25 / 35). Every sale lands in one of these rows:

| Row | Kenya | Tanzania | Uganda | Side |
|---|---|---|---|---|
| **Not on offer** | ✓ | ✓ | ✓ | not on offer |
| **Power deals** | ✓ | — | — | on offer |
| **Combos** | ✓ running combos (combo button) | ✓ running combos (receipts) | ✓ running combos (receipts) | on offer |
| **Deal of wk** | ✓ | — | — | on offer |
| **Corporate** | ✓ (invoices) | — | — | others |
| **Mid-month offers** | new products + timed offers + runway bags | listed singles + new products | listed singles + new products | on offer |
| **Samples** | ✓ | — | — | others |
| **Gift bags** | ✓ | ✓ (receipts, refunds netted) | ✓ (receipts, refunds netted) | others |

- **On offer = Power deals + Combos + Deal of wk + Mid-month offers.** Others = Corporate + Samples + Gift bags.
- **Deal of the Week from 25 Oct 2026** = the regional lists (docs/self-made-combos.md › Regional Deals of the Week).
  A Kenya single sale counts as Deal of wk only at a shop in that region, in the weeks from 25 Oct.
- **Corporate** = the **Denri Corporate app** (`denri_corporate_invoice` / `_line` / `_payment`), the same source and
  rule as the Sales card (`sql/corporate_bags.sql`): an invoice's bags × the share of its agreed amount paid, counted
  on the payment date (a deposit before the invoice counts on the invoice date), whole bags per invoice per day;
  revenue = KES received, capped at the agreed amount (`CORPORATE_SQL`). *Fixed 26 Oct 2026:* the page still read
  Odoo Accounting customer invoices, which no longer hold corporate sales, so the row was empty (Oct: 865 bags missing).
- **Runway bags are a Mid-month offer (22 Oct 2026, user's call).** A Kenya till line whose name the offer lists
  don't know, but whose style is a runway bag (`lib/runway_bags`: first created in Odoo in the last 30 days),
  goes to Mid-month offers tagged `Runway` instead of Unclassified. Each Mid-month sale is also tagged with its
  part (Runway bags → New products → Timed offers in Kenya; New products / Listed singles in TZ / UG): period
  field `midParts`. Unclassified lines are listed with their money in `unclassifiedBags`. The month's split is
  saved to `data/offer_mix.json` for the Price per Bag card (docs/current-performance.md).
- A Kenya single sale counts in the first that applies: **Power Deal → Deal of the Week → Mid-month offer**
  (sold on an Odoo deal / inside a timed-offer campaign, or a new product), else **not on offer**. A combo bag
  bought on its own is still not on offer.
- **From 1 Nov 2026 the offers are Odoo's (26 Nov 2026, user's call)** — the deals in POS Requests → Deals,
  `lib/odoo_deals.py`, the same rule as Timed Offers (docs/timed-offers.md › Source): a single-bag line is on offer
  when its **till, product (exact colour) and Kenya-time day** fall inside an approved, not-removed deal that cut
  the price. A line on a **Deals of the Week** deal (regional, 25 Oct–7 Nov, 9–21 Nov, 22 Nov–5 Dec) is a **Deal of
  the Week** sale; on any other deal (one-day deals, Bag of the Month, Final Takeover, shop deals, the 6 Nov monthly
  offer) a **Mid-month offer** (part *Timed offers*). The deals_kenya.csv Deal-of-the-Week lists no longer decide
  November sales (Power Deals still come from it). Keyed on ids, so a sale counts the same on both pages: before,
  this page matched names (`infer("Sierra")` found nothing for Odoo's `SIERRA HANDBAG …`), and 24 Sierra sales
  on 11 Nov counted on Timed Offers but not here. Days before November keep the config campaigns and CSV lists.
- **Every day on the page is a Kenya-time day** (`date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi'`),
  so a sale at 1 am is that day's, as on Timed Offers. Tanzania / Uganda receipts (`lib/receipt_combos`) still use
  the UTC day.
- **Bulk orders (26 Nov 2026):** one POS sales line of **10+ units** (`lib/pos_lines.is_bulk`, the rule Timed Offers
  uses), all three countries. It is counted like any sale (on or not on offer), and flagged: **⚠ bulk** on the bag's
  row (hover: the order, shop, date and the bag's units *without corporate order*) and a line under the page listing
  every bulk order with the on / not-on-offer totals without them (`periods[*].bulk`, `periods[*].withoutBulk`,
  `onBags/offBags[].bulk`, `.unitsWithoutBulk`). E.g. 27 × Travolta, WEBSITE SALES/30665, 4 Nov. The old
  Tanzania / Uganda rule (a receipt of 5+ bags → all Not on offer) is gone.
- **A failed Odoo read stops the build** (exit 1) and leaves the last good page and `offer_mix.json` (it used to
  publish a page of zeros).
- **Combos = running-combo BAGS only (14 Oct 2026, user's call).** A combo counts in Combos only if it is a
  **running** combo (its bags match a combo on the month's offer sheet — `self_made_combos._matches_sheet` in Kenya,
  `receipt_combos._fits` against `offers_monthly.csv` in Tanzania / Uganda), and it counts **one unit per bag**
  (*Jumbo + Jumbo* = 2). A **self-made** combo is not on offer as a combo: each of its bags is counted **on its
  own**, exactly like a single sale (Kenya: Power Deal → Deal of wk → Mid-month → Not on offer; Tanzania / Uganda:
  listed single / new product → Mid-month, else Not on offer), with the combo's money split evenly over its bags.
  Kenya's bags come from the combo's **sub-lines** (`parent_id` = the combo line's product, same order). A
  returned combo's bags come from `POS_LINES` (docs/README.md › Combo refunds): its KES 0 return lines, else the
  original sale's sub-lines; only a refund with neither falls back to its name's slots. *Fixed 25 Oct 2026:* the
  KES 0 return lines were also taken off as single bags, so 16 Oct bags came off twice. Checked 14 Oct 2026 against the marketing sheet:
  Oct Wk 1 running-combo bags 234 vs sheet 232, Wk 2 452 vs 451.
- **Tanzania / Uganda count every bag Sales counts (25 Oct 2026, user's call):** a bag the offer lists don't know
  (Mini Washbag…) is still counted, under its own name (Not on offer / self-made like any single), and gift bags
  go to **Gift bags**. Before, 7 Dar-es-Salaam Mini Washbags and 3 Gift Bag A3 were skipped (Oct 2026).
- Tanzania / Uganda receipts (`lib/receipt_combos`): a running combo → **Combos** (one unit per bag, money split
  evenly over its bags for category / tier); a self-made combo's bags → counted as singles; a single on the market's singles list in
  `offers_monthly.csv`, or a new product → **Mid-month offers**; every other single → **Not on offer**;
  a bulk line (10+ units) is classified the same way and flagged (*Bulk orders* above). Gift bags are not read there.
- **Country tab** in the Offer type summary: each row split Kenya / Tanzania / Uganda.
- Data: `offerTypes.mkt = {row: {Kenya|Tanzania|Uganda: {units, revenue}}}`; `BOO.markets` was removed.

## Period selector (Monthly / Weekly / Last week / Custom)

**The Period selector follows the reader** (19 Oct 2026): it pins at the top while scrolling, so the period can be changed beside any chart (`assets/sticky_controls.js`, docs/sticky-controls.md).


A **Period** dropdown (top right, same wording as New Products) switches the whole page. All three
are pre-computed by the generator into `BOO.periods.{monthly, weekly, lastweek}`:

| Period | Window | Trend chart | Odoo target used |
|---|---|---|---|
| **Monthly** | the live report month (`report_month.live_month_window()`), to date | revenue per Sun–Sat week | `period = 'month'` |
| **Weekly** | the current Sun–Sat week, to date | revenue per day | `period = 'week'` |
| **Last week** | the previous complete Sun–Sat week (may straddle the month boundary) | revenue per day | `period = 'week'` |
| **Custom** | any From – To dates you pick (up to 366 days; both days included) | revenue per day (≤ 31 days) or per Sun–Sat week | each overlapping `period = 'month'` target × the share of its days inside the range |

**Custom range.** Pick it in the **Period** dropdown itself: **Custom range…** (or **Change range…**) opens a
From / To picker (quick picks: last 7 / 30 days, last month, this month). Apply saves the dates to
`boo_custom_range.json` (`{"from", "to"}`) and rebuilds the page from Odoo; the dropdown then shows
**Custom (dd Mon – dd Mon)** and selects it. (The separate date bar above the page was removed Oct 2026 —
[README › Custom range](README.md#custom-range-oct-2026).)
The range stays (auto-refresh keeps rebuilding it) until a new one is applied or **Clear** is
pressed (deletes the file). Locally: `python generators/bags_on_offer.py 2026-09-15 2026-10-03` (or
`python generators/bags_on_offer.py clear`). Days of any month whose offer list is archived
(`bags_offer_source_<YYYY-MM>.json`) use that month's list; other months fall back to the
current month's list (the build log says which). The Offer type › weekly split stays Monthly-only.

**Each sale is judged by the offers of its own month.** A window that straddles the month boundary
(Last week = 27 Sep – 3 Oct) classifies the September days with September's offer list (Power
Deals, Deal of the Week runs + weeks, combo components) and the October days with October's. Every
month's list is archived as `bags_offer_source_<YYYY-MM>.json` (written by self_made_combos.py
alongside `bags_offer_source.json`); if the previous month's archive is missing, those days fall
back to the current month's list. Deal-of-the-Week week numbers count from each month's own
Sunday anchor.

The chosen period is remembered per viewer (browser storage). Stock / days-of-cover on the
not-on-offer table are point-in-time (today's stock, this month's selling pace) in every period.

## Buckets

Every Kenya POS line in the window (Kenya-time days; returns netted, `qty <> 0` — the same counting as Timed Offers;
delivery, customisation fees ("Customization …")
and straps excluded; customized bags count like any bag, as on Sales) and every qualifying corporate invoice line falls into exactly one bucket:

| Bucket | Rule | Tag |
|---|---|---|
| **On offer** | a **running** combo product (`name LIKE '%+%'` matching the offer sheet), one unit per bag; a self-made combo's bags are judged one by one like singles (14 Oct 2026) | `Combo sale` |
| **On offer** | a single bag sold on an **Odoo deal** (from Nov 2026) or inside a **timed offer** campaign, or that resolves to a bag that is a **running-combo component**, a **Deal of the Week** or a **Power Deal** | `Timed offer` / `Combo component` / `Deal of the Week` / `Power Deal` (several allowed; money counted **once** — see *Counted by how it was sold*) |
| **Not on offer** | a single bag that resolves to a catalogue bag on no offer | — |
| **Not on offer** | a **new product** (`data/new_products.txt` — the New Products list; the sheet's col I ticks are no longer read) that is on no offer, **even if it isn't in the price catalogue yet** (e.g. LaFemme) | `NEW` |
| **Others** | **gift bags** (POS `name ILIKE 'gift bag%'`), **samples** (`SAMPLE…`) and **corporate** sales (Denri Corporate app, paid share on the payment date — see *Corporate* above) | `Gift bags` / `Samples` / `Corporate` |
| **Unclassified** | a single POS product that matches no catalogue bag and no new product | footnote count/revenue |

- A new product that **is** on an offer (Sep 2026: **Lola** — combo component, **Zoezi** — deal)
  stays **on offer** (its sales are offer sales) and carries the `NEW` tag there.
- The on-offer set and the bag resolver are the ones Menu 4 uses: `self_made_combos.py` exports
  `onOffer` (= `kenya_on`: `comboBags` + DoW + Power-Deal products) to `bags_offer_source.json`, and
  both pages classify with the shared `bag_classifier()`. So the Monthly not-on-offer revenue equals
  Menu 4's `SMC.bagsNotOnOffer.notOnOfferRevenue` **plus** the new products Menu 4 can't resolve
  (the generator prints both figures).
- **Deals guard:** if the on-offer source has **no Power Deal and no Deal of the Week** bags (the
  deals sheet failed to load — the 25 Sep 15:55 build lost ~KES 3M of on-offer money this way,
  all of it shown as combo bags or not on offer), the source is rebuilt live once; if it is still
  deal-less the build stops and bags_on_offer.html is left unchanged. For a month that genuinely
  has no deals, run with `BOO_ALLOW_NO_DEALS=1`.
- New-product list: read from the sheet at build time; if the sheet can't be read, the list from
  the previous build (`BOO.newProducts`) is reused.

## Counted by how it was sold

Every sale is counted **once**, in the channel it actually went through (agreed Sep 2026):

- **Printed inside a running combo** (rung on the combo button) → the **Combo sales** row — whatever
  else the bag is on. Bags inside a **self-made** combo are counted as if sold singly (14 Oct 2026). E.g. Sep 1–24: **367 Jumbos** were printed inside combos (290 in
  Jumbo + Jumbo, 77 in Jumbo + Standard/Liam + …) → Combos.
- **Sold singly** → the offer the single sale belongs to, in this order:
  **Power Deal → Deal of the Week**, and if neither applies → **not on offer**.
- **Changed 8 Oct 2026 (user's call):** **on offer = combo sales + Power Deals + Deal of the Week only.**
  - **A combo bag bought on its own** (no Power Deal / Deal of the Week at that shop and time) is a full-price
    single sale, so it's **not on offer**. The *Combo bags sold singly* row is gone from both panels.
  - **Timed-offer sales** are short sales boosts, not offers, so they're **not on offer** either, unless the
    bag is also a Power Deal / Deal of the Week there and then. The Timed Offers menu still tracks them.
  - Months archived before 8 Oct keep the old split.
  - **9 Oct 2026:** timed-offer sales and new products are back **on offer**, as **Mid-month offers** (after
    Power Deal and Deal of the Week). See *Three countries, one page*.
  - Such bags in the Not on offer list carry a tag ("combo bag" / "timed offer") so they stay recognisable
    (`offBags[].comboBag`, `offBags[].timed`).
- *(Until 8 Oct 2026)* **Timed offer** (added 27 Sep 2026) = a single-bag sale inside a campaign from
  `timed_offers_config.json` (the Timed Offers menu), matched **per till line** with that menu's
  own filters (`timed_offers._shop_sql / _time_sql / _price_sql / _name_sql`): its **shops**
  (empty = all Kenya), **dates** (from `clearanceStart` when set — the day the clearance really
  began), **hours** (`startTime`–`endTime`, Nairobi time) and **bags** (`bags` resolved with
  `bag_classifier`; a `nameLike` offer such as `[REJECT]` takes every matching bag instead).
  It comes first because the campaign is how the sale was actually priced. A line in two
  overlapping campaigns counts once, for the first in the config. Sep 2026: *KES 300 Off — Bags
  Not On Offer* (CBD 10–11 Sep; all Kenya 4–7 pm 11–12 Sep) and *Kitengela Rejects* (from 18 Sep).
- The **KES 300 discount** till line ("300.0 KES DISCOUNT ON TOTAL AMOUNT") is a general reward
  rung all month at almost every shop, not the timed offer's discount — it stays **Unclassified**.
  A sale is a **Deal of the Week** sale only if it happened **at a shop running that deal, in its
  tier's weeks** (Tier 1 = Wk 1–2, Tier 2 = Wk 3+; `dowRuns` in `bags_offer_source.json`). A DoW
  bag sold elsewhere / at another time is not a deal sale — e.g. Jumbo sold at Hilton counts as a
  combo bag sold singly, Kai sold outside its deal shops/weeks is not on offer. A Power Deal runs at every shop
  all month, so a single sale of a bag that is both (e.g. Jamela) is a Power-Deal sale; the
  722 single Jumbos (a Deal of the Week + combo bag) → Deal of the Week.
- The rows of *Where the on-offer money comes from* therefore sum exactly to the on-offer total.
- **Inside combos vs on its own (Oct 2026):** a panel under *Where the on-offer money comes from*, grouped by
  running combo (Amaya/Elyse + Moon/Nizana …). Each bag shows **units inside combos** (combo prints: running and
  self-made combos, net of refunds) next to **units sold on its own** (every single sale: Power Deal, Deal of the
  Week or not on offer), the share inside combos, and which wins. Combo list: `combos` in
  `bags_offer_source.json` (`self_made_combos.write_bags_offer_source`, one `{label, bags}` per running card).
  Data: `periods[*].comboVsAlone = [{combo, bags: [{bag, inThis, inCombos, alone, aloneKes}]}]`.
  **Per combo, and which combo did better (26 Oct 2026, user's call):** a bag is counted **inside that combo only**
  (`inThis`: Kenya running-combo sales matched to that combo's label), so Jumbo in Jumbo+Jumbo, Jumbo+Mega and
  Jumbo+Standard shows each combo's own units (before, every combo showed Jumbo's total across all combos).
  Each row reads **% in combo** = in this combo ÷ (in this combo + alone), the units, and **combo wins / alone wins /
  even**. ★ = the bag the combo pulls hardest (highest % in combo, 10+ sales). A summary on top counts how many bags
  sold more inside their combo than alone and lists the five highest shares. Hover a row for the sum and the bag's
  total inside all combos (running and self-made).
- **Row layout (Oct 2026):** each row shows its money (**KES 1.38M**) in the row's bar colour, its share of
  on-offer money, and its units spelled out. Combo sales read "**312 combos · 647 bags**": combos rung, plus the
  bags inside them (`comboPrints`, net of refunded combos; a 3-bag combo holds 3). The other rows read "**N bags**".
  A one-line description sits under each label. *(Until 8 Oct 2026)* **Combo bags sold singly** read "a bag from a running combo
  bought on its own, with no other offer; offer the combo at the till". It then lists the biggest such bags where
  singles beat combo prints, e.g. "Big Man Bag 42 alone vs 5 in combos · Mini Umbra 41 vs 6 · Neo Man 21 vs 2"
  (`onBags[].bySource["Combo component"]` vs `inCombos`). Each example also gives the **price it rang at on the
  till** when bought alone: average = revenue ÷ units (`price_subtotal_incl`, so line discounts are in), with the
  low–high range of the per shop-and-day prices, e.g. "Code 3 55 alone at KES 2,4xx avg (2,000–2,600)". Data:
  `onBags[].revBySource[source]` (KES) and `onBags[].priceBySource[source] = [low, high]` (KES per unit, refund lines
  left out).

**Bags printed inside combos** come from Odoo's combo **sub-lines** (`sub_product_line = true`):
one line per bag inside every combo, with the exact colour variant and a KES 0 price — they cover
every combo exactly (Sep: 2,053 bags across 946 combo orders). Sub-lines are therefore **excluded
from single sales** (else each combo bag counted twice). Combo **returns** get their sub-lines from
`POS_LINES` (docs/README.md › Combo refunds); one that still has none takes its bags from `combo_product_attribute_values` (padded to the combo's bag count,
name split on `+` if empty). Units only — combo **money** stays on the combo line in Combo sales.

**Colour coverage (audited 25 Sep 2026):** every product variant resolves to its bag — colours,
finishes (CRACKED, SPICE, WOOVEN, CHOCO, CN, ANTELOPE, PATTERN), `[REJECT]` clearance variants and
`[S_0]`-style codes. New products are matched on every variant too (e.g. Lamora Black / Brown /
Red / Sky Blue; LaFemme's four colours exist in Odoo, created 21 Sep, none sold yet). Laptop sleeves and
samples are counted as sales under **Others** (added 25 Sep 2026); only foam cleaner, the 300-KES
discount reward and a couple of one-off items (Enzo, KCB briefcase) stay unclassified.

## What the page shows (per period)

**Sidebar** ([page sidebar](README.md#page-sidebar)) — sections only (Money per week … Bags not on offer). No picker: the region chips here are Kenyan sales areas that filter the shops table, so they stay beside it.

1. **Money KPIs** — on-offer, not-on-offer and others revenue (KES) + units; on-offer share of
   all revenue; average price per unit (on vs not on offer); under-performing shops.
2. **Trend** — on offer / not on offer / others revenue per week (Monthly) or per day (weekly periods).
3. **On-offer breakdown by source** — Combo sales / Deal of the Week / Power Deal / combo bags
   sold singly — counted by how it was sold (above). Bar length is relative to the largest row.
4. **Offer type summary** (below) — one matrix of offer type × category group × tier.
5. **Shops by region** vs their Odoo target (below). Gift bags show in each shop's **Others** column.
   A **By region / All shops** toggle (remembered per browser): *By region* groups shops under
   their region (with the region filter buttons); *All shops* is one table of every shop with a
   **Region** column, ranked by pace (no-target shops last, then by revenue). Badges are unchanged.
   All shops has filters — region, status (red / amber / green / no target), shop search — and
   click-to-sort headers; **#** stays the Kenya-wide pace rank whatever the filter or sort.
   **Sinza and Uganda (9 Oct 2026)** are in the table too, under **Diaspora**. **Sinza** combines the Sinza and
   Dar-es-Salaam tills, as everywhere else on the page. Its target is the sum of both tills' Odoo targets;
   in Oct 2026 only Dar-es-Salaam has one. Till revenue (`MARKET_TILL_SQL`) is converted to KES in SQL by each
   order's Odoo rate (`/ pos_order.currency_rate`: 25 TSh, 34.48 USh = 1 KES), because Odoo keeps those targets in KES (Oct: Dar
   1,374,081, Uganda 1,056,986). On / not-on-offer money comes from the same `_market_records` rows as the
   country totals. They're left out of **Kenya pace**, so the Kenya benchmark doesn't move; Diaspora is
   judged by its own region pace. 9 Oct 2026, Monthly: Sinza KES 198k of 1.37M (pace 50%), Uganda 123k of
   1.06M (pace 40%, red).
6. **Bag tables** — on-offer bags: offer tags, `NEW`, **in combos** (units printed inside combos),
   **sold singly** (units), which row the singles count in, and singles revenue. Not-on-offer bags:
   `NEW`, sold singly, in combos (self-made combos), revenue, stock, days of cover.
   Both tables have a **Tier** column — a coloured tag per bag (**Premium** violet, **Core** blue,
   **Entry** green, dim **No tier**), from `bag_tiers.csv` (each `onBags` / `offBags` row carries
   `tier` + `category`) — with a **Tier** filter, and it sorts Premium → Core → Entry → No tier.
   Both tables sort by clicking a header (default revenue high→low; blanks always last) and filter
   by bag search + `NEW` only. On-offer adds an **Offer** filter (Power / DoW / Combo); not-on-offer
   adds **Stock** (30+ / 1–29 / out), **Cover** (<14 / 14–90 / >90 days) and **DoW elsewhere**.

## Laptop sleeves are bags (27 Sep 2026)

Any product with **`LAPTOP SLEEVE`** in its name (incl. *Handled Laptop Sleeve…*) resolves to the
bag **LAPTOP SLEEVE** (category BRIEFCASE) and is counted like any other bag — **not on offer**
unless an offer covers it. It is no longer an *Others* group.

## Offer type summary (matrix)

Every sale in the period lands in exactly one **offer type** row (same money as the buckets, so
the rows add up to on + not on + others):

| Row (key) | What it holds |
|---|---|
| NOT ON OFFER (`OFF`) | the *Not on offer* bucket, all three countries |
| POWER DEALS (`POWER`) | Kenya single sales counted as Power Deal |
| COMBOS (`COMBOS`) | running-combo bags, all three countries: a *Jumbo + Jumbo* is **2** units (14 Oct 2026; was 1 per combo, self-made included) |
| DEAL OF WK (`DOW`) | Kenya single sales counted as Deal of the Week |
| CORPORATE (`CORP`) | corporate invoices |
| MID-MONTH OFFERS (`MID`) | new products + timed offers (Kenya), listed singles + new products (Tanzania, Uganda) — 9 Oct 2026 |
| SAMPLES (`SAMPLE`) | samples (was key `MID` until 9 Oct 2026) |
| GIFT BAGS (`GIFT`) | gift bags |

~~COMBO BAGS SOLD SINGLY~~ (`SINGLE`) was removed 8 Oct 2026; those sales are NOT ON OFFER.

Columns (revenue / units / share toggle): **All**, **Top 5 categories**, **Other 13 categories**,
**Premium**, **Core**, **Entry**, and **Unassigned** when anything has no category / tier.
- **Category** of a bag: `bag_tiers.csv` (`CATEGORY`) when set, else the offer sheet's category
  (`offer_picking._read_offers` + `reject_sales._category_of`: aliases, then name keywords). The 18
  categories are the offer sheet's `bag_names` list: BABY BAG, BACKPACK, BRIEFCASE, CHEST BAG,
  GIFT BAG, HANDBAG, HOOD, LUNCH BAG, MAKE UP, MAN BAG, MESSENGER, SCHOOL BAG, SLING, SPORT,
  THIGH BAG, TRAVEL, WAIST BAG, WASHBAG.
- **Top 5** = the 5 categories with the most revenue **in the selected period**; **Other 13** = the
  rest of the 18. Hovering a header lists its categories.
- **Tier** of a bag comes from its **price** (`bag_tiers.csv` › `PRICE`, KES; price list of 5 Oct 2026),
  the same rule as the sheet formula `=IFS(B3<=2000,"Entry",AND(B3>=2001,B3<=3000),"Core",B3>3000,"Premium")`:
  | Price (KES) | Tier |
  |---|---|
  | ≤ 2,000 | **Entry** |
  | 2,001 – 3,000 | **Core** |
  | > 3,000 | **Premium** |

  Change a bag's tier by editing its PRICE; the `TIER` column is written alongside for reading and
  is used only for a bag with no price (LILY, STANDARD — Unassigned until priced). CODE 3 BP takes
  CODE 3's price, LAPTOP SLEEVE takes SLEEVE 1's. GIFT BAG (KES 250) is Entry.
- **Three tabs** (27 Sep 2026). A shared Revenue / Units / Mix % toggle and an **Offer types**
  filter (chips — show / hide any offer type; totals and Mix % recompute over the ones shown)
  drive all of them; tab, filters and toggle are remembered in the browser.
  - **Offer type** —
    - *Offer mix by period*: stacked bars + **By period** table for **Monthly, Weekly, Last week**,
      with a **Periods** filter (pick any of the three; the page's selected period is highlighted).
    - *Weekly breakdown*: Wk 1 … the current week (Sun–Sat weeks, clipped to the month, same as
      the trend chart), from `periods.monthly.offerTypesByWeek`: stacked chart + table with a
      **Weeks** filter; the change column compares the **first and last week picked** (absolute
      and %). **Last complete week vs the week before (26 Oct 2026, user's call):** a second change column before
      it, e.g. **Wk 3 → Wk 4** while Wk 5 is running — the last two finished weeks picked (the running week is never
      used), same basis (Totals / Per day / Mix %). Left out when it would repeat the first → last column. **Totals / Per day** divides each week by its days so far, so a part-week compares
      fairly.
    - *Week 1 → latest week*: grouped bars per offer type — the first picked week beside the last
      (default Wk 1 vs the current week), each bar labelled with its number and the change
      (▲ / ▼ %) above the pair; a Total pair on the right. Same filters and switches as above.
      **Pick the two weeks (26 Oct 2026, user's call):** two dropdowns in its heading, *Compare [week] → [week]*,
      list every week of the month (the Weeks chips don't limit them). Default = the last complete week vs the week
      before (e.g. Wk 3 → Wk 4); the choice is remembered per browser and falls back to the default when a new month
      doesn't have those weeks. Same week twice shows that week alone.
  - **Numbers on the bars:** the Offer type tab's charts print each segment's value inside it
    (when the segment is big enough to hold it) and each stacked bar's total above it.
  - **Category** — for the page's selected period: the 18 categories ranked by revenue (Top 5
    tagged), each split by offer type — stacked chart + table (total, share). Mix % = each offer
    type's share within the category.
  - **Tier** — a **Tier → Category → Bag** tree (like the tier pivot), for the selected period:
    Premium / Core / Entry / No tier, each expanding to its categories, each to its individual
    bags, with every level split by offer type (+ total, share) and a stacked chart per tier.
    Each **bag row carries its offer tags** (Timed / Power / DoW / Combo — the same pills as the
    on-offer bag table). Data: `offerTypes.tree` = `{row: {"tier|category|bag": {units, revenue}}}`. Bags without a
    tier in `bag_tiers.csv` sit under **No tier** — the tree shows exactly which ones.
- **A running combo counts its bags:** *Jumbo + Jumbo* rung on the combo button is **2** units in the
  Combos row, its money once (14 Oct 2026; until then 1 unit per combo). For category / tier / bag its money
  and units are split evenly over its slots (1 + 1 to JUMBO). Self-made combos aren't in Combos — their bags
  sit in the row each bag earns on its own.
- **Checked 27 Sep 2026** against independent SQL (`pos_order_line` / `account_move`): every row
  (Combos' combo-button part, Gift bag, samples + timed = Mid-month, Corporate) and every
  period / week total matched to rounding (≤ KES 15); category and tier columns each sum to the
  total; the Top 5 are the 5 highest-revenue categories; Last week = Wk 4.
- A **combo sale** is split evenly across its slots (each slot's bag → its category / tier).
  **Corporate** and **samples** have no bag, so they sit in **Unassigned**.

## Shop metrics (vs the Odoo revenue target)

- **Target:** `sales_pos_target`, `target_scope = 'pos'`, `period` = month or week (see the period
  table), latest row whose `start_date…end_date` overlaps the window; `config_id → pos_config.name`.
- **Corporate** gets its own row (region **Corporate**) against the `target_scope = 'corporate'`
  row of the same period; its revenue is the corporate invoices above.
- **Revenue vs target:** the shop's **total till revenue** in the window (all POS lines,
  `SUM(price_subtotal_incl)`, returns netted) — the target covers the whole till.
- **Attainment %** = revenue ÷ target. **Pace %** = revenue ÷ (target × days elapsed ÷ days in the
  period) — Last week is complete, so its pace = attainment.
- **Region:** till name → shop label (`_SHOP_TO_LOC`) → region from [shop-regions.md](shop-regions.md);
  sorted by pace; best pace = **Region leader**.
- **Red = under-performing:** pace **< 100 %** **and** below its **benchmark** — the region's pace
  (2+ targeted shops) or the Kenya-wide POS pace (one-shop regions: Coastal, Online, Corporate).
  Behind target alone flagged every shop mid-month (Sep 2026 day 24: all 17 at 43–81 %).
- **Amber** = behind target but at/above its benchmark; **green** = pace ≥ 100 %. No target row
  (Staff Pos, Jumia) → "no target", never red; tills not in shop-regions.md → **Other**.

## Out of stock — call back

> **Online + walk-in (Oct 2026).** The demand now comes from **two** Odoo modules, split everywhere:
> **Online** = WhatsApp Monitoring (below; bag recorded from Jun 2026) and **Walk-in** = the **leads module**
> (`denri_lead`, `sql/oos_walkin.sql`): leads whose status **is or ever was "Awaiting stock"** (the status history
> is read from the chatter, `mail_tracking_value` — 431 leads moved Awaiting stock → Purchased by Oct 2026), from
> Jan 2026. Lead branches map onto the WhatsApp shop names (KTDA SHOP → Ktda, DAR-ES-ALAM → Sinza, WEBSITE SALES /
> JUMIA → Website, Flash Sale tills → their shop; Marketing / Shoot / Staff POS / Rejects dropped); a lead's person
> = last 9 phone digits (same key as WhatsApp, so someone who asked in both counts once in the total), else
> name@shop, else the lead. "Still waiting" for a walk-in = status still Awaiting stock. A free-text lead bag takes its
> colour when one is given ("MINI MAYA" + Black). The chip reads **📞 24 asked · 7 online · 17 walk-in**; the
> popover adds Online / Walk-in totals and tags every shop and colour (`Hilton 6 · 1 online · 5 walk-in · 42 stk`).
> Data per bag: `online`, `walkin`, `shopCh {shop: [online, walkin]}`, and a 4th item on each colour
> `{shop: [online, walkin]}` (`lib/oos_callbacks.py`, `oos_chip.js`). Mis-picked lead products (e.g. "Ajab
> Homebaking Flour", "Drawer Repair") never match a bag, so they drop out.
> **Net counts (Oct 2026):** every 📞 number is **people still waiting** — asked in the period and **not bought
> since** (WhatsApp `is_purchased` unset / lead still "Awaiting stock"); people who bought drop out. Chip:
> `📞 12 waiting · 2 online · 10 walk-in`; popover header: `12 still waiting · 15 asked, 3 already bought` (entry
> `asked` = gross). The separate **"Waiting now"** toggles were removed (redundant). On Combos the Marketing guide's
> 📞 and "remind all N" are the same number.
> **Call now vs waiting (Oct 2026):** a still-waiting client counts as **📲 call now** when their bag is in stock at
> the shop where they asked. If they named a colour, that colour must be in stock there. Everyone else stays **📞 waiting**
> (no stock at their shop yet). A person is "call now" if any of their requests for that bag is in stock. Entry
> `callNow` = those people (`lib/oos_callbacks.attach_stock(..., rows=…)`). The chip reads **📲 11 call now · 📞 1
> waiting** when anyone can be called. Otherwise it stays as before (**📞 N waiting · online · walk-in**). The popover
> header repeats the split, and the online / walk-in totals stay in the popover. Example (8 Oct 2026): all 12 Amaya
> clients asked at shops that hold Amaya (Hilton 21, Starmall 11, Mombasa 25 …), so 11 are "call now" and 1 is still
> waiting (Thika, Black: 0 there).
> **Popover (8 Oct 2026):** hover or tap a bag's 📞 chip for the full popover: the call-now / waiting header and what
> "call now" means, the "N asked, M already bought" line, the Online / Walk-in totals, By shop (with stock) and
> By colour, then the source note.
> **Any colour:** a request that names no colour (e.g. a lead that just says "Amaya") can take **any** colour. The
> popover lists it as **"Any colour"**, and each shop's stock there is the bag's stock in **every** colour (Hilton
> Amaya 21 stk), not stock with no colour. Internally the group is still keyed "No colour". Call-now uses the same
> rule (any colour in stock).
> **Combo requests:** a request whose product names a whole combo (contains "+", e.g. "Amaya Handbag or Elyse
> Handbag + Moon Bag or Nizana") is **not** counted on any single bag. It counts only on that combo's
> "📞 clients to convert" chip (Combos page). The bag matcher used to file it under the first bag (Amaya).
> **Long popovers scroll:** the pointer can move from the chip onto the popover (220 ms grace) and it stays open
> while hovered, scrolled or clicked inside; scrolling the page or moving away closes it.

Who asked for each bag on WhatsApp while it was out of stock — per shop.

**Source** — the Odoo **WhatsApp Monitoring** module (`denri_monitor_*`), via `lib/oos_callbacks.py`
(query: `sql/oos_callbacks.sql`). An **out-of-stock request** = a `denri_monitor_interaction` whose
reason has `is_out_of_stock` ("Out Of Stock"); the bags asked for are its
`denri_monitor_interaction_oos_product_rel` products plus `oos_product_id`, named by
`product_template.name`. Shops = `denri_monitor_shop` (rows with no `code` — webi / webs / sina / rong — are junk and skipped).

- **People, not requests.** One person = `phone_key`, else WhatsApp username, else the
  interaction itself; every number is **distinct people** for that bag (a customer who asked
  twice, or at two shops, counts once in the total and once per shop).
- **Periods** — `lifetime` (all), `monthly` (live report month), `weekly` (this Sun–Sat week to
  date), `lastweek` (previous complete Sun–Sat week), **`current` = still waiting** (any date,
  `is_purchased` not set — the live call-back list).
- **Bags are recorded from June 2026** — older OOS requests have no product, so Lifetime really
  starts in June 2026 (the hover says so).
- **Chip:** `📞 N asked` (`📞 N waiting` for Waiting now), hidden when 0. Hover **or tap** opens the
  per-shop list, high → low (`Hilton 4 · Thika 2 · …`), then **each colour asked for** with its own
  shops (`Black 63 — Ktda 23 · Eldoret 6`); an outside tap closes it.
- **Stock beside every shop (live Odoo on-hand):** each shop count carries that shop's current
  stock of the bag — at bag level in "By shop", and of **that colour** under "By colour"
  (`Mombasa 2 · 0 in stock`, red at 0, green above). Same bag/colour matching as the counts;
  stock is today's whatever the period. Website has no shelf (shows "online"); a shop with no
  stock code shows nothing. Data: `lib/oos_callbacks.attach_stock` over `lib/stock.odoo_stock_by_shop_code`,
  so `shops` / colour shops are `[shop, people, stock|null]`.
- **Offline:** if Odoo can't be read (and there's no cached copy) the block is empty and no chips show;
  the page still builds.

**On this page:** `BOO.oos = {period: {bag: {total, shops}}}`, keyed exactly like the `onBags` /
`offBags` rows — the page's own `base()` classification (`bag_classifier` infer, laptop sleeves,
new products), so colour shades fold into the bag. **Kenya only**, like the page: Sinza and Uganda
requests are left out (Website stays — it's a Kenya till). Both bag tables get a sortable
**Call-backs** column (the chip). It follows the **Period** dropdown (Monthly / Weekly / Last week);
a **Waiting now** toggle switches the column to `current`.
**Colours:** each bag entry carries `colours: [[colour, people, [[shop, people], …]], …]`, high → low;
the colour is the colour **family** (`lib/colours.family` — Maroon → Red, Choco → Brown). A request whose product has no colour shows as "No colour".


## Shop birthdays

Opening anniversaries from [shop-birthdays.md](shop-birthdays.md) (shown from 30 days before to 1 day after): a 🎂 badge beside the shop name in the shops table (`BOO.birthdays`).

## Sinza & Uganda (Oct 2026) — replaced 9 Oct 2026

> Superseded by *Three countries, one page*: the switch and the separate market view were removed; the receipt
> rules below still decide combos vs singles. The section is kept for history.

A **market switch** (Kenya | Sinza | Uganda) sits at the top. It defaults to Kenya, is remembered per browser, and
uses the same period picker. Kenya is unchanged. Sinza (tills `sinza`, `dar-es-alam`, TSh) and Uganda (till `uganda`,
USh) follow the **same on-offer rule as Kenya** (8 Oct 2026): **on offer = combo sales + the market's deal singles**.
Those markets have no Power Deal / Deal of the Week. Their deals are the **listed singles** in `offers_monthly.csv`
(the same list the Combos page uses), so:

- **On offer:** every **combo** read from the till receipts (running + self-made), plus **single sales of a bag on
  the market's singles list**.
- **Not on offer:** every other single sale, including a listed-combo bag bought on its own. There are no timed
  offers in these markets.
- **Others:** **bulk** receipts (5+ bags), reported apart.

Combos come from receipts (`lib/receipt_combos.py`): refunds dropped; 5+ bags = bulk; bags at the same unit price
on one receipt = a combo; 2+ leftover bags at different prices = one combo; a lone bag = a single. A combo fitting a
listed combo = running, else self-made. Delivery, gift bags and non-bag lines are ignored.

**Shown per market and period:**
- KPI cards: on / not on / others, with money, bags and share.
- *Where the on-offer money comes from*: Running combos · Self-made combos · Listed singles.
- On-offer and not-on-offer bag tables: bag, units, money, and bags inside self-made combos.

Running combos are counted by combo, not by bag, because a receipt doesn't say which option of a slot was picked.
Money is in TSh / USh with KSh in brackets (25 TSh = 1 KSh, 35 USh = 1 KSh).

Data: `BOO.markets = {sinza, uganda}`, each `{label, currency, fx, periods: {monthly, weekly, lastweek[, custom]}}`.
Each period has `{label, range, from, to, totals: {on, off, oth}, sources: [{label, units, revenue}],
onBags: [{bag, units, revenue}], offBags: [{bag, units, revenue, comboBag}], comboBags: {bag: units},
bulk: {receipts, bags, revenue}}`. Built by `receipt_combos.offer_split()`, a pure function tested in
`tests/test_receipt_combos.py`.

## Regenerate

```
python generators/self_made_combos.py    # writes bags_offer_source.json (on-offer set + not-on-offer list)
python generators/bags_on_offer.py       # DENRI_LAUNCHER=1 to skip the browser tab
```
If `bags_offer_source.json` is missing or older than 15 minutes, `bags_on_offer.py` rebuilds it
live by running `self_made_combos.fetch()`.

## Layout (laptop / tablet / phone)

- **Laptop (> 820px):** full tables; the six KPI cards sit in one row; the two bag tables are
  stacked full-width (side by side they were too narrow — columns were cut off).
- **≤ 820px (tablet, narrow window, Streamlit with the sidebar open on a small laptop):** every
  table (`table.rt`) turns each row into a labelled card (`td[data-label]`), 4 values per line on a
  tablet, 2 on a phone — nothing scrolls sideways. Under-performing shops keep the red card.
- **≤ 700px (phone):** KPI cards 2 per row, tighter padding/fonts, shorter chart. The bag lists
  keep their own scroll (36rem) so the page doesn't become endless.
- Stock / days of cover are filled for **every** not-on-offer bag from `stockMap` in
  `bags_offer_source.json` (Kenya stock, sheet + Odoo live) ÷ this month's pace on the days the bag
  sold (single sales + combo prints).
- Check changes at 390px in a real narrow frame — headless Chrome won't shrink a window below
  ~500px, so a plain `--window-size=390` screenshot is cropped, not reflowed.

## Corporate-lead till orders

**Corporate-lead till orders (16 Oct 2026, user's call — revised the same day):** when a client the **Corporate team** brought in (a Corporate-app lead) pays at a shop till, the sale is **credited to that shop** like any till sale, but it's still marked as a Corporate lead (October: ESK Company, HAZINA/29958 + 29613, KES 1,707,197 → Hazina, "Corporate app lead 17 Sep · Scola Mithiri"). One that hasn't paid yet goes to the shop that hunted it (quote note → bought there before → client's town), still noted as a Corporate lead; with no shop link it isn't shown at all until something is paid at a till. Here: they count in the shop's till revenue (shop vs target) and its bag lines, like any till sale.

## Bag of month row and Odoo monthly offers (6 Dec 2026, user's call)

- **Bag of month** (`BOTM`) is its own offer-type row, after Deal of wk, counted as on offer: a Kenya single sale on
  an Odoo deal labelled "Bag of the Month" (`lib/odoo_deals.campaigns`). Order: Power Deal → Deal of the Week → Bag of
  the Month → Mid-month offer.
- A Kenya sale on an Odoo **monthly offer** (`pos_monthly_offer`) is a single: Mid-month offers, part "Listed singles".
