#!/usr/bin/env python3
"""
Νηστικό Αρκούδι: ντετερμινιστική προσομοίωση παραστατικών (έσοδα & έξοδα).

Η προσομοίωση "τρέχει" πάντα από την EPOCH (1/10/2026) μέχρι την τελική ημερομηνία,
ώστε οι αριθμοί παραστατικών, οι μέσοι όροι πωλήσεων και οι κύκλοι να είναι συνεπείς.
Επιστρέφει μόνο τις εγγραφές του ζητούμενου διαστήματος.

Έκτακτα γεγονότα (αυξήσεις τιμών, βλάβες, καμπάνιες, κλειστές ημέρες κ.λπ.)
διαβάζονται από το data/events.json, το οποίο εμπλουτίζει ο Agent κάθε εβδομάδα.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]          # .../Nistiko Arkoudi
EVENTS_FILE = ROOT / "data" / "events.json"
EPOCH = date(2026, 10, 1)

GR_DAYS = ["Δευτέρα", "Τρίτη", "Τετάρτη", "Πέμπτη", "Παρασκευή", "Σάββατο", "Κυριακή"]
GR_MONTHS = ["Ιανουάριος", "Φεβρουάριος", "Μάρτιος", "Απρίλιος", "Μάιος", "Ιούνιος",
             "Ιούλιος", "Αύγουστος", "Σεπτέμβριος", "Οκτώβριος", "Νοέμβριος", "Δεκέμβριος"]

# ---------------------------------------------------------------- columns
REVENUE_COLUMNS = [
    "ID", "Ημερομηνία", "Μήνας", "Ημέρα", "Τύπος Παραστατικού", "Αρ. Παραστατικού",
    "Κανάλι Πώλησης", "Πελάτης / Πλατφόρμα", "Αρ. Παραγγελιών",
    "Τυλιχτά & Πίτες (€)", "Μερίδες & Πιάτα (€)", "Ορεκτικά & Σαλάτες (€)",
    "Αναψυκτικά & Νερά (€)", "Μπύρες & Κρασί (€)", "Καθαρή Αξία (€)",
    "ΦΠΑ 13% (€)", "ΦΠΑ 24% (€)", "Συνολικό Ποσό (€)", "Είσπραξη Μετρητοίς (€)",
    "Είσπραξη Κάρτα / Online (€)", "Τρόπος Είσπραξης", "Παρατηρήσεις", "Κύκλος Ενημέρωσης",
]
EXPENSE_COLUMNS = [
    "ID", "Ημερομηνία", "Μήνας", "Τύπος Παραστατικού", "Αρ. Παραστατικού",
    "Προμηθευτής / Εκδότης", "Κατηγορία", "Υποκατηγορία", "Περιγραφή",
    "Καθαρή Αξία (€)", "Συντ. ΦΠΑ", "ΦΠΑ (€)", "Λοιποί Φόροι / Τέλη (€)",
    "Συνολικό Ποσό (€)", "Τρόπος Πληρωμής", "Ημ/νία Λήξης", "Παρατηρήσεις",
    "Κύκλος Ενημέρωσης",
]

CHANNELS = ["Σάλα", "Take-away", "Delivery Ιδιόκτητο", "efood", "Wolt"]
CAT_KEYS = ["wraps", "plates", "sides", "soft", "alcohol"]

# ---------------------------------------------------------------- business profile
BASE_ORDERS = {"Σάλα": 23, "Take-away": 28, "Delivery Ιδιόκτητο": 18, "efood": 31, "Wolt": 15}
AVG_TICKET = {"Σάλα": 13.40, "Take-away": 10.30, "Delivery Ιδιόκτητο": 15.90, "efood": 16.80, "Wolt": 17.30}
MIX = {  # μερίδιο καθαρής αξίας ανά κατηγορία
    "Σάλα": [0.40, 0.27, 0.14, 0.10, 0.09],
    "Take-away": [0.58, 0.18, 0.12, 0.10, 0.02],
    "Delivery Ιδιόκτητο": [0.50, 0.24, 0.15, 0.10, 0.01],
    "efood": [0.50, 0.24, 0.15, 0.10, 0.01],
    "Wolt": [0.49, 0.25, 0.15, 0.10, 0.01],
    "B2B / Catering": [0.55, 0.20, 0.15, 0.10, 0.00],
}
CARD_SHARE = {"Σάλα": 0.72, "Take-away": 0.63, "Delivery Ιδιόκτητο": 0.55, "efood": 0.86, "Wolt": 0.93}
WEEKDAY_F = [0.86, 0.84, 0.90, 0.96, 1.24, 1.33, 1.14]
SEASON_F = {1: .88, 2: .92, 3: .97, 4: 1.0, 5: 1.02, 6: .98, 7: .90, 8: .78, 9: .97, 10: 1.0, 11: .98, 12: 1.04}
RAIN_P = {1: .30, 2: .25, 3: .20, 4: .12, 5: .06, 6: .02, 7: .02, 8: .02, 9: .06, 10: .12, 11: .28, 12: .32}
PLATFORM_COMMISSION = {"efood": 0.25, "Wolt": 0.27}

B2B_CUSTOMERS = [
    ("Γραφεία Μελετών Δομή Α.Ε.", 30), ("Γυμναστήριο Ορμή Παγκρατίου", 15),
    ("Φροντιστήριο Πρόοδος Ο.Ε.", 30), ("Ιατρικό Κέντρο Υμηττού Ι.Κ.Ε.", 30),
    ("Σχολή Χορού Ρυθμός", 0), ("Εταιρεία Λογισμικού Byteworks Α.Ε.", 30),
]

EMPLOYEES = [  # (αρχικά, θέση, μικτές αποδοχές μήνα)
    ("Κ.Π.", "Ψήστης Α'", 1550.0), ("Δ.Μ.", "Ψήστης Β'", 1350.0),
    ("Σ.Λ.", "Προετοιμασία / Κουζίνα", 1000.0), ("Ε.Σ.", "Βοηθός Κουζίνας", 1080.0),
    ("Μ.Α.", "Ταμείο / Σέρβις", 1050.0), ("Χ.Ν.", "Σέρβις (μερική απασχόληση)", 650.0),
    ("Γ.Τ.", "Διανομέας", 1100.0), ("Α.Ρ.", "Διανομέας (μερική απασχόληση)", 650.0),
]
EMPLOYER_CONTRIB = 0.2179

C_FOOD = "Κόστος Πρώτων Υλών"
C_BEV = "Κόστος Ποτών"
C_PACK = "Υλικά Συσκευασίας"
C_LAB = "Κόστος Προσωπικού"
C_PLAT = "Προμήθειες Πλατφορμών"
C_RENT = "Ενοίκιο"
C_ENERGY = "Ενέργεια & Καύσιμα Παραγωγής"
C_DELIV = "Διανομή"
C_OPEX = "Λειτουργικά Έξοδα"
C_MKT = "Μάρκετινγκ"
C_ADMIN = "Διοικητικά & Χρηματοοικονομικά"
C_CAPEX = "Επενδύσεις (Πάγια)"
EXPENSE_CATEGORIES = [C_FOOD, C_BEV, C_PACK, C_LAB, C_PLAT, C_RENT, C_ENERGY, C_DELIV,
                      C_OPEX, C_MKT, C_ADMIN, C_CAPEX]

# Προμηθευτές πρώτων υλών: (κλειδί, επωνυμία, υποκατηγορία, ημέρες εβδομάδας, λόγος επί πωλήσεων φαγητού,
#                           είδη [(περιγραφή, μερίδιο, τιμή μονάδας, μονάδα)], πρόθεμα τιμολογίου, αρχικό νούμερο, όροι)
FOOD_SUPPLIERS = [
    ("meat", "Κρεατεμπορική Αττικής Α.Ε.", "Κρέατα", (0, 3), 0.105,
     [("Χοιρινός λαιμός α/κ", .50, 6.40, "kg"), ("Κοτόπουλο μπούτι φιλέτο", .30, 6.90, "kg"),
      ("Κιμάς μοσχαρο-χοιρινός για κεμπάπ", .20, 7.80, "kg")], "ΤΔΑ Α-", 18240, 30),
    ("gyros", "Γυροπαραγωγή Βύρωνα Ο.Ε.", "Γύρος", (1, 4), 0.070,
     [("Γύρος χοιρινός (κώνοι 15kg)", .62, 8.20, "kg"), ("Γύρος κοτόπουλο (κώνοι 12kg)", .38, 8.60, "kg")],
     "ΤΔΑ ", 7311, 15),
    ("pita", "Αρτοποιία Αφοί Λαμπράκη Ο.Ε.", "Πίτες & Αρτοσκευάσματα", (0, 2, 4), 0.035,
     [("Πίτα για σουβλάκι (συσκ. 10τμχ)", .82, 1.15, "συσκ."), ("Ψωμί χωριάτικο", .18, 1.40, "τεμ.")],
     "ΤΠ-", 2205, 7),
    ("veg", "Οπωροκηπευτικά Σταμάτης & Σια Ο.Ε.", "Λαχανικά & Φρούτα", (0, 2, 4), 0.030,
     [("Ντομάτες", .45, 1.85, "kg"), ("Κρεμμύδια ξερά", .20, 0.95, "kg"), ("Πατάτες φρέσκιες", .20, 0.85, "kg"),
      ("Μαρούλια / λάχανο / μαϊντανός", .15, 1.30, "kg")], "Α-", 9810, 7),
    ("dairy", "Γαλακτοκομικά Μαργαρίτη Ι.Κ.Ε.", "Γαλακτοκομικά & Τυριά", (1,), 0.018,
     [("Γιαούρτι στραγγιστό 10% (δοχ. 10kg)", .55, 4.10, "kg"), ("Φέτα ΠΟΠ", .45, 9.20, "kg")],
     "ΤΔΑ-", 5517, 30),
    ("grocery", "Χονδρεμπόριο Τροφίμων Αττική Α.Ε. (Cash & Carry)", "Είδη Παντοπωλείου & Κατεψυγμένα", (2,), 0.040,
     [("Πατάτες κατεψυγμένες 9x9", .38, 1.95, "kg"), ("Ηλιέλαιο τηγανίσματος 20lt", .30, 2.10, "lt"),
      ("Ελαιόλαδο 5lt", .12, 8.90, "lt"), ("Σάλτσες, μπαχαρικά, αλάτι, πιπέρι", .20, 1.0, "σύνολο")],
     "ΑΛΠ/ΤΙΜ ", 64120, 0),
]

ROUND = lambda x: round(x + 1e-9, 2)


def fmt_gr(x: float, dec: int = 2) -> str:
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def d_gr(d: date) -> str:
    return d.strftime("%d/%m/%Y")


def month_key(d: date) -> str:
    return f"{d.year}-{d.month:02d}"


def orthodox_easter(year: int) -> date:
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month = (d + e + 114) // 31
    day = ((d + e + 114) % 31) + 1
    return date(year, month, day) + timedelta(days=13)


def last_day_of_month(d: date) -> date:
    nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return nxt - timedelta(days=1)


# ---------------------------------------------------------------- update cycles
def month_cycles(year: int, month: int) -> list[tuple[date, date]]:
    """Κύκλοι ενημέρωσης ενός μήνα: Δευτέρα-Κυριακή, χωρίς να περνούν όριο μήνα.
    Αρχικό/τελικό τμήμα < 4 ημερών συγχωνεύεται με την επόμενη/προηγούμενη εβδομάδα."""
    first = date(year, month, 1)
    last = last_day_of_month(first)
    segs = []
    start = first
    while start <= last:
        end = min(start + timedelta(days=6 - start.weekday()), last)
        segs.append([start, end])
        start = end + timedelta(days=1)
    if len(segs) > 1 and (segs[0][1] - segs[0][0]).days + 1 < 4:
        segs[1][0] = segs[0][0]
        segs.pop(0)
    if len(segs) > 1 and (segs[-1][1] - segs[-1][0]).days + 1 < 4:
        segs[-2][1] = segs[-1][1]
        segs.pop()
    return [(a, b) for a, b in segs]


def cycle_of(d: date) -> tuple[date, date]:
    for a, b in month_cycles(d.year, d.month):
        if a <= d <= b:
            return a, b
    raise ValueError(d)


def cycle_label(a: date, b: date) -> str:
    return f"Κύκλος {a.strftime('%d/%m')}–{b.strftime('%d/%m/%Y')} ({(b - a).days + 1} ημ.)"


def complete_cycles_between(after: date, until: date) -> list[tuple[date, date]]:
    """Όλοι οι κύκλοι που ξεκινούν μετά το `after` και έχουν ολοκληρωθεί έως `until`."""
    out = []
    y, m = after.year, after.month
    while date(y, m, 1) <= until:
        for a, b in month_cycles(y, m):
            if a > after and b <= until:
                out.append((a, b))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


# ---------------------------------------------------------------- events
def load_events() -> list[dict]:
    if EVENTS_FILE.exists():
        return json.loads(EVENTS_FILE.read_text(encoding="utf-8")).get("events", [])
    return []


def _in_range(ev: dict, d: date) -> bool:
    if "date" in ev:
        return date.fromisoformat(ev["date"]) == d
    a = date.fromisoformat(ev["from"])
    b = date.fromisoformat(ev["to"]) if ev.get("to") else date(2100, 1, 1)
    return a <= d <= b


# ---------------------------------------------------------------- simulation
@dataclass
class DaySales:
    d: date
    closed: bool = False
    rain: bool = False
    notes: list = field(default_factory=list)
    ch: dict = field(default_factory=dict)  # channel -> dict(orders, net[5], gross, card)

    def net_total(self, channels=None):
        return sum(sum(v["net"]) for k, v in self.ch.items() if channels is None or k in channels)

    def cat_total(self, idx):
        return sum(v["net"][idx] for v in self.ch.values())

    def gross_total(self, channels=None):
        return sum(v["gross"] for k, v in self.ch.items() if channels is None or k in channels)

    def card_total(self, channels=None):
        return sum(v["card"] for k, v in self.ch.items() if channels is None or k in channels)


class Simulator:
    def __init__(self, events=None):
        self.events = load_events() if events is None else events
        self.days: dict[date, DaySales] = {}
        self.z_base = 4180            # αριθμός Ζ την 30/09/2026
        self.counters: dict[str, int] = {}

    # ---------- helpers
    def evs(self, kind, d):
        return [e for e in self.events if e.get("type") == kind and _in_range(e, d)]

    def price_factor(self, group: str, d: date) -> float:
        f = 1.0
        for e in self.events:
            if e.get("type") == "cost_price_change" and e.get("group") == group:
                if date.fromisoformat(e["from"]) <= d:
                    f *= float(e["factor"])
        return f

    def menu_factor(self, d: date) -> float:
        f = 1.0
        for e in self.events:
            if e.get("type") == "menu_price_change" and date.fromisoformat(e["from"]) <= d:
                f *= float(e["factor"])
        return f

    def next_no(self, key: str, start: int) -> int:
        self.counters[key] = self.counters.get(key, start - 1) + 1
        return self.counters[key]

    # ---------- sales
    def sales_for(self, d: date) -> DaySales:
        if d in self.days:
            return self.days[d]
        rng = random.Random(f"sales-{d.isoformat()}")
        ds = DaySales(d)
        for e in self.evs("closure", d):
            ds.closed = True
            ds.notes.append(e.get("note", "Κλειστό"))
        if ds.closed:
            self.days[d] = ds
            return ds
        forced = self.evs("weather", d)
        ds.rain = forced[0].get("rain", True) if forced else rng.random() < RAIN_P[d.month]
        if ds.rain:
            ds.notes.append("Βροχή")
        base_f = WEEKDAY_F[d.weekday()] * SEASON_F[d.month]
        if d.day <= 5:
            base_f *= 1.05
        elif d.day >= 22:
            base_f *= 0.96
        demand = {c: 1.0 for c in CHANNELS}
        for e in self.evs("demand", d):
            chans = e.get("channels") or CHANNELS
            for c in chans:
                demand[c] *= float(e["factor"])
            if e.get("note") and e["note"] not in ds.notes:
                ds.notes.append(e["note"])
        mf = self.menu_factor(d)
        for c in CHANNELS:
            f = base_f * demand[c]
            if ds.rain:
                f *= {"Σάλα": 0.70, "Take-away": 0.85}.get(c, 1.22)
            orders = max(0, round(BASE_ORDERS[c] * f * rng.uniform(0.88, 1.12)))
            ticket = AVG_TICKET[c] * mf * rng.uniform(0.95, 1.05)
            gross = orders * ticket
            mix = [m * rng.uniform(0.93, 1.07) for m in MIX[c]]
            s = sum(mix)
            mix = [m / s for m in mix]
            # gross = net13*1.13 + net24*1.24  ->  net_total = gross / (1.13*(1-a)+1.24*a)
            a = mix[4]
            net_total = gross / (1.13 * (1 - a) + 1.24 * a)
            net = [ROUND(net_total * m) for m in mix]
            vat13 = ROUND(sum(net[:4]) * 0.13)
            vat24 = ROUND(net[4] * 0.24)
            gross = ROUND(sum(net) + vat13 + vat24)
            card = ROUND(gross * min(0.99, CARD_SHARE[c] * rng.uniform(0.94, 1.06)))
            ds.ch[c] = dict(orders=orders, net=net, vat13=vat13, vat24=vat24, gross=gross, card=card)
        self.days[d] = ds
        return ds

    def trailing_food_sales(self, d: date, days=7) -> float:
        vals = []
        for i in range(1, days + 1):
            x = d - timedelta(days=i)
            if x < EPOCH:
                x = d + timedelta(days=i - 1)   # για τις πρώτες ημέρες: εκτίμηση από τις επόμενες
            ds = self.sales_for(x)
            vals.append(ds.net_total() - ds.cat_total(3) - ds.cat_total(4))
        return sum(vals) / len(vals)

    def trailing(self, d: date, fn, days=7) -> float:
        vals = []
        for i in range(1, days + 1):
            x = d - timedelta(days=i)
            if x < EPOCH:
                x = d + timedelta(days=i - 1)
            vals.append(fn(self.sales_for(x)))
        return sum(vals) / len(vals)

    # ---------- revenue rows
    def revenue_rows(self, d: date) -> list[dict]:
        ds = self.sales_for(d)
        rows = []
        if ds.closed:
            return rows
        z = self.z_base + (d - EPOCH).days + 1
        note = ", ".join(ds.notes)
        for c in CHANNELS:
            v = ds.ch[c]
            if c in ("efood", "Wolt"):
                doc_type = "Αποδείξεις Λιανικής μέσω Πλατφόρμας (ημερήσια σύνοψη)"
                doc_no = f"Ζ-{z:05d} / {'EF' if c == 'efood' else 'WO'}-{d.strftime('%y%m%d')}"
                client = f"{c} (Λιανική)"
                pay = "Online μέσω πλατφόρμας / Μετρητά στον διανομέα"
            else:
                doc_type = "Δελτίο Ζ – Αποδείξεις Λιανικής"
                doc_no = f"Ζ-{z:05d} / τμ. {c}"
                client = "Πελάτες Λιανικής"
                pay = "Μετρητά / Κάρτα (POS)"
            rows.append(self._rev_row(d, doc_type, doc_no, c, client, v, pay, note))
        # B2B / catering
        rng = random.Random(f"b2b-{d.isoformat()}")
        if d.weekday() < 5 and rng.random() < 0.24:
            cust, terms = rng.choice(B2B_CUSTOMERS)
            orders = rng.randint(8, 30)
            net_total = orders * rng.uniform(7.2, 9.4) * self.menu_factor(d)
            net = [ROUND(net_total * m) for m in MIX["B2B / Catering"]]
            v = dict(orders=orders, net=net, vat13=ROUND(sum(net[:4]) * .13), vat24=0.0)
            v["gross"] = ROUND(sum(net) + v["vat13"])
            v["card"] = v["gross"] if terms else 0.0
            no = self.next_no("b2b", 412)
            pay = f"Τραπεζική μεταφορά, πίστωση {terms} ημερών" if terms else "Μετρητά"
            rows.append(self._rev_row(d, "Τιμολόγιο Πώλησης", f"ΤΠΥ-{no:04d}", "B2B / Catering",
                                      cust, v, pay, f"Παραγγελία γραφείου ({orders} μερίδες)"))
        return rows

    def _rev_row(self, d, doc_type, doc_no, channel, client, v, pay, note):
        net = v["net"]
        return {
            "ID": None, "Ημερομηνία": d.isoformat(), "Μήνας": month_key(d), "Ημέρα": GR_DAYS[d.weekday()],
            "Τύπος Παραστατικού": doc_type, "Αρ. Παραστατικού": doc_no, "Κανάλι Πώλησης": channel,
            "Πελάτης / Πλατφόρμα": client, "Αρ. Παραγγελιών": v["orders"],
            "Τυλιχτά & Πίτες (€)": net[0], "Μερίδες & Πιάτα (€)": net[1], "Ορεκτικά & Σαλάτες (€)": net[2],
            "Αναψυκτικά & Νερά (€)": net[3], "Μπύρες & Κρασί (€)": net[4], "Καθαρή Αξία (€)": ROUND(sum(net)),
            "ΦΠΑ 13% (€)": v["vat13"], "ΦΠΑ 24% (€)": v["vat24"], "Συνολικό Ποσό (€)": v["gross"],
            "Είσπραξη Μετρητοίς (€)": ROUND(v["gross"] - v["card"]), "Είσπραξη Κάρτα / Online (€)": v["card"],
            "Τρόπος Είσπραξης": pay, "Παρατηρήσεις": note, "Κύκλος Ενημέρωσης": cycle_label(*cycle_of(d)),
        }

    # ---------- expense rows
    def _exp(self, d, doc_type, doc_no, supplier, cat, sub, desc, net, vat_rate, pay, terms=0,
             other=0.0, note=""):
        net = ROUND(net)
        vat = ROUND(net * vat_rate)
        other = ROUND(other)
        return {
            "ID": None, "Ημερομηνία": d.isoformat(), "Μήνας": month_key(d), "Τύπος Παραστατικού": doc_type,
            "Αρ. Παραστατικού": doc_no, "Προμηθευτής / Εκδότης": supplier, "Κατηγορία": cat,
            "Υποκατηγορία": sub, "Περιγραφή": desc, "Καθαρή Αξία (€)": net,
            "Συντ. ΦΠΑ": vat_rate, "ΦΠΑ (€)": vat, "Λοιποί Φόροι / Τέλη (€)": other,
            "Συνολικό Ποσό (€)": ROUND(net + vat + other), "Τρόπος Πληρωμής": pay,
            "Ημ/νία Λήξης": (d + timedelta(days=terms)).isoformat(), "Παρατηρήσεις": note,
            "Κύκλος Ενημέρωσης": cycle_label(*cycle_of(d)),
        }

    def _items_desc(self, amount, items, d, group):
        pf = self.price_factor(group, d)
        parts = []
        for name, share, price, unit in items:
            p = price * pf
            if unit == "σύνολο":
                parts.append(f"{name} {fmt_gr(amount * share)} €")
            else:
                q = amount * share / p
                parts.append(f"{name} {fmt_gr(q, 1)} {unit} × {fmt_gr(p)} €")
        return "; ".join(parts)

    def expense_rows(self, d: date) -> list[dict]:
        rows = []
        wd = d.weekday()
        rng = random.Random(f"exp-{d.isoformat()}")
        ld = last_day_of_month(d)
        iso_week = d.isocalendar()[1]
        terms_pay = lambda t: "Μετρητά" if t == 0 else ("Τραπεζική μεταφορά" if t >= 15 else "Πίστωση – εβδομαδιαία εξόφληση")

        # --- πρώτες ύλες φαγητού
        food_avg = self.trailing_food_sales(d)
        for key, name, sub, days, ratio, items, prefix, start_no, terms in FOOD_SUPPLIERS:
            if wd not in days:
                continue
            nxt = [x for x in days if x > wd]
            cover = (nxt[0] - wd) if nxt else (7 - wd + days[0])
            amount = food_avg * cover * ratio * self.price_factor(sub, d) * rng.uniform(0.9, 1.1)
            no = self.next_no(key, start_no)
            doc_type = "Τιμολόγιο Αγοράς – Δελτίο Αποστολής" if prefix.startswith("ΤΔΑ") else "Τιμολόγιο Αγοράς"
            rows.append(self._exp(d, doc_type, f"{prefix}{no}", name, C_FOOD, sub,
                                  self._items_desc(amount, items, d, sub), amount, 0.13,
                                  terms_pay(terms), terms))

        # --- ποτά
        if wd == 3:
            soft = self.trailing(d, lambda s: s.cat_total(3)) * 7 * 0.36 * self.price_factor("Αναψυκτικά & Νερά", d)
            soft *= rng.uniform(0.9, 1.1)
            no = self.next_no("soft", 3304)
            rows.append(self._exp(d, "Τιμολόγιο Αγοράς – Δελτίο Αποστολής", f"ΤΔΑ-Β {no}",
                                  "Διανομές Αναψυκτικών Ν. Σμύρνης Α.Ε.", C_BEV, "Αναψυκτικά & Νερά",
                                  self._items_desc(soft, [("Αναψυκτικά κουτί 330ml (κιβ. 24)", .62, 13.40, "κιβ."),
                                                          ("Νερό 500ml (κιβ. 24)", .38, 3.60, "κιβ.")], d, "Αναψυκτικά & Νερά"),
                                  soft, 0.24, terms_pay(30), 30))
            if iso_week % 2 == 0:
                alc = self.trailing(d, lambda s: s.cat_total(4)) * 14 * 0.38 * self.price_factor("Μπύρες & Κρασί", d)
                alc *= rng.uniform(0.9, 1.1)
                no = self.next_no("beer", 1188)
                rows.append(self._exp(d, "Τιμολόγιο Αγοράς", f"ΤΙΜ-{no}", "Ζυθοδιανομή Αττικής Ε.Π.Ε.", C_BEV,
                                      "Μπύρες & Κρασί",
                                      self._items_desc(alc, [("Μπύρα φιάλη 330ml (κιβ. 24)", .75, 21.50, "κιβ."),
                                                             ("Κρασί χύμα λευκό/κόκκινο", .25, 3.20, "lt")], d, "Μπύρες & Κρασί"),
                                      alc, 0.24, terms_pay(30), 30))

        # --- συσκευασίες
        if wd == 1:
            pk = self.trailing(d, lambda s: s.net_total(["Take-away", "Delivery Ιδιόκτητο", "efood", "Wolt"])) * 7 * 0.048
            pk *= self.price_factor("Συσκευασίες", d) * rng.uniform(0.9, 1.1)
            no = self.next_no("pack", 870)
            rows.append(self._exp(d, "Τιμολόγιο Αγοράς", f"ΤΙΜ Α-{no}", "Συσκευασίες Delivery Pack Ε.Π.Ε.", C_PACK,
                                  "Συσκευασίες Delivery & Take-away",
                                  self._items_desc(pk, [("Χάρτινα σακουλάκια/φάκελοι πίτας", .35, 0.035, "τμχ"),
                                                        ("Δοχεία αλουμινίου/χάρτινα για μερίδες", .40, 0.16, "τμχ"),
                                                        ("Σακούλες μεταφοράς & λαδόχαρτο", .25, 0.06, "τμχ")], d, "Συσκευασίες"),
                                  pk, 0.24, terms_pay(30), 30))

        # --- καθαριστικά (κάθε 2 εβδομάδες)
        if wd == 0 and iso_week % 2 == 1:
            amt = rng.uniform(85, 135)
            no = self.next_no("clean", 4410)
            rows.append(self._exp(d, "Τιμολόγιο Αγοράς", f"ΤΙΜ-{no}", "Χημικά Καθαρισμού Λευκός Ο.Ε.", C_OPEX,
                                  "Καθαριστικά & Αναλώσιμα",
                                  "Απορρυπαντικά κουζίνας, απολυμαντικά, γάντια νιτριλίου, χαρτί κουζίνας, χαρτοπετσέτες",
                                  amt, 0.24, "Μετρητά"))

        # --- κάρβουνα (Σάββατο)
        if wd == 5:
            amt = self.trailing_food_sales(d) * 7 * 0.011 * self.price_factor("Κάρβουνα", d) * rng.uniform(.9, 1.1)
            no = self.next_no("coal", 2630)
            rows.append(self._exp(d, "Τιμολόγιο Αγοράς", f"ΤΙΜ-{no}", "Ξυλάνθρακες Βορείου Ελλάδος Ο.Ε.", C_ENERGY,
                                  "Κάρβουνα", self._items_desc(amt, [("Κάρβουνο ψησίματος (σάκος 15kg)", 1, 11.50, "σάκ.")], d, "Κάρβουνα"),
                                  amt, 0.24, terms_pay(15), 15))

        # --- καύσιμα μηχανακιών (Τρίτη & Σάββατο)
        if wd in (1, 5):
            orders = sum(self.sales_for(d - timedelta(days=i)).ch.get("Delivery Ιδιόκτητο", {"orders": 0})["orders"]
                         for i in range(1, 4) if d - timedelta(days=i) >= EPOCH) or 50
            amt = orders * 0.42 * rng.uniform(0.9, 1.1)
            no = self.next_no("fuel", 55120)
            rows.append(self._exp(d, "Απόδειξη Λιανικής (Καύσιμα)", f"ΑΛΠ {no}", "Πρατήριο Καυσίμων Υμηττού",
                                  C_DELIV, "Καύσιμα Μηχανακιών",
                                  f"Αμόλυβδη 95 για 2 μηχανάκια διανομής ({fmt_gr(amt * 1.24 / 1.85, 1)} lt)",
                                  amt, 0.24, "Κάρτα"))

        # --- μηνιαία πάγια
        if d.day == 1:
            rows.append(self._exp(d, "Απόδειξη Είσπραξης Μισθώματος", f"ΜΙΣ-{d.strftime('%m/%Y')}",
                                  "Εκμισθωτής Ακινήτου (Γ.Δ.)", C_RENT, "Μίσθωμα Καταστήματος",
                                  f"Μίσθωμα {GR_MONTHS[d.month - 1]} {d.year} καταστήματος Λ. Υμηττού (χαρτόσημο 3,6%)",
                                  2800.0, 0.0, "Τραπεζική μεταφορά", 5, other=2800 * 0.036))
            rows.append(self._exp(d, "Απόδειξη Ασφαλίστρων", f"ΑΣΦ-{d.strftime('%y%m')}-118",
                                  "Ασφαλιστική Αττικής Α.Ε.Γ.Α.", C_ADMIN, "Ασφάλιστρα",
                                  "Μηνιαία δόση ασφάλισης καταστήματος & αστικής ευθύνης (φόρος ασφαλίστρων 15%)",
                                  83.48, 0.0, "Πάγια εντολή", other=12.52))
        if d.day == 5:
            no = self.next_no("possw", 301)
            rows.append(self._exp(d, "Τιμολόγιο Παροχής Υπηρεσιών", f"ΤΠΥ-{no}", "PosCloud Hellas Ι.Κ.Ε.", C_OPEX,
                                  "Λογισμικό & Συνδρομές", "Συνδρομή λογισμικού POS & σύνδεση με myDATA / πάροχο",
                                  35.0, 0.24, "Πάγια εντολή"))
        if d.day == 10:
            amt = rng.uniform(150, 195) * self.price_factor("Υγραέριο", d)
            no = self.next_no("lpg", 9902)
            rows.append(self._exp(d, "Τιμολόγιο Αγοράς", f"ΤΙΜ-{no}", "Υγραέριο Αττικής Διανομή Α.Ε.", C_ENERGY,
                                  "Υγραέριο", f"Υγραέριο για φριτέζες (2 φιάλες 25kg) – {fmt_gr(amt / 1.62, 1)} kg",
                                  amt, 0.24, "Μετρητά"))
        if d.day == 14:
            prev = d.replace(day=1) - timedelta(days=1)
            kwh = rng.uniform(4300, 4900) * (1.06 if prev.month in (12, 1, 2, 7, 8) else 1.0)
            amt = kwh * 0.262 * self.price_factor("Ηλεκτρικό Ρεύμα", d)
            rows.append(self._exp(d, "Λογαριασμός Ηλεκτρικού Ρεύματος", f"ΔΕΗ-{d.strftime('%y%m')}-77310",
                                  "ΔΕΗ Α.Ε.", C_ENERGY, "Ηλεκτρικό Ρεύμα",
                                  f"Κατανάλωση {GR_MONTHS[prev.month - 1]} {prev.year}: {fmt_gr(kwh, 0)} kWh (επαγγελματικό τιμολόγιο). Λοιπά: δημοτικά τέλη & ΤΑΠ",
                                  amt, 0.06, "Πάγια εντολή", 20, other=rng.uniform(88, 102)))
        if d.day == 18 and d.month in (3, 7, 11):
            amt = rng.uniform(195, 240)
            rows.append(self._exp(d, "Λογαριασμός Ύδρευσης", f"ΕΥΔΑΠ-{d.strftime('%y%m')}-4410",
                                  "ΕΥΔΑΠ Α.Ε.", C_OPEX, "Νερό", "Κατανάλωση νερού τετραμήνου & αποχέτευση",
                                  amt, 0.13, "Πάγια εντολή", 20))
        if d.day == 20:
            rows.append(self._exp(d, "Λογαριασμός Τηλεπικοινωνιών", f"CT-{d.strftime('%y%m')}-55021",
                                  "Cosmote Α.Ε.", C_OPEX, "Τηλεπικοινωνίες",
                                  "Σταθερό & internet καταστήματος, 1 κινητό παραγγελιών", 58.0, 0.24, "Πάγια εντολή"))
        if d.day == 25:
            no = self.next_no("pest", 760)
            rows.append(self._exp(d, "Τιμολόγιο Παροχής Υπηρεσιών", f"ΤΠΥ-{no}", "Απολυμάνσεις Ασπίδα Ο.Ε.", C_OPEX,
                                  "Απεντόμωση & Υγιεινή", "Μηνιαία απεντόμωση – μυοκτονία & πιστοποιητικό HACCP",
                                  45.0, 0.24, "Μετρητά"))

        # --- προμήθειες πλατφορμών: στο τέλος κάθε εβδομάδας και στο τέλος του μήνα
        if wd == 6 or d == ld:
            p_start = max(d - timedelta(days=wd), d.replace(day=1))
            for plat, rate in PLATFORM_COMMISSION.items():
                gross = sum(self.sales_for(p_start + timedelta(days=i)).ch.get(plat, {"gross": 0})["gross"]
                            for i in range((d - p_start).days + 1))
                orders = sum(self.sales_for(p_start + timedelta(days=i)).ch.get(plat, {"orders": 0})["orders"]
                             for i in range((d - p_start).days + 1))
                if gross <= 0:
                    continue
                no = self.next_no(plat, 88120 if plat == "efood" else 23041)
                issuer = "Delivery Hero Hellas (efood)" if plat == "efood" else "Wolt Hellas Μ.Ε.Π.Ε."
                rows.append(self._exp(d, "Τιμολόγιο Παροχής Υπηρεσιών (Προμήθεια)",
                                      f"{'EFH' if plat == 'efood' else 'WLT'}-{no}", issuer, C_PLAT, plat,
                                      f"Προμήθεια {int(rate * 100)}% επί παραγγελιών {d_gr(p_start)}–{d_gr(d)}: "
                                      f"{orders} παραγγελίες, αξία {fmt_gr(gross)} €",
                                      gross * rate, 0.24, "Συμψηφισμός με εκκαθάριση πλατφόρμας"))

        # --- τέλος μήνα: μισθοδοσία, ΕΦΚΑ, λογιστής, POS
        if d == ld:
            prng = random.Random(f"payroll-{month_key(d)}")
            total_gross = 0.0
            for initials, role, salary in EMPLOYEES:
                extra = salary * prng.uniform(0.04, 0.11)
                g = salary + extra
                total_gross += g
                rows.append(self._exp(d, "Μισθοδοτική Κατάσταση", f"ΜΙΣΘ-{d.strftime('%m/%Y')}",
                                      f"Εργαζόμενος {initials}", C_LAB, "Μικτές Αποδοχές",
                                      f"Μισθοδοσία {GR_MONTHS[d.month - 1]}: {role} – βασικός {fmt_gr(salary)} €, "
                                      f"Κυριακές/υπερωρίες {fmt_gr(extra)} €", g, 0.0, "Τραπεζική μεταφορά"))
            rows.append(self._exp(d, "Αναλυτική Περιοδική Δήλωση (ΑΠΔ)", f"ΑΠΔ-{d.strftime('%m/%Y')}",
                                  "e-ΕΦΚΑ", C_LAB, "Εργοδοτικές Εισφορές",
                                  f"Εργοδοτικές εισφορές {fmt_gr(EMPLOYER_CONTRIB * 100)}% επί μικτών αποδοχών {fmt_gr(total_gross)} €",
                                  total_gross * EMPLOYER_CONTRIB, 0.0, "Τραπεζική μεταφορά", 30))
            rows.append(self._exp(d, "Τιμολόγιο Παροχής Υπηρεσιών", f"ΛΓ-{d.strftime('%y%m')}",
                                  "Λογιστικό Γραφείο – Τήρηση βιβλίων", C_ADMIN, "Λογιστικές Υπηρεσίες",
                                  f"Τήρηση βιβλίων, ΦΠΑ, μισθοδοσία {GR_MONTHS[d.month - 1]} {d.year}",
                                  380.0, 0.24, "Τραπεζική μεταφορά", 10))
            card = sum(self.sales_for(d.replace(day=i)).card_total(["Σάλα", "Take-away", "Delivery Ιδιόκτητο"])
                       for i in range(1, d.day + 1))
            rows.append(self._exp(d, "Εκκαθάριση Προμηθειών POS", f"POS-{d.strftime('%y%m')}",
                                  "Τράπεζα – Υπηρεσίες Αποδοχής Καρτών", C_ADMIN, "Τραπεζικές Προμήθειες POS",
                                  f"Προμήθεια 0,90% επί συναλλαγών με κάρτα {fmt_gr(card)} €", card * 0.009, 0.0,
                                  "Χρέωση λογαριασμού"))

        # --- επιδόματα εορτών
        bonus = None
        if d == date(d.year, 12, 21):
            bonus = ("Δώρο Χριστουγέννων", 1.0 * 1.04166)
        if d == orthodox_easter(d.year) - timedelta(days=4):
            bonus = ("Δώρο Πάσχα", 0.5 * 1.04166)
        if d == date(d.year, 7, 15):
            bonus = ("Επίδομα Αδείας", 0.5)
        if bonus:
            tot = 0.0
            for initials, role, salary in EMPLOYEES:
                amt = salary * bonus[1]
                tot += amt
                rows.append(self._exp(d, "Μισθοδοτική Κατάσταση", f"{bonus[0][:4].upper()}-{d.year}",
                                      f"Εργαζόμενος {initials}", C_LAB, "Δώρα & Επιδόματα",
                                      f"{bonus[0]} {d.year}: {role}", amt, 0.0, "Τραπεζική μεταφορά"))
            rows.append(self._exp(d, "Αναλυτική Περιοδική Δήλωση (ΑΠΔ)", f"ΑΠΔ-{bonus[0][:4].upper()}-{d.year}",
                                  "e-ΕΦΚΑ", C_LAB, "Εργοδοτικές Εισφορές",
                                  f"Εργοδοτικές εισφορές επί {bonus[0]} ({fmt_gr(tot)} €)", tot * EMPLOYER_CONTRIB,
                                  0.0, "Τραπεζική μεταφορά", 30))

        # --- έκτακτα έξοδα από events.json
        for e in self.evs("expense", d):
            rows.append(self._exp(d, e.get("doc_type", "Τιμολόγιο Αγοράς"), e["doc_no"], e["supplier"],
                                  e["category"], e.get("subcategory", ""), e["description"], float(e["net"]),
                                  float(e.get("vat_rate", 0.24)), e.get("payment", "Τραπεζική μεταφορά"),
                                  int(e.get("terms_days", 0)), float(e.get("other_tax", 0)), e.get("note", "")))
        return rows

    # ---------- main entry
    def generate(self, start: date, end: date) -> tuple[list[dict], list[dict]]:
        rev, exp = [], []
        d = EPOCH
        while d <= end:
            r = self.revenue_rows(d)
            x = self.expense_rows(d)      # πάντα, για συνεπή αρίθμηση
            if d >= start:
                rev += r
                exp += x
            d += timedelta(days=1)
        return rev, exp
