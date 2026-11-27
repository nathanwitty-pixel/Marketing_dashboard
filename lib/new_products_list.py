"""lib/new_products_list.py — which bag types count as this month's NEW PRODUCTS, plus the bits the New Products
page and its Weekly Report slides share: the shop codes and the month's perfect-week count.

Source: data/new_products.txt (editable, one bag type per line). It is the only source — the ✅ ticks in
MONTHLY_TARGET col I are no longer read. The file has no month: a past month's slides use today's list.
"""
import datetime as _dt

from lib import paths as _paths

_FILE = _paths.data("new_products.txt")


def names():
    """Upper-cased bag types from new_products.txt in file order ([] = no new products)."""
    out = []
    try:
        with open(_FILE, encoding="utf-8") as f:
            for line in f:
                s = line.split("#", 1)[0].strip().upper()
                if s and s not in out:
                    out.append(s)
    except OSError:
        pass
    return out


# The New Products page's shop codes, in column order, with each one's till (pos_config name, lower case).
SHOP_CODES = [("STR", "starmall"), ("MSA", "mombasa"), ("NAK", "nakuru"), ("ELD", "eldoret"), ("KSM", "kisumu"),
              ("MER", "meru"), ("THK", "thika"), ("HAZ", "hazina"), ("KIT", "kitengela"), ("WEB", "website sales"),
              ("NAN", "nanyuki"), ("KAK", "kakamega"), ("HTN", "hilton"), ("SNZ", "sinza"), ("UGD", "uganda"),
              ("KSII", "kisii"), ("KTD", "ktda shop"), ("BSA", "busia"), ("RGI", "rongai"), ("NYR", "nyeri")]
TILL_CODE = dict({t: c for c, t in SHOP_CODES}, **{"dar-es-alam": "SNZ", "ktda": "KTD", "website": "WEB"})


def complete_weeks(ref):
    """Perfect weeks in ref's month: Sun–Sat weeks with 5+ days in it (the weekly target = monthly ÷ this)."""
    m1 = ref.replace(day=1)
    nxt = (m1 + _dt.timedelta(days=32)).replace(day=1)
    ws, n = m1 - _dt.timedelta(days=(m1.weekday() + 1) % 7), 0
    while ws < nxt:
        n += sum(1 for i in range(7) if m1 <= ws + _dt.timedelta(days=i) < nxt) >= 5
        ws += _dt.timedelta(days=7)
    return max(n, 1)
