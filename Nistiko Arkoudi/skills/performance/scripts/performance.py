#!/usr/bin/env python3
"""
Skill "performance": μηνιαίοι οικονομικοί δείκτες του Νηστικού Αρκουδιού.

  python performance.py compute [--asof YYYY-MM-DD]
      Υπολογίζει τους δείκτες από data/revenue.csv & data/expenses.csv και γράφει data/performance.json.

  python performance.py sheet-rows
      Τυπώνει τις γραμμές του φύλλου "Performance" (A2:BE…) ως JSON για `update_formulas`:
      τα αθροίσματα/δείκτες είναι ΤΥΠΟΙ (SUMIFS πάνω στα Revenue/Expenses), ώστε κάθε αριθμός να
      είναι ιχνηλάσιμος. Μόνο τα πεδία Μήνας, Κατάσταση, Εκτίμηση μισθοδοσίας, Σημειώσεις είναι τιμές.

  python performance.py check --sheet-json FILE
      Συγκρίνει τις τιμές που διάβασε το get_values από το φύλλο με τον υπολογισμό της Python.
"""
from __future__ import annotations

import argparse
import calendar
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"

GR_MONTHS = ["Ιανουάριος", "Φεβρουάριος", "Μάρτιος", "Απρίλιος", "Μάιος", "Ιούνιος",
             "Ιούλιος", "Αύγουστος", "Σεπτέμβριος", "Οκτώβριος", "Νοέμβριος", "Δεκέμβριος"]
CHANNELS = ["Σάλα", "Take-away", "Delivery Ιδιόκτητο", "efood", "Wolt", "B2B / Catering"]

R = lambda col: f"Revenue!${col}:${col}"
E = lambda col: f"Expenses!${col}:${col}"
RM = "Revenue!$C:$C,$A{r}"
EM = "Expenses!$C:$C,$A{r}"


def rsum(col, extra=""):
    return f"SUMIFS({R(col)},{RM}{extra})"


def ecat(cat):
    return f"=SUMIFS({E('J')},{EM},Expenses!$G:$G,\"{cat}\")"


# (κλειδί, επικεφαλίδα, τύπος ή None για τιμή, μορφή)
SPEC = [
    ("month", "Μήνας", None, "text"),
    ("status", "Κατάσταση", None, "text"),
    ("days", "Ημέρες Λειτουργίας", f"=COUNTIFS({RM},Revenue!$G:$G,\"Σάλα\")", "int"),
    ("net_sales", "Καθαρές Πωλήσεις (€)", "=" + rsum("O"), "eur"),
    ("gross_sales", "Πωλήσεις με ΦΠΑ (€)", "=" + rsum("R"), "eur"),
    ("avg_daily", "Μέσες Ημερήσιες Καθαρές Πωλήσεις (€)", "=IF(C{r}=0,0,D{r}/C{r})", "eur"),
    ("proj_sales", "Εκτίμηση Καθαρών Πωλήσεων Μήνα (€)",
     "=IF(B{r}=\"Κλειστός\",D{r},F{r}*DAY(EOMONTH(DATEVALUE($A{r}&\"-01\"),0)))", "eur"),
    ("orders", "Αριθμός Παραγγελιών", "=" + rsum("I"), "int"),
    ("aov", "Μέση Αξία Παραγγελίας με ΦΠΑ (€)", "=IF(H{r}=0,0,E{r}/H{r})", "eur"),
    ("ch_sala", "Πωλήσεις Σάλα (€)", "=" + rsum("O", ",Revenue!$G:$G,\"Σάλα\""), "eur"),
    ("ch_ta", "Πωλήσεις Take-away (€)", "=" + rsum("O", ",Revenue!$G:$G,\"Take-away\""), "eur"),
    ("ch_own", "Πωλήσεις Delivery Ιδιόκτητο (€)", "=" + rsum("O", ",Revenue!$G:$G,\"Delivery Ιδιόκτητο\""), "eur"),
    ("ch_efood", "Πωλήσεις efood (€)", "=" + rsum("O", ",Revenue!$G:$G,\"efood\""), "eur"),
    ("ch_wolt", "Πωλήσεις Wolt (€)", "=" + rsum("O", ",Revenue!$G:$G,\"Wolt\""), "eur"),
    ("ch_b2b", "Πωλήσεις B2B / Catering (€)", "=" + rsum("O", ",Revenue!$G:$G,\"B2B / Catering\""), "eur"),
    ("platform_share", "% Πωλήσεων μέσω Πλατφορμών", "=IF(D{r}=0,0,(M{r}+N{r})/D{r})", "pct"),
    ("card_share", "% Εισπράξεων με Κάρτα / Online", "=IF(E{r}=0,0," + rsum("T") + "/E{r})", "pct"),
    ("mix_wraps", "Μερίδιο Τυλιχτά & Πίτες %", "=IF($D{r}=0,0," + rsum("J") + "/$D{r})", "pct"),
    ("mix_plates", "Μερίδιο Μερίδες & Πιάτα %", "=IF($D{r}=0,0," + rsum("K") + "/$D{r})", "pct"),
    ("mix_sides", "Μερίδιο Ορεκτικά & Σαλάτες %", "=IF($D{r}=0,0," + rsum("L") + "/$D{r})", "pct"),
    ("mix_soft", "Μερίδιο Αναψυκτικά & Νερά %", "=IF($D{r}=0,0," + rsum("M") + "/$D{r})", "pct"),
    ("mix_alcohol", "Μερίδιο Μπύρες & Κρασί %", "=IF($D{r}=0,0," + rsum("N") + "/$D{r})", "pct"),
    ("food_cost", "Κόστος Πρώτων Υλών (€)", ecat("Κόστος Πρώτων Υλών"), "eur"),
    ("food_cost_pct", "Food Cost % (επί πωλήσεων φαγητού)", "=IF(D{r}=0,0,W{r}/(D{r}*(1-U{r}-V{r})))", "pct"),
    ("bev_cost", "Κόστος Ποτών (€)", ecat("Κόστος Ποτών"), "eur"),
    ("bev_cost_pct", "Beverage Cost % (επί πωλήσεων ποτών)", "=IF(D{r}*(U{r}+V{r})=0,0,Y{r}/(D{r}*(U{r}+V{r})))", "pct"),
    ("pack_cost", "Υλικά Συσκευασίας (€)", ecat("Υλικά Συσκευασίας"), "eur"),
    ("pack_pct", "Συσκευασία % Πωλήσεων", "=IF(D{r}=0,0,AA{r}/D{r})", "pct"),
    ("cogs", "Κόστος Πωληθέντων (€)", "=W{r}+Y{r}+AA{r}", "eur"),
    ("gross_profit", "Μικτό Κέρδος (€)", "=D{r}-AC{r}", "eur"),
    ("gross_margin", "Μικτό Περιθώριο %", "=IF(D{r}=0,0,AD{r}/D{r})", "pct"),
    ("labor_booked", "Κόστος Προσωπικού Καταχωρημένο (€)", ecat("Κόστος Προσωπικού"), "eur"),
    ("labor_est", "Εκτίμηση Μη Καταχωρημένης Μισθοδοσίας (€)", None, "eur_input"),
    ("labor", "Κόστος Προσωπικού Σύνολο (€)", "=AF{r}+AG{r}", "eur"),
    ("labor_pct", "Labor Cost %", "=IF(D{r}=0,0,AH{r}/D{r})", "pct"),
    ("prime_pct", "Prime Cost %", "=IF(D{r}=0,0,(AC{r}+AH{r})/D{r})", "pct"),
    ("platform_fees", "Προμήθειες Πλατφορμών (€)", ecat("Προμήθειες Πλατφορμών"), "eur"),
    ("platform_fee_rate", "Προμήθεια % επί Πωλήσεων Πλατφορμών", "=IF(M{r}+N{r}=0,0,AK{r}/(M{r}+N{r}))", "pct"),
    ("rent", "Ενοίκιο (€)", ecat("Ενοίκιο"), "eur"),
    ("energy", "Ενέργεια & Καύσιμα Παραγωγής (€)", ecat("Ενέργεια & Καύσιμα Παραγωγής"), "eur"),
    ("delivery", "Διανομή (€)", ecat("Διανομή"), "eur"),
    ("opex", "Λειτουργικά Έξοδα (€)", ecat("Λειτουργικά Έξοδα"), "eur"),
    ("marketing", "Μάρκετινγκ (€)", ecat("Μάρκετινγκ"), "eur"),
    ("admin", "Διοικητικά & Χρηματοοικονομικά (€)", ecat("Διοικητικά & Χρηματοοικονομικά"), "eur"),
    ("total_costs", "Σύνολο Λειτουργικών Εξόδων (€)", "=AC{r}+AH{r}+AK{r}+AM{r}+AN{r}+AO{r}+AP{r}+AQ{r}+AR{r}", "eur"),
    ("ebitda", "EBITDA (€)", "=D{r}-AS{r}", "eur"),
    ("ebitda_margin", "Περιθώριο EBITDA %", "=IF(D{r}=0,0,AT{r}/D{r})", "pct"),
    ("fixed_costs", "Σταθερά Έξοδα (€)", "=AH{r}+AM{r}+AN{r}+AP{r}+AQ{r}+AR{r}", "eur"),
    ("contrib_margin", "Περιθώριο Συνεισφοράς %", "=IF(D{r}=0,0,1-(AC{r}+AK{r}+AO{r})/D{r})", "pct"),
    ("breakeven", "Νεκρό Σημείο Πωλήσεων (€)", "=IF(AW{r}<=0,0,AV{r}/AW{r})", "eur"),
    ("safety_margin", "Περιθώριο Ασφαλείας %", "=IF(D{r}=0,0,(D{r}-AX{r})/D{r})", "pct"),
    ("vat_out", "ΦΠΑ Εκροών (€)", "=" + rsum("P") + "+" + rsum("Q"), "eur"),
    ("vat_in", "ΦΠΑ Εισροών (€)", f"=SUMIFS({E('L')},{EM})", "eur"),
    ("vat_due", "ΦΠΑ προς Απόδοση (€)", "=AZ{r}-BA{r}", "eur"),
    ("capex", "Επενδύσεις σε Πάγια (€)", ecat("Επενδύσεις (Πάγια)"), "eur"),
    ("mom_daily", "Μεταβολή Μέσων Ημερήσιων Πωλήσεων vs Προηγ. Μήνα %", "=IF(F{p}=0,0,F{r}/F{p}-1)", "pct"),
    ("notes", "Σημειώσεις", None, "text"),
]
KEYS = [s[0] for s in SPEC]
HEADERS = [s[1] for s in SPEC]


def col_letter(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, rem = divmod(i - 1, 26)
        s = chr(65 + rem) + s
    return s


assert col_letter(len(SPEC) - 1) == "BE", col_letter(len(SPEC) - 1)


def read(name):
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def div(a, b):
    return a / b if b else 0.0


def compute(asof: date | None = None) -> list[dict]:
    rev, exp = read("revenue.csv"), read("expenses.csv")
    last = max(date.fromisoformat(r["Ημερομηνία"]) for r in rev)
    if asof:
        last = min(last, asof)
    months = sorted({r["Μήνας"] for r in rev})
    out = []
    prev = None
    for m in months:
        y, mo = map(int, m.split("-"))
        dim = calendar.monthrange(y, mo)[1]
        R_ = [r for r in rev if r["Μήνας"] == m]
        X_ = [x for x in exp if x["Μήνας"] == m]
        closed = last >= date(y, mo, dim)
        k = {"month": m}
        k["status"] = "Κλειστός" if closed else f"Σε εξέλιξη (έως {last.strftime('%d/%m')})"
        k["days"] = sum(1 for r in R_ if r["Κανάλι Πώλησης"] == "Σάλα")
        s = lambda col, ch=None: sum(f(r[col]) for r in R_ if ch is None or r["Κανάλι Πώλησης"] == ch)
        k["net_sales"] = s("Καθαρή Αξία (€)")
        k["gross_sales"] = s("Συνολικό Ποσό (€)")
        k["avg_daily"] = div(k["net_sales"], k["days"])
        k["proj_sales"] = k["net_sales"] if closed else k["avg_daily"] * dim
        k["orders"] = s("Αρ. Παραγγελιών")
        k["aov"] = div(k["gross_sales"], k["orders"])
        for key, ch in zip(["ch_sala", "ch_ta", "ch_own", "ch_efood", "ch_wolt", "ch_b2b"], CHANNELS):
            k[key] = s("Καθαρή Αξία (€)", ch)
        k["platform_share"] = div(k["ch_efood"] + k["ch_wolt"], k["net_sales"])
        k["card_share"] = div(s("Είσπραξη Κάρτα / Online (€)"), k["gross_sales"])
        for key, col in zip(["mix_wraps", "mix_plates", "mix_sides", "mix_soft", "mix_alcohol"],
                            ["Τυλιχτά & Πίτες (€)", "Μερίδες & Πιάτα (€)", "Ορεκτικά & Σαλάτες (€)",
                             "Αναψυκτικά & Νερά (€)", "Μπύρες & Κρασί (€)"]):
            k[key] = div(s(col), k["net_sales"])
        cat = defaultdict(float)
        sub = defaultdict(float)
        for x in X_:
            cat[x["Κατηγορία"]] += f(x["Καθαρή Αξία (€)"])
            sub[x["Υποκατηγορία"]] += f(x["Καθαρή Αξία (€)"])
        food_sales = k["net_sales"] * (1 - k["mix_soft"] - k["mix_alcohol"])
        bev_sales = k["net_sales"] * (k["mix_soft"] + k["mix_alcohol"])
        k["food_cost"] = cat["Κόστος Πρώτων Υλών"]
        k["food_cost_pct"] = div(k["food_cost"], food_sales)
        k["bev_cost"] = cat["Κόστος Ποτών"]
        k["bev_cost_pct"] = div(k["bev_cost"], bev_sales)
        k["pack_cost"] = cat["Υλικά Συσκευασίας"]
        k["pack_pct"] = div(k["pack_cost"], k["net_sales"])
        k["cogs"] = k["food_cost"] + k["bev_cost"] + k["pack_cost"]
        k["gross_profit"] = k["net_sales"] - k["cogs"]
        k["gross_margin"] = div(k["gross_profit"], k["net_sales"])
        k["labor_booked"] = cat["Κόστος Προσωπικού"]
        notes = []
        k["labor_est"] = 0.0
        if not closed and sub["Μικτές Αποδοχές"] == 0 and prev:
            base = prev.get("_regular_labor", prev["labor"])
            k["labor_est"] = round(base * last.day / dim, 2)
            notes.append(f"Η μισθοδοσία {GR_MONTHS[mo - 1]} δεν έχει καταχωρηθεί: εκτίμηση pro-rata "
                         f"{last.day}/{dim} ημερών από τον προηγούμενο μήνα.")
        bonuses = sum(f(x["Καθαρή Αξία (€)"]) for x in X_ if x["Υποκατηγορία"] == "Δώρα & Επιδόματα")
        if bonuses:
            notes.append(f"Περιλαμβάνει δώρα/επιδόματα εργαζομένων {round(bonuses):,} € (+ εισφορές).".replace(",", "."))
        k["_regular_labor"] = k["labor_booked"] - bonuses * 1.2179 if closed else (prev or {}).get("_regular_labor", 0)
        k["labor"] = k["labor_booked"] + k["labor_est"]
        k["labor_pct"] = div(k["labor"], k["net_sales"])
        k["prime_pct"] = div(k["cogs"] + k["labor"], k["net_sales"])
        k["platform_fees"] = cat["Προμήθειες Πλατφορμών"]
        k["platform_fee_rate"] = div(k["platform_fees"], k["ch_efood"] + k["ch_wolt"])
        k["rent"] = cat["Ενοίκιο"]
        k["energy"] = cat["Ενέργεια & Καύσιμα Παραγωγής"]
        k["delivery"] = cat["Διανομή"]
        k["opex"] = cat["Λειτουργικά Έξοδα"]
        k["marketing"] = cat["Μάρκετινγκ"]
        k["admin"] = cat["Διοικητικά & Χρηματοοικονομικά"]
        k["total_costs"] = sum(k[x] for x in ["cogs", "labor", "platform_fees", "rent", "energy", "delivery",
                                              "opex", "marketing", "admin"])
        k["ebitda"] = k["net_sales"] - k["total_costs"]
        k["ebitda_margin"] = div(k["ebitda"], k["net_sales"])
        k["fixed_costs"] = sum(k[x] for x in ["labor", "rent", "energy", "opex", "marketing", "admin"])
        k["contrib_margin"] = 1 - div(k["cogs"] + k["platform_fees"] + k["delivery"], k["net_sales"]) if k["net_sales"] else 0
        k["breakeven"] = div(k["fixed_costs"], k["contrib_margin"]) if k["contrib_margin"] > 0 else 0
        k["safety_margin"] = div(k["net_sales"] - k["breakeven"], k["net_sales"])
        k["vat_out"] = s("ΦΠΑ 13% (€)") + s("ΦΠΑ 24% (€)")
        k["vat_in"] = sum(f(x["ΦΠΑ (€)"]) for x in X_)
        k["vat_due"] = k["vat_out"] - k["vat_in"]
        k["capex"] = cat["Επενδύσεις (Πάγια)"]
        k["mom_daily"] = (div(k["avg_daily"], prev["avg_daily"]) - 1) if prev else None
        if not closed:
            notes.append("Μερικός μήνας: τα σταθερά έξοδα (π.χ. ενοίκιο) καταχωρούνται στην αρχή, ενώ "
                         "λογαριασμοί/προμήθειες στο τέλος· σύγκρινε κυρίως μέσες ημερήσιες τιμές και %.")
        k["notes"] = " ".join(notes)
        k["_subcategories"] = {a: round(b, 2) for a, b in sorted(sub.items(), key=lambda t: -t[1])}
        k["_suppliers"] = {}
        for x in X_:
            k["_suppliers"][x["Προμηθευτής / Εκδότης"]] = round(k["_suppliers"].get(x["Προμηθευτής / Εκδότης"], 0)
                                                                 + f(x["Καθαρή Αξία (€)"]), 2)
        # ημερήσια δεδομένα για το dashboard
        daily = defaultdict(lambda: {"net": 0.0, "orders": 0, "rain": False, "notes": ""})
        for r in R_:
            dd = daily[r["Ημερομηνία"]]
            dd["net"] += f(r["Καθαρή Αξία (€)"])
            dd["orders"] += int(f(r["Αρ. Παραγγελιών"]))
            if "Βροχή" in r["Παρατηρήσεις"]:
                dd["rain"] = True
            if r["Κανάλι Πώλησης"] == "Σάλα" and r["Παρατηρήσεις"]:
                dd["notes"] = r["Παρατηρήσεις"]
        k["_daily"] = [{"date": d, **{a: (round(b, 2) if isinstance(b, float) else b) for a, b in v.items()}}
                       for d, v in sorted(daily.items())]
        out.append(k)
        prev = k
    return out


def round_row(k):
    return {a: (round(b, 4) if isinstance(b, float) else b) for a, b in k.items()}


def sheet_rows(perf: list[dict], sep: str = ";") -> list[list]:
    """sep=";" για το Google Sheet (locale el_GR: διαχωριστικό ορισμάτων ';'), sep="," για xlsx."""
    rows = []
    for i, k in enumerate(perf):
        r = i + 2
        row = []
        for key, _, formula, _fmt in SPEC:
            if formula is None:
                v = k[key]
                row.append(f"'{v}" if key == "month" else (round(v, 2) if isinstance(v, float) else v))
            elif key == "mom_daily" and i == 0:
                row.append("")
            else:
                fx = formula.format(r=r, p=r - 1)
                row.append(fx.replace(",", ";") if sep == ";" else fx)
        rows.append(row)
    return rows


def parse_num(s: str):
    s = str(s).strip().replace("€", "").replace(" ", "").replace(" ", "")
    pct = s.endswith("%")
    s = s.rstrip("%")
    if re.search(r",\d{1,2}$", s) or (s.count(".") > 1):   # ελληνική μορφή 1.234,56
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return v / 100 if pct else v


def cmd_check(args):
    perf = compute()
    data = json.loads(Path(args.sheet_json).read_text(encoding="utf-8"))
    values = data.get("values", data)
    bad = []
    for i, k in enumerate(perf):
        row = values[i + 1] if i + 1 < len(values) else []
        for j, (key, _, formula, fmt) in enumerate(SPEC):
            if formula is None or key == "mom_daily" or j >= len(row):
                continue
            got = parse_num(row[j])
            exp = k[key]
            tol = 0.0015 if fmt == "pct" else max(1.0, abs(exp) * 0.001)
            if got is None or abs(got - exp) > tol:
                bad.append((k["month"], HEADERS[j], row[j], round(exp, 4)))
    print(json.dumps({"mismatches": bad[:50], "count": len(bad)}, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("compute"); p.add_argument("--asof")
    p = sub.add_parser("sheet-rows")
    p = sub.add_parser("check"); p.add_argument("--sheet-json", required=True)
    a = ap.parse_args()
    if a.cmd == "compute":
        perf = compute(date.fromisoformat(a.asof) if a.asof else None)
        (DATA / "performance.json").write_text(
            json.dumps({"generated_from": "data/revenue.csv + data/expenses.csv", "headers": dict(zip(KEYS, HEADERS)),
                        "months": [round_row(k) for k in perf]}, ensure_ascii=False, indent=1), encoding="utf-8")
        for k in perf:
            print(f"{k['month']} {k['status']:<24} πωλήσεις {k['net_sales']:>10,.0f}  EBITDA {k['ebitda']:>9,.0f} "
                  f"({k['ebitda_margin']:.1%})  food {k['food_cost_pct']:.1%}  labor {k['labor_pct']:.1%}  "
                  f"πλατφόρμες {k['platform_share']:.1%}")
    elif a.cmd == "sheet-rows":
        perf = compute()
        print(json.dumps({"range": f"Performance!A2:BE{len(perf) + 1}", "values": sheet_rows(perf)},
                         ensure_ascii=False))
    else:
        cmd_check(a)


if __name__ == "__main__":
    main()
