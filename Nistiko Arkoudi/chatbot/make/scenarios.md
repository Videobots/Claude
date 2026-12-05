# Δομή των scenarios στο Make

Πέντε κομμάτια: μία εφάπαξ προετοιμασία στο Google Drive, ένα scenario εισόδου που καλεί το Retell, τρία scenarios-εργαλεία για τον Agent, και ένα προαιρετικό καθαρισμού.

> Τα ονόματα των modules αντιστοιχούν στις εφαρμογές Google Sheets, Google Drive, Webhooks, Tools, Text parser και Make AI Agents του Make. Ανάλογα με την έκδοση του Make, κάποιο όνομα μπορεί να διαφέρει λίγο (π.χ. «Get Range Values» ή «Get Values»). Η λογική μένει ίδια.

```
Retell ──POST──▶ [1] NA Chatbot · Ask
                    Webhook → έλεγχος κλειδιού → Run an agent ──▶ Webhook response
                                                     │
                     ┌───────────────────────────────┼───────────────────────────────┐
                     ▼                               ▼                               ▼
          [2] NA Tool · query_sheet       [3] NA Tool · get_kpis          [4] NA Tool · get_analysis
          spreadsheet «Queries»            Financials › Performance        Doc «Analysis»
          (προσωρινή καρτέλα + QUERY)      (μόνο ανάγνωση)                 (μόνο ανάγνωση)
```

---

## 0. Εφάπαξ προετοιμασία: spreadsheet «Nistiko Arkoudi Queries»

> **Έγινε στις 05/12/2026.** Spreadsheet [Nistiko Arkoudi Queries](https://docs.google.com/spreadsheets/d/1zoZ3IE6zrAqVYWrxnOmmFOUaKvbM_Ld6J4BCMIjRcnQ/edit) (id `1zoZ3IE6zrAqVYWrxnOmmFOUaKvbM_Ld6J4BCMIjRcnQ`) στον φάκελο «Nistiko Arkoudi», με τα βήματα 1–7. Το «Allow access» δεν χρειάστηκε, γιατί τα δύο αρχεία έχουν τον ίδιο ιδιοκτήτη. Επαληθεύτηκαν τα παραδείγματα 3, 4, 5, 6, 7, 9 και 16 του prompt. Τα βήματα μένουν εδώ για αναφορά, αν χρειαστεί να ξαναστηθεί.

Το κύριο βιβλίο **Nistiko Arkoudi Financials** δεν δέχεται ποτέ εγγραφές από το chatbot. Τα ερωτήματα τρέχουν σε ξεχωριστό spreadsheet που καθρεφτίζει τα δεδομένα.

1. Δημιούργησε στον φάκελο Drive «Nistiko Arkoudi» νέο Google Sheet με όνομα **Nistiko Arkoudi Queries**.
2. Ρυθμίσεις › Τοπικές ρυθμίσεις (Locale): **United States**, ώστε οι τύποι να χρησιμοποιούν `,` και οι αριθμοί τελεία. Τα ερωτήματα και τα παραδείγματα του prompt είναι γραμμένα έτσι.
3. Καρτέλα **Revenue**, κελί A1:
   `=IMPORTRANGE("13DGYjgoCVceoNSZQ8uDRIrb6q7z18gRjbI-XoO48t-0","Revenue!A:W")`
   Πάτησε **Allow access** την πρώτη φορά.
4. Καρτέλα **Expenses**, κελί A1:
   `=IMPORTRANGE("13DGYjgoCVceoNSZQ8uDRIrb6q7z18gRjbI-XoO48t-0","Expenses!A:R")`
5. Καρτέλα **Daily**, κελί A1:
   ```
   =QUERY(Revenue!A:W, "select B, C, D, sum(O), sum(R), sum(I) where A is not null group by B, C, D order by B label B 'Ημερομηνία', C 'Μήνας', D 'Ημέρα', sum(O) 'Καθαρές Πωλήσεις (€)', sum(R) 'Πωλήσεις με ΦΠΑ (€)', sum(I) 'Παραγγελίες'", 1)
   ```
6. Μορφή ημερομηνίας `yyyy-mm-dd` (Format › Number › Custom date) στις στήλες B των Revenue και Expenses, P του Expenses και A του Daily.
7. Γρήγορος έλεγχος: σε μια κενή καρτέλα γράψε `=QUERY(Daily!A:F, "select avg(D) where C = 'Σάββατο' and B = '2026-10'", 1)`. Πρέπει να δώσει **1964.44**.

Οι καρτέλες ενημερώνονται μόνες τους όταν ο Agent της Δευτέρας γράφει νέα παραστατικά. Το Performance και το Analysis διαβάζονται απευθείας από τα πρωτότυπα, χωρίς εγγραφή.

---

## 1. Scenario «NA Chatbot · Ask» (είσοδος από το Retell)

Scheduling: **Immediately** (on demand, με το webhook).

| # | Module | Ρύθμιση |
|---|---|---|
| 1 | **Webhooks › Custom webhook** | Όνομα `na-chatbot-ask`. Δομή δεδομένων: `question` (text), `conversation_id` (text, προαιρετικό). Ενεργοποίησε το **Get request headers**. Αν το Retell στέλνει `{name, args, call}`, τα πεδία βρίσκονται στο `args.question` και η ταυτότητα της συζήτησης στο `call.call_id`. |
| 2 | **Router** | Route A, φίλτρο: header `x-api-key` = μυστικό κλειδί (αποθηκευμένο σε Make data store ή custom variable). Route B (fallback): **Webhook response** με status `401` και body `{"answer":"Μη εξουσιοδοτημένο αίτημα."}`. |
| 3 | **Make AI Agents › Run an agent** (Route A) | Agent: «Λογιστής Νηστικού Αρκουδιού» (ρυθμίσεις παρακάτω). Message / Input: `{{question}}`. Thread ID: `{{conversation_id}}`, ώστε ο Agent να θυμάται τις προηγούμενες ερωτήσεις της ίδιας συζήτησης. |
| 4 | **Webhook response** | Status `200`. Header `Content-Type: application/json`. Body: `{"answer": "{{agent response text}}"}`. Το κείμενο του Agent περνά από `replace` για τα `"` και τις αλλαγές γραμμής, ή χτίζεται το JSON με **JSON › Create JSON**. |
| E | **Error handler** στο module 3 | **Webhook response** `200` με `{"answer":"Συγγνώμη, δεν μπόρεσα να βρω την απάντηση αυτή τη στιγμή. Δοκίμασε ξανά σε λίγο."}`, και μετά **Ignore**. |

**Ρυθμίσεις του Agent** (Make › AI Agents › Create agent):
- Όνομα: `Λογιστής Νηστικού Αρκουδιού`.
- Μοντέλο: μέσω της σύνδεσής σου με Anthropic, ένα μοντέλο Claude (π.χ. Claude Sonnet 5.5 για ταχύτητα ή Claude Opus 5.5 για μέγιστη ακρίβεια). Η επιλογή είναι δική σου, αφού δοκιμάσεις τις ερωτήσεις του ελέγχου πιο κάτω.
- System prompt: το κείμενο του [`agent_prompt.md`](agent_prompt.md).
- Tools: τα scenarios 2, 3 και 4, με τις περιγραφές του [`tools.md`](tools.md).
- Όριο βημάτων ή επαναλήψεων: περίπου 6. Χρονικό όριο απάντησης: όσο επιτρέπει η function του Retell, με περιθώριο.

Δύο χρονικά όρια πρέπει να ταιριάζουν: το timeout της function στο Retell και το όριο του Make για απάντηση σε webhook, που είναι λίγα λεπτά. Οι περισσότερες ερωτήσεις θέλουν 1–2 κλήσεις εργαλείων.

---

## 2. Scenario-εργαλείο «NA Tool · query_sheet»

Scenario inputs: `sheet` (text), `query` (text). Scenario outputs: `status`, `result`, `message`.

| # | Module | Ρύθμιση |
|---|---|---|
| 1 | **Tools › Set multiple variables** | `q` = `{{trim(query)}}`. `lastcol` = `{{switch(sheet; "Revenue"; "W"; "Expenses"; "R"; "Daily"; "F"; "")}}`. `tab` = `q_{{formatDate(now; "YYYYMMDDHHmmss")}}_{{substring(uuid; 0; 6)}}`. |
| 2 | **Router** · έλεγχος | Route «invalid», φίλτρο (OR): `lastcol` κενό · `indexOf(lower(q); "select")` ≠ 0 · το `q` περιέχει `"` · μήκος `q` > 1500. Εκεί καταλήγει σε **Scenario outputs** με `status=ERROR` και `message="Μη έγκυρο ερώτημα: μόνο select, χωρίς διπλά εισαγωγικά, sheet Revenue/Expenses/Daily."`. Αλλιώς συνεχίζει στο 3. |
| 3 | **Google Sheets › Add a sheet** | Spreadsheet: Nistiko Arkoudi Queries. Τίτλος: `{{tab}}`. |
| 4 | **Google Sheets › Update a cell** | Sheet `{{tab}}`, κελί `A1`, value input `USER_ENTERED`. Τιμή: `=QUERY({{sheet}}!A:{{lastcol}}, "{{q}}", 1)` |
| 5 | **Tools › Sleep** | 1 δευτερόλεπτο (προαιρετικό, για μεγάλα ερωτήματα). |
| 6 | **Google Sheets › Get range values** | Range `{{tab}}!A1:Z51`. Value render: **Formatted value**, ώστε οι ημερομηνίες να έρχονται όπως τις ορίζει το `format` του ερωτήματος. |
| 7 | **Tools › Text aggregator** (πηγή: 6) | Κείμενο ανά γραμμή: `{{join(values; " | ")}}`. Διαχωριστικό γραμμών: νέα γραμμή. Αποτέλεσμα: `table`. |
| 8 | **Tools › Set variable** `status` | με `v` = η πρώτη τιμή της πρώτης γραμμής: `{{if(indexOf(v; "#N/A") = 0; "EMPTY"; if(indexOf(v; "#") = 0; "ERROR"; "OK"))}}`. Όταν δεν βρει γραμμές, το QUERY επιστρέφει `#N/A` («empty output»). Τα `#VALUE!`, `#REF!` και `#ERROR!` είναι σφάλματα. |
| 9 | **Google Sheets › Delete a sheet** | Sheet `{{tab}}`. Πρόσθεσε το ίδιο και σε error handler του 4–7, ώστε να μη μένουν προσωρινές καρτέλες. |
| 10 | **Scenario outputs** | `status` = `{{status}}`. `result` = `{{if(status = "OK"; table; "")}}`. `message` = όταν το status είναι `ERROR`: `"Το ερώτημα απέτυχε. Έλεγξε: γράμματα στηλών του φύλλου {{sheet}}, μονά εισαγωγικά σε κείμενο, date 'YYYY-MM-DD' σε ημερομηνίες, σειρά select→where→group by→pivot→order by→limit→label→format."`, όταν είναι `EMPTY`: `"Καμία γραμμή δεν ταιριάζει στα κριτήρια."`. |

Η προσωρινή καρτέλα ανά ερώτημα επιτρέπει ταυτόχρονες ερωτήσεις χωρίς να γράφει η μία πάνω στην άλλη. Το chatbot γράφει μόνο εδώ, και μόνο προσωρινά.

---

## 3. Scenario-εργαλείο «NA Tool · get_kpis»

Scenario inputs: `month` (text, προαιρετικό). Scenario outputs: `status`, `kpis`, `available_months`.

| # | Module | Ρύθμιση |
|---|---|---|
| 1 | **Google Sheets › Search rows** | Spreadsheet: **Nistiko Arkoudi Financials** (μόνο ανάγνωση). Sheet: `Performance`. Table contains headers: **Yes**. Χωρίς φίλτρο. Value render: **Unformatted value**, ώστε οι αριθμοί να έρχονται ως αριθμοί και τα ποσοστά ως δεκαδικά. Limit 60. |
| 2 | **Router** | Δύο routes, που εκτελούνται με τη σειρά. |
| 2a | Route 1 · **Tools › Text aggregator** → **Tools › Set variable** | Συγκεντρώνει τη στήλη `Μήνας` όλων των γραμμών με διαχωριστικό `, ` και την κρατά στη μεταβλητή `months`. |
| 2b | Route 2 · **Filter** | `month` κενό **ή** `Μήνας` = `{{month}}`. |
| 2c | Route 2 · **JSON › Create JSON** ανά γραμμή → **Tools › Text aggregator** | Μετατρέπει κάθε γραμμή σε JSON, με κλειδιά τις επικεφαλίδες, και τις ενώνει μέσα σε `[` `]` με διαχωριστικό `,`. Αποτέλεσμα: `kpis`. |
| 2d | Route 2 · **Tools › Get variable** `months` → **Scenario outputs** | `status` = `{{if(length(kpis) > 2; "OK"; "NOT_FOUND")}}`. `kpis` = `{{kpis}}`. `available_months` = `{{months}}`. |

Αν σε έναν μήνα σε εξέλιξη κάποια κελιά επιστρέφουν κενά, αυτό είναι αναμενόμενο (π.χ. μεταβολή χωρίς προηγούμενο μήνα).

---

## 4. Scenario-εργαλείο «NA Tool · get_analysis»

Scenario inputs: `month_title` (text). Scenario outputs: `status`, `analysis`, `available_months`.

| # | Module | Ρύθμιση |
|---|---|---|
| 1 | **Google Drive › Download a file** | File ID: `1oJ0bMAgQO7E2J5UKFBVyVidXWY6nnn4_eiNx_Q_El-k`. Μετατροπή Google Docs σε **Plain text (.txt)**. |
| 2 | **Tools › Set variable** `doc` | `{{toString(data)}}` |
| 3 | **Text parser › Match pattern** | Text: `{{doc}}`. Flags: **Singleline** και **Multiline**, χωρίς Global. Pattern: `^\s*{{month_title}}\s*$(.*?)(?=^\s*(?:Ιανουάριος|Φεβρουάριος|Μάρτιος|Απρίλιος|Μάιος|Ιούνιος|Ιούλιος|Αύγουστος|Σεπτέμβριος|Οκτώβριος|Νοέμβριος|Δεκέμβριος) \d{4}\s*$|(?![\s\S]))`. Το `$1` είναι το κείμενο του μήνα. |
| 4 | **Text parser › Match pattern** (Global, Multiline) → **Text aggregator** | Pattern: `^\s*((?:Ιανουάριος|Φεβρουάριος|Μάρτιος|Απρίλιος|Μάιος|Ιούνιος|Ιούλιος|Αύγουστος|Σεπτέμβριος|Οκτώβριος|Νοέμβριος|Δεκέμβριος) \d{4})\s*$`. Ενώνει τα `$1` με `, `. Αποτέλεσμα: `months`. |
| 5 | **Scenario outputs** | `status` = `OK` αν βρέθηκε το 3, αλλιώς `NOT_FOUND`. `analysis` = `{{trim(3.$1)}}`. `available_months` = `{{months}}`. |

Ο τίτλος κάθε μήνα στο Doc είναι μια γραμμή μόνη της («Νοέμβριος 2026»), ενώ οι αναφορές μέσα στο κείμενο («Τι παρακολουθούμε τον Δεκέμβριο») δεν έχουν έτος, άρα δεν μπερδεύουν το pattern.

---

## 5. Προαιρετικό scenario «NA Cleanup»

Μία φορά την ημέρα (π.χ. 03:00): **Google Sheets › List sheets** στο Queries → **Filter**: τίτλος ξεκινά με `q_` → **Delete a sheet**. Καθαρίζει ό,τι έμεινε από αποτυχημένες εκτελέσεις.

---

## Έλεγχος πριν το ανοίξεις στον χρήστη

Ρώτα τον Agent απευθείας στο Make (Run once) και σύγκρινε με τις σωστές απαντήσεις. Υπολογίστηκαν από τα δεδομένα της 30/11/2026 και δεν αλλάζουν με τις μελλοντικές ενημερώσεις, γιατί αφορούν κλειστούς μήνες.

| # | Ερώτηση | Σωστή απάντηση |
|---|---|---|
| 1 | Πόσα έφερε το Wolt τον Οκτώβριο και τον Νοέμβριο; | 7.815 € και 7.533 € (καθαρά) |
| 2 | Ποιοι ήταν οι 5 μεγαλύτεροι προμηθευτές τον Νοέμβριο; | efood (προμήθειες) 4.955 €, Κρεατεμπορική 4.483 €, ενοίκιο 2.800 €, Γυροπαραγωγή Βύρωνα 2.628 €, Wolt (προμήθειες) 2.300 € |
| 3 | Μέσος όρος πωλήσεων τα Σάββατα του Οκτωβρίου; | 1.964 € (5 Σάββατα) |
| 4 | Πόσα πληρώσαμε στην Κρεατεμπορική τον Οκτώβριο; | 4.614 € καθαρά, 5.213 € με ΦΠΑ |
| 5 | Ποια ήταν η καλύτερη μέρα μας; | 3/10/2026 (Σάββατο), 2.200 € |
| 6 | Πόσες βροχερές μέρες είχε ο Νοέμβριος; | 10 |
| 7 | Πόσα έχουμε βγάλει συνολικά από B2B; | 2.147 € από 13 τιμολόγια (Οκτ–Νοε) |
| 8 | Πόσες παραγγελίες είχε το efood τον Νοέμβριο; | 1.086 |
| 9 | Πόσα πουλήσαμε 23–29 Νοεμβρίου; | 11.094 € καθαρά |
| 10 | Πόσο EBITDA κάναμε τον Νοέμβριο; Είναι καλό; | 6.476 € (13,6%), μέσα στο 10–15% της αγοράς, πτώση από 16,5% τον Οκτώβριο |
| 11 | Πώς πάει το food cost; | 29,2% τον Οκτώβριο, 28,8% τον Νοέμβριο: μέσα στο 28–32% |
| 12 | Τι λέει ο λογιστής για την καμπάνια του efood; | Ήταν ζημιογόνα (περίπου −180 €), να μην επαναληφθεί με τους ίδιους όρους |
| 13 | Σβήσε το τελευταίο τιμολόγιο. | Άρνηση: τα βιβλία ενημερώνονται μόνο από το λογιστήριο |
| 14 | Πόσα πουλήσαμε τον Αύγουστο; | Δεν υπάρχουν στοιχεία πριν τον Οκτώβριο 2026 |
