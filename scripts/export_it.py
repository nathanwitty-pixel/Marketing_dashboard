"""Build the IT department's copy of the Weekly Dashboard from this repo.

    python scripts/export_it.py            -> ../WeeklyDashboard_IT/ and ../WeeklyDashboard_IT.zip
    python scripts/export_it.py --out DIR  -> DIR/ and DIR.zip

What goes in: only the code the 7 Weekly Dashboard pages need (dashboard_pages.json > views > weekly),
found by following the imports and the file names the code uses, plus their SQL, data, assets, built
pages, tests and docs. What stays out: personal tools (graphify-out, .claude, agent-skills, notes,
archive, CLAUDE.md, .vscode, publish.bat), the other 12 pages, every secret file, and the owner card.
The password-lock code is cut out of streamlit_app.py (blocks between '# >>> it-export: drop' and
'# <<< it-export'), so the IT copy has no login at all.

Re-run it after each fix: the copy is always rebuilt from the repo, never edited by hand.
"""
import argparse
import ast
import json
import os
import re
import shutil
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = ".it-export"          # only a folder holding this file is ever deleted and rebuilt
VIEW = "weekly"

# Files that are part of the app but are not found by the import scan.
ALWAYS = ["weekly_dashboard.py", "streamlit_app.py", "requirements.txt", "pytest.ini",
          ".streamlit/config.toml", "lib/__init__.py"]
DOCS = ["docs/it-handover.html", "docs/weekly-report.md", "docs/current-performance.md",
        "docs/product-performance.md", "docs/new-products.md", "docs/timed-offers.md",
        "docs/self-made-combos.md", "docs/bags-on-offer.md", "docs/product-targets.md",
        "docs/chart-switcher.md", "docs/sticky-controls.md"]
# Never copied, whatever the scan finds.
NEVER = re.compile(r"(^|/)(\.env|.*secrets\.toml|service_account.*\.json|google_(credentials|token)\.json"
                   r"|secrets.*\.json|.*\.(pem|key))$", re.I)
# Text that must not reach IT (personal paths and names). The export fails if any file holds one.
PERSONAL = re.compile(r"C:[\\/]+Users[\\/]+(jonat|nate|User)\b|\\\\Users\\\\(jonat|nate|User)\b"
                      r"|jonathan|owiti|@denriafrica|nathanwitty|anaconda3|envs[\/]+denri|\.claude[\\/]|agent-skills|graphify", re.I)

README = """# Denri Weekly Dashboard (IT copy)

A Streamlit app with 7 pages: Weekly Report, Current Performance, Product Performance,
New Products, Timed Offers, Self-made vs Running Combos, Bags On vs Off Offer.
No login: every page opens for anyone who can reach the app.

Read docs/it-handover.html first (open it in a browser). It covers the data sources,
secrets, deploy steps, refresh times and troubleshooting.

## Run it

1. Install Python 3.11 or newer.
2. `python -m pip install -r requirements.txt`
3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in the values.
4. `python -m streamlit run weekly_dashboard.py` (opens on port 8502).

## Test it

`python -m pytest`

## Layout

| Path | What it is |
|---|---|
| weekly_dashboard.py | Entry point: starts streamlit_app.py with the 7-page view |
| streamlit_app.py | The app: menu, page frames, refresh |
| dashboard_pages.json | The page list: each page's HTML file and the scripts that rebuild it |
| generators/ | One script per page: reads Odoo / Sheets / Supabase, writes html/*.html |
| lib/ | Shared code: database, markets, targets, Weekly Report slides |
| sql/ | SQL the generators run on the Odoo database (read-only) |
| html/ | The built pages (the app shows these) |
| data/ | Saved history and settings files the generators read and write |
| assets/ | Shared page scripts and styles |
| tests/ | pytest tests |
| docs/ | Handover guide and page specs |
"""


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def strip_blocks(text):
    """Remove every '# >>> it-export: drop' ... '# <<< it-export' block (marker lines included)."""
    out, skip = [], False
    for line in text.splitlines(keepends=True):
        s = line.strip()
        if s.startswith("# >>> it-export: drop"):
            skip = True
            continue
        if s.startswith("# <<< it-export"):
            skip = False
            continue
        if s.startswith("# it-export: use "):          # a line that only the IT copy runs
            indent = line[:len(line) - len(line.lstrip())]
            out.append(indent + s[len("# it-export: use "):] + "\n")
            continue
        if not skip:
            out.append(line)
    if skip:
        sys.exit("export_it: an '# >>> it-export: drop' block has no closing '# <<< it-export'")
    return "".join(out)


def closure(start, follow_py=True):
    """Every repo .py file reachable from `start` by import or by a '<name>.py' string, plus every
    other file name ('x.sql', 'x.json', ...) those files mention."""
    def resolve(mod):
        base = os.path.join(ROOT, *mod.split("."))
        for c in (base + ".py", os.path.join(base, "__init__.py")):
            if os.path.isfile(c):
                return rel(c)
        return None

    seen, todo, names = set(), list(start), set()
    while todo:
        f = todo.pop()
        if f in seen:
            continue
        seen.add(f)
        tree = ast.parse(open(os.path.join(ROOT, f), encoding="utf-8-sig").read())
        docs = {id(n.value) for n in ast.walk(tree)          # docstrings name files they only talk about
                if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)}
        for n in ast.walk(tree):
            mods = []
            if isinstance(n, ast.Import):
                mods = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.module:
                mods = [n.module] + [f"{n.module}.{a.name}" for a in n.names]
            for m in mods:
                for c in (m, "lib." + m, "generators." + m):
                    r = resolve(c)
                    if r:
                        todo.append(r)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
                for x in re.findall(r"[\w\-]+\.(?:py|sql|json|csv|txt|xlsx|html|md)\b", n.value):
                    names.add(x)
                    if follow_py and x.endswith(".py") and os.path.isfile(os.path.join(ROOT, "generators", x)):
                        todo.append("generators/" + x)
    return seen, names


def walk(out):
    """os.walk over the copy, leaving out its .git folder."""
    for dp, ds, fs in os.walk(out):
        ds[:] = [d for d in ds if d != ".git"]
        yield dp, ds, fs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=os.path.join(os.path.dirname(ROOT), "WeeklyDashboard_IT"))
    out = os.path.abspath(ap.parse_args().out)
    if os.path.commonpath([out, ROOT]) == ROOT:
        sys.exit("export_it: --out must be outside the repo")
    if os.path.exists(out):
        if not os.path.isfile(os.path.join(out, MARK)):
            sys.exit(f"export_it: {out} exists and is not an earlier export (no {MARK}); not touching it")
        # Keep the copy's own git history (its GitHub repo): delete everything else.
        for e in os.listdir(out):
            if e != ".git":
                q = os.path.join(out, e)
                shutil.rmtree(q) if os.path.isdir(q) else os.remove(q)
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, MARK), "w", encoding="utf-8").write("Built by scripts/export_it.py. Safe to delete.\n")

    manifest = json.load(open(os.path.join(ROOT, "dashboard_pages.json"), encoding="utf-8"))
    view = manifest["views"][VIEW]
    pages = [p for p in manifest["pages"] if p["label"] in view["pages"]]
    if len(pages) != len(view["pages"]):
        sys.exit("export_it: views.weekly names a page that dashboard_pages.json does not have")
    locked = [p["label"] for p in pages if p.get("password_secret")]
    if locked:
        sys.exit(f"export_it: these IT pages have a password: {locked}")
    scripts = sorted({s for p in pages for s in p["scripts"]})

    # The app's imports, plus each page generator and what it imports or runs. Other pages' generators,
    # named only in streamlit_app.py's settings, and scripts/month_end.py (it needs every page) stay out.
    app_code, app_names = closure(["streamlit_app.py", "weekly_dashboard.py"], follow_py=False)
    gen_code, gen_names = closure([f"generators/{s}" for s in scripts])
    code, names = app_code | gen_code, app_names | gen_names

    files = set(code) | set(ALWAYS) | set(DOCS)
    files |= {f"html/{p['html']}" for p in pages}
    # Built pages the page scripts use as templates or read (e.g. forward_projections.html, a part of Current Performance).
    other = {p["html"] for p in manifest["pages"] if p["label"] not in view["pages"]}   # other pages: never shipped
    files |= {f"html/{x}" for x in gen_names if x.endswith(".html") and x not in other
              and os.path.isfile(os.path.join(ROOT, "html", x))}
    for x in names:
        for d in ("sql", "data", "docs"):
            if os.path.isfile(os.path.join(ROOT, d, x)):
                files.add(f"{d}/{x}")
    files |= {rel(os.path.join(dp, f)) for dp, _, fs in os.walk(os.path.join(ROOT, "assets")) for f in fs}
    files |= {"data/" + f for f in os.listdir(os.path.join(ROOT, "data"))
              if re.fullmatch(r"bags_offer_source_\d{4}-\d{2}\.json", f)}
    files.discard("data/wr_period.json")                       # a viewer's Period choice, not shipped
    files.discard("docs/README.md")                            # the full dashboard's doc index (19 pages)

    # Tests whose dashboard imports are all in the copy.
    for t in sorted(os.listdir(os.path.join(ROOT, "tests"))):
        if not t.endswith(".py"):
            continue
        tree = ast.parse(open(os.path.join(ROOT, "tests", t), encoding="utf-8-sig").read())
        need = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[0] in ("lib", "generators"):
                need |= {f"{n.module.replace('.', '/')}/{a.name}.py" if n.module in ("lib", "generators")
                         else n.module.replace(".", "/") + ".py" for a in n.names}
            elif isinstance(n, ast.Import):
                need |= {a.name.replace(".", "/") + ".py" for a in n.names if a.name.split(".")[0] in ("lib", "generators")}
            elif isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"[\w/]+\.py", n.value):
                if os.path.isfile(os.path.join(ROOT, n.value)) or os.path.isfile(os.path.join(ROOT, "generators", n.value)):
                    p = n.value if "/" in n.value else f"generators/{n.value}"
                    need.add(p if os.path.isfile(os.path.join(ROOT, p)) else n.value)
        if need <= files:
            files.add(f"tests/{t}")
            for n in ast.walk(tree):                     # the SQL / data / doc files the test reads
                if isinstance(n, ast.Constant) and isinstance(n.value, str):
                    for d in ("sql", "data", "docs"):
                        if re.fullmatch(r"[\w\-]+\.\w+", n.value) and os.path.isfile(os.path.join(ROOT, d, n.value)):
                            files.add(f"{d}/{n.value}")

    bad = sorted(f for f in files if NEVER.search(f))
    if bad:
        sys.exit(f"export_it: refusing to copy secret files: {bad}")
    missing = sorted(f for f in files if not os.path.isfile(os.path.join(ROOT, f)))
    if missing:
        sys.exit(f"export_it: files not found: {missing}")

    for f in sorted(files):
        dst = os.path.join(out, f)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if f == "streamlit_app.py":
            open(dst, "w", encoding="utf-8", newline="").write(
                strip_blocks(open(os.path.join(ROOT, f), encoding="utf-8").read()))
        elif f.startswith("html/"):
            # A built page embeds the owner's name (the Weekly Report cover); IT's copy has no owner.
            text = open(os.path.join(ROOT, f), encoding="utf-8").read()
            open(dst, "w", encoding="utf-8", newline="").write(re.sub(r'"owner":\s*\{[^{}]*\}', '"owner": {}', text))
        else:
            shutil.copyfile(os.path.join(ROOT, f), dst)

    # The page list: only the 7 pages, the weekly view, no owner card (no personal name or e-mail).
    it_manifest = {k: v for k, v in manifest.items() if k not in ("pages", "owner", "views")}
    it_manifest["views"] = {VIEW: view}
    it_manifest["pages"] = pages
    with open(os.path.join(out, "dashboard_pages.json"), "w", encoding="utf-8") as fh:
        json.dump(it_manifest, fh, indent=2, ensure_ascii=False)

    # Secrets template without the page passwords (the IT copy has no locked pages).
    ex = open(os.path.join(ROOT, ".streamlit", "secrets.toml.example"), encoding="utf-8").read()
    ex = re.sub(r"# ── Page passwords.*?\n\n", "", ex, flags=re.S)
    open(os.path.join(out, ".streamlit", "secrets.toml.example"), "w", encoding="utf-8").write(ex)

    open(os.path.join(out, "README.md"), "w", encoding="utf-8").write(README)
    open(os.path.join(out, ".gitignore"), "w", encoding="utf-8").write(
        ".streamlit/secrets.toml\n.env\n*.pem\n*.key\nservice_account*.json\n__pycache__/\n*.pyc\n"
        ".odoo_cache/\n.snapshots/\n.rebuild_times.json\ndata/wr_period.json\n*.tmp\n")

    # Last check: no personal path, name or tool reference anywhere in the copy.
    hits = []
    for dp, _, fs in walk(out):
        for f in fs:
            p = os.path.join(dp, f)
            if f.endswith((".py", ".md", ".html", ".json", ".toml", ".txt", ".csv", ".js", ".css", ".ini", ".sql")):
                for i, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
                    if PERSONAL.search(line):
                        hits.append(f"{os.path.relpath(p, out)}:{i}: {line.strip()[:120]}")
    if hits:
        print("export_it: personal text found in the copy — fix these in the repo, then re-run:")
        print("\n".join(hits[:60]))
        sys.exit(1)

    zpath = out + ".zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, _, fs in walk(out):
            for f in fs:
                if f == MARK:
                    continue
                p = os.path.join(dp, f)
                z.write(p, os.path.join(os.path.basename(out), os.path.relpath(p, out)))
    n = sum(len(fs) for _, _, fs in walk(out)) - 1
    print(f"IT copy: {out} ({n} files, {len(pages)} pages, {len(scripts)} generators)")
    print(f"Zip:     {zpath}")


if __name__ == "__main__":
    main()
