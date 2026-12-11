"""lib/markets.py is the one list of tills outside Kenya; about 50 SQL strings and sql/*.sql files still spell it out.
This test finds every SQL IN (...) list naming one of those tills, and every Python list holding
DAR-ES-ALAM (a till name only), and fails, naming the file and line, when the list
is not exactly one of lib/markets' lists. Run:
    python -m pytest tests/test_markets.py -q
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import markets   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDERS = ("lib", "generators", "scripts", "sql")
ALLOWED = {frozenset(markets.OUTSIDE_KENYA), frozenset(markets.SINZA_TILLS), frozenset(markets.UGANDA_TILLS)}
SQL_IN = re.compile(r"""\bIN\s*\(([^()]*)\)""")                             # SQL: IN (capitals, as this repo writes SQL) ('a', 'b')
PY_LIST = re.compile(r"""[(\[]\s*((?:["'][\w-]+["']\s*,?\s*)+)[)\]]""")    # Python: ("a", "b") / ["a"]


def _copies():
    for folder in FOLDERS:
        for dirpath, _, files in os.walk(os.path.join(ROOT, folder)):
            for fn in files:
                if not fn.endswith((".py", ".sql")):
                    continue
                path = os.path.join(dirpath, fn)
                for no, line in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
                    if "# markets:" in line:                   # a marked line is not a till list (it says why)
                        continue
                    for m in SQL_IN.finditer(line):            # every SQL list that names a non-Kenya till
                        names = _names(m.group(1))
                        if names & set(markets.OUTSIDE_KENYA):
                            yield os.path.relpath(path, ROOT), no, names
                    for m in PY_LIST.finditer(line):           # Python lists of tills (DAR-ES-ALAM is a till only)
                        names = _names(m.group(1))
                        if "dar-es-alam" in names:
                            yield os.path.relpath(path, ROOT), no, names


def _names(text):
    return frozenset(n.lower() for n in re.findall(r"""["']([\w-]+)["']""", text))


def test_every_till_list_matches_lib_markets():
    found = sorted(set(_copies()), key=lambda x: (x[0], x[1]))     # a line can match both scans: list it once
    assert len(found) > 20, "the scan found too few lists: the regex no longer matches the code"
    wrong = [f"{p}:{no} {sorted(n)}" for p, no, n in found if n not in ALLOWED]
    assert not wrong, "these till lists disagree with lib/markets.py:\n" + "\n".join(wrong)


def test_market_names():
    assert [markets.market(x) for x in ("Sinza", " DAR-ES-ALAM ", "uganda", "Nyeri", "", None)] == \
        ["TZ", "TZ", "UG", "KE", "KE", "KE"]
