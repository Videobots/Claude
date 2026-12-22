---
name: eikona
description: Συντηρεί το live interactive dashboard "eikona" του «Νηστικό Αρκούδι» (Claude artifact τύπου Dashboard), που δείχνει performance και analysis από 1/10/2026 έως την τελευταία ενημέρωση, μήνα-μήνα και συγκεντρωτικά. Τρέχει μετά το analysis, ή όταν ζητηθεί αλλαγή στο dashboard.
---

# eikona: το dashboard

- Artifact: slug `2791cca2-b699-4e66-9853-9bbdb24d53d6` · https://claude.ai/artifact/5tQE1MNK83QLvqDAR64KKs
- Τύπος: Dashboard. Το περιεχόμενο ζει στη βάση του artifact (documents), όχι σε αρχεία. Εργαλεία: `db_get`, `db_list`, `db_write` (το `ifVersion` χρειάζεται σε κάθε document που υπάρχει ήδη, και κάθε κλήση μένει κάτω από 64 KB). Οδηγίες του τύπου: `read_file` του `SKILL.md` στο artifact.

## Πώς ενημερώνεται

Το dashboard **διαβάζει live** τις πηγές κάθε φορά που ανοίγει, με την πρόσβαση του αναγνώστη:

| Dataset | Connector · εργαλείο | Τι διαβάζει |
|---|---|---|
| `perf` | Google Sheets · `get_values` | `Performance!A1:BE` |
| `revenue` | Google Sheets · `get_values` | `Revenue!A1:W` |
| `expenses` | Google Sheets · `get_values` | `Expenses!A1:R` |
| `analysis` | Google Drive · `read_file_content` | Doc Analysis (`includeComments: true`) |

Γι' αυτό, μετά από κάθε εβδομαδιαία ενημέρωση το dashboard δείχνει αυτόματα τον νέο κύκλο, τον νέο μήνα και τη νέα ανάλυση, **χωρίς** εγγραφή. Η εβδομαδιαία εργασία είναι έλεγχος.

## Εβδομαδιαίος έλεγχος

1. `db_whoami` για το id. Μετά `db_get` των `data/users/<id>/check` και `data/users/<id>/runs`.
   - Αν δεν υπάρχουν, κανείς δεν έχει ανοίξει τη σελίδα από την τελευταία αλλαγή. Αυτό δεν είναι σφάλμα.
   - `failed` ή εγγραφές στο `runs`: διάβασε τι έσπασε (`where` = το `data-draw` ή `id`) και διόρθωσέ το στο αντίστοιχο αρχείο.
2. Έλεγξε ότι οι δομές που διαβάζει ο κώδικας δεν άλλαξαν:
   - Οι στήλες του Performance έχουν την ίδια σειρά με τον πίνακα `keys` του loader `perf` (`dashboard/na-data.js`).
   - Revenue: B ημερομηνία, C μήνας, D ημέρα, G κανάλι, I παραγγελίες, O καθαρή αξία, R σύνολο, V παρατηρήσεις.
   - Expenses: C μήνας, F προμηθευτής, G κατηγορία, H υποκατηγορία, J καθαρή αξία.
   - Το Doc έχει `# Μήνας Έτος` και `## Ενότητα`, και ο loader `analysis` τα αναγνωρίζει από το markdown του `read_file_content`.
3. Αν άλλαξε δομή (π.χ. νέα στήλη στο Performance), διόρθωσε τον loader ή τα σχέδια.
4. Ξαναφτιάξε το αυτόνομο HTML με τα νέα δεδομένα: `python3 dashboard/build_html.py`. Γράφει το `dashboard/eikona.html`, ένα αρχείο που ανοίγει σε οποιονδήποτε browser χωρίς σύνδεση και περιέχει στιγμιότυπο των CSV, του Performance και της ανάλυσης. Μπαίνει στο ίδιο commit.

## Αλλαγή σε αρχείο της σελίδας

Τα αρχεία της σελίδας είναι documents `files/<όνομα>` με `{text}`: `index.html`, `na-data.js` (loaders και calc `totals`), `na-kpi.js` (κοινά, KPI, gauges, επιλογή μήνα), `na-charts.js` (μηνιαίο, ημερήσιο, ημέρες εβδομάδας, κανάλια), `na-more.js` (κόστη και drilldown, προσομοιωτής, ανάλυση, πίνακας). Αντίγραφα υπάρχουν στο `dashboard/` του repo. Κάθε αλλαγή εδώ περνά και στο αυτόνομο HTML με `python3 dashboard/build_html.py`, που χρησιμοποιεί τα ίδια αρχεία.

1. Διάβασε **πρώτα** τα `artifact-type/reference/one-writer.md` και `design-defaults.md` του artifact. Η σελίδα έχει `<meta name="dash-one-writer">`: τα δεδομένα μπαίνουν στη σελίδα μόνο μέσα σε `dash.draw(...)`.
2. Άλλαξε το αρχείο στο `dashboard/` και κάνε `db_get` του `files/<όνομα>` για να πάρεις το version.
3. `db_write` με `{"op":"set","path":"files/<όνομα>","ifVersion":<v>,"data":{"text":"..."}}`. Κάθε αρχείο σε δική του κλήση, κάτω από 64 KB.
4. Περίμενε λίγα δευτερόλεπτα και διάβασε `check` και `runs` (βήμα 1 του ελέγχου).
5. Κάθε script έχει δικό του scope. Τα κοινά περνούν μέσω `window.NA` (κατάσταση) και `window.NAU` (helpers).

## Τι δείχνει

Συμπέρασμα της τελευταίας ενημέρωσης · κουμπιά μηνών και «Σύνολο από 1/10» · 8 κάρτες KPI με μεταβολή · 6 dials υγείας σε σχέση με την αγορά (food, labor, prime cost, πλατφόρμες, EBITDA, περιθώριο ασφαλείας) · μηνιαίο γράφημα πωλήσεων/εξόδων/EBITDA · ημερήσιες πωλήσεις με βροχή και γεγονότα στο hover · ημέρες εβδομάδας · μείγμα καναλιών · πού πηγαίνει κάθε ευρώ με drilldown σε υποκατηγορίες και προμηθευτές · προσομοιωτής «τι θα γινόταν αν» · καρτέλες ανάλυσης από το Doc · πίνακας όλων των δεικτών · ορισμοί.
