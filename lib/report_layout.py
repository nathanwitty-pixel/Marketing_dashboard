"""Layout check for the weekly report page (21 Dec 2026, user: "make sure it doesn't go bad again").

Opens html/weekly_report.html in the installed Microsoft Edge (Playwright, no browser download) at the widths people
use (phone-ish 875, the dashboard 1200, a wide screen 1400) and returns every problem found:
  - a chart whose plot area (bars and lines, without title and legend) is under MIN_PLOT px: squashed flat, like the
    Sinza / Uganda daily charts were;
  - a "Month vs month / Week vs week" comparison row (cmpRows) that wraps to a second line: the slides grow long again;
  - a slide the PDF / PowerPoint export would stretch to 16:9 (fitIn must keep each slide's own shape).
"""
from __future__ import annotations

import pathlib

WIDTHS = (875, 1200, 1400)
MIN_PLOT = 90          # px; every chart measured 100+ on 21 Dec 2026, the squashed one about 25

_JS = """() => {
  const out = [];
  document.querySelectorAll('.slide canvas').forEach(c => {
    if (!c.offsetParent) return;                                   // hidden (a table-only slide)
    const ch = window.Chart && Chart.getChart(c), a = ch && ch.chartArea;
    const h = a ? Math.round(a.bottom - a.top) : 0;
    if (h < %d) out.push((c.closest('.slide') || {}).id + ' ' + c.id + ': plot ' + h + ' px');
  });
  document.querySelectorAll('.cmpt').forEach(t => {                // the header row is one line: a taller row wrapped
    const one = t.rows[0].getBoundingClientRect().height;
    [...t.rows].slice(1).forEach(r => {
      if (r.getBoundingClientRect().height > one * 1.5) out.push((t.closest('.slide') || {}).id + ' comparison row wraps: ' + r.cells[0].textContent);
    });
  });
  if (typeof window.fitIn !== 'function') out.push('exports: fitIn is missing, so PDF / PowerPoint may stretch slides');
  else document.querySelectorAll('section.slide').forEach(s => {   // each slide keeps its shape on a 16:9 page
    const r = s.getBoundingClientRect(); if (!r.height) return;
    const f = window.fitIn(r.width, r.height, 13.333, 7.5);
    if (Math.abs(f.w / f.h - r.width / r.height) > 0.01 || f.w > 13.334 || f.h > 7.501) out.push(s.id + ': export would distort it');
  });
  return out;
}""" % MIN_PLOT


def problems(html: str | pathlib.Path) -> list[str]:
    """Problems at every width, e.g. ['1200 px: slide-followers-tzug cv-followers-tzug-0: plot 25 px']."""
    from playwright.sync_api import sync_playwright
    url = pathlib.Path(html).resolve().as_uri()
    found = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        try:
            for w in WIDTHS:
                pg = b.new_page(viewport={"width": w, "height": 900})
                pg.goto(url)
                pg.wait_for_function("() => window.Chart && Object.keys(Chart.instances).length > 0", timeout=20000)
                pg.wait_for_timeout(800)                           # the fonts-ready redraw
                found += [f"{w} px: {x}" for x in pg.evaluate(_JS)]
                pg.close()
        finally:
            b.close()
    return found
