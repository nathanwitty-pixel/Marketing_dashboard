"""lib/fx.py: Tanzania and Uganda shillings per KES, from Odoo (user's call, 26 Nov 2026).

SQL divides by the order's own rate instead: `amount / NULLIF(p.currency_rate, 0)` (pos_order.currency_rate
is 1 for KES tills, 25 for TZS, 34.48 for UGX). Python code without an order row uses rates().
"""
from functools import lru_cache

from lib import db

FALLBACK = {"TZ": 25.0, "UG": 34.482759}          # Odoo's res_currency_rate on 26 Nov 2026
_CODES = {"TZS": "TZ", "UGX": "UG"}


@lru_cache(maxsize=1)
def rates() -> dict:
    """{"TZ": TZS per KES, "UG": UGX per KES}: Odoo's latest rate, the fallback when Odoo can't be read."""
    df = db.run_query("""SELECT DISTINCT ON (c.name) c.name, r.rate FROM res_currency_rate r
                         JOIN res_currency c ON c.id = r.currency_id
                         WHERE c.name IN ('TZS', 'UGX') ORDER BY c.name, r.name DESC""")
    out = dict(FALLBACK)
    if df is None:
        print("  fx: Odoo currency rates not readable, using the saved rates", FALLBACK)
        return out
    for name, rate in zip(df["name"], df["rate"]):
        if rate:
            out[_CODES[name]] = float(rate)
    return out
