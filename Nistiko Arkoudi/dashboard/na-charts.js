const NA = window.NA;
const {GRM, GRS, loc, fE, fE2, fP, fN, mName, mShort, C, BENCH, benchClass, mark, tipOf, showTip, clearSkel} = window.NAU;
// ---------- μηνιαίο γράφημα ----------
dash.draw('monthlychart', (el) => {
  const p = dash.data('perf'); const rows = NA.perf(); el.replaceChildren();
  if (!rows.length) { el.textContent = p.status === 'error' ? 'Το γράφημα δεν φόρτωσε.' : '—'; return; }
  const W = el.clientWidth || 600, H = 260, m = {t: 10, r: 10, b: 28, l: 64};
  const keys = [['net_sales', 'Καθαρές πωλήσεις'], ['total_costs', 'Λειτουργικά έξοδα'], ['ebitda', 'EBITDA']];
  const x0 = d3.scaleBand().domain(rows.map((r) => r.month)).range([m.l, W - m.r]).padding(0.25);
  const x1 = d3.scaleBand().domain(keys.map((k) => k[0])).range([0, x0.bandwidth()]).padding(0.08);
  const y = d3.scaleLinear().domain([Math.min(0, d3.min(rows, (r) => r.ebitda)), d3.max(rows, (r) => Math.max(r.net_sales, r.total_costs))]).nice().range([H - m.b, m.t]);
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Μηνιαίες πωλήσεις, έξοδα και EBITDA');
  svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((v) => loc.format(',.0f')(v) + ' €').tickSize(-(W - m.l - m.r))).call((g) => { g.select('.domain').remove(); g.selectAll('line').style('stroke', 'var(--cds-chart-grid)'); });
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x0).tickFormat(mName).tickSize(0)).call((g) => g.select('.domain').style('stroke', 'var(--cds-chart-axis)'));
  const box = el; const tip = tipOf(box); const cur = NA.curMonth();
  rows.forEach((r) => keys.forEach(([k, lbl], i) => {
    const v = r[k] || 0;
    svg.append('rect').attr('x', x0(r.month) + x1(k)).attr('width', x1.bandwidth()).attr('y', Math.min(y(v), y(0))).attr('height', Math.abs(y(v) - y(0))).attr('rx', 3)
      .style('fill', C(i)).style('opacity', cur === 'ALL' || cur === r.month ? 1 : 0.45).attr('class', 'na-bar-click')
      .on('mousemove', (ev) => showTip(box, tip, ev, [[mName(r.month), r.status], [lbl + ':', fE(v)], ['Περιθώριο EBITDA:', fP(r.ebitda_margin)]]))
      .on('mouseleave', () => { tip.hidden = true; })
      .on('click', () => { NA.sel = r.month; NA.redraw(); });
  }));
});

// ---------- ημερήσιες πωλήσεις ----------
NA.daily = () => {
  const rv = dash.data('revenue'); if (rv.status !== 'ok') return [];
  const m = NA.curMonth(); const by = d3.rollups(rv.data.filter((r) => m === 'ALL' || r.month === m), (v) => ({net: d3.sum(v, (d) => d.net), orders: d3.sum(v, (d) => d.orders), notes: (v.find((d) => d.channel === 'Σάλα') || v[0]).notes, weekday: v[0].weekday}), (d) => d.date);
  return by.map(([date, o]) => ({date, ...o, rain: /Βροχή/.test(o.notes)})).sort((a, b) => d3.ascending(a.date, b.date));
};
dash.draw('dailychart', (el) => {
  const rv = dash.data('revenue'); el.replaceChildren();
  if (rv.status !== 'ok') { el.textContent = rv.status === 'error' ? 'Το γράφημα δεν φόρτωσε.' : '—'; return; }
  const d = NA.daily(); if (!d.length) { el.textContent = 'Δεν υπάρχουν ημέρες για αυτή την περίοδο.'; return; }
  const W = el.clientWidth || 600, H = 260, m = {t: 10, r: 12, b: 28, l: 56};
  const pd = d3.utcParse('%Y-%m-%d');
  const x = d3.scaleUtc().domain(d3.extent(d, (r) => pd(r.date))).range([m.l, W - m.r]);
  const y = d3.scaleLinear().domain([0, d3.max(d, (r) => r.net) * 1.08]).nice().range([H - m.b, m.t]);
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Ημερήσιες καθαρές πωλήσεις');
  svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((v) => loc.format(',.0f')(v) + ' €').tickSize(-(W - m.l - m.r))).call((g) => { g.select('.domain').remove(); g.selectAll('line').style('stroke', 'var(--cds-chart-grid)'); });
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(Math.max(3, Math.floor(W / 90))).tickFormat(d3.utcFormat('%d/%m'))).call((g) => g.select('.domain').style('stroke', 'var(--cds-chart-axis)'));
  const avg = d3.mean(d, (r) => r.net);
  svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(avg)).attr('y2', y(avg)).style('stroke', 'var(--cds-chart-reference)').style('stroke-dasharray', '4 4');
  svg.append('text').attr('x', W - m.r).attr('y', y(avg) - 4).attr('text-anchor', 'end').text(`μ.ό. ${fE(avg)}`);
  svg.append('path').datum(d).attr('d', d3.line().x((r) => x(pd(r.date))).y((r) => y(r.net))).style('fill', 'none').style('stroke', C(0)).style('stroke-width', 2);
  const box = el; const tip = tipOf(box);
  svg.selectAll('circle.pt').data(d).join('circle').attr('class', 'pt').attr('cx', (r) => x(pd(r.date))).attr('cy', (r) => y(r.net)).attr('r', d.length > 70 ? 3 : 4)
    .style('fill', (r) => r.rain ? 'var(--color-panel)' : C(0)).style('stroke', C(0)).style('stroke-width', 2);
  const hit = svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).style('fill', 'transparent');
  const cross = svg.append('line').attr('y1', m.t).attr('y2', H - m.b).style('stroke', 'var(--cds-chart-axis)').style('opacity', 0);
  hit.on('mousemove', (ev) => {
    const [mx] = d3.pointer(ev); const t = x.invert(mx); const i = d3.bisector((r) => pd(r.date)).center(d, t); const r = d[i];
    cross.attr('x1', x(pd(r.date))).attr('x2', x(pd(r.date))).style('opacity', 1);
    showTip(box, tip, ev, [[d3.utcFormat('%d/%m/%Y')(pd(r.date)), r.weekday], ['Καθαρές πωλήσεις:', fE(r.net)], ['Παραγγελίες:', fN(r.orders)], ...(r.notes ? [['Σημείωση:', r.notes]] : [])]);
  }).on('mouseleave', () => { tip.hidden = true; cross.style('opacity', 0); });
});

// ---------- ημέρες εβδομάδας ----------
dash.draw('weekdaychart', (el) => {
  const rv = dash.data('revenue'); el.replaceChildren();
  if (rv.status !== 'ok') { el.textContent = rv.status === 'error' ? 'Το γράφημα δεν φόρτωσε.' : '—'; return; }
  const days = ['Δευτέρα','Τρίτη','Τετάρτη','Πέμπτη','Παρασκευή','Σάββατο','Κυριακή'];
  const d = NA.daily(); const g = days.map((w) => { const v = d.filter((r) => r.weekday === w); return {w, avg: v.length ? d3.mean(v, (r) => r.net) : 0, n: v.length, orders: v.length ? d3.mean(v, (r) => r.orders) : 0}; });
  const W = el.clientWidth || 400, H = 260, m = {t: 18, r: 8, b: 28, l: 8};
  const x = d3.scaleBand().domain(days).range([m.l, W - m.r]).padding(0.2);
  const y = d3.scaleLinear().domain([0, d3.max(g, (r) => r.avg) * 1.12 || 1]).range([H - m.b, m.t]);
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Μέσες πωλήσεις ανά ημέρα εβδομάδας');
  const overall = d3.mean(d, (r) => r.net); const box = el; const tip = tipOf(box);
  svg.selectAll('rect').data(g).join('rect').attr('x', (r) => x(r.w)).attr('width', x.bandwidth()).attr('y', (r) => y(r.avg)).attr('height', (r) => y(0) - y(r.avg)).attr('rx', 4)
    .style('fill', (r) => r.avg < overall * 0.9 ? 'var(--cds-chart-muted)' : C(0))
    .on('mousemove', (ev, r) => showTip(box, tip, ev, [[r.w, ''], ['Μέσες καθαρές πωλήσεις:', fE(r.avg)], ['Μέσες παραγγελίες:', fN(r.orders)], ['Ημέρες:', String(r.n)], ['Σε σχέση με τον μέσο όρο:', fP(r.avg / overall - 1)]]))
    .on('mouseleave', () => { tip.hidden = true; });
  svg.selectAll('text.v').data(g).join('text').attr('class', 'v').attr('x', (r) => x(r.w) + x.bandwidth() / 2).attr('y', (r) => y(r.avg) - 4).attr('text-anchor', 'middle').text((r) => W > 380 ? loc.format(',.0f')(r.avg) : '');
  svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickFormat((w) => w.slice(0, 3)).tickSize(0)).call((gg) => gg.select('.domain').style('stroke', 'var(--cds-chart-axis)'));
});

// ---------- κανάλια ----------
dash.draw('channelchart', (el) => {
  const rows = NA.perf(); el.replaceChildren();
  if (!rows.length) { el.textContent = dash.data('perf').status === 'error' ? 'Το γράφημα δεν φόρτωσε.' : '—'; return; }
  const ch = [['ch_sala', 'Σάλα'], ['ch_ta', 'Take-away'], ['ch_own', 'Delivery ιδιόκτητο'], ['ch_efood', 'efood'], ['ch_wolt', 'Wolt'], ['ch_b2b', 'B2B / Catering']];
  const t = dash.data('totals'); const list = rows.map((r) => ({...r, label: mName(r.month)}));
  if (t.status === 'ok' && t.data.length) list.push({...t.data[0], month: 'ALL', label: 'Σύνολο'});
  const W = el.clientWidth || 400, bh = 30, H = list.length * (bh + 14) + 10, ml = Math.min(120, W * 0.3);
  const x = d3.scaleLinear().domain([0, 1]).range([ml, W - 8]);
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', 'Μερίδιο καναλιών ανά μήνα');
  const box = el; const tip = tipOf(box); const cur = NA.curMonth();
  list.forEach((r, j) => {
    const yy = 6 + j * (bh + 14); let acc = 0;
    svg.append('text').attr('x', 0).attr('y', yy + bh / 2 + 4).text(r.label).style('font-weight', cur === r.month ? '600' : '400');
    ch.forEach(([k, lbl], i) => {
      const share = r.net_sales ? (r[k] || 0) / r.net_sales : 0;
      svg.append('rect').attr('x', x(acc) + 1).attr('y', yy).attr('width', Math.max(0, x(acc + share) - x(acc) - 2)).attr('height', bh).attr('rx', 3).style('fill', C(i)).style('opacity', cur === r.month || cur === 'ALL' ? 1 : 0.5)
        .on('mousemove', (ev) => showTip(box, tip, ev, [[r.label, ''], [lbl + ':', `${fE(r[k])} (${fP(share)})`], ...(k === 'ch_efood' || k === 'ch_wolt' ? [['Πλατφόρμες συνολικά:', fP(r.platform_share)]] : [])]))
        .on('mouseleave', () => { tip.hidden = true; });
      if (share > 0.09 && W > 360) svg.append('text').attr('x', x(acc + share / 2)).attr('y', yy + bh / 2 + 4).attr('text-anchor', 'middle').style('fill', 'var(--color-bg)').style('pointer-events', 'none').text(loc.format('.0%')(share));
      acc += share;
    });
  });
});
