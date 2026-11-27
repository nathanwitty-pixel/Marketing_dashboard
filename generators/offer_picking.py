"""
offer_picking.py
─────────────────────────────────────────────────────────────────
Offer Picking — a planning tool for which offers/combos to run.

Two jobs (built incrementally):
  1. PROFIT RANKING of the offers currently running — real profit per combo
     = selling price − production cost (BOM). So you can see which offers make
     the most money (a cheap-to-make combo can beat a high-revenue one) and
     which to keep, push, or drop.
  2. NEXT-MONTH PICKER (scaffolded) — take the combos that ran in a reference
     month (e.g. Oct 2025) and match them to CURRENT Odoo stock, so you only
     plan combos you can actually assemble now. Awaiting the reference list.

Data sources:
  • self_made_combos.html  → the SMC payload (running combos: units, revenue,
    component bags + live Odoo stock). Reused so numbers stay consistent and we
    don't re-query — so this runs AFTER self_made_combos.py.
  • "Updated BOMs" sheet   → per-bag production cost (col A = bag, col G = cost).
  • Offers sheet (pending) → official price (D) + offer price (F). When shared,
    swap the price source from actual-sales to the official offer price.

Injects `OP` into offer_picking.html between the OP_DATA markers.
─────────────────────────────────────────────────────────────────
"""
import os
import re
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # project root → lib/
from lib import paths

SMC_HTML = paths.html("self_made_combos.html")
HTML = paths.html("offer_picking.html")
# Local downloaded copy of the offers-sheet prices — refreshed on every successful run,
# consulted automatically when the Google Sheet is unreachable (see _read_offers).
OFFERS_CACHE = paths.data("offers_prices.json")

# Google Sheets: production BOM (accessible) + offers (pending share)
BOM_GID = 678614335

# category/colour words dropped when matching a combo alternative to a BOM bag type
_STOP = {"HANDBAG", "BAG", "TRAVEL", "BACKPACK", "SLING", "SLINGBAG", "COMBO", "OR", "THE",
         "MINI", "BLACK", "GREY", "GREEN", "BROWN", "NUDE", "RED", "BLUE", "MAROON",
         "SPICE", "BEIGE", "CRACKED", "WOOVEN", "PRO", "MAN"}
# Bag-name aliases — reuses the stock-levels name-matching (self_made_combos BAG_ALIASES):
# the attendants' combo wording → the BOM/catalogue bag type. e.g. "Standard" is sold as
# "Standard Travel" but the BOM lists it as TRAVEL, so both map to TRAVEL — that's how a
# bag missing its own BOM row is matched under another name.
_ALIAS = {"STANDARD TRAVEL": "TRAVEL", "STANDARD": "TRAVEL",
          "LAPTOP BACKPACK": "CODE 3", "NEO MAN BAG": "NEO MAN", "CAIRO BACKPACK": "CAIRO BP",
          "ANTI THEFT": "ANTITHEFT", "MIN UMBRA": "MINI UMBRA", "ZIPPED": "ZIPPED LUNCHSET"}


def _apply_alias(up):
    """Apply bag aliases, longest key first (so 'STANDARD TRAVEL' wins over 'STANDARD')."""
    for a, b in sorted(_ALIAS.items(), key=lambda kv: -len(kv[0])):
        up = re.sub(r"\b" + re.escape(a) + r"\b", b, up)
    return up


# Bags that are NEVER discounted — priced at the original/full price (col D) even for the
# "NOW" price, so they carry no offer reduction. Matched by name (equal or word-prefix, so
# "LOOP" catches "LOOP BP", "MEGA" catches "MEGA BAGPACK").
FULL_PRICE_BAGS = ("MEGA", "TAJI", "LOOP", "ZULA")


def _is_full_price(name):
    up = str(name).upper().strip()
    return any(up == b or up.startswith(b + " ") for b in FULL_PRICE_BAGS)

# Reference-month combos to consider for next month, matched against current Odoo stock.
# (October 2025, user-supplied.) Each line: bags joined by '+', alternatives by '/'.
OCT_2025_COMBOS = [
    "Amaya + Nizana/Zipped",
    "Code 3 + Man Bag/Nizana",
    "Fabela + Code 3/Double Press + Luna/Nizana",
    "Jumbo + Standard/Antitheft",
    "Lola + Mini Zuri/Trecento",
    "Mega/Kai + Man Bag/Nizana/Mini Umbra",
    "Safiri + Standard/Liam/Antitheft",
    "Sierra + Nizana",
    "Standard + Liam + Kaz",
    "Standard + Code 3/Double Press + Mini Umbra/Man Bag",
]

# The full 2025 monthly combo calendar (user-supplied) — for the seasonality analysis.
MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHLY_COMBOS_2025 = {
    "Jan": ["Butterfly/Moonbag + Man Bag/Zane", "Gym Bag + Lunchset/Zipped", "Fayola + Man Bag",
            "Lola + Mini Zuri/Oval", "Code 3 + Man Bag", "Travel + Code 3/Double Press + Man Bag/Nizana",
            "Jumbo + Antitheft/Double Press", "Antitheft/Tyler + Man Bag/Zane", "Amaya + Nizana/Zipped",
            "Travel + Nizana/Man Bag"],
    "Feb": ["Baby Bag get Travel free", "Butterfly/Moonbag + Man Bag/Zane", "Code 9/Cairo + Travel",
            "Elyse + Zipped/Lunchset", "Lola + Mini Zuri/Trecento", "Oval + Travel/Fabela",
            "Safiri + Antitheft", "Travel + Code 3/Double Press + Man Bag/Nizana", "Travel + Nizana/Man Bag",
            "Zane/Big Man + Ace/Nizana"],
    "Mar": ["Bonita/Pocket + Antitheft", "Baby Bag get Travel free", "Elyse + Zipped/Lunchset",
            "Jumbo + Jumbo", "Lola + Avana/Mini Zuri", "Oval/Moon + Luna/Zane", "Reo + Kaz",
            "Safiri + Code 3", "Travel + Code 3/Double Press + Man Bag/Nizana", "Zuri + Liam/Nizana"],
    "Apr": ["Baby Bag get Travel free", "Gym Bag get Washbag free", "Elyse + Nizana/Zipped/Lunchset",
            "Fabela + Code 3/Double Press + Luna/Nizana", "Fabela + Code 9/Code 3", "Jumbo + Antitheft",
            "Jumbo + Travel/Liam", "Liam + Kaz", "Moon/Butterfly + Man Bag/Zane", "Safiri + Travel"],
    "May": ["Sierra get Liam/Travel free", "Code 3 + Man Bag/Nizana", "Elyse + Zipped/Lunchset/Nizana",
            "Gym Bag + Splash Bag", "Jumbo + Standard", "Jumbo + Jumbo", "Lola + Cathy",
            "Lola + Aurora/Moon", "Standard + Code 3/Double Press + Nizana/Man Bag", "Zuri get Zipped free"],
    "Jun": ["Big Man + Code 3/Double Press", "Feroz get Washbag free", "Elyse + Zipped",
            "Jumbo + Standard/Antitheft", "Jumbo + Fabela/Liam + Man Bag/Washbag", "Lola + Mini Zuri/Trecento",
            "Reo + Man Bag", "Safiri + Code 3", "Standard + Double Press/Code 3 + Man Bag/Nizana",
            "Standard + Antitheft"],
    "Jul": ["Amaya + Nizana/Zipped", "Baby get Liam free", "Code 3 + Man Bag/Nizana", "Elyse + Nizana/Zipped",
            "Fabela + Code 3/Double Press + Luna/Nizana", "Jumbo + Code 3/Double Press",
            "Lola + Mini Zuri/Trecento", "Safiri + Standard/Liam", "Safiri + Code 3",
            "Travel + Double Press/Code 3 + Man Bag/Nizana"],
    "Aug": ["Baby get Liam free", "Cathy/Skye + Nizana/Mandy", "Claire + Zipped", "Code 3 + Man Bag/Nizana",
            "Fabela + Code 3/Double Press + Luna/Nizana", "Jumbo + Jumbo", "Jumbo + Standard + Luna/Nizana",
            "Lola + Trecento/Mini Zuri", "Safiri + Standard/Antitheft", "Standard/Liam + Code 3/Double Press + Man Bag"],
    "Sep": ["Antitheft + Man Bag", "Baby Bag get Liam Travel free", "Elyse + Nizana/Zipped",
            "Fabela + Code 3/Code 9", "Gym Bag + Mini Umbra", "Jumbo + Jumbo", "Jumbo + Standard + Luna/Nizana",
            "Mini Zuri + Avana/Lola", "Safiri + Standard/Antitheft", "Standard + Code 3/Double Press + Man Bag"],
    "Oct": ["Amaya + Nizana/Zipped", "Code 3 + Man Bag/Nizana", "Fabela + Code 3/Double Press + Luna/Nizana",
            "Jumbo + Standard/Antitheft", "Lola + Mini Zuri/Trecento", "Mega/Kai + Man Bag/Nizana/Mini Umbra",
            "Safiri + Standard/Liam/Antitheft", "Sierra + Nizana", "Standard + Liam + Kaz",
            "Standard + Code 3/Double Press + Mini Umbra/Man Bag"],
    "Nov": ["Baby get Liam free", "Cathy/Skye + Nizana/Mandy", "Elyse + Zipped",
            "Fabela + Code 3/Double Press + Luna/Nizana", "Jumbo + Standard", "Jumbo + Standard + Luna/Mini Umbra",
            "Lola + Trecento/Mini Zuri", "Safiri + Standard/Antitheft",
            "Standard/Liam + Code 3/Double Press + Man Bag", "Standard + Liam + Kaz"],
    "Dec": ["Bonita + Code 3", "Claire + Nizana/Zipped", "Code 3 + Man Bag/Nizana",
            "Fabela + Code 3/Double Press + Luna/Nizana", "Jumbo + Monah/Cairo", "Lola + Mini Zuri/Trecento",
            "Safiri + Standard/Liam/Antitheft", "Standard + Liam + Kaz", "Standard + Mini Umbra",
            "Standard + Code 3/Double Press + Man Bag"],
}


def _read_bom_costs():
    """{BAG TYPE (upper): production cost} from bom_costs.json — the local copy of the BOM
    costs (edit it by hand; no sheet is read any more — docs/offer-picking.md)."""
    try:
        raw = json.load(open(paths.data("bom_costs.json"), encoding="utf-8"))
        return {str(k).strip().upper(): float(v) for k, v in raw.get("costs", {}).items()}
    except Exception:                                        # noqa: BLE001
        return {}


# Staff price list wording → the catalogue bag type (staff_prices.json keeps the list's own names).
STAFF_ALIAS = {
    "ADRIAN CAMERA BACK PACK": "ADRIAN", "ALPHA": "ALPHA TRAVEL", "ARIA": "ARIA SLING",
    "ARLO": "ARLO MAN BAG", "AVANA": "AVANA HB", "BUTTERFLY/ROUND SLING": "BUTTERFLY SLING",
    "CAIRO": "CAIRO BP", "CATHY SLING BAG": "CATHY HANDBAG", "CELINE": "CELINE SLING BAG",
    "CESS HB": "CESS", "CHASE THIGH BAG": "CHASE", "CLAIRE": "CLAIRE HANDBAG", "COLLEGE": "COLLEGE HB",
    "DARIA BACKPACK": "DARIA", "DOUBLE PRESS BACKPACK": "DOUBLE PRESS", "ELEKTRA THIGH BAG": "ELEKTRA",
    "ELLA": "ELLA SLING", "FABELLA": "FABELA", "FANNYPACK AMAPIANO": "FANNY AMAPIANO",
    "JAYDEN": "JAYDEN MAN", "KAI BACKPACK": "KAI", "KAOS BACKPACK": "KAOS", "KATE SLING BAG": "KATE",
    "KAZ TRAVEL BAG": "KAZ", "LEGACY BRIEFCASE": "LEGACY", "LIAM TRAVELER": "LIAM", "LITE TRAVEL": "LITE",
    "LOOP(IMARA) BP": "LOOP BP", "MANDY HANDBAG": "MANDY HB", "MEGA BACKPACK": "MEGA",
    "MINI SCHOOL BAG": "MINI SCHOOL", "MONAH BACKPACK": "MONAH BP", "MONTANA SLING BAG": "MONTANA",
    "MRADI": "MRADI TRAVEL", "NEO MANBAG": "NEO MAN", "NYLA": "NYLA BP", "OLD MESSENGER": "0LD MESSENGER",
    "POH": "POH HAIRISTIC", "PRIME BACKPACK": "PRIME", "REESTO CHEST BAG": "REESTO CHEST",
    "REO": "REO TRAVEL", "RUNNING ARMBAND": "ARM BAND", "S .TRAVEL": "TRAVEL",
    "SAFIRI BACKPACK": "SAFIRI BP", "SCARLET HB": "SCARLET", "SHUGLI": "SHUGLI BACKPACK",
    "TRI MIO": "TRIO MIO", "VAL TOTE": "VAL", "VOYAGE TRAVEL BAG": "VOYAGE",
    "WONDER LUXE": "WANDER LUXE", "ZANE MAN BAG": "ZANE MAN", "ZING": "ZING SLING",
}


def _staff_key(name):
    """Letters and digits only, so 'CODE3' meets 'CODE 3' and 'FANNYPACK(N)' meets 'FANNYPACK N'."""
    return re.sub(r"[^A-Z0-9]", "", str(name).upper())


def _read_staff_prices():
    """{_staff_key(catalogue bag type): staff price} from staff_prices.json (a 0 = no price)."""
    try:
        raw = json.load(open(paths.data("staff_prices.json"), encoding="utf-8"))
    except Exception:                                        # noqa: BLE001
        return {}
    out = {}
    for k, v in raw.get("prices", {}).items():
        up = str(k).strip().upper()
        if isinstance(v, (int, float)) and v > 0:
            out[_staff_key(STAFF_ALIAS.get(up, up))] = round(v)
    return out


def _read_bag_prices():
    """{BAG (upper): official full price} from bag_original_prices.json (fallback)."""
    p = paths.data("bag_original_prices.json")
    try:
        raw = json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}
    return {str(k).strip().upper(): v for k, v in raw.items()
            if not str(k).startswith("_") and isinstance(v, (int, float))}


def _write_offers_cache(offers):
    """Save a local, human-editable copy of the offers prices to OFFERS_CACHE."""
    import datetime as _dt
    # Keep what only this file knows: the hand-entered "offerAlts" (the sheet has no such
    # column) and the current "_lock". Without this a single unlocked run rewrites the file
    # wholesale and every alternate price is lost silently.
    prev, prev_lock = {}, False
    try:
        _raw = json.load(open(OFFERS_CACHE, encoding="utf-8"))
        if isinstance(_raw, dict):
            prev = _raw.get("offers", {}) if isinstance(_raw.get("offers"), dict) else {}
            prev_lock = bool(_raw.get("_lock"))
    except Exception:                                        # noqa: BLE001
        pass
    for _bag, _val in (offers.items() if isinstance(offers, dict) else []):
        if not isinstance(_val, dict) or "offerAlts" in _val:
            continue
        _alts = (prev.get(_bag) or {}).get("offerAlts")
        if isinstance(_alts, list) and _alts:
            _val["offerAlts"] = _alts
    payload = {
        "_note": ("Local copy of the offers-sheet prices (price = full price col D, "
                  "offer = offer price col F, category = col C). Auto-refreshed on every "
                  "successful run and consulted automatically when the Google Sheet is "
                  "unreachable. Set \"_lock\": true to use THIS file as the source of truth — "
                  "your hand edits then win and are never overwritten by the sheet."),
        "_updated": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "_source": "local copy (the offers sheet is no longer read)",
        "_lock": prev_lock,                                  # preserve, never force back to False
        "offers": offers,
    }
    try:
        with open(OFFERS_CACHE, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)
    except Exception:                                        # noqa: BLE001
        pass


def _read_offers_cache():
    """Load the downloaded copy: ({BAG: {category, price, offer}}, locked?)."""
    try:
        raw = json.load(open(OFFERS_CACHE, encoding="utf-8"))
    except Exception:                                        # noqa: BLE001
        return {}, False
    src = raw.get("offers", {}) if isinstance(raw, dict) else {}
    out = {}
    for k, v in (src.items() if isinstance(src, dict) else []):
        if not isinstance(v, dict):
            continue
        try:
            entry = {
                "category": str(v.get("category", "")).strip().upper(),
                "price": float(v.get("price") or 0),
                "offer": float(v.get("offer") or 0),
            }
        except (ValueError, TypeError):
            continue
        # "offerAlts" = every allowed offer price for the bag (the slash-separated list).
        # A bad entry drops only itself, never the bag: "offer" is the default and must
        # always be a member, so the picker can never offer fewer prices than the engine used.
        alts = []
        for a in (v.get("offerAlts") or []) if isinstance(v.get("offerAlts"), list) else []:
            try:
                a = float(a)
            except (ValueError, TypeError):
                continue
            if a > 0 and a not in alts:
                alts.append(a)
        if entry["offer"] and entry["offer"] not in alts:
            alts.insert(0, entry["offer"])
        if len(alts) > 1:
            entry["offerAlts"] = alts
        out[str(k).strip().upper()] = entry
    return out, bool(raw.get("_lock")) if isinstance(raw, dict) else False


def _read_offers():
    """{BAG (upper): {category, price, offer}} → (offers, source), from offers_prices.json — the
    local copy of the old offers sheet (edit it by hand; no sheet is read any more). Category drives
    handbag detection; offer price is what handbags value at."""
    cached, _locked = _read_offers_cache()
    if cached:
        return cached, "offers_prices.json (local copy)"
    return {}, "unavailable (offers_prices.json missing)"


def _read_smc_payload():
    """Parse `const SMC = {…}` out of self_made_combos.html (no DB round-trip)."""
    html = open(SMC_HTML, encoding="utf-8").read()
    i = html.find("const SMC =")
    j = html.find("{", i)
    depth, instr, esc, k = 0, False, False, j
    while k < len(html):
        c = html[k]
        if instr:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return json.loads(html[j:k + 1])
        k += 1
    return {}


def _alt_cost(alt, cost):
    """One combo alternative (e.g. 'Amaya Handbag') → its BOM production cost."""
    up = _apply_alias(str(alt).upper().strip())
    words = [w for w in re.split(r"[^A-Z0-9]+", up) if w]
    core = " ".join(w for w in words if w not in _STOP).strip()
    for cand in (up, core):
        if cand in cost:
            return cost[cand], cand
    best, blen = None, 0
    for k in cost:
        if core and (core.startswith(k) or k.startswith(core)) and len(k) > blen:
            best, blen = k, len(k)
    return (cost[best], best) if best else (None, None)


def _combo_slots(name):
    """Combo name → list of slots, each a list of alternative strings."""
    slots = []
    for grp in re.split(r"\s*\+\s*|\s+[x×]\s+", str(name), flags=re.I):
        alts = [a.strip() for a in re.split(r"\s+or\s+|/", grp, flags=re.I) if a.strip()]
        if alts:
            slots.append(alts)
    return slots


def _combo_cost(name, cost):
    """Production cost = Σ over slots of the average matched-alternative cost.
    Same-bag combos (Jumbo+Jumbo) therefore count each slot → the ×2 you expect."""
    total, missing = 0.0, []
    for alts in _combo_slots(name):
        vals = []
        for a in alts:
            bc, _ = _alt_cost(a, cost)
            if bc is None:
                missing.append(a)
            else:
                vals.append(bc)
        total += (sum(vals) / len(vals)) if vals else 0
    return total, missing


def _resolve_bag(name, cost, bomkeys):
    """Resolve any bag wording → (canonical BOM bag type, cost or None, in_bom).
    Reuses the stock-levels aliases (STANDARD→TRAVEL, etc.)."""
    up = _apply_alias(str(name).upper().strip())
    if up in cost:
        return up, cost[up], True
    for k in bomkeys:                                       # bomkeys sorted longest-first
        if up == k or up.startswith(k + " ") or k.startswith(up + " ") or up.startswith(k) or k.startswith(up):
            return k, cost[k], True
    return up, None, False                                  # real bag not in the BOM


def _build_catalog(cost, prod, bomkeys, offers):
    """Every bag the user can pick for a slot, with two prices from the offers sheet:
    `valueWas` = full price (col D) and `valueNow` = offer price (col F). Bags not on the
    sheet fall back to 2 × production cost for both. `value` mirrors valueNow."""
    bag_stock = {}
    # A bag with no BOM row (e.g. LAMORA) would otherwise keep each colour as its own entry
    # ("LAMORA BLACK", "LAMORA RED" …) while the offers-sheet "LAMORA" showed 0 stock — so
    # fold it into the offers-sheet bag type it starts with (whole words, longest first).
    offer_keys = sorted(offers.keys(), key=len, reverse=True)
    for nm, q in prod.items():
        canon, _, in_bom = _resolve_bag(nm, cost, bomkeys)
        if not in_bom:
            canon = next((k for k in offer_keys if canon == k or canon.startswith(k + " ")), canon)
        bag_stock[canon] = bag_stock.get(canon, 0) + int(q or 0)
    names = set(cost.keys()) | set(bag_stock.keys()) | set(offers.keys())
    staff = _read_staff_prices()
    cat = []
    for n in sorted(names):
        c = round(cost[n]) if n in cost else None
        o = offers.get(n, {})
        fallback = (2 * cost[n]) if n in cost else None
        was = o.get("price") or fallback                      # col D full price
        now = o.get("offer") or o.get("price") or fallback    # col F offer price
        if _is_full_price(n):                                  # never discounted → NOW = full price
            now = was
        # Every allowed NOW price for this bag (high→low), always including valueNow itself.
        # A never-discounted bag has nothing to choose from — it sits at the full price.
        alts = [round(a) for a in (o.get("offerAlts") or []) if a]
        if _is_full_price(n):
            alts = []
        if now and round(now) not in alts:
            alts.append(round(now))
        alts = sorted({a for a in alts if a}, reverse=True)
        cat.append({"name": n, "cost": c, "stock": int(bag_stock.get(n, 0)),
                    "valueWas": (round(was) if was else None),
                    "valueNow": (round(now) if now else None),
                    "value": (round(now) if now else None),
                    "valueAlts": (alts if len(alts) > 1 else []),
                    "staff": staff.get(_staff_key(n)),
                    "isHandbag": o.get("category", "") == "HANDBAG",
                    "category": o.get("category", "")})
    return cat, bag_stock


def _next_month(cost, offers, ref_month="October 2025"):
    """Reference-month combos matched to current Odoo stock, laid out like the offers sheet
    — a fixed 3-pair grid (slot/slot ➕ slot/slot ➕ slot/slot), each slot pickable (or Zero).
    Prices: NOW = Σ MAX(offer price per pair), WAS = Σ MAX(full price per pair). Pre-fills the
    grid from each October combo; the page lets the user change every slot freely."""
    from lib import stock as _stock
    prod = _stock.odoo_stock_by_product("kenya")            # {PRODUCT NAME: qty} live Kenya
    bomkeys = sorted(cost.keys(), key=len, reverse=True)
    catalog, _ = _build_catalog(cost, prod, bomkeys, offers)
    cat = {c["name"]: c for c in catalog}

    def bag(canon):
        return cat.get(canon, {"name": canon, "cost": 0, "stock": 0, "valueNow": 0, "valueWas": 0,
                               "valueAlts": []})

    cands = []
    for combo in OCT_2025_COMBOS:
        # map the combo's '+' slots (each with '/' alternatives) into a 3×2 grid
        grid = [["Zero", "Zero"], ["Zero", "Zero"], ["Zero", "Zero"]]
        for gi, grp in enumerate(re.split(r"\s*\+\s*", combo)[:3]):
            alts = []
            for a in re.split(r"/", grp):
                a = a.strip()
                if not a:
                    continue
                canon, _, _ = _resolve_bag(a, cost, bomkeys)
                if canon not in alts:
                    alts.append(canon)
            for ai, canon in enumerate(alts[:2]):
                grid[gi][ai] = canon

        price_now = price_was = cost_sum = 0.0
        builds = []                                          # (pair stock, [bag names])
        for pair in grid:
            slotbags = [bag(x) for x in pair if x and x != "Zero"]
            if not slotbags:
                continue
            now = max((b.get("valueNow") or 0) for b in slotbags)
            was = max((b.get("valueWas") or 0) for b in slotbags)
            top = max(slotbags, key=lambda b: (b.get("valueNow") or 0))
            price_now += now
            price_was += was
            cost_sum += (top.get("cost") or 0)
            builds.append((sum(int(b.get("stock") or 0) for b in slotbags),
                           [b["name"] for b in slotbags]))
        buildable = min((s for s, _ in builds), default=0)
        scarce = min(builds, key=lambda x: x[0])[1] if builds else []   # bags of the scarcest pair
        profit = price_now - cost_sum
        cands.append({
            "combo": combo, "grid": grid, "buildable": buildable, "scarce": scarce,
            "priceNow": round(price_now), "priceWas": round(price_was),
            "cost": round(cost_sum), "profit": round(profit),
            "margin": (round(profit / price_now * 100, 1) if price_now else None),
        })
    cands.sort(key=lambda x: -x["profit"])
    return {"ready": True, "refMonth": ref_month, "candidates": cands, "catalog": catalog}


def _region_of(shop_up, SR):
    if shop_up in SR:
        return SR[shop_up]
    for suf in (" SHOP", " SALES", " POS", " STORE"):
        if shop_up.endswith(suf) and shop_up[:-len(suf)] in SR:
            return SR[shop_up[:-len(suf)]]
    return "Other"


def _seasonality(cost, prices, catalog):
    """Per combo in the 2025 monthly calendar: planned months, actual sales by CALENDAR
    month (POS combo '+' lines, Jul 2025 onward — the only window combos were rung as
    products), region split, recurrence, and the formula price. monthTotals lets the page
    de-trend (index a month vs its total) since combo volume is on a growth curve."""
    from lib import db
    from self_made_combos import _combo_sheet_slots, _combo_odoo_slots
    try:
        from self_made_combos import _SHOP_REGION_DEFAULT as SR
    except Exception:                                        # noqa: BLE001
        SR = {}
    bomkeys = sorted(cost.keys(), key=len, reverse=True)
    catval = {c["name"]: c for c in catalog}

    uniq, order = {}, []
    for mi, mn in enumerate(MONTH_NAMES):
        for c in MONTHLY_COMBOS_2025[mn]:
            if c not in uniq:
                uniq[c] = {"slots": _combo_sheet_slots(c), "months": []}
                order.append(c)
            uniq[c]["months"].append(mi + 1)
    sheet_slots = [(c, uniq[c]["slots"]) for c in order]

    def best_match(name):
        """Most-specific match: same slot count, every slot overlaps, and among those the
        combo whose alternatives overlap the sold product most tightly (so 'Safiri +
        Standard/Antitheft' wins over the looser 'Safiri + Antitheft')."""
        o = _combo_odoo_slots(name)
        best, best_score = None, -1.0
        for lbl, s in sheet_slots:
            if len(s) != len(o) or not all((o[i] & s[i]) for i in range(len(s))):
                continue
            overlap = sum(len(o[i] & s[i]) for i in range(len(s)))
            looseness = sum(len(x) for x in s)               # fewer spare alternatives = tighter
            score = overlap - 0.01 * looseness
            if score > best_score:
                best_score, best = score, lbl
        return best

    def price_of(slots):
        tot = 0.0
        for slot in slots:
            best = 0
            for tok in slot:
                canon, _, _ = _resolve_bag(tok, cost, bomkeys)
                b = catval.get(canon)
                if b and b.get("value") is not None and b["value"] > best:
                    best = b["value"]
            tot += best
        return round(tot)

    agg = {c: {"monthly": [0] * 12, "total": 0, "regions": {}} for c in order}
    month_totals = [0] * 12
    sql = """
    SELECT pt."name" AS product, UPPER(COALESCE(pc."name",'?')) AS shop,
           EXTRACT(MONTH FROM p.date_order)::int AS mo, SUM(pl.qty)::int AS units
    FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
    LEFT JOIN pos_session ps ON p.session_id=ps.id
    LEFT JOIN pos_config pc ON ps.config_id=pc.id
    LEFT JOIN product_product pp ON pl.product_id=pp.id
    LEFT JOIN product_template pt ON pp.product_tmpl_id=pt.id
    WHERE p.state IN ('done', 'invoiced', 'paid') AND pl.qty>0 AND pl.price_subtotal>0
      AND pt."name" LIKE '%+%' AND pt."name" NOT ILIKE '%delivery%' AND pt."name" NOT ILIKE '%customi%'
      AND lower(COALESCE(pc."name",'')) NOT IN ('sinza','dar-es-alam','uganda')
      AND p.date_order >= '2025-07-01'
    GROUP BY pt."name", shop, mo
    """
    df = db.run_query(sql, {})
    if df is not None and not df.empty:
        for _, r in df.iterrows():
            mo, u = int(r["mo"]), int(r["units"])
            month_totals[mo - 1] += u
            lbl = best_match(r["product"])
            if not lbl:
                continue
            a = agg[lbl]
            a["monthly"][mo - 1] += u
            a["total"] += u
            reg = _region_of(str(r["shop"]).strip().upper(), SR)
            a["regions"][reg] = a["regions"].get(reg, 0) + u

    combos = []
    for c in order:
        a = agg[c]
        top = max(a["regions"].items(), key=lambda kv: kv[1])[0] if a["regions"] else None
        combos.append({"combo": c, "months": uniq[c]["months"], "monthly": a["monthly"],
                       "total": a["total"], "price": price_of(uniq[c]["slots"]),
                       "topRegion": top, "regions": a["regions"], "recur": len(uniq[c]["months"])})
    combos.sort(key=lambda x: -x["total"])
    return {"monthNames": MONTH_NAMES, "monthTotals": month_totals, "combos": combos,
            "salesFrom": "Jul 2025",
            "note": "Combos are rung as POS products only from Jul 2025; earlier months show the plan, sales de-trend via month totals."}


MONTHLY_BAG_SALES_SQL = """
SELECT to_char(date_trunc('month', (p.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')), 'YYYY-MM') AS m,
       UPPER(pt."name") AS name, SUM(pl.qty) AS units
FROM pos_order p
JOIN POS_LINES(p) pl ON pl.order_id = p.id
JOIN pos_session ps ON ps.id = p.session_id
JOIN pos_config pc ON pc.id = ps.config_id
JOIN product_product pp ON pp.id = pl.product_id
JOIN product_template pt ON pt.id = pp.product_tmpl_id
WHERE (p.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date BETWEEN :s AND :e
  AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0
  AND pt."name" NOT LIKE '%%+%%'
  AND pt."name" !~* '(delivery|strap|customi[sz]ation|gift bag|kes discount|sample)'
  AND lower(pc."name") NOT IN ('sinza', 'dar-es-alam', 'uganda')
GROUP BY 1, 2
"""


def _monthly_bag_sales(catalog, cost, offers, months=5):
    """{"months": ["Jun", …], "keys": ["2026-06", …], "bags": [{bag, category, stock, monthly[], was, now, cost}]} —
    Kenya till units per bag type (bags inside combos count) for the last `months` complete months, oldest first."""
    import datetime as _dt
    from lib import db
    first_this = _dt.date.today().replace(day=1)
    keys, d = [], first_this
    for _ in range(months):
        d = (d - _dt.timedelta(days=1)).replace(day=1)
        keys.insert(0, d.strftime("%Y-%m"))
    s = _dt.date.fromisoformat(keys[0] + "-01")
    e = first_this - _dt.timedelta(days=1)
    df = db.run_query(MONTHLY_BAG_SALES_SQL, {"s": s.isoformat(), "e": e.isoformat()})
    bomkeys = sorted(cost.keys(), key=len, reverse=True)
    offer_keys = sorted(offers.keys(), key=len, reverse=True)
    sold = {}
    for r in (df.itertuples(index=False) if df is not None else []):
        canon, _, in_bom = _resolve_bag(r.name, cost, bomkeys)
        if not in_bom:
            canon = next((k for k in offer_keys if canon == k or canon.startswith(k + " ")), canon)
        if r.m in keys:
            row = sold.setdefault(canon, [0] * months)
            row[keys.index(r.m)] += float(r.units or 0)
    out = []
    not_bag = re.compile(r"(WIPE|CLEANER|GIFT BAG|FREE|SPRAY|STRAP|DISCOUNT|DELIVERY|SAMPLE)")
    for b in catalog:
        m = [round(x) for x in sold.get(b["name"], [0] * months)]
        if (b.get("stock") or 0) <= 0 and not any(m):
            continue
        if not (b.get("valueNow") or b.get("valueWas")) or not_bag.search(b["name"]):   # real, priced bags only
            continue
        out.append({"bag": b["name"], "category": b.get("category", ""), "stock": int(b.get("stock") or 0),
                    "monthly": m, "was": b.get("valueWas"), "now": b.get("valueNow"), "cost": b.get("cost"),
                    "alts": b.get("valueAlts") or []})   # other allowed offer prices (offers_prices.json offerAlts)
    return {"keys": keys, "months": [_dt.date.fromisoformat(k + "-01").strftime("%b") for k in keys], "bags": out}


TIMED_CFG = paths.data("timed_offers_config.json")
TIMED_BASE_DAYS = 28      # normal-day pace: the 28 days before the first timed offer up to yesterday, offer days out
TIMED_BULK_QTY = 10       # a POS line of 10+ units is a bulk / corporate order, left out (as on Timed Offers)

DAILY_BAG_SALES_SQL = """
SELECT to_char((p.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date, 'YYYY-MM-DD') AS d,
       UPPER(pt."name") AS name, SUM(pl.qty) AS units
FROM pos_order p
JOIN POS_LINES(p) pl ON pl.order_id = p.id
JOIN pos_session ps ON ps.id = p.session_id
JOIN pos_config pc ON pc.id = ps.config_id
JOIN product_product pp ON pp.id = pl.product_id
JOIN product_template pt ON pt.id = pp.product_tmpl_id
WHERE (p.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date BETWEEN :s AND :e
  AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0 AND pl.qty < 10
  AND pt."name" NOT LIKE '%%+%%'
  AND pt."name" !~* '(delivery|strap|customi[sz]ation|gift bag|kes discount|sample)'
  AND lower(pc."name") NOT IN ('sinza', 'dar-es-alam', 'uganda')
GROUP BY 1, 2
"""


def _timed_offer_history(catalog, cost, offers):
    """{BAG: {"days": [{d, name, was, now, units, today}], "offerDays", "offerUnits", "perDay", "normalPerDay", "lift"}}
    — every Kenya timed offer a bag ran in (from Nov 2026 Odoo's deals, lib/odoo_deals; before that
    data/timed_offers_config.json), its Kenya walk-in units on each offer day (bags inside combos count, bulk
    lines of 10+ left out), against its normal-day pace (docs/offer-picking.md)."""
    import datetime as _dt
    from lib import db, odoo_deals
    try:
        with open(TIMED_CFG, encoding="utf-8") as f:
            cfg = json.load(f)
    except OSError:
        cfg = {}
    except ValueError as ex:
        raise SystemExit(f"offer_picking: {TIMED_CFG} is not valid JSON ({ex})")
    today = _dt.date.today()
    bomkeys = sorted(cost.keys(), key=len, reverse=True)
    offer_keys = sorted(offers.keys(), key=len, reverse=True)
    names = {b["name"] for b in catalog}

    def canon(name):
        c, _, in_bom = _resolve_bag(name, cost, bomkeys)
        if not in_bom:
            c = next((k for k in offer_keys if c == k or c.startswith(k + " ")), c)
        if c not in names:
            c = next((n for n in sorted(names, key=len) if n.startswith(c + " ")), c)
        return c

    runs = {}                                    # BAG -> {iso day: {name, was, now}}
    for o in cfg.get("offers", []):
        if str(o.get("market", "Kenya")).lower() != "kenya" or not o.get("startDate") \
                or o["startDate"] >= odoo_deals.FROM.isoformat():          # Odoo has those (below)
            continue
        s = _dt.date.fromisoformat(o["startDate"])
        e = _dt.date.fromisoformat(o.get("endDate") or o["startDate"])
        for b in o.get("bags", []):
            p = (o.get("prices") or {}).get(b) or {}
            d = s
            while d <= min(e, today):
                runs.setdefault(canon(b), {})[d.isoformat()] = {"name": o.get("name", ""), "was": p.get("was"), "now": p.get("now")}
                d += _dt.timedelta(days=1)
    for c in odoo_deals.campaigns(odoo_deals.deals(odoo_deals.FROM, today)):
        name = (f"{c['start'].day} {c['start']:%b} " if c["start"] == c["end"] else "") + c["name"]
        for r in c["rows"]:
            d = max(r["date_start"], odoo_deals.FROM)
            while d <= min(r["date_end"], today):
                runs.setdefault(canon(r["family"]), {})[d.isoformat()] = {
                    "name": name, "was": round(r["was_incl"]) if r["was_incl"] else None,
                    "now": round(r["deal_incl"]) if r["deal_incl"] else None}
                d += _dt.timedelta(days=1)
    if not runs:
        return {}
    all_days = {d for r in runs.values() for d in r}
    first = _dt.date.fromisoformat(min(all_days))
    s = first - _dt.timedelta(days=TIMED_BASE_DAYS)
    df = db.run_query(DAILY_BAG_SALES_SQL, {"s": s.isoformat(), "e": today.isoformat()})
    if df is None:
        print("  Timed offer history: Odoo sales unreadable — left out")
        return {}
    sold = {}                                    # BAG -> {day: units}
    for r in (df.itertuples(index=False) if df is not None else []):
        c = canon(r.name)
        if c in runs:
            sold.setdefault(c, {})
            sold[c][r.d] = sold[c].get(r.d, 0) + float(r.units or 0)
    base_days = []                               # every full day in the window that no timed offer touched
    d = s
    while d < today:
        if d.isoformat() not in all_days:
            base_days.append(d.isoformat())
        d += _dt.timedelta(days=1)
    out = {}
    for bag, days in runs.items():
        u = sold.get(bag, {})
        rows = [{"d": d, **v, "units": round(u.get(d, 0)), "today": d == today.isoformat()} for d, v in sorted(days.items())]
        full = [r for r in rows if not r["today"]]
        normal = sum(u.get(d, 0) for d in base_days) / len(base_days) if base_days else 0
        per = sum(r["units"] for r in full) / len(full) if full else None
        out[bag] = {"days": rows, "offerDays": len(full), "offerUnits": sum(r["units"] for r in full),
                    "perDay": None if per is None else round(per, 1), "normalPerDay": round(normal, 1),
                    "lift": round(per / normal, 1) if per is not None and normal > 0 else None}
    return out


def build():
    smc = _read_smc_payload()
    cost = _read_bom_costs()
    cards = smc.get("runningCards", []) or []
    mi = {r["combo"]: r for r in (smc.get("monetaryImplication", {}) or {}).get("running", [])}

    offers, missing = [], set()
    for c in cards:
        lbl = c.get("sheetLabel") or c.get("name")
        name = c.get("name", "")
        pc, miss = _combo_cost(name, cost)
        missing.update(miss)
        m = mi.get(lbl, {})
        units = m.get("units") or c.get("total") or 0
        price = round(m["actual"] / units) if (m.get("actual") and units) else 0
        profit = price - pc
        # buildable from current Odoo stock: min over slots of the slot's combined stock
        stock_by = {str(b.get("name", "")).upper(): int(b.get("stock") or 0) for b in c.get("bags", [])}
        slot_stock = []
        for alts in _combo_slots(name):
            s = 0
            for a in alts:
                _, key = _alt_cost(a, cost)
                # match the alt to one of this combo's bag names for its live stock
                for bn, bs in stock_by.items():
                    if key and (bn == key or bn.startswith(key) or key.startswith(bn)):
                        s += bs
                        break
            slot_stock.append(s)
        buildable = min(slot_stock) if slot_stock else 0

        offers.append({
            "combo": lbl,
            "category": c.get("category", "") or "",
            "price": price,
            "cost": round(pc),
            "profit": round(profit),
            "margin": round(profit / price * 100, 1) if price else 0.0,
            "units": units,
            "totalProfit": round(profit * units),
            "revenue": m.get("actual", 0) or 0,
            "buildable": buildable,
            "bags": [{"name": b.get("name"), "stock": int(b.get("stock") or 0), "star": bool(b.get("star"))}
                     for b in c.get("bags", [])],
        })

    offers.sort(key=lambda x: -x["totalProfit"])

    offer_prices, offers_source = _read_offers()
    try:
        next_month = _next_month(cost, offer_prices)
    except Exception as ex:                                   # noqa: BLE001
        next_month = {"ready": False, "refMonth": None, "candidates": [], "error": str(ex)[:200]}

    # Power-deal candidates: single bags to run as a discounted deal, priced WAS (full,
    # col D) vs NOW (offer, col F). Margin on the offer price; stock = inventory to clear.
    catalog = next_month.get("catalog", []) if isinstance(next_month, dict) else []
    power = []
    for b in catalog:
        now, was, c = b.get("valueNow"), b.get("valueWas"), b.get("cost")
        if now and c is not None and b.get("stock", 0) > 0:
            profit = now - c
            power.append({"bag": b["name"], "priceWas": was or now, "priceNow": now, "cost": c,
                          "profit": round(profit), "margin": round(profit / now * 100, 1),
                          "stock": b["stock"],
                          # Allowed alternate offer prices — the page's per-bag price picker
                          # re-derives profit/margin client-side from whichever is chosen.
                          "priceAlts": b.get("valueAlts") or []})
    power.sort(key=lambda x: -x["margin"])

    try:
        seasonality = _seasonality(cost, offer_prices, catalog)
    except Exception as ex:                                   # noqa: BLE001
        seasonality = {"monthNames": MONTH_NAMES, "monthTotals": [0] * 12, "combos": [], "error": str(ex)[:200]}

    # Forecast the NEXT calendar month for each picked combo: its historical share of that
    # month's combo sales, whether its offer price sits in the target band, and a
    # recommendation. Best October picks (in-band + selling that month) sort to the top.
    import datetime as _dt
    _fm = (_dt.date.today().month % 12) + 1                    # next month (Sep → Oct)
    _sea = {c["combo"]: c for c in seasonality.get("combos", [])}
    _mt = (seasonality.get("monthTotals") or [0] * 12)[_fm - 1] or 1
    PMIN, PMAX = 3399, 6199
    STOCK_MIN = 100                                            # bags above 100 are "doable" now
    _bk = sorted(cost.keys(), key=len, reverse=True)

    # Client demand from THIS month's self-made combos (CBR) — what clients are requesting
    # now, per bag, weighted by units. A leading demand signal for next month's offers.
    sm_demand = {}
    for r in (smc.get("selfMade") or []):
        q = int(r.get("qty") or 0)
        seen = set()
        for slot in _combo_slots(r.get("name", "")):
            for a in slot:
                canon, _, _ = _resolve_bag(a, cost, _bk)
                if canon in seen:
                    continue
                seen.add(canon)
                sm_demand[canon] = sm_demand.get(canon, 0) + q

    if isinstance(next_month, dict) and next_month.get("candidates"):
        for cand in next_month["candidates"]:
            sc = _sea.get(cand["combo"], {})
            units = (sc.get("monthly") or [0] * 12)[_fm - 1]
            cand["forecastUnits"] = units
            cand["forecastPct"] = round(units / _mt * 100, 1)
            bags = set(x for pair in cand.get("grid", []) for x in pair if x and x != "Zero")
            cand["clientDemand"] = sum(sm_demand.get(b, 0) for b in bags)   # self-made requests for its bags
            cand["inRange"] = bool(PMIN <= (cand.get("priceNow") or 0) <= PMAX)
            cand["stockReady"] = bool((cand.get("buildable") or 0) >= STOCK_MIN)
            # demand = it sold that month last year OR clients are self-making its bags now
            good = cand["inRange"] and (units > 0 or cand["clientDemand"] > 0)
            cand["recommended"] = bool(good and cand["stockReady"])
            cand["needsProduction"] = bool(good and not cand["stockReady"])
        # picks first, then produce, then rest; within each by forecast units + client demand
        next_month["candidates"].sort(key=lambda x: (
            0 if x.get("recommended") else (1 if x.get("needsProduction") else 2),
            -(x.get("forecastUnits") or 0), -(x.get("clientDemand") or 0), -(x.get("profit") or 0)))
        next_month["forecastMonth"] = MONTH_NAMES[_fm - 1]
        next_month["priceMin"], next_month["priceMax"], next_month["stockMin"] = PMIN, PMAX, STOCK_MIN
        next_month["smMonth"] = smc.get("month", "")

    # Bags not on offer we can still sell — Kenya sales per bag for the last 5 complete months (docs/offer-picking.md)
    not_on_offer = None
    try:
        not_on_offer = _monthly_bag_sales(catalog, cost, offer_prices)
    except Exception as ex:                                   # noqa: BLE001
        print(f"  Bags-not-on-offer sales skipped: {ex}")
    if not_on_offer:
        # This month's Kenya Power Deals — the same list as the Current Performance power-deal cards
        # (self_made_combos payload deals.powerDeals, from the Kenya deals sheet).
        try:
            names = [b["bag"] for b in not_on_offer["bags"]]
            cur_pd = {}
            for r in ((smc.get("deals") or {}).get("powerDeals") or []):
                up = _apply_alias(str(r.get("product", "")).upper().strip())
                hit = up if up in names else next((n for n in sorted(names, key=len)
                                                   if n.startswith(up + " ") or up.startswith(n + " ")), None)
                if hit:
                    cur_pd[hit] = {"was": r.get("orig"), "now": r.get("now"), "sold": r.get("sold")}
            not_on_offer["currentPD"] = {"month": smc.get("month", ""), "bags": cur_pd}
            for b in not_on_offer["bags"]:
                if b["bag"] in cur_pd:
                    b["curPD"] = cur_pd[b["bag"]]
        except Exception as ex:                               # noqa: BLE001
            print(f"  Current power deals skipped: {ex}")
        try:
            timed =_timed_offer_history(catalog, cost, offer_prices)
            for b in not_on_offer["bags"]:
                if b["bag"] in timed:
                    b["timed"] = timed[b["bag"]]
            seen = {}
            for t in timed.values():
                for r in t["days"]:
                    seen.setdefault(r["d"], {"d": r["d"], "name": r["name"], "today": r["today"]})
            not_on_offer["timedDates"] = [seen[d] for d in sorted(seen)]
            not_on_offer["timedUnmatched"] = sorted(k for k in timed if k not in {b["bag"] for b in not_on_offer["bags"]})
        except Exception as ex:                               # noqa: BLE001
            print(f"  Timed-offer history skipped: {ex}")

    payload = {
        "month": smc.get("month", ""),
        "notOnOffer": not_on_offer,
        "priceSource": "WAS = full price (col D), NOW = offer price (col F) · " + offers_source,
        "offers": offers,
        "bomBags": len(cost),
        "unmatched": sorted(missing),
        "nextMonth": next_month,
        "powerDeals": power,
        "seasonality": seasonality,
    }

    with open(HTML, encoding="utf-8") as f:
        html = f.read()
    block = ("<!-- OP_DATA_START -->\n<script>const OP = "
             + json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
             + ";</script>\n<!-- OP_DATA_END -->")
    html = re.sub(r"<!-- OP_DATA_START -->.*?<!-- OP_DATA_END -->", lambda _: block, html, flags=re.S)
    paths.write_atomic(HTML, html)
    return payload


if __name__ == "__main__":
    p = build()
    print("offer_picking.html updated.")
    print(f"  Price source    : {p.get('priceSource', '')}")
    if os.path.exists(OFFERS_CACHE):
        print(f"  Downloaded copy : {OFFERS_CACHE}")
    print(f"  Offers ranked   : {len(p['offers'])}  (BOM bags: {p['bomBags']})")
    for o in p["offers"][:5]:
        print(f"    {o['combo'][:34]:<34} price {o['price']:>5}  cost {o['cost']:>5}  "
              f"margin {o['margin']:>5}%  units {o['units']:>3}  profit {o['totalProfit']:>8}  build {o['buildable']}")
    if p["unmatched"]:
        print(f"  Unmatched bags  : {p['unmatched']}")
