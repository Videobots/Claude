# Chatbot «ρώτα τον λογιστή»: Retell AI → Make.com → Google Sheets/Docs

Ο χρήστης γράφει μια ερώτηση στο chatbot του Retell AI. Η ερώτηση πηγαίνει σε ένα scenario του Make, όπου ένας AI Agent τη μετατρέπει σε ερώτημα δεδομένων (Google Query Language) ή διαβάζει τους έτοιμους δείκτες και την ανάλυση, και επιστρέφει απάντηση σε φυσική γλώσσα.

| Αρχείο | Περιεχόμενο |
|---|---|
| [`make/agent_prompt.md`](make/agent_prompt.md) | System prompt του Agent: κανόνες, χάρτης στηλών, παραδείγματα ερωτημάτων |
| [`make/tools.md`](make/tools.md) | Περιγραφές, inputs και outputs των εργαλείων `query_sheet`, `get_kpis`, `get_analysis` |
| [`make/scenarios.md`](make/scenarios.md) | Προετοιμασία του spreadsheet «Queries», δομή των scenarios ανά module, έλεγχος με σωστές απαντήσεις |

Σειρά στησίματος: (0) spreadsheet Queries → (2)(3)(4) scenarios-εργαλεία → Agent → (1) scenario Ask → έλεγχος με τις 14 ερωτήσεις → σύνδεση της function στο Retell.

**Συντήρηση:** αν αλλάξουν στήλες, κατηγορίες ή τίτλοι ενοτήτων του Analysis, ενημερώνονται το `agent_prompt.md` και ο Agent στο Make. Ο Agent της Δευτέρας το ελέγχει (δες `CLAUDE.md`).
