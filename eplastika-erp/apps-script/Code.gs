/**
 * e-plastika – Παραγγελία πώλησης (data entry)
 * Σερβίρει τη φόρμα ως web app και γράφει κάθε γραμμή είδους
 * στην καρτέλα "Entersoft" του Google Sheet "e-plasika ERP data entry".
 */
const SPREADSHEET_ID = '1BAt3EwdLeypE6oc55PTJSez9BE29gYBLkp7yrJpnDiE';
const SHEET_NAME = 'Entersoft';
const NUM_COLS = 50;      // A:AX, όπως η γραμμή επικεφαλίδων
const MAX_ROWS = 300;     // μέγιστες γραμμές ειδών ανά αποθήκευση
const MAX_TEXT = 500;     // μέγιστο μήκος κειμένου ανά κελί
const TZ = 'Europe/Athens';

function doGet() {
  return HtmlService.createHtmlOutputFromFile('Index')
    .setTitle('Παραγγελία πώλησης – data entry')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

/** Καλείται από τη φόρμα με google.script.run.saveOrder(rows). */
function saveOrder(rows) {
  if (!Array.isArray(rows) || rows.length === 0) throw new Error('Δεν υπάρχουν γραμμές για αποθήκευση.');
  if (rows.length > MAX_ROWS) throw new Error('Πάρα πολλές γραμμές (μέγιστο ' + MAX_ROWS + ').');

  const now = new Date();
  const stamp = Utilities.formatDate(now, TZ, 'dd/MM/yyyy HH:mm:ss');
  const id = 'ENT-' + Utilities.formatDate(now, TZ, 'yyyyMMdd-HHmmss') + '-' +
             Utilities.getUuid().slice(0, 4).toUpperCase();

  const clean = rows.map(function (r) {
    if (!Array.isArray(r) || r.length !== NUM_COLS) throw new Error('Μη έγκυρη μορφή γραμμής.');
    const out = r.map(cleanCell);
    out[0] = stamp;   // χρονοσφραγίδα διακομιστή
    out[1] = id;      // μοναδικό ID καταχώρησης
    return out;
  });

  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const sh = SpreadsheetApp.openById(SPREADSHEET_ID).getSheetByName(SHEET_NAME);
    if (!sh) throw new Error('Δεν βρέθηκε η καρτέλα "' + SHEET_NAME + '".');
    const start = Math.max(sh.getLastRow(), 1) + 1;
    sh.getRange(start, 1, clean.length, NUM_COLS).setValues(clean);
    SpreadsheetApp.flush();
  } finally {
    lock.releaseLock();
  }
  return { ok: true, count: clean.length, id: id };
}

/** Κρατά αριθμούς ως έχουν· τα κείμενα κόβονται και δεν εκτελούνται ως τύποι. */
function cleanCell(v) {
  if (typeof v === 'number') return isFinite(v) ? v : '';
  if (typeof v === 'boolean') return v;
  if (v === null || v === undefined) return '';
  let s = String(v).slice(0, MAX_TEXT);
  if (/^[=+\-@]/.test(s)) s = "'" + s;
  return s;
}
