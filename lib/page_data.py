"""lib/page_data.py — read one value out of a built page's data block, e.g. Current Performance's PERF / PROJ lines
(`  sales:   "4,064",`). The Weekly Report reads other pages this way so its figures match them
(docs/weekly-report.md); one reader, so every slide parses the pages the same way.
"""
from __future__ import annotations

import json
import re

from lib import paths


def read(html_name: str) -> str:
    """The built page's text ('' if it was never built)."""
    try:
        with open(paths.html(html_name), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def field(text: str, name: str, after: str | None = None):
    """The JSON value of the first line `  name: <json>,` in text (only after the marker `after`, when given);
    None when the line, the marker or valid JSON is missing."""
    if after is not None:
        i = text.find(after)
        if i < 0:
            return None
        text = text[i:]
    m = re.search(r"^\s*" + re.escape(name) + r":\s*(.+?),?\s*$", text, re.M)
    try:
        return json.loads(m.group(1)) if m else None
    except ValueError:
        return None
