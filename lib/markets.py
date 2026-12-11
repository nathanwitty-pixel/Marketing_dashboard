"""lib/markets.py — which tills (Odoo pos_config names, lower case) are outside Kenya. The ONE list.

Every other till is Kenya. Python code calls market(); SQL strings and the sql/*.sql files still spell the lists out
(`NOT IN ('sinza', 'dar-es-alam', 'uganda')`), and tests/test_markets.py fails, naming each copy, when one of them
disagrees with this file. To add a till outside Kenya: add it here, run that test, and fix every copy it lists.
"""
from __future__ import annotations

SINZA_TILLS = ("sinza", "dar-es-alam")          # Tanzania (TZ); DAR-ES-ALAM is Sinza's second till
UGANDA_TILLS = ("uganda",)                      # Uganda (UG)
OUTSIDE_KENYA = SINZA_TILLS + UGANDA_TILLS


def market(name) -> str:
    """'TZ' / 'UG' / 'KE' for a till, footfall location or WhatsApp Monitor shop name (any case)."""
    s = str(name or "").strip().lower()
    return "TZ" if s in SINZA_TILLS else "UG" if s in UGANDA_TILLS else "KE"
