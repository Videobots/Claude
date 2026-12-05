# Nistiko Arkoudi: προσομοίωση λογιστικού γραφείου με AI Agent

Ένας AI Agent (Claude) παίζει τον ρόλο λογιστικού γραφείου για το υποθετικό σουβλατζίδικο **«Νηστικό Αρκούδι»** (Παγκράτι, Αθήνα, με delivery). Κάθε Δευτέρα στις 9:00:

1. **enimerosi**: καταχωρεί τα παραστατικά της εβδομάδας στο Google Sheet *Nistiko Arkoudi Financials* (φύλλα Revenue, Expenses).
2. **performance**: υπολογίζει τους μηνιαίους δείκτες στο φύλλο Performance.
3. **analysis**: γράφει την ανάλυση του μήνα στο Google Doc *Analysis*.
4. **eikona**: ελέγχει το live dashboard.

Ξεκίνα από το [`CLAUDE.md`](CLAUDE.md). Τα δεδομένα είναι υποθετικά, για σκοπούς προσομοίωσης.

Links: [Drive folder](https://drive.google.com/drive/folders/1dVJ3IUegeFWp1cqXDDxDQMkuKS9jt-Dg) · [Sheet](https://docs.google.com/spreadsheets/d/13DGYjgoCVceoNSZQ8uDRIrb6q7z18gRjbI-XoO48t-0/edit) · [Analysis](https://docs.google.com/document/d/1oJ0bMAgQO7E2J5UKFBVyVidXWY6nnn4_eiNx_Q_El-k/edit) · [eikona](https://claude.ai/artifact/5tQE1MNK83QLvqDAR64KKs)

Τοπικά (μόνο Python 3.10+ standard library):

```bash
python3 skills/enimerosi/scripts/generate.py plan
python3 skills/performance/scripts/performance.py compute
```
