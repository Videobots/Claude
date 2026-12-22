#!/usr/bin/env python3
"""
Φτιάχνει το αυτόνομο dashboard/eikona.html: ένα αρχείο HTML που ανοίγει σε οποιονδήποτε browser,
χωρίς σύνδεση, με τα ίδια γραφήματα και κουμπιά με το live dashboard «eikona».

  python3 dashboard/build_html.py            # γράφει dashboard/eikona.html
  python3 dashboard/build_html.py --out X    # σε άλλο αρχείο

Τα δεδομένα είναι ΣΤΙΓΜΙΟΤΥΠΟ των data/revenue.csv, data/expenses.csv, του υπολογισμού του
performance.py και των data/analysis/*.md τη στιγμή που τρέχει το script. Το live dashboard
διαβάζει απευθείας τα Google Sheets/Doc. Αυτό το αρχείο πρέπει να ξαναφτιάχνεται μετά από κάθε
εβδομαδιαία ενημέρωση (βήμα του skill eikona).

Ο κώδικας της σελίδας (index.html, na-*.js) είναι ο ίδιος με του artifact. Εδώ προστίθενται:
d3 (vendor/d3.min.js), ένα μικρό «dash» runtime που μιμείται το artifact (loaders, calc, draw,
data), τα χρώματα και οι γραμματοσειρές (φωτεινό και σκοτεινό θέμα), και τα δεδομένα.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "skills" / "performance" / "scripts"))
import performance as P  # noqa: E402

PAGE_JS = ["na-data.js", "na-kpi.js", "na-charts.js", "na-more.js"]


# ---------------------------------------------------------------- δεδομένα (όπως τα δίνει το get_values)
def gr(v, kind):
    """Ελληνική εμφάνιση τιμών, όπως τις επιστρέφει το Google Sheets με locale el_GR."""
    if v is None or v == "":
        return ""
    if kind == "pct":
        return f"{v * 100:.1f}%".replace(".", ",")
    if kind in ("eur", "eur_input"):
        return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"
    if kind == "int":
        return str(int(round(v)))
    return str(v)


def sheet_values(name: str, money_cols: list[int]) -> list[list[str]]:
    rows = list(csv.reader(open(ROOT / "data" / name, encoding="utf-8")))
    out = [rows[0]]
    for r in rows[1:]:
        rr = list(r)
        y, m, d = rr[1].split("-")
        rr[1] = f"{d}/{m}/{y}"
        for i in money_cols:
            rr[i] = gr(float(rr[i] or 0), "eur")
        out.append(rr)
    return out


def analysis_text() -> str:
    """Τα data/analysis/*.md στη μορφή markdown που δίνει το Drive read_file_content."""
    out = []
    for f in sorted(glob.glob(str(ROOT / "data" / "analysis" / "????-??.md"))):
        for line in open(f, encoding="utf-8"):
            line = line.rstrip()
            if line.startswith("## "):
                out.append("## **" + line[3:] + "**")
            elif line.startswith("# "):
                out.append("# **" + line[2:] + "**")
            elif line.startswith("- "):
                out.append("  - " + line[2:])
            else:
                out.append(line)
    return "\n".join(out)


def snapshot() -> tuple[dict, str]:
    perf = P.compute()
    values = [P.HEADERS] + [[gr(k[key], fmt) for key, _, _, fmt in P.SPEC] for k in perf]
    rev = sheet_values("revenue.csv", list(range(9, 20)))
    exp = sheet_values("expenses.csv", [9, 11, 12, 13])
    last = max(r[1] for r in csv.reader(open(ROOT / "data" / "revenue.csv", encoding="utf-8")) if r[0] != "ID")
    answers = {
        "perf": {"values": values},
        "revenue": {"values": rev},
        "expenses": {"values": exp},
        "analysis": {"fileContent": analysis_text()},
    }
    return answers, last


# ---------------------------------------------------------------- θέμα (tokens που περιμένει η σελίδα)
THEME = """
:root {
  color-scheme: light;
  --font-anthropic-sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-anthropic-serif: Georgia, "Times New Roman", serif;
  --color-bg: #faf9f5; --color-panel: #ffffff; --color-fg: #191919; --color-fg-muted: #666666;
  --color-border-line: #e3e1da; --color-ok: #1f7a34; --color-warn: #b36b00; --color-bad: #c92a2a;
  --cds-gap-xs: 6px; --cds-gap-sm: 10px; --cds-gap-md: 14px; --cds-gap-lg: 22px; --cds-pad-lg: 18px;
  --cds-radius: 10px; --cds-font-size-title: 28px; --cds-font-size-heading: 17px; --cds-font-size-body: 16px;
  --cds-font-size-caption: 13px; --cds-font-weight-medium: 600;
  --cds-text-secondary: #666666; --cds-surface-popover: #ffffff; --cds-border: #d9d6cc;
  --cds-shadow-popover: 0 6px 20px rgba(0,0,0,.12);
  --cds-chart-grid: #ecebe6; --cds-chart-axis: #b9b6ad; --cds-chart-reference: #8a877f; --cds-chart-muted: #c9c6bd;
  --s1: #257de0; --s2: #f47230; --s3: #00b894; --s4: #f2a600; --s5: #ee7fac; --s6: #008a17;
}
@media (prefers-color-scheme: dark) {
  :root:where(:not([data-theme="light"])) {
    color-scheme: dark;
    --color-bg: #141413; --color-panel: #1f1e1d; --color-fg: #efefef; --color-fg-muted: #9c9c9c;
    --color-border-line: #33322f; --color-ok: #3fb950; --color-warn: #e3a008; --color-bad: #f0605f;
    --cds-text-secondary: #9c9c9c; --cds-surface-popover: #262624; --cds-border: #3a3936;
    --cds-shadow-popover: 0 6px 20px rgba(0,0,0,.5);
    --cds-chart-grid: #2c2b29; --cds-chart-axis: #55534e; --cds-chart-reference: #8a877f; --cds-chart-muted: #4a4945;
    --s1: #338ced; --s2: #e76624; --s3: #00a888; --s4: #d28e05; --s5: #e24d8b; --s6: #0aac23;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --color-bg: #141413; --color-panel: #1f1e1d; --color-fg: #efefef; --color-fg-muted: #9c9c9c;
  --color-border-line: #33322f; --color-ok: #3fb950; --color-warn: #e3a008; --color-bad: #f0605f;
  --cds-text-secondary: #9c9c9c; --cds-surface-popover: #262624; --cds-border: #3a3936;
  --cds-shadow-popover: 0 6px 20px rgba(0,0,0,.5);
  --cds-chart-grid: #2c2b29; --cds-chart-axis: #55534e; --cds-chart-reference: #8a877f; --cds-chart-muted: #4a4945;
  --s1: #338ced; --s2: #e76624; --s3: #00a888; --s4: #d28e05; --s5: #e24d8b; --s6: #0aac23;
}
html, body { margin: 0; background: var(--color-bg); color: var(--color-fg); }
#dash-root { max-width: 1200px; margin: 0 auto; padding: 24px 16px 48px; box-sizing: border-box; }
.dash-skeleton { color: var(--color-fg-muted); }
.na-snapshot { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; margin-top: 8px; }
.na-snapshot button { font: inherit; font-size: var(--cds-font-size-caption); padding: 4px 10px; border-radius: 999px;
  border: 1px solid var(--color-border-line); background: var(--color-panel); color: var(--color-fg); cursor: pointer; }
@media print { .na-snapshot button { display: none; } .na-card { break-inside: avoid; } }
"""

# ---------------------------------------------------------------- runtime που μιμείται το «dash» του artifact
RUNTIME = """
(function () {
  const loaders = {}, calcs = {}, draws = {}, data = {}, mounted = new WeakMap();
  function run(name) {
    const f = draws[name];
    if (!f) return;
    document.querySelectorAll('[data-draw="' + name + '"]').forEach(function (el) {
      try {
        if (typeof f === 'function') { f(el); return; }
        if (!mounted.has(el)) mounted.set(el, f.mount ? f.mount(el) : null);
        if (f.update) f.update(el, mounted.get(el));
      } catch (e) { console.error('draw ' + name, e); }
    });
  }
  window.dash = {
    colors: ['var(--s1)', 'var(--s2)', 'var(--s3)', 'var(--s4)', 'var(--s5)', 'var(--s6)'],
    loader: function (id, o) { loaders[id] = o; },
    calc: function (id, o) { calcs[id] = o; },
    data: function (id) { return data[id] || { status: 'loading', data: [] }; },
    draw: function (name, f) { if (f) draws[name] = f; else run(name); },
    onData: function (fn) { fn(); }, params: function () { return {}; },
    setParams: function () {}, resetParams: function () {}, setLink: function () {}, refresh: function () {}
  };
  window.__naBoot = function (answers) {
    Object.keys(loaders).forEach(function (id) {
      try { const r = loaders[id].fn({ answer: answers[id] }); data[id] = { status: 'ok', data: r.rows, columns: r.columns }; }
      catch (e) { data[id] = { status: 'error', data: [], message: String(e) }; console.error('loader ' + id, e); }
    });
    Object.keys(calcs).forEach(function (id) {
      const c = calcs[id];
      try { data[id] = { status: 'ok', data: c.fn.apply(null, c.inputs.map(function (i) { return (data[i] || {}).data || []; })) }; }
      catch (e) { data[id] = { status: 'error', data: null }; console.error('calc ' + id, e); }
    });
    const all = function () { Object.keys(draws).forEach(run); };
    all();
    let t = null, w = window.innerWidth;
    window.addEventListener('resize', function () {
      if (window.innerWidth === w) return;
      w = window.innerWidth; clearTimeout(t); t = setTimeout(all, 150);
    });
  };
})();
"""

THEME_TOGGLE = """
<p class="na-sub na-snapshot"><span>Στιγμιότυπο δεδομένων έως <b>{last}</b> · αρχείο HTML που δημιουργήθηκε {built}. Το live dashboard ενημερώνεται κάθε Δευτέρα.</span>
<button type="button" id="na-theme">Φωτεινό / σκοτεινό θέμα</button><button type="button" onclick="window.print()">Εκτύπωση / PDF</button></p>
"""

THEME_JS = """
document.getElementById('na-theme').addEventListener('click', function () {
  const r = document.documentElement;
  const dark = r.dataset.theme ? r.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
  r.dataset.theme = dark ? 'light' : 'dark';
});
"""


def build(out: Path) -> dict:
    page = (HERE / "index.html").read_text(encoding="utf-8")
    page = re.sub(r'<meta name="dash-[^"]+"(?: content="[^"]*")?>\n?', "", page)
    page = re.sub(r'<script src="[^"]+"></script>\n?', "", page)
    answers, last = snapshot()
    y, m, d = last.split("-")
    page = page.replace("</header>", THEME_TOGGLE.format(last=f"{d}/{m}/{y}",
                                                        built=date.today().strftime("%d/%m/%Y")) + "  </header>", 1)
    d3 = (HERE / "vendor" / "d3.min.js").read_text(encoding="utf-8")
    js = "\n".join(f"/* {f} */\n(function () {{\n{(HERE / f).read_text(encoding='utf-8')}\n}})();" for f in PAGE_JS)
    data_json = json.dumps(answers, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    def safe(s: str) -> str:
        return s.replace("</script", "<\\/script")

    html = f"""<!DOCTYPE html>
<html lang="el" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Νηστικό Αρκούδι · eikona</title>
<style>{THEME}</style>
</head>
<body>
<div id="dash-root">
{page}
</div>
<script>{safe(d3)}</script>
<script>{RUNTIME}</script>
<script>
{safe(js)}
</script>
<script>
{THEME_JS}
window.__naBoot({data_json});
</script>
</body>
</html>
"""
    out.write_text(html, encoding="utf-8")
    return {"out": str(out), "bytes": len(html.encode("utf-8")), "data_until": last,
            "months": [r[0] for r in answers["perf"]["values"][1:]]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "eikona.html"))
    a = ap.parse_args()
    print(json.dumps(build(Path(a.out)), ensure_ascii=False))


if __name__ == "__main__":
    main()
