// ---------- κοινά ----------
window.NA = window.NA || {sel: null, tab: 'Συμπέρασμα', drill: null, sim: {shift: 10, price: 3, food: 1, weak: 10}};
const NA = window.NA;
const GRM = ['Ιανουάριος','Φεβρουάριος','Μάρτιος','Απρίλιος','Μάιος','Ιούνιος','Ιούλιος','Αύγουστος','Σεπτέμβριος','Οκτώβριος','Νοέμβριος','Δεκέμβριος'];
const GRS = ['Ιαν','Φεβ','Μαρ','Απρ','Μάι','Ιουν','Ιουλ','Αυγ','Σεπ','Οκτ','Νοε','Δεκ'];
const loc = d3.formatLocale({decimal: ',', thousands: '.', grouping: [3], currency: ['', ' €']});
const fE = (v) => v == null ? '—' : loc.format('$,.0f')(v);
const fE2 = (v) => v == null ? '—' : loc.format('$,.2f')(v);
const fP = (v) => v == null ? '—' : loc.format('.1%')(v);
const fN = (v) => v == null ? '—' : loc.format(',.0f')(v);
const mName = (m) => { const [y, mo] = String(m).split('-'); return `${GRM[+mo - 1]} ${y}`; };
const mShort = (m) => { const [y, mo] = String(m).split('-'); return `${GRS[+mo - 1]} ${y.slice(2)}`; };
const C = (i) => dash.colors[i % dash.colors.length];
document.querySelectorAll('.na').forEach((el) => { for (let i = 0; i < 6; i++) el.style.setProperty(`--na-c${i}`, C(i)); });
// όρια αγοράς (σταθερές αναφοράς)
const BENCH = {
  food_cost_pct: {min: 0.15, max: 0.45, good: [0, 0.32], warn: [0.32, 0.35], dir: 'low', txt: 'Συνηθισμένο εύρος για σουβλατζίδικα 28-32%. Πάνω από 35% τρώει το περιθώριο.'},
  labor_pct: {min: 0.10, max: 0.40, good: [0, 0.25], warn: [0.25, 0.30], dir: 'low', txt: 'Σε μικρά καταστήματα με εργαζόμενο ιδιοκτήτη 20-25%. Πάνω από 30% είναι υψηλό.'},
  prime_pct: {min: 0.40, max: 0.75, good: [0, 0.60], warn: [0.60, 0.65], dir: 'low', txt: 'Πρώτες ύλες, ποτά, συσκευασία και προσωπικό. Υγιές κάτω από 60%, επικίνδυνο πάνω από 65%.'},
  platform_share: {min: 0, max: 0.70, good: [0, 0.35], warn: [0.35, 0.45], dir: 'low', txt: 'Πάνω από 45% των πωλήσεων μέσω efood/Wolt σημαίνει μεγάλη εξάρτηση και προμήθειες ~29% επί αυτών των πωλήσεων.'},
  ebitda_margin: {min: -0.05, max: 0.25, good: [0.12, 1], warn: [0.08, 0.12], dir: 'high', txt: 'Για μικρά καταστήματα εστίασης 10-15% είναι καλό. Κάτω από 8% δεν αφήνει περιθώριο για απρόοπτα.'},
  safety_margin: {min: -0.1, max: 0.5, good: [0.25, 1], warn: [0.10, 0.25], dir: 'high', txt: 'Πόσο μπορούν να πέσουν οι πωλήσεις πριν η επιχείρηση μπει σε ζημιά.'}
};
const benchClass = (k, v) => { const b = BENCH[k]; if (!b || v == null) return 'na-mut'; if (v >= b.good[0] && v <= b.good[1]) return 'na-good'; if (v >= b.warn[0] && v <= b.warn[1]) return 'na-warn'; return 'na-bad'; };
NA.perf = () => { const p = dash.data('perf'); return p.status === 'ok' ? p.data : []; };
NA.curMonth = () => { const rows = NA.perf(); if (!rows.length) return null; if (NA.sel && (NA.sel === 'ALL' || rows.some((r) => r.month === NA.sel))) return NA.sel; return rows[rows.length - 1].month; };
NA.current = () => {
  const m = NA.curMonth(); if (!m) return null;
  if (m === 'ALL') { const t = dash.data('totals'); return t.status === 'ok' && t.data.length ? {row: t.data[0], src: 'totals', where: null, all: true} : null; }
  const rows = NA.perf(); const i = rows.findIndex((r) => r.month === m);
  return {row: rows[i], prev: rows[i - 1] || null, src: 'perf', where: `month=${m}`, all: false, month: m};
};
NA.analysisMonth = () => { const m = NA.curMonth(); if (m && m !== 'ALL') return m; const rows = NA.perf(); return rows.length ? rows[rows.length - 1].month : null; };
NA.redraw = () => ['monthbtns','statusline','dailychart','weekdaychart','channelchart','costchart','drill_title','drilltable','drillnote','sim_base','sim_controls','sim_result','sim_delta','sim_chart','analysistext','perftable','monthlychart',
  ...Object.keys(BENCH).map((k) => 'g_' + k), ...['net_sales','ebitda','ebitda_margin','avg_daily','orders','aov','breakeven','vat_due'].flatMap((k) => ['k_' + k, 'c_' + k])].forEach((n) => dash.draw(n));
const mark = (el, src, field, where) => { const s = document.createElement('span'); s.setAttribute('data-source', src); s.setAttribute('data-field', field); if (where) s.setAttribute('data-where', where); else if (src === 'totals') s.setAttribute('data-row', '0'); el.replaceChildren(s); return s; };
const tipOf = (box) => { let t = box.querySelector(':scope > .na-tip'); if (!t) { t = document.createElement('div'); t.className = 'na-tip'; t.hidden = true; box.appendChild(t); } return t; };
const showTip = (box, tip, ev, lines) => {
  tip.replaceChildren(...lines.map(([b, txt]) => { const d = document.createElement('div'); if (b) { const bb = document.createElement('b'); bb.textContent = b; d.appendChild(bb); if (txt) d.append(' ' + txt); } else d.textContent = txt; return d; }));
  tip.hidden = false; const r = box.getBoundingClientRect(); let x = ev.clientX - r.left + 12, y = ev.clientY - r.top + 12;
  const w = tip.offsetWidth, h = tip.offsetHeight; if (x + w > r.width) x = Math.max(0, ev.clientX - r.left - w - 12); if (y + h > r.height + 40) y = Math.max(0, ev.clientY - r.top - h - 12);
  tip.style.left = x + 'px'; tip.style.top = y + 'px';
};
const clearSkel = (el, st) => { if (st !== 'loading') el.classList.remove('dash-skeleton'); };

window.NAU = {GRM, GRS, loc, fE, fE2, fP, fN, mName, mShort, C, BENCH, benchClass, mark, tipOf, showTip, clearSkel};

// ---------- takeaway ----------
const lastRow = () => { const r = NA.perf(); return r.length ? r[r.length - 1] : null; };
const tk = (name, field, fmt) => dash.draw(name, (el) => {
  const p = dash.data('perf'); clearSkel(el, p.status); const r = lastRow();
  if (!r) { el.textContent = '—'; return; }
  if (field === 'month') { el.textContent = `${mName(r.month)}, ${r.status.toLowerCase()}`; return; }
  mark(el, 'perf', field, `month=${r.month}`).textContent = fmt(r[field]);
});
tk('t_month', 'month'); tk('t_sales', 'net_sales', fE); tk('t_ebitda', 'ebitda', fE); tk('t_margin', 'ebitda_margin', fP); tk('t_plat', 'platform_share', fP); tk('t_fees', 'platform_fees', fE);

// ---------- επιλογή μήνα ----------
dash.draw('monthbtns', (el) => {
  const rows = NA.perf(); const cur = NA.curMonth();
  const btns = rows.map((r) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = mName(r.month); b.setAttribute('aria-pressed', String(cur === r.month)); b.onclick = () => { NA.sel = r.month; NA.drill = null; NA.redraw(); }; return b; });
  if (rows.length) { const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Σύνολο από 1/10'; b.setAttribute('aria-pressed', String(cur === 'ALL')); b.onclick = () => { NA.sel = 'ALL'; NA.drill = null; NA.redraw(); }; btns.push(b); }
  el.replaceChildren(...btns);
  if (!rows.length) el.textContent = dash.data('perf').status === 'error' ? 'Τα στοιχεία δεν φόρτωσαν.' : '—';
});
dash.draw('statusline', (el) => {
  const c = NA.current(); if (!c) { el.textContent = '—'; return; }
  if (c.all) { const r = NA.perf(); el.textContent = `Σύνολο ${r.length} μηνών · ${fN(c.row.days)} ημέρες λειτουργίας`; return; }
  el.textContent = `${mName(c.month)}: ${c.row.status} · ${fN(c.row.days)} ημέρες με δεδομένα`;
});

// ---------- KPI ----------
const KPI = {
  net_sales: {f: fE, good: 'up'}, ebitda: {f: fE, good: 'up'}, ebitda_margin: {f: fP, good: 'up', pts: true}, avg_daily: {f: fE, good: 'up'},
  orders: {f: fN, good: 'up'}, aov: {f: fE2, good: 'up'}, breakeven: {f: fE, good: 'down'}, vat_due: {f: fE, good: 'none'}
};
Object.entries(KPI).forEach(([k, cfg]) => {
  dash.draw('k_' + k, (el) => {
    const p = dash.data('perf'); clearSkel(el, p.status); const c = NA.current();
    if (!c) { el.textContent = p.status === 'error' ? 'Δεν φόρτωσε' : '—'; return; }
    mark(el, c.src, k, c.where).textContent = cfg.f(c.row[k]);
  });
  dash.draw('c_' + k, (el) => {
    const c = NA.current(); el.className = 'chg'; el.replaceChildren();
    if (!c) return;
    if (c.all) { el.textContent = k === 'breakeven' ? 'Άθροισμα μηνιαίων νεκρών σημείων' : 'Από 1/10 έως την τελευταία ενημέρωση'; el.classList.add('na-mut'); return; }
    if (k === 'breakeven') { el.textContent = `Περιθώριο ασφαλείας ${fP(c.row.safety_margin)}`; el.classList.add(benchClass('safety_margin', c.row.safety_margin)); return; }
    if (k === 'vat_due') { el.textContent = `Εκροών ${fE(c.row.vat_out)} μείον εισροών ${fE(c.row.vat_in)}`; el.classList.add('na-mut'); return; }
    const partial = !String(c.row.status).startsWith('Κλειστ');
    if (!c.prev) { el.textContent = 'Πρώτος μήνας της περιόδου'; el.classList.add('na-mut'); return; }
    const a = c.row[k], b = c.prev[k];
    if (partial && ['net_sales', 'ebitda', 'orders'].includes(k)) { el.textContent = `Μερικός μήνας · προηγ. μήνας ${cfg.f(b)}`; el.classList.add('na-mut'); return; }
    const d = cfg.pts ? (a - b) : (b ? a / b - 1 : 0);
    const txt = cfg.pts ? `${d >= 0 ? '+' : ''}${loc.format('.1f')(d * 100)} μον.` : `${d >= 0 ? '+' : ''}${fP(d)}`;
    el.textContent = `${txt} έναντι ${mName(c.prev.month).split(' ')[0]}`;
    const good = cfg.good === 'up' ? d >= 0 : cfg.good === 'down' ? d <= 0 : null;
    el.classList.add(good == null ? 'na-mut' : good ? 'na-good' : 'na-bad');
  });
});

// ---------- gauges ----------
Object.keys(BENCH).forEach((k) => dash.draw('g_' + k, (el) => {
  const b = BENCH[k]; const c = NA.current(); el.replaceChildren();
  if (!c) { el.textContent = '—'; return; }
  const v = c.row[k]; const w = Math.min(180, el.clientWidth || 160), h = w * 0.62, r = w * 0.42, cx = w / 2, cy = h * 0.82;
  const box = el; box.style.position = 'relative';
  const sc = d3.scaleLinear().domain([b.min, b.max]).range([-Math.PI / 2, Math.PI / 2]).clamp(true);
  const svg = d3.select(el).append('svg').attr('width', w).attr('height', h).attr('role', 'img').attr('aria-label', `${k}: ${fP(v)}`);
  const arc = d3.arc().innerRadius(r * 0.72).outerRadius(r);
  const zones = b.dir === 'low'
    ? [[b.min, b.good[1], 'var(--color-ok)'], [b.warn[0], b.warn[1], 'var(--color-warn)'], [b.warn[1], b.max, 'var(--color-bad)']]
    : [[b.min, b.warn[0], 'var(--color-bad)'], [b.warn[0], b.warn[1], 'var(--color-warn)'], [b.good[0], b.max, 'var(--color-ok)']];
  zones.forEach(([a0, a1, col]) => svg.append('path').attr('transform', `translate(${cx},${cy})`).attr('d', arc({startAngle: sc(a0), endAngle: sc(a1)})).style('fill', col).style('opacity', 0.35));
  const ang = sc(v ?? b.min);
  svg.append('line').attr('x1', cx).attr('y1', cy).attr('x2', cx + Math.sin(ang) * r * 0.95).attr('y2', cy - Math.cos(ang) * r * 0.95).style('stroke', 'var(--color-fg)').style('stroke-width', 2).style('stroke-linecap', 'round');
  svg.append('circle').attr('cx', cx).attr('cy', cy).attr('r', 4).style('fill', 'var(--color-fg)');
  const val = document.createElement('div'); val.className = 'na-big ' + benchClass(k, v); val.style.fontSize = 'var(--cds-font-size-heading)';
  mark(val, c.src, k, c.where).textContent = fP(v);
  el.appendChild(val);
  const tip = tipOf(box);
  el.onmousemove = (ev) => showTip(box, tip, ev, [[fP(v), c.all ? '(σύνολο περιόδου)' : `(${mName(c.month)})`], ['', b.txt]]);
  el.onmouseleave = () => { tip.hidden = true; };
}));
