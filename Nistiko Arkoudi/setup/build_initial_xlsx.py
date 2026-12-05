#!/usr/bin/env python3
"""Εφάπαξ: χτίζει το αρχικό xlsx (Expenses, Revenue, Performance) που ανεβαίνει στο Drive
και μετατρέπεται σε Google Sheet "Nistiko Arkoudi Financials"."""
import csv, sys
from datetime import date
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/enimerosi/scripts"))
sys.path.insert(0, str(ROOT / "skills/performance/scripts"))
from simulator import REVENUE_COLUMNS, EXPENSE_COLUMNS
import performance as P

HEAD_FILL = PatternFill("solid", fgColor="5B3A1E")
HEAD_FONT = Font(name="Arial", bold=True, color="FFFFFF")
BODY = Font(name="Arial")
EUR = '#,##0.00 "€"'
NUM_COLS_R = {"Αρ. Παραγγελιών": "0"}
DATE_COLS = {"Ημερομηνία", "Ημ/νία Λήξης"}

def add_table(ws, cols, rows, widths):
    ws.append(cols)
    for c in ws[1]:
        c.fill, c.font = HEAD_FILL, HEAD_FONT
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for r in rows:
        out = []
        for c in cols:
            v = r[c]
            if c in DATE_COLS: v = date.fromisoformat(v)
            elif c.endswith("(€)") or c in NUM_COLS_R or c == "Συντ. ΦΠΑ": v = float(v)
            out.append(v)
        ws.append(out)
    for j, c in enumerate(cols, 1):
        L = get_column_letter(j)
        ws.column_dimensions[L].width = widths.get(c, 16)
        fmt = "dd/mm/yyyy" if c in DATE_COLS else EUR if c.endswith("(€)") else "0%" if c == "Συντ. ΦΠΑ" else "0" if c in NUM_COLS_R else None
        for cell in ws[L][1:]:
            cell.font = BODY
            if fmt: cell.number_format = fmt
    ws.freeze_panes = "B2"
    ws.row_dimensions[1].height = 42

wb = Workbook()
read = lambda n: list(csv.DictReader(open(ROOT / "data" / n, encoding="utf-8")))
ws = wb.active; ws.title = "Expenses"
add_table(ws, EXPENSE_COLUMNS, read("expenses.csv"),
          {"ID": 12, "Ημερομηνία": 12, "Μήνας": 9, "Τύπος Παραστατικού": 30, "Αρ. Παραστατικού": 16,
           "Προμηθευτής / Εκδότης": 34, "Κατηγορία": 26, "Υποκατηγορία": 26, "Περιγραφή": 70, "Συντ. ΦΠΑ": 9,
           "Τρόπος Πληρωμής": 26, "Παρατηρήσεις": 30, "Κύκλος Ενημέρωσης": 30})
ws = wb.create_sheet("Revenue")
add_table(ws, REVENUE_COLUMNS, read("revenue.csv"),
          {"ID": 12, "Ημερομηνία": 12, "Μήνας": 9, "Ημέρα": 11, "Τύπος Παραστατικού": 36, "Αρ. Παραστατικού": 22,
           "Κανάλι Πώλησης": 18, "Πελάτης / Πλατφόρμα": 30, "Αρ. Παραγγελιών": 11, "Τρόπος Είσπραξης": 34,
           "Παρατηρήσεις": 30, "Κύκλος Ενημέρωσης": 30})
ws = wb.create_sheet("Performance")
perf = P.compute()
ws.append(P.HEADERS)
for c in ws[1]:
    c.fill, c.font = HEAD_FILL, HEAD_FONT
    c.alignment = Alignment(wrap_text=True, vertical="center")
for row in P.sheet_rows(perf, sep=","):
    ws.append([v[1:] if isinstance(v, str) and v.startswith("'") else v for v in row])
for j, (key, head, formula, fmt) in enumerate(P.SPEC, 1):
    L = get_column_letter(j)
    ws.column_dimensions[L].width = 60 if key == "notes" else 14
    nf = {"eur": EUR, "eur_input": EUR, "pct": "0.0%", "int": "0"}.get(fmt)
    for cell in ws[L][1:]:
        cell.font = Font(name="Arial", color="0000FF") if formula is None and key not in ("month", "status", "notes") else BODY
        if nf: cell.number_format = nf
ws.row_dimensions[1].height = 70
ws.freeze_panes = "C2"
out = ROOT / "setup" / "Nistiko_Arkoudi_Financials_initial.xlsx"
wb.save(out); print(out, out.stat().st_size)
