#!/usr/bin/env python3
"""
Εργαλεία για το Google Doc "Analysis".

Μορφή markdown που υποστηρίζεται (data/analysis/YYYY-MM.md):
  "# Τίτλος μήνα"   -> Heading 1   (π.χ. "# Δεκέμβριος 2026")
  "## Ενότητα"      -> Heading 2
  "- κείμενο"       -> κουκκίδα
  "**έντονα**"      -> bold μέσα σε γραμμή
  άλλη γραμμή       -> κανονική παράγραφος

Εντολές
  python md_docs.py html --out FILE
        Πλήρες HTML (τίτλος + όλοι οι μήνες με χρονολογική σειρά) για αρχική δημιουργία μέσω Drive.

  python md_docs.py plan --doc-json READ_DOC.json --md data/analysis/2026-12.md
        Διαβάζει το αποτέλεσμα του read_doc (αρχείο JSON) και τυπώνει το {"requests": [...],
        "writeControl": {"requiredRevisionId": ...}} για update_doc:
          - αν υπάρχει ήδη Heading 1 με τον τίτλο του μήνα (πρέπει να είναι η ΤΕΛΕΥΤΑΙΑ ενότητα),
            σβήνει την ενότητα και τη γράφει ξανά στην ίδια θέση,
          - αλλιώς προσθέτει την ενότητα στο τέλος, αμέσως μετά τον προηγούμενο μήνα.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ANALYSIS = ROOT / "data" / "analysis"
DOC_TITLE = "Νηστικό Αρκούδι – Οικονομική & Εμπορική Ανάλυση"
DOC_INTRO = ("Μηνιαία ανάλυση των οικονομικών δεικτών του φύλλου Performance (Nistiko Arkoudi Financials), "
             "σε σύγκριση με την αγορά και παρόμοια καταστήματα. Ο τρέχων μήνας ενημερώνεται κάθε Δευτέρα με τα "
             "παραστατικά της προηγούμενης εβδομάδας. Τα στοιχεία είναι υποθετικά, για σκοπούς προσομοίωσης.")

BOLD = re.compile(r"\*\*(.+?)\*\*")


def u16(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2


def parse_md(text: str) -> list[dict]:
    """-> [{kind: h1|h2|bullet|p, text: plain, bold: [(start,end) σε utf16 μέσα στο text]}]"""
    out = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("## "):
            kind, body = "h2", line[3:]
        elif line.startswith("# "):
            kind, body = "h1", line[2:]
        elif line.lstrip().startswith("- "):
            kind, body = "bullet", line.lstrip()[2:]
        else:
            kind, body = "p", line
        plain, spans, pos = "", [], 0
        for m in BOLD.finditer(body):
            plain += body[pos:m.start()]
            s = u16(plain)
            plain += m.group(1)
            spans.append((s, u16(plain)))
            pos = m.end()
        plain += body[pos:]
        out.append({"kind": kind, "text": plain.strip(), "bold": spans})
    return out


def to_html_inline(text: str) -> str:
    return BOLD.sub(lambda m: f"<b>{m.group(1)}</b>", html.escape(text, quote=False))


def cmd_html(args):
    parts = [f"<html><head><meta charset='utf-8'><title>Analysis</title></head><body>",
             f"<p style='font-size:22pt'><b>{html.escape(DOC_TITLE)}</b></p>",
             f"<p><i>{html.escape(DOC_INTRO)}</i></p>"]
    for f in sorted(ANALYSIS.glob("????-??.md")):
        in_list = False
        for raw in f.read_text(encoding="utf-8").splitlines():
            line = raw.rstrip()
            if not line.strip():
                continue
            is_b = line.lstrip().startswith("- ")
            if in_list and not is_b:
                parts.append("</ul>")
                in_list = False
            if line.startswith("## "):
                parts.append(f"<h2>{to_html_inline(line[3:])}</h2>")
            elif line.startswith("# "):
                parts.append(f"<h1>{to_html_inline(line[2:])}</h1>")
            elif is_b:
                if not in_list:
                    parts.append("<ul>")
                    in_list = True
                parts.append(f"<li>{to_html_inline(line.lstrip()[2:])}</li>")
            else:
                parts.append(f"<p>{to_html_inline(line)}</p>")
        if in_list:
            parts.append("</ul>")
    parts.append("</body></html>")
    Path(args.out).write_text("\n".join(parts), encoding="utf-8")
    print(args.out)


def find_doc(obj):
    """Επιστρέφει {"documentId", "revisionId", "body"} από το JSON του read_doc (με ή χωρίς tabs)."""
    if isinstance(obj, str):
        try:
            return find_doc(json.loads(obj))
        except json.JSONDecodeError:
            return None
    if isinstance(obj, list):
        for v in obj:
            r = find_doc(v)
            if r:
                return r
        return None
    if not isinstance(obj, dict):
        return None
    if "revisionId" in obj:
        if "body" in obj:
            return obj
        tabs = obj.get("tabs") or []
        if tabs:
            dt = tabs[0].get("documentTab", {})
            if "body" in dt:
                return {"documentId": obj.get("documentId"), "revisionId": obj["revisionId"], "body": dt["body"]}
    for v in obj.values():
        r = find_doc(v)
        if r:
            return r
    return None


def para_text(p) -> str:
    return "".join(e.get("textRun", {}).get("content", "") for e in p.get("elements", []))


def cmd_plan(args):
    doc = find_doc(json.loads(Path(args.doc_json).read_text(encoding="utf-8")))
    if not doc:
        sys.exit("Δεν βρέθηκε έγγραφο (body/revisionId) στο JSON του read_doc.")
    content = doc["body"]["content"]
    body_end = content[-1]["endIndex"]
    blocks = parse_md(Path(args.md).read_text(encoding="utf-8"))
    title = blocks[0]["text"]
    assert blocks[0]["kind"] == "h1", "Το αρχείο πρέπει να ξεκινά με '# <Μήνας Έτος>'"

    h1s = [(el["startIndex"], para_text(el["paragraph"]).strip()) for el in content
           if "paragraph" in el and el["paragraph"].get("paragraphStyle", {}).get("namedStyleType") == "HEADING_1"]
    existing = [s for s, t in h1s if t == title]
    reqs = []
    if existing:
        start = existing[0]
        later = [s for s, t in h1s if s > start]
        if later:
            sys.exit(f"Η ενότητα '{title}' δεν είναι η τελευταία του εγγράφου· δεν αντικαθίσταται αυτόματα.")
        if body_end - 1 > start:
            reqs.append({"deleteContentRange": {"range": {"startIndex": start, "endIndex": body_end - 1}}})
        at, lead = start, ""
    else:
        if h1s:
            months_order = [t for _, t in h1s]
            # προσθήκη μόνο στο τέλος: ο νέος μήνας πρέπει να είναι μεταγενέστερος του τελευταίου
        at, lead = body_end - 1, "\n"
    text = lead + "\n".join(b["text"] for b in blocks)
    reqs.append({"insertText": {"location": {"index": at}, "text": text}})
    base = at + u16(lead)
    end = base + u16("\n".join(b["text"] for b in blocks)) + 1
    rng = lambda a, b: {"startIndex": a, "endIndex": b}
    reqs.append({"deleteParagraphBullets": {"range": rng(base, end)}})
    reqs.append({"updateParagraphStyle": {"range": rng(base, end),
                                          "paragraphStyle": {"namedStyleType": "NORMAL_TEXT"},
                                          "fields": "namedStyleType"}})
    reqs.append({"updateTextStyle": {"range": rng(base, end - 1), "textStyle": {"bold": False, "italic": False},
                                     "fields": "bold,italic"}})
    pos = base
    bullet_start = None
    styled = []
    for i, b in enumerate(blocks):
        L = u16(b["text"])
        p0, p1 = pos, pos + L + 1
        if b["kind"] in ("h1", "h2"):
            reqs.append({"updateParagraphStyle": {"range": rng(p0, p1), "paragraphStyle": {
                "namedStyleType": "HEADING_1" if b["kind"] == "h1" else "HEADING_2"}, "fields": "namedStyleType"}})
        for s, e in b["bold"]:
            reqs.append({"updateTextStyle": {"range": rng(p0 + s, p0 + e), "textStyle": {"bold": True},
                                             "fields": "bold"}})
        if b["kind"] == "bullet":
            if bullet_start is None:
                bullet_start = p0
            nxt = blocks[i + 1]["kind"] if i + 1 < len(blocks) else None
            if nxt != "bullet":
                reqs.append({"createParagraphBullets": {"range": rng(bullet_start, p1 - 1),
                                                        "bulletPreset": "BULLET_DISC_CIRCLE_SQUARE"}})
                styled.append(rng(p0, p1))
                bullet_start = None
        elif b["kind"] == "p":
            styled.append(rng(p0, p1))
        pos = p1
    for r in styled:
        reqs.append({"updateParagraphStyle": {"range": r, "paragraphStyle": {"spaceBelow": {"magnitude": 8, "unit": "PT"}},
                                              "fields": "spaceBelow"}})
    print(json.dumps({"documentId": doc.get("documentId"), "mode": "replace" if existing else "append",
                      "requests": reqs, "writeControl": {"requiredRevisionId": doc["revisionId"]}},
                     ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("html"); p.add_argument("--out", required=True)
    p = sub.add_parser("plan"); p.add_argument("--doc-json", required=True); p.add_argument("--md", required=True)
    a = ap.parse_args()
    {"html": cmd_html, "plan": cmd_plan}[a.cmd](a)


if __name__ == "__main__":
    main()
