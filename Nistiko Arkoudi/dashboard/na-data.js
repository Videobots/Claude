// ---------- loaders: Google Sheets get_values -> rows ----------
dash.loader('perf', {
  description: 'Μετατρέπει τις γραμμές του φύλλου Performance (κείμενο σε ελληνική μορφή) σε αριθμούς, με σταθερά ονόματα στηλών.',
  fn: ({answer}) => {
    const a = typeof answer === 'string' ? JSON.parse(answer) : answer;
    if (a && a.error) throw new Error(a.error.message || String(a.error));
    const values = (a && (a.values || (a.content && a.content.values))) || [];
    const keys = ['month','status','days','net_sales','gross_sales','avg_daily','proj_sales','orders','aov','ch_sala','ch_ta','ch_own','ch_efood','ch_wolt','ch_b2b','platform_share','card_share','mix_wraps','mix_plates','mix_sides','mix_soft','mix_alcohol','food_cost','food_cost_pct','bev_cost','bev_cost_pct','pack_cost','pack_pct','cogs','gross_profit','gross_margin','labor_booked','labor_est','labor','labor_pct','prime_pct','platform_fees','platform_fee_rate','rent','energy','delivery','opex','marketing','admin','total_costs','ebitda','ebitda_margin','fixed_costs','contrib_margin','breakeven','safety_margin','vat_out','vat_in','vat_due','capex','mom_daily','notes'];
    const num = (s) => {
      if (s === undefined || s === null || String(s).trim() === '') return null;
      let t = String(s).replace(/[€\s ]/g, '');
      const pct = t.endsWith('%'); t = t.replace('%', '');
      t = t.replace(/\./g, '').replace(',', '.');
      const v = Number(t);
      return Number.isFinite(v) ? (pct ? v / 100 : v) : null;
    };
    const rows = values.slice(1).filter((r) => r && r[0]).map((r) => {
      const o = {};
      keys.forEach((k, i) => { o[k] = (k === 'month' || k === 'status' || k === 'notes') ? (r[i] || '') : num(r[i]); });
      return o;
    });
    return {columns: keys, rows};
  }
});
dash.loader('revenue', {
  description: 'Διαβάζει τα παραστατικά εσόδων (φύλλο Revenue) και κρατά ημερομηνία, κανάλι, παραγγελίες, καθαρή αξία και παρατηρήσεις.',
  fn: ({answer}) => {
    const a = typeof answer === 'string' ? JSON.parse(answer) : answer;
    if (a && a.error) throw new Error(a.error.message || String(a.error));
    const values = (a && (a.values || (a.content && a.content.values))) || [];
    const num = (s) => { if (s == null || s === '') return 0; const v = Number(String(s).replace(/[€\s ]/g, '').replace(/\./g, '').replace(',', '.')); return Number.isFinite(v) ? v : 0; };
    const iso = (s) => { const m = String(s).match(/^(\d{2})\/(\d{2})\/(\d{4})$/); return m ? `${m[3]}-${m[2]}-${m[1]}` : String(s); };
    const rows = values.slice(1).filter((r) => r && r[0]).map((r) => ({
      id: r[0], date: iso(r[1]), month: r[2], weekday: r[3], channel: r[6], orders: num(r[8]), net: num(r[14]), gross: num(r[17]), notes: r[21] || ''
    }));
    return {columns: ['id','date','month','weekday','channel','orders','net','gross','notes'], rows};
  }
});
dash.loader('expenses', {
  description: 'Διαβάζει τα παραστατικά εξόδων (φύλλο Expenses) και κρατά μήνα, κατηγορία, υποκατηγορία, προμηθευτή και καθαρή αξία.',
  fn: ({answer}) => {
    const a = typeof answer === 'string' ? JSON.parse(answer) : answer;
    if (a && a.error) throw new Error(a.error.message || String(a.error));
    const values = (a && (a.values || (a.content && a.content.values))) || [];
    const num = (s) => { if (s == null || s === '') return 0; const v = Number(String(s).replace(/[€\s ]/g, '').replace(/\./g, '').replace(',', '.')); return Number.isFinite(v) ? v : 0; };
    const rows = values.slice(1).filter((r) => r && r[0]).map((r) => ({
      id: r[0], date: r[1], month: r[2], category: r[6], subcategory: r[7], supplier: r[5], net: num(r[9])
    }));
    return {columns: ['id','date','month','category','subcategory','supplier','net'], rows};
  }
});
dash.loader('analysis', {
  description: 'Χωρίζει το κείμενο του εγγράφου Analysis σε μήνες, ενότητες και παραγράφους/κουκκίδες.',
  fn: ({answer}) => {
    const a = typeof answer === 'string' ? (answer.trim().startsWith('{') ? JSON.parse(answer) : {fileContent: answer}) : answer;
    if (a && a.error) throw new Error(a.error.message || String(a.error));
    const text = (a && (a.fileContent || (a.content && a.content.fileContent))) || '';
    const months = {'Ιανουάριος':'01','Φεβρουάριος':'02','Μάρτιος':'03','Απρίλιος':'04','Μάιος':'05','Ιούνιος':'06','Ιούλιος':'07','Αύγουστος':'08','Σεπτέμβριος':'09','Οκτώβριος':'10','Νοέμβριος':'11','Δεκέμβριος':'12'};
    const rows = []; let month = '', section = '', n = 0;
    for (const raw of text.split('\n')) {
      const line = raw.trim(); if (!line) continue;
      const h1 = line.match(/^#\s+\**([^*]+?)\**$/); const h2 = line.match(/^##\s+\**([^*]+?)\**$/);
      if (h2) { section = h2[1].trim(); continue; }
      if (h1) { const m = h1[1].trim().match(/^(\S+)\s+(\d{4})$/); month = m && months[m[1]] ? `${m[2]}-${months[m[1]]}` : ''; section = ''; continue; }
      if (!month) continue;
      const bullet = /^[-*•]\s+/.test(line);
      const body = line.replace(/^[-*•]\s+/, '');
      const lm = body.match(/^\*\*(.+?)\*\*\s*(.*)$/);
      rows.push({n: n++, month, section: section || 'Γενικά', kind: bullet ? 'bullet' : 'p', lead: lm ? lm[1] : '', text: (lm ? lm[2] : body).replace(/\*\*/g, '')});
    }
    return {columns: ['n','month','section','kind','lead','text'], rows};
  }
});

// ---------- σύνολο περιόδου ----------
dash.calc('totals', {
  title: 'Σύνολο περιόδου από 1/10',
  description: 'Αθροίζει τα ποσά όλων των μηνών του Performance και ξαναϋπολογίζει τα ποσοστά επί του συνόλου.',
  inputs: ['perf'],
  fn: (perf) => {
    if (!perf.length) return [];
    const s = (k) => d3.sum(perf, (r) => r[k] || 0);
    const net = s('net_sales');
    const foodSales = d3.sum(perf, (r) => (r.net_sales || 0) * (1 - (r.mix_soft || 0) - (r.mix_alcohol || 0)));
    const t = {scope: 'Σύνολο'};
    ['days','net_sales','gross_sales','orders','ch_sala','ch_ta','ch_own','ch_efood','ch_wolt','ch_b2b','food_cost','bev_cost','pack_cost','cogs','gross_profit','labor','platform_fees','rent','energy','delivery','opex','marketing','admin','total_costs','ebitda','fixed_costs','vat_due','breakeven'].forEach((k) => { t[k] = s(k); });
    t.avg_daily = t.days ? net / t.days : 0;
    t.aov = t.orders ? t.gross_sales / t.orders : 0;
    t.ebitda_margin = net ? t.ebitda / net : 0;
    t.food_cost_pct = foodSales ? t.food_cost / foodSales : 0;
    t.labor_pct = net ? t.labor / net : 0;
    t.prime_pct = net ? (t.cogs + t.labor) / net : 0;
    t.platform_share = net ? (t.ch_efood + t.ch_wolt) / net : 0;
    t.platform_fee_rate = (t.ch_efood + t.ch_wolt) ? t.platform_fees / (t.ch_efood + t.ch_wolt) : 0;
    t.contrib_margin = net ? 1 - (t.cogs + t.platform_fees + t.delivery) / net : 0;
    t.safety_margin = net ? (net - t.breakeven) / net : 0;
    return [t];
  }
});
