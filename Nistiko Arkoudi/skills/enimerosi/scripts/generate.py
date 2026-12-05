#!/usr/bin/env python3
"""
CLI του skill "enimerosi".

  python generate.py plan [--today YYYY-MM-DD]
      Δείχνει ποιοι κύκλοι ενημέρωσης έχουν ολοκληρωθεί και δεν έχουν καταχωρηθεί ακόμη.

  python generate.py run --start YYYY-MM-DD --end YYYY-MM-DD [--dry-run]
      Παράγει τα παραστατικά του διαστήματος, τα προσθέτει στα data/revenue.csv & data/expenses.csv
      (με συνεχή αρίθμηση ID) και γράφει έτοιμες γραμμές για Google Sheets στο data/pending/.

  python generate.py rows --sheet revenue|expenses [--offset N] [--limit N]
      Τυπώνει (compact JSON) τις εκκρεμείς γραμμές για append_values, σε κομμάτια.

  python generate.py done
      Καθαρίζει το data/pending/ αφού επιβεβαιωθεί η εγγραφή στο Google Sheet.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simulator import (EPOCH, EXPENSE_COLUMNS, REVENUE_COLUMNS, ROOT, Simulator,  # noqa: E402
                       complete_cycles_between, cycle_label)

DATA = ROOT / "data"
PENDING = DATA / "pending"
FILES = {"revenue": (DATA / "revenue.csv", REVENUE_COLUMNS, "REV"),
         "expenses": (DATA / "expenses.csv", EXPENSE_COLUMNS, "EXP")}
TEXT_COLS = {"Μήνας"}                       # κείμενο που μοιάζει με ημερομηνία -> απόστροφος
DATE_COLS = {"Ημερομηνία", "Ημ/νία Λήξης"}


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def last_date() -> date | None:
    rows = read_csv(FILES["revenue"][0])
    return max((date.fromisoformat(r["Ημερομηνία"]) for r in rows), default=None)


def to_sheet_row(row: dict, cols: list[str]) -> list:
    out = []
    for c in cols:
        v = row[c]
        if c in TEXT_COLS:
            out.append(f"'{v}")
        elif isinstance(v, (int, float)) or c in DATE_COLS:
            out.append(v)
        else:
            out.append("" if v is None else str(v))
    return out


def cmd_plan(args):
    today = date.fromisoformat(args.today) if args.today else date.today()
    ld = last_date() or (EPOCH - timedelta(days=1))
    cycles = complete_cycles_between(ld, today - timedelta(days=1))
    print(json.dumps({
        "today": today.isoformat(), "last_recorded_date": ld.isoformat(),
        "cycles_to_process": [{"start": a.isoformat(), "end": b.isoformat(), "label": cycle_label(a, b)}
                              for a, b in cycles],
        "note": "Κανένας ολοκληρωμένος κύκλος: δεν καταχωρούνται νέα παραστατικά αυτή την εβδομάδα."
                if not cycles else "Τρέξε `run` για κάθε κύκλο με τη σειρά.",
    }, ensure_ascii=False, indent=2))


def cmd_run(args):
    start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    ld = last_date()
    if ld and start <= ld:
        sys.exit(f"ΣΦΑΛΜΑ: υπάρχουν ήδη εγγραφές έως {ld}. Το διάστημα πρέπει να ξεκινά μετά από αυτή την ημερομηνία.")
    if ld and start != ld + timedelta(days=1):
        sys.exit(f"ΣΦΑΛΜΑ: κενό διάστημα. Η επόμενη ημερομηνία πρέπει να είναι {ld + timedelta(days=1)}.")
    rev, exp = Simulator().generate(start, end)
    PENDING.mkdir(parents=True, exist_ok=True)
    summary = {}
    for key, rows in (("revenue", rev), ("expenses", exp)):
        path, cols, prefix = FILES[key]
        existing = read_csv(path)
        n0 = max((int(r["ID"].split("-")[1]) for r in existing), default=0)
        for i, r in enumerate(rows, 1):
            r["ID"] = f"{prefix}-{n0 + i:06d}"
        if not args.dry_run:
            new = not path.exists()
            with path.open("a", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=cols)
                if new:
                    w.writeheader()
                w.writerows(rows)
            pend = PENDING / f"{key}_rows.json"
            prev = json.loads(pend.read_text(encoding="utf-8")) if pend.exists() else []
            pend.write_text(json.dumps(prev + [to_sheet_row(r, cols) for r in rows], ensure_ascii=False),
                            encoding="utf-8")
        tot_key = "Καθαρή Αξία (€)"
        summary[key] = {"rows": len(rows), "net_total": round(sum(float(r[tot_key]) for r in rows), 2),
                        "first_id": rows[0]["ID"] if rows else None, "last_id": rows[-1]["ID"] if rows else None}
    print(json.dumps({"period": f"{start}..{end}", "dry_run": args.dry_run, **summary},
                     ensure_ascii=False, indent=2))


def cmd_rows(args):
    pend = PENDING / f"{args.sheet}_rows.json"
    rows = json.loads(pend.read_text(encoding="utf-8")) if pend.exists() else []
    chunk = rows[args.offset: args.offset + args.limit]
    print(json.dumps({"total": len(rows), "offset": args.offset, "count": len(chunk)}, ensure_ascii=False))
    print(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")))


def cmd_done(_):
    for p in PENDING.glob("*_rows.json"):
        p.unlink()
    print("pending cleared")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("--today"); p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("run"); p.add_argument("--start", required=True); p.add_argument("--end", required=True)
    p.add_argument("--dry-run", action="store_true"); p.set_defaults(fn=cmd_run)
    p = sub.add_parser("rows"); p.add_argument("--sheet", required=True, choices=["revenue", "expenses"])
    p.add_argument("--offset", type=int, default=0); p.add_argument("--limit", type=int, default=40)
    p.set_defaults(fn=cmd_rows)
    p = sub.add_parser("done"); p.set_defaults(fn=cmd_done)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
