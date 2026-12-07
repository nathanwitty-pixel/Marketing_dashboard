# Offers vs Odoo (offer check)

**What it is:** on every rebuild of the Bags on Offer page, `lib/offer_check.py` compares each line of the month's offer
lists with what Odoo will charge at the tills. It also checks that the Supabase archive is reachable and holds last
month. User's call, 6 Dec 2026 (options 1 + 4 + 6: page panel, exceptions CSV, Supabase check).

| Output | Where |
|---|---|
| Red / green panel "Offers vs Odoo" | Bags on Offer page, under the KPI tiles (`html/bags_on_offer.html`, `BOO.offerCheck`) |
| Exceptions CSV to send to the person who sets up Odoo | `data/offer_exceptions.csv` (only the lines that need a fix) |
| Full result | `data/offer_check.json` |
| Run on its own | `python -m lib.offer_check` (prints the exceptions) |

> **Panel hidden (7 Dec 2026, user's call).** `html/bags_on_offer.html` returns early from the panel script, so
> "Offers vs Odoo" does not show. The check still runs on every rebuild and writes `data/offer_exceptions.csv`.
> To show it again, delete the `return;   // HIDDEN 7 Dec 2026` line.

## The offer lists (input)

The monthly uploads, picked by Month and Year (`lib/offer_data.month_rows`):

- `data/offers_monthly.csv`: Kenya, Sinza and Uganda combos and singles. `Bags` = the standard bag names, `+` between
  the bags of a combo, `/` between the bags a shop can choose. `Now` = the offer price, VAT included, in the market's currency.
- `data/deals_kenya.csv`: Kenya Power Deals (`Type` = Power Deals, `Current` = the offer price). A deal on two bags
  ("Cairo/Monah") is one row per bag.

A month with no rows gives one "Missing: upload the month's lists" line.

## Where Odoo keeps each list (checked 6 Dec 2026)

| List | Odoo | Price compared |
|---|---|---|
| Combos, Kenya | `family_combo` → `product_template`, plus every approved `pos_combo_request.combo_product_id` | `list_price × 1.16` |
| Combos, Sinza / Uganda | same combo product | that market's pricelist (TANZANIA / UGANDA) fixed price `× 1.18` |
| Singles, Sinza / Uganda | `pos_monthly_offer` (active, today in its dates, market currency) | `price_incl` |
| Power Deals, Kenya | the bag's own **list price** (`list_price × 1.16`, any colour; Dec 2026 Power Deals are set this way), or a KES `pos_monthly_offer`, or a Kenya pricelist fixed price running 20+ days, or a weekly deal labelled "power" | price with VAT |

The month's official combos are also created through the combo request screen (`pos_combo_request`), so requested
combos are not left out.

## Bag of the Month (added 6 Dec 2026, user's call)

No list is shared for it: the check reads it from Odoo (`pos_weekly_deal_request`, label "Bag of the Month", approved,
today in its dates; bags from `pos_weekly_deal_bag`, removed bags left out). Each bag must have a live price rule at
the deal price (× 1.16) at every till on the request (`pos_weekly_deal_request_product_pricelist_item_rel`). The panel
lists every bag (was, now, dates, tills, live at every till).

**Only the shared offers are checked** (6 Dec 2026, user's call): Odoo offer prices that no list explains are not
reported any more.

**Dates:** every shared offer runs from the 1st to the last day of its month. Sinza singles and Bag of the Month
carry Odoo dates; Uganda / Sinza combo prices carry the pricelist rule's dates; Kenya combos use the product's
list price, which has no dates (it does not stop by itself at month end).

## Every offer this month, sold or not (6 Dec 2026, user's call)

`run()` writes `sales`: one row per offer, by offer type, with **Sold this month** and **Last 7 days** (0 in red,
not-sold rows first, "N not sold yet" per type):

| Offer type | Rows | Sold = |
|---|---|---|
| Combos | the month's combo list | see below |
| Power Deals | Kenya Power Deal list | Kenya single sales of the bag (name starts with it), not combo sub-lines |
| Singles | Sinza / Uganda singles list | receipts: listed single bags sold on their own (`singlesOffer`) |
| Bag of the Month | each bag on the Odoo deal | bags sold ON the deal: its tills, its dates (`lib/odoo_deals`) |
| Deals of the Week | each bag family per Odoo round | bags sold ON the deal, this month's days only |

### Combos sales (6 Dec 2026)

The panel lists every combo on the month's list with its sales: **Sold this month** and **Last 7 days**, 0 in red.
Kenya counts the Odoo combo products that sell at the offer's price (the combo's own line, not its bag lines).
Sinza and Uganda count receipts (`lib/receipt_combos.market_summary`, the combos pages' rule), because those tills
ring a combo's bags as separate lines. The weekly report's combos slide for each market adds "Not sold yet this
month: …" from `data/offer_check.json` (only when that file is from today and for the slide's month).

## Matching rules

1. Each `+` part of the list's Bags must find one of its `/` options in the Odoo combo name, and the Odoo name must
   have the same number of parts. Words used: the first word of the bag name, or the `KEY` table in the module
   (TRAVEL → "standard", MAN BAG → "man", MINI ZURI → "zuri", DOUBLE PRESS → "double" …).
2. Among the matches, the one at the list price (±2 for rounding) wins, then an official name (no colour words),
   then the newest.

| Status | Meaning |
|---|---|
| OK | an official Odoo combo / offer has the list price |
| Missing | no Odoo combo or offer price for it |
| Price differs | it is in Odoo at another price |
| No price | the combo is in Odoo, but not on that market's pricelist |
| Duplicate | (not used since 6 Dec 2026: the list's price runs; another combo with the same name shows as a note on the OK line, user's call for Sinza Alpha 158,000 vs 120,000) |
| Shop-made only | only a shop's one-off combo (colours in the name) has the price; the official one is missing |
| Wrong dates | the Odoo price starts after the 1st or ends before the last day of the month (the shared lists run the whole month, user 6 Dec 2026). No date in Odoo = always on |
| Not live everywhere | Bag of the Month: a till on the request has no live price rule at the deal price |

## Supabase

`supabase_status()` connects with `SUPABASE_DB_URL` from `.env` (6 s time-out) and reads the newest month in
`denri_mkt_monthly`. States: `ok`, `behind` (last month missing: run `scripts/month_end.py`), `down` (cannot connect;
"not available", "circuit breaker" or a time-out usually means the free project is paused: restore it in the
Supabase dashboard), `no-config`.

## December 2026 result (fixed check, 6 Dec evening)

49 of 52 OK. Two check bugs were fixed: the Power Deals are the bags' lowered list price (the tills sell at it,
e.g. Antitheft 2,200 × 242), and the Sinza / Uganda poster-deal combos made in the request hub (CBR/2026/1154–1176,
reason "December 2026 poster deal: …") are not all in `family_combo`. Still open: Sinza Alpha + Antitheft + Man Bag
has two hub poster deals (CBR/2026/1154 at 158,000, was 202,500; CBR/2026/1175 at 120,000, was 147,500; only 158,000
is on the list), and Bag of the Month is not live at Kisii for Mini Maya Wooven Black and Maroon.

## December 2026 result (first run, 6 Dec)

First run: 32 of 47 lines OK; with Bag of the Month 35 of 52 (Mini Maya Wooven Black and Maroon have no live
1,200 rule at Kisii, which has its own 1,600 rule). Fix in Odoo: the 11 Kenya Power Deals have no Odoo price; Sinza Mini Zuri + Lunchset and Safiri +
Washbag/Nizana are missing; Sinza Alpha + Antitheft + Man Bag exists twice (158,000 and 120,000); Uganda Safiri +
Man Bag exists only as a shop-made combo. Supabase was not reachable (paused).
