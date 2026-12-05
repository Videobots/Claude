const NA = window.NA;
const {GRM, GRS, loc, fE, fE2, fP, fN, mName, mShort, C, BENCH, benchClass, mark, tipOf, showTip, clearSkel} = window.NAU;
// ---------- κόστη ----------
NA.costRows = () => {
  const ex = dash.data('expenses'); const c = NA.current(); if (ex.status !== 'ok' || !c) return null;
  const m = NA.curMonth(); const rows = ex.data.filter((r) => m === 'ALL' || r.month === m);
  const sales = c.row.net_sales || 0;
  const cats = d3.rollups(rows, (v) => d3.sum(v, (r) => r.net), (r) => r.category).map(([cat, net]) => ({cat, net, pct: sales ? net / sales : 0}));
  const est = c.all ? d3.sum(NA.perf(), (r) => r.labor_est || 0) : (c.row.labor_est || 0);
  if (est > 0) { const l = cats.find((x) => x.cat === 'Κόστος Προσωπικού'); if (l) { l.net += est; l.pct = sales ? l.net / sales : 0; l.est = est; } else cats.push({cat: 'Κόστος Προσωπικού', net: est, pct: sales ? est / sales : 0, est}); }
  cats.sort((a, b) => b.net - a.net);
  return {cats, rows, sales, ebitda: c.row.ebitda};
};
dash.draw('costchart', (el) => {
  el.replaceChildren(); const cr = NA.costRows();
  if (!cr) { const s = dash.data('expenses').status; el.textContent = s === 'error' ? 'Το γράφημα δεν φόρτωσε.' : '—'; return; }
  const list = [...cr.cats, {cat: 'EBITDA (μένει)', net: cr.ebitda, pct: cr.sales ? cr.ebitda / cr.sales : 0, profit: true}];
  const W = el.clientWidth || 600, bh = 22, H = list.length * (bh + 8) + 8, ml = Math.min(230, W * 0.42);
  const x = d3.scaleLinear().domain([Math.min(0, d3.min(list, (r) => r.pct)), d3.max(list, (r) => r.pct) * 1.18]).range([ml, W - 10]);
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Κατηγορίες εξόδων ως ποσοστό πωλήσεων');
  const box = el; const tip = tipOf(box);
  list.forEach((r, i) => {
    const yy = 4 + i * (bh + 8);
    svg.append('text').attr('x', 0).attr('y', yy + bh / 2 + 4).text(r.cat.length > 34 && W < 500 ? r.cat.slice(0, 32) + '…' : r.cat).style('font-weight', NA.drill === r.cat ? '600' : '400');
    svg.append('rect').attr('x', Math.min(x(0), x(r.pct))).attr('y', yy).attr('width', Math.abs(x(r.pct) - x(0))).attr('height', bh).attr('rx', 3)
      .style('fill', r.profit ? 'var(--color-ok)' : (NA.drill && NA.drill !== r.cat ? 'var(--cds-chart-muted)' : C(0))).attr('class', r.profit ? '' : 'na-bar-click')
      .on('mousemove', (ev) => showTip(box, tip, ev, [[r.cat, ''], ['Ποσό:', fE(r.net)], ['Επί των πωλήσεων:', fP(r.pct)], ...(r.est ? [['Περιλαμβάνει εκτίμηση μισθοδοσίας:', fE(r.est)]] : []), ...(r.profit ? [] : [['', 'Πάτησε για ανάλυση']])]))
      .on('mouseleave', () => { tip.hidden = true; })
      .on('click', () => { if (r.profit) return; NA.drill = NA.drill === r.cat ? null : r.cat; ['costchart', 'drill_title', 'drilltable', 'drillnote'].forEach((n) => dash.draw(n)); });
    svg.append('text').attr('x', x(Math.max(0, r.pct)) + 6).attr('y', yy + bh / 2 + 4).text(`${fP(r.pct)} · ${fE(r.net)}`);
  });
});
dash.draw('drill_title', (el) => { el.textContent = NA.drill || 'όλες οι κατηγορίες (πάτησε μία μπάρα)'; });
dash.draw('drilltable', (el) => {
  el.replaceChildren(); const cr = NA.costRows(); if (!cr) return;
  const rows = cr.rows.filter((r) => !NA.drill || r.category === NA.drill);
  const grouped = NA.drill
    ? d3.rollups(rows, (v) => ({net: d3.sum(v, (r) => r.net), n: v.length, sup: d3.rollups(v, (w) => d3.sum(w, (r) => r.net), (r) => r.supplier).sort((a, b) => b[1] - a[1])[0][0]}), (r) => r.subcategory)
    : d3.rollups(rows, (v) => ({net: d3.sum(v, (r) => r.net), n: v.length, sup: d3.rollups(v, (w) => d3.sum(w, (r) => r.net), (r) => r.supplier).sort((a, b) => b[1] - a[1])[0][0]}), (r) => r.category);
  grouped.sort((a, b) => b[1].net - a[1].net);
  const th = document.createElement('thead'); const tr = document.createElement('tr');
  [NA.drill ? 'Υποκατηγορία' : 'Κατηγορία', 'Καθαρό ποσό', '% πωλήσεων', 'Παραστατικά', 'Κύριος προμηθευτής'].forEach((h) => { const t = document.createElement('th'); t.textContent = h; tr.appendChild(t); });
  th.appendChild(tr); const tb = document.createElement('tbody');
  grouped.forEach(([k, o]) => { const r = document.createElement('tr'); [k, fE(o.net), fP(cr.sales ? o.net / cr.sales : 0), String(o.n), o.sup].forEach((v) => { const td = document.createElement('td'); td.textContent = v; r.appendChild(td); }); tb.appendChild(r); });
  el.append(th, tb);
});
dash.draw('drillnote', (el) => { const c = NA.current(); el.textContent = c && !c.all && c.row.labor_est > 0 ? `Ο πίνακας δείχνει μόνο καταχωρημένα παραστατικά. Η εκτίμηση μισθοδοσίας ${fE(c.row.labor_est)} για τις ημέρες του μήνα προστίθεται μόνο στο γράφημα.` : ''; });

// ---------- προσομοιωτής ----------
NA.simBase = () => {
  const rows = NA.perf(); if (!rows.length) return null; const m = NA.curMonth();
  let r = m && m !== 'ALL' ? rows.find((x) => x.month === m) : null;
  if (!r || !String(r.status).startsWith('Κλειστ')) r = [...rows].reverse().find((x) => String(x.status).startsWith('Κλειστ')) || rows[rows.length - 1];
  return r;
};
const SLIDERS = [
  ['shift', 'Παραγγελίες πλατφορμών που περνούν στο ιδιόκτητο delivery', 0, 30, 1, '%'],
  ['price', 'Αύξηση τιμών μενού', 0, 8, 0.5, '%'],
  ['food', 'Μείωση food cost (μονάδες)', 0, 4, 0.5, ' μον.'],
  ['weak', 'Περισσότερη κίνηση Δευτέρα και Τρίτη', 0, 25, 1, '%']
];
NA.simCalc = () => {
  const b = NA.simBase(); if (!b) return null; const s = NA.sim;
  const plat = (b.ch_efood || 0) + (b.ch_wolt || 0); const moved = plat * s.shift / 100;
  const dShift = moved * (b.platform_fee_rate || 0) - moved * 0.10;
  const p = s.price / 100; const dPrice = b.net_sales * p * (1 - 0.4) - b.net_sales * 0.4 * p * (b.contrib_margin || 0);
  const foodSales = b.net_sales * (1 - (b.mix_soft || 0) - (b.mix_alcohol || 0)); const dFood = foodSales * s.food / 100;
  const rv = dash.data('revenue'); const weakSales = rv.status === 'ok' ? d3.sum(rv.data.filter((r) => r.month === b.month && (r.weekday === 'Δευτέρα' || r.weekday === 'Τρίτη')), (r) => r.net) : 0;
  const dWeak = weakSales * s.weak / 100 * (b.contrib_margin || 0);
  const delta = dShift + dPrice + dFood + dWeak; const newE = b.ebitda + delta; const newSales = b.net_sales * (1 + p * 0.6) + weakSales * s.weak / 100;
  return {b, parts: [['Μεταφορά σε ιδιόκτητο delivery', dShift], ['Αύξηση τιμών', dPrice], ['Μείωση food cost', dFood], ['Κίνηση Δευτέρας-Τρίτης', dWeak]], delta, newE, newMargin: newSales ? newE / newSales : 0};
};
dash.draw('sim_base', (el) => { const b = NA.simBase(); el.textContent = b ? `${mName(b.month)} (EBITDA ${fE(b.ebitda)}, ${fP(b.ebitda_margin)})` : '—'; });
dash.draw('sim_controls', {
  mount: (el) => {
    const out = {};
    SLIDERS.forEach(([k, lbl, mn, mx, st, unit]) => {
      const w = document.createElement('div'); w.className = 'na-slider';
      const l = document.createElement('label'); const sp = document.createElement('span'); sp.textContent = lbl; const o = document.createElement('output'); l.append(sp, o);
      const inp = document.createElement('input'); inp.type = 'range'; inp.min = mn; inp.max = mx; inp.step = st; inp.value = NA.sim[k]; inp.setAttribute('aria-label', lbl);
      inp.oninput = () => { NA.sim[k] = +inp.value; o.textContent = loc.format(',.1f')(NA.sim[k]).replace(',0', '') + unit; ['sim_result', 'sim_delta', 'sim_chart'].forEach((n) => dash.draw(n)); };
      o.textContent = loc.format(',.1f')(NA.sim[k]).replace(',0', '') + unit;
      w.append(l, inp); el.appendChild(w); out[k] = inp;
    });
    const reset = document.createElement('button'); reset.type = 'button'; reset.textContent = 'Μηδενισμός'; reset.className = 'na-status'; reset.style.cursor = 'pointer'; reset.style.alignSelf = 'flex-start';
    reset.onclick = () => { SLIDERS.forEach(([k]) => { NA.sim[k] = 0; out[k].value = 0; out[k].oninput(); }); };
    el.appendChild(reset); return out;
  },
  update: () => {}
});
dash.draw('sim_result', (el) => { const r = NA.simCalc(); el.textContent = r ? `${fE(r.newE)} (${fP(r.newMargin)})` : '—'; });
dash.draw('sim_delta', (el) => { const r = NA.simCalc(); el.className = 'na-sub'; if (!r) { el.textContent = '—'; return; } el.textContent = `${r.delta >= 0 ? '+' : ''}${fE(r.delta)} τον μήνα, περίπου ${r.delta >= 0 ? '+' : ''}${fE(r.delta * 12)} τον χρόνο`; el.classList.add(r.delta >= 0 ? 'na-good' : 'na-bad'); });
dash.draw('sim_chart', (el) => {
  el.replaceChildren(); const r = NA.simCalc(); if (!r) return;
  const W = el.clientWidth || 300, bh = 20, H = r.parts.length * (bh + 8) + 4, ml = Math.min(190, W * 0.5);
  const mx = d3.max(r.parts, (p) => Math.abs(p[1])) || 1; const x = d3.scaleLinear().domain([Math.min(0, d3.min(r.parts, (p) => p[1])), mx * 1.4]).range([ml, W - 4]);
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Επίδραση κάθε αλλαγής στο EBITDA');
  r.parts.forEach(([lbl, v], i) => {
    const yy = 2 + i * (bh + 8);
    svg.append('text').attr('x', 0).attr('y', yy + bh / 2 + 4).text(lbl);
    svg.append('rect').attr('x', Math.min(x(0), x(v))).attr('y', yy).attr('width', Math.abs(x(v) - x(0))).attr('height', bh).attr('rx', 3).style('fill', v >= 0 ? C(2) : 'var(--color-bad)');
    svg.append('text').attr('x', x(Math.max(0, v)) + 4).attr('y', yy + bh / 2 + 4).text(`${v >= 0 ? '+' : ''}${fE(v)}`);
  });
});

// ---------- ανάλυση ----------
document.querySelectorAll('#analysis-tabs button').forEach((b) => b.addEventListener('click', () => {
  NA.tab = b.getAttribute('data-tab');
  document.querySelectorAll('#analysis-tabs button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  dash.draw('analysistext');
}));
dash.draw('analysistext', (el) => {
  const a = dash.data('analysis'); el.replaceChildren();
  if (a.status !== 'ok') { el.textContent = a.status === 'error' ? 'Η ανάλυση δεν φόρτωσε.' : '—'; return; }
  const m = NA.analysisMonth(); const rows = a.data.filter((r) => r.month === m && r.section.startsWith(NA.tab));
  const h = document.createElement('p'); h.className = 'na-sub'; h.style.marginBottom = '8px'; h.textContent = m ? `${mName(m)} · ${NA.tab}` : ''; el.appendChild(h);
  if (!rows.length) { const p = document.createElement('p'); p.textContent = 'Δεν υπάρχει ακόμη ανάλυση για αυτόν τον μήνα και την ενότητα.'; el.appendChild(p); return; }
  const ul = document.createElement('ul'); ul.className = 'na-list';
  rows.forEach((r) => {
    const node = document.createElement(r.kind === 'bullet' ? 'li' : 'p'); node.setAttribute('data-source', 'analysis'); node.setAttribute('data-field', 'text'); node.setAttribute('data-where', `n=${r.n}`);
    node.style.lineHeight = '1.55';
    if (r.lead) { const s = document.createElement('strong'); s.textContent = r.lead + ' '; node.appendChild(s); }
    node.append(r.text);
    (r.kind === 'bullet' ? ul : el).appendChild(node);
  });
  if (ul.children.length) el.appendChild(ul);
});

// ---------- πίνακας ----------
dash.draw('perftable', (el) => {
  const rows = NA.perf(); el.replaceChildren(); if (!rows.length) return;
  const spec = [['Καθαρές πωλήσεις', 'net_sales', fE], ['Μέσες ημερήσιες πωλήσεις', 'avg_daily', fE], ['Παραγγελίες', 'orders', fN], ['Μέση αξία παραγγελίας', 'aov', fE2], ['% μέσω πλατφορμών', 'platform_share', fP], ['% κάρτα / online', 'card_share', fP], ['Food cost %', 'food_cost_pct', fP], ['Beverage cost %', 'bev_cost_pct', fP], ['Μικτό περιθώριο', 'gross_margin', fP], ['Κόστος προσωπικού %', 'labor_pct', fP], ['Prime cost %', 'prime_pct', fP], ['Προμήθειες πλατφορμών', 'platform_fees', fE], ['Προμήθεια % πλατφορμών', 'platform_fee_rate', fP], ['Ενοίκιο', 'rent', fE], ['Ενέργεια', 'energy', fE], ['Μάρκετινγκ', 'marketing', fE], ['Σύνολο εξόδων', 'total_costs', fE], ['EBITDA', 'ebitda', fE], ['Περιθώριο EBITDA', 'ebitda_margin', fP], ['Νεκρό σημείο', 'breakeven', fE], ['Περιθώριο ασφαλείας', 'safety_margin', fP], ['ΦΠΑ προς απόδοση', 'vat_due', fE]];
  const th = document.createElement('thead'); const tr = document.createElement('tr'); const t0 = document.createElement('th'); t0.textContent = 'Δείκτης'; tr.appendChild(t0);
  rows.forEach((r) => { const t = document.createElement('th'); t.textContent = mShort(r.month) + (String(r.status).startsWith('Κλειστ') ? '' : ' *'); tr.appendChild(t); });
  th.appendChild(tr); const tb = document.createElement('tbody');
  spec.forEach(([lbl, k, f]) => { const r = document.createElement('tr'); const td0 = document.createElement('td'); td0.textContent = lbl; r.appendChild(td0); rows.forEach((x) => { const td = document.createElement('td'); const s = document.createElement('span'); s.setAttribute('data-source', 'perf'); s.setAttribute('data-field', k); s.setAttribute('data-where', `month=${x.month}`); s.textContent = f(x[k]); td.appendChild(s); r.appendChild(td); }); tb.appendChild(r); });
  el.append(th, tb);
});
