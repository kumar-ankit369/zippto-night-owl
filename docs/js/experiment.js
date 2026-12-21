/* =====================================================================
   Zippto Night Owl — M4 experiment readout + store-night drill-down.
   Experiment numbers come from answers/experiment_results.json (embedded
   in the bundle); store scorecard is recomputed live from order arrays
   using the Q5b definition (control-arm CM before store per store-night).
   ===================================================================== */
(function () {
  'use strict';
  var Z = window.ZD, F = Z.fmt, M = Z.M, E = M.experiment;
  var C = { red: '#f87171', teal: '#2dd4bf', amber: '#f6b23e', blue: '#60a5fa', violet: '#a78bfa' };
  var WEEK_SHORT = ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7', 'W8'];

  function sgnClass(x) { return x < 0 ? 'neg' : (x > 0 ? 'pos' : 'mut'); }
  function ppCI(lo, hi, d) {
    return '[' + F.pp(lo, d === undefined ? 2 : d) + ', ' + F.pp(hi, d === undefined ? 2 : d) + ']';
  }
  function numCI(lo, hi, d) {
    return '[' + F.signedNum(lo, d === undefined ? 3 : d) + ', ' + F.signedNum(hi, d === undefined ? 3 : d) + ']';
  }
  function inrCI(lo, hi) {
    return '[' + F.inrS(lo, 2) + ', ' + F.inrS(hi, 2) + ']';
  }

  // ------------------------------------------------------------------ top cards
  function renderExpCards() {
    var host = document.getElementById('expCards');
    if (!host) return;
    var o = E.outcomes;
    var trial = o.night_trial_conversion, noc = o.night_orders_per_customer, ncm = o.night_cm_per_customer, tcm = o.total_cm_per_customer;
    var cards = [
      {
        lbl: 'Night orders / customer (ITT)', val: F.pct(noc.rel_lift_pct, 1, true), cls: 'pos',
        note: F.num(noc.mean_treat, 3) + ' vs ' + F.num(noc.mean_control, 3) + ' &middot; diff ' + F.signedNum(noc.diff, 4) + ' ' + numCI(noc.ci_low, noc.ci_high, 4) + ', p ' + F.pval(noc.p_value)
      },
      {
        lbl: 'Total CM / customer, 8 wks', val: F.inrS(tcm.diff, 2), cls: 'neg',
        note: F.inrS(tcm.mean_control, 2) + ' control vs ' + F.inrS(tcm.mean_treat, 2) + ' free &middot; 95% CI ' + inrCI(tcm.ci_low, tcm.ci_high)
      },
      {
        lbl: 'Night CM / customer, 8 wks', val: F.inrS(ncm.diff, 2), cls: 'neg',
        note: F.inrS(ncm.mean_control, 2) + ' control vs ' + F.inrS(ncm.mean_treat, 2) + ' free &middot; 95% CI ' + inrCI(ncm.ci_low, ncm.ci_high)
      },
      {
        lbl: 'Night trial conversion', val: F.pp(trial.diff * 100, 2), cls: '',
        note: F.pct(trial.rate_treat * 100, 2) + ' vs ' + F.pct(trial.rate_control * 100, 2) + ' &middot; CI ' + ppCI(trial.ci_low * 100, trial.ci_high * 100) + ', p ' + F.pval(trial.p_value) + ' (n.s.)'
      }
    ];
    host.innerHTML = cards.map(function (c) {
      var color = c.cls === 'pos' ? 'var(--teal)' : (c.cls === 'neg' ? 'var(--red)' : 'var(--txt)');
      return '<div class="exp-card"><div class="lbl">' + c.lbl + '</div><div class="val" style="color:' + color + '">' + c.val + '</div><div class="note">' + c.note + '</div></div>';
    }).join('');
  }

  // ------------------------------------------------------------------ weekly novelty charts
  function renderWeeklyOrders() {
    var w = E.weekly;
    var x = w.map(function (r) { return 'W' + r.exp_week; });
    var ctrl = w.map(function (r) { return r.orders_per_customer_c; });
    var free = w.map(function (r) { return r.orders_per_customer_t; });
    var hc = w.map(function (r) {
      return '<b>Week ' + r.exp_week + ' &middot; control</b><br>' + F.num(r.night_orders_c) + ' night orders &middot; ' + F.num(r.night_active_c) + ' active customers<br>' + F.num(r.orders_per_customer_c, 4) + ' night orders/customer &middot; conv ' + F.pct(r.conv_c * 100, 2) + '<extra></extra>';
    });
    var hf = w.map(function (r) {
      return '<b>Week ' + r.exp_week + ' &middot; free delivery</b><br>' + F.num(r.night_orders_t) + ' night orders &middot; ' + F.num(r.night_active_t) + ' active customers<br>' + F.num(r.orders_per_customer_t, 4) + ' night orders/customer &middot; conv ' + F.pct(r.conv_t * 100, 2) + '<br><b>Diff ' + F.signedNum(r.orders_per_customer_diff, 4) + '</b> ' + numCI(r.orders_ci_low, r.orders_ci_high, 4) + ' &middot; lift ' + F.pct(r.night_orders_lift_pct, 1, true) + ' &middot; p ' + F.pval(r.orders_p) + '<extra></extra>';
    });
    var maxY = Math.max.apply(null, ctrl.concat(free));
    Z.plot('chartWeeklyOrders', [
      { type: 'bar', name: 'Control (₹25 night fee)', x: x, y: ctrl, marker: { color: C.amber, opacity: 0.9 }, customdata: hc, hovertemplate: '%{customdata}' },
      { type: 'bar', name: 'Free delivery (₹0 night fee)', x: x, y: free, marker: { color: C.blue, opacity: 0.86 }, customdata: hf, hovertemplate: '%{customdata}' }
    ], {
      barmode: 'group', bargap: 0.3, bargroupgap: 0.1, margin: { l: 58, r: 14, t: 42, b: 38 },
      showlegend: true, legend: { orientation: 'h', x: 0, y: 1.1, font: { size: 11, color: '#b6c4d9' }, bgcolor: 'rgba(0,0,0,0)' },
      xaxis: { type: 'category' },
      yaxis: { title: { text: 'Night orders / assigned customer', font: { size: 11, color: '#8fa3bf' } }, range: [0, maxY * 1.22] },
      annotations: w.map(function (r) {
        return {
          x: 'W' + r.exp_week, y: Math.max(r.orders_per_customer_c, r.orders_per_customer_t) + maxY * 0.045,
          text: F.pct(r.night_orders_lift_pct, 1, true), showarrow: false, font: { size: 10.5, color: r.exp_week >= 7 ? '#8fa3bf' : '#f6b23e' }
        };
      })
    });
  }

  function renderWeeklyCm() {
    var w = E.weekly;
    var x = w.map(function (r) { return 'W' + r.exp_week; });
    var ctrl = w.map(function (r) { return r.cm_per_customer_c; });
    var free = w.map(function (r) { return r.cm_per_customer_t; });
    var hc = w.map(function (r) { return '<b>Week ' + r.exp_week + ' &middot; control</b><br>Night CM ' + F.inr(r.cm_per_customer_c, 2) + ' per assigned customer<br>' + F.num(r.night_orders_c) + ' orders &middot; AOV ' + F.inr(r.aov_c, 0) + '<extra></extra>'; });
    var hf = w.map(function (r) { return '<b>Week ' + r.exp_week + ' &middot; free delivery</b><br>Night CM ' + F.inr(r.cm_per_customer_t, 2) + ' per assigned customer<br>' + F.num(r.night_orders_t) + ' orders &middot; AOV ' + F.inr(r.aov_t, 0) + '<extra></extra>'; });
    Z.plot('chartWeeklyCm', [
      { type: 'scatter', mode: 'lines+markers', name: 'Control', x: x, y: ctrl, line: { color: C.amber, width: 2.5 }, marker: { size: 6, color: C.amber }, customdata: hc, hovertemplate: '%{customdata}' },
      { type: 'scatter', mode: 'lines+markers', name: 'Free delivery', x: x, y: free, line: { color: C.blue, width: 2.5 }, marker: { size: 6, color: C.blue }, customdata: hf, hovertemplate: '%{customdata}' }
    ], {
      margin: { l: 58, r: 16, t: 30, b: 38 }, showlegend: true,
      legend: { orientation: 'h', x: 0, y: 1.12, font: { size: 11, color: '#b6c4d9' }, bgcolor: 'rgba(0,0,0,0)' },
      xaxis: { type: 'category' },
      yaxis: { title: { text: 'Night CM / assigned customer (₹)', font: { size: 11, color: '#8fa3bf' } }, tickprefix: '₹', zeroline: true, range: [-4.2, 0.7] }
    });
  }

  // ------------------------------------------------------------------ outcomes table
  function renderOutcomes() {
    var host = document.getElementById('expOutcomes');
    if (!host) return;
    var o = E.outcomes;
    var rows = [
      { key: 'night_trial_conversion', label: 'Night trial conversion (≥1 night order)', kind: 'rate' },
      { key: 'night_orders_per_customer', label: 'Night orders / assigned customer', kind: 'num', d: 3 },
      { key: 'any_order_conversion', label: 'Any-order conversion', kind: 'rate' },
      { key: 'total_orders_per_customer', label: 'Total orders / assigned customer', kind: 'num', d: 3 },
      { key: 'day_orders_per_customer', label: 'Day orders / assigned customer', kind: 'num', d: 3 },
      { key: 'night_gmv_per_customer', label: 'Night GMV / assigned customer', kind: 'money' },
      { key: 'night_cm_per_customer', label: 'Night CM / assigned customer', kind: 'money' },
      { key: 'day_cm_per_customer', label: 'Day CM / assigned customer', kind: 'money' },
      { key: 'total_cm_per_customer', label: 'Total CM / assigned customer', kind: 'money' },
      { key: 'night_orders_per_night_active_customer', label: 'Night orders / night-active customer', kind: 'num', d: 3 },
      { key: 'night_active_weeks_per_customer', label: 'Night-active weeks / customer', kind: 'num', d: 3 }
    ];
    var html = '<table class="data"><thead><tr><th>Outcome (8 weeks, ITT)</th><th>Control</th><th>Free delivery</th><th>Difference (95% CI)</th><th>p</th></tr></thead><tbody>';
    rows.forEach(function (r) {
      var v = o[r.key], ctrl, treat, diff, cls;
      if (r.kind === 'rate') {
        ctrl = F.pct(v.rate_control * 100, 2);
        treat = F.pct(v.rate_treat * 100, 2);
        diff = F.pp(v.diff * 100, 2) + ' <span class="mut">' + ppCI(v.ci_low * 100, v.ci_high * 100, 2) + '</span>';
        cls = sgnClass(v.diff);
      } else if (r.kind === 'money') {
        ctrl = F.inr(v.mean_control, 2);
        treat = F.inr(v.mean_treat, 2);
        diff = F.inrS(v.diff, 2) + ' <span class="mut">' + inrCI(v.ci_low, v.ci_high) + '</span>';
        cls = sgnClass(v.diff);
      } else {
        ctrl = F.num(v.mean_control, r.d || 3);
        treat = F.num(v.mean_treat, r.d || 3);
        diff = F.signedNum(v.diff, r.d || 3) + ' <span class="mut">' + numCI(v.ci_low, v.ci_high, r.d || 3) + '</span>';
        cls = sgnClass(v.diff);
      }
      html += '<tr><td>' + r.label + '</td><td>' + ctrl + '</td><td>' + treat + '</td><td class="' + cls + '">' + diff + '</td><td>' + F.pval(v.p_value) + '</td></tr>';
    });
    html += '</tbody></table>';
    host.innerHTML = html;
  }

  // ------------------------------------------------------------------ checks & scenarios
  function renderChecks() {
    var host = document.getElementById('expChecks');
    if (!host) return;
    var b0 = E.balance[0], b1 = E.balance[1], b2 = E.balance[2], b3 = E.balance[3];
    var m = E.manipulation_check;
    var freeNight = m.filter(function (r) { return r.experiment_group === 'free_delivery' && r.is_night; })[0];
    var ctrlNight = m.filter(function (r) { return r.experiment_group === 'control' && r.is_night; })[0];
    var raw = E.robustness.raw_uncleaned_night_orders_per_customer;
    var preAct = E.robustness.pre_active_customers;
    var perm = E.robustness.permutation_test;
    var aovW = E.robustness.aov_winsorised;
    var cup = E.cuped;
    var items = [
      ['ok', '<b>SRM / randomisation:</b> ' + F.num(E.srm.n_control) + ' control vs ' + F.num(E.srm.n_treat) + ' free delivery (χ² ' + F.num(E.srm.chi2, 2) + ', p ' + F.pval(E.srm.p_value) + '); city mix p ' + F.pval(E.city_balance.p_value) + '.'],
      ['warn', '<b>Balance:</b> pre-orders ' + b0.control_mean.toFixed(2) + ' vs ' + b0.treat_mean.toFixed(2) + ' (SMD ' + b0.smd.toFixed(3) + '); pre-AOV SMD ' + b1.smd.toFixed(3) + '; all |SMD| &lt; 0.05. Small imbalances: any pre-order (SMD ' + b2.smd.toFixed(3) + ', p ' + F.pval(b2.p_value) + ') and tenure (SMD ' + b3.smd.toFixed(3) + '); covariate-adjusted OLS gives the same answers.'],
      ['ok', '<b>Manipulation check:</b> ' + F.pct(freeNight.zero_fee_share * 100, 0) + ' of free-delivery night orders paid ₹0 (' + F.num(freeNight.orders) + '); ' + F.pct(ctrlNight.zero_fee_share * 100, 0) + ' of control night orders did (mean fee ' + F.inr(ctrlNight.mean_fee, 0) + '). Day fee ₹15 in both arms.'],
      ['warn', '<b>Power:</b> trial conversion MDE ' + F.num(E.mde_conv_pp, 2) + ' pp vs observed +0.35 pp → underpowered for trial; frequency MDE ' + F.num(E.robustness.power.mde_night_orders_per_customer, 3) + ' vs observed +0.0966 → well powered.'],
      ['ok', '<b>CUPED (pre-orders):</b> ' + F.signedNum(cup.diff, 4) + ' ' + numCI(cup.ci_low, cup.ci_high, 4) + ', p ' + F.pval(cup.p_value) + ' — identical to raw ITT. OLS with covariates: night orders +' + F.num(E.adjusted.night_orders.coef, 4) + ', total CM ' + F.inrS(E.adjusted.total_cm.coef, 2) + '.'],
      ['ok', '<b>Pre-active customers only:</b> night orders +' + F.num(preAct.diff, 4) + ' ' + numCI(preAct.ci_low, preAct.ci_high, 4) + ' (p ' + F.pval(preAct.p_value) + '). <b>Permutation test</b> (' + F.num(perm.n_permutations) + '): p &lt; 0.001.'],
      ['ok', '<b>AOV winsorised:</b> ' + F.inrS(aovW.diff, 2) + ' (CI ' + inrCI(aovW.ci_low, aovW.ci_high) + ', p ' + F.pval(aovW.p_value) + ') — no AOV effect is not outlier-driven.'],
      ['warn', '<b>Cleaning matters:</b> on raw uncleaned rows the night-order lift is only +' + F.num(raw.lift_pct, 1) + '% (vs +' + F.num(oLift(), 1) + '% clean): mixed UTC/IST and refund rows would have understated the experiment.']
    ];
    host.innerHTML = items.map(function (it) {
      return '<div class="check"><span class="' + it[0] + '">' + (it[0] === 'ok' ? '✓' : '!') + '</span><div>' + it[1] + '</div></div>';
    }).join('');
    function oLift() { return E.outcomes.night_orders_per_customer.rel_lift_pct; }
  }

  function renderScenarios() {
    var host = document.getElementById('expScenarios');
    if (!host) return;
    var short = {
      'A': 'A. Status quo (4 cities)',
      'B': 'B. ₹25 fee, 4 cities',
      'C': 'C. ₹25 fee, BLR + MUM only',
      'D': 'D. GUR + HYD only (as-is)',
      'E': 'E. BLR + MUM at ₹25 fee'
    };
    var html = '<table class="data"><thead><tr><th>56-night scenario</th><th>Orders</th><th>CM</th><th>CM / order</th></tr></thead><tbody>';
    E.scenarios.forEach(function (s) {
      var label = short[s.scenario.charAt(0)] || s.scenario;
      var cls = s.cm >= 0 ? 'pos' : 'neg';
      html += '<tr title="' + F.esc(s.scenario) + '"><td>' + label + '</td><td>' + F.num(s.orders) + '</td><td class="' + cls + '"><b>' + F.lakh(s.cm, 2, true) + '</b></td><td class="' + cls + '">' + F.inrS(s.cm_per_order, 2) + '</td></tr>';
    });
    html += '</tbody></table>';
    host.innerHTML = html;
  }

  // ------------------------------------------------------------------ store scorecard (Q5b definition)
  function computeStoreData() {
    var f = Z.makeFilter({ ignoreBand: true, nightOnly: true });
    var O = Z.O, N = Z.N, K = 2300, NSTORE = Z.NSTORE;
    var size = NSTORE * 56;
    var volN = new Int32Array(size), ctrlN = new Int32Array(size), poolN = new Int32Array(size);
    var ctrlCm = new Float64Array(size), poolCm25 = new Float64Array(size);
    var i;
    for (i = 0; i < N; i++) {
      if (O.status[i] !== 1 || O.hour[i] > 3) continue;
      if (f.city >= 0 && O.city[i] !== f.city) continue;
      if (f.week > 0 && O.week[i] !== f.week) continue;
      var si = O.store[i], key = si * 56 + O.day[i];
      var cm25pre = 0.22 * (O.gmv[i] + O.refund[i] - O.discount[i]) + 25 - 58 - 7;
      poolN[key]++; poolCm25[key] += cm25pre;
      if (O.grp[i] === 0) { ctrlN[key]++; ctrlCm[key] += cm25pre; }
      if (f.group < 0 || O.grp[i] === f.group) volN[key]++;
    }
    var rows = [], byStore = {}, totalStores = 0;
    for (var s = 0; s < NSTORE; s++) {
      if (!Z.STORE_NIGHT[s]) continue;
      if (f.city >= 0 && Z.STORE_CITY[s] !== f.city) continue;
      totalStores++;
      var orders = 0, activeNights = 0, benchSum = 0;
      var wkVol = new Float64Array(8), wkNights = new Float64Array(8);
      for (var d = 0; d < 56; d++) {
        var k = s * 56 + d, v = volN[k];
        if (v <= 0) continue;
        var bench = ctrlN[k] > 0 ? ctrlCm[k] / ctrlN[k] : (poolN[k] > 0 ? poolCm25[k] / poolN[k] : 0);
        orders += v; activeNights++; benchSum += bench;
        var w = Math.floor(d / 7);
        wkVol[w] += v; wkNights[w] += 1;
      }
      if (orders <= 0) continue;
      var cmPre = benchSum / activeNights;
      var opn = orders / activeNights;
      var storeCostPo = K / opn;
      var cm25 = cmPre - storeCostPo;
      var wkCmPo = [], wkCm = [];
      for (var ww = 0; ww < 8; ww++) {
        var wopn = wkNights[ww] > 0 ? wkVol[ww] / wkNights[ww] : NaN;
        var wcm = (wkVol[ww] > 0) ? (cmPre - K / wopn) : NaN;
        wkCmPo.push(wcm); wkCm.push(wkVol[ww] > 0 ? wkVol[ww] * cmPre - K * wkNights[ww] : 0);
      }
      var row = {
        si: s, store_id: Z.STORE_IDS[s], city: Z.CITY_NAMES[Z.STORE_CITY[s]], orders: orders, activeNights: activeNights,
        opn: opn, cmPre: cmPre, be: cmPre > 0 ? K / cmPre : NaN, storeCostPo: storeCostPo, cm25: cm25,
        wkVol: Array.prototype.slice.call(wkVol), wkNights: Array.prototype.slice.call(wkNights), wkCmPo: wkCmPo, wkCm: wkCm
      };
      rows.push(row); byStore[s] = row;
    }
    rows.sort(function (a, b) { return b.cm25 - a.cm25; });
    return { rows: rows, byStore: byStore, totalStores: totalStores };
  }

  function renderStoreDetail(data) {
    var title = document.getElementById('sdTitle'), sub = document.getElementById('sdSub'), stats = document.getElementById('sdStats');
    var r = data.byStore[Z.state.store];
    if (!r) {
      if (title) title.textContent = 'No night store in this cut';
      if (sub) sub.textContent = 'Adjust the city / week / experiment-group filters above.';
      if (stats) stats.innerHTML = '';
      return;
    }
    if (title) title.innerHTML = r.store_id + ' <span class="mut" style="font-weight:400;font-size:12.5px">&middot; ' + r.city + ' &middot; night-enabled</span>';
    var pos = r.cm25 > 0;
    if (sub) sub.innerHTML = (pos ? '<span class="pos"><b>Clears break-even</b></span>' : '<span class="neg"><b>Below break-even</b></span>') + ' at the ₹25-fee benchmark: CM before store ' + F.inr(r.cmPre, 2) + ' − store cost ' + F.inr(r.storeCostPo, 2) + ' = <b>' + F.inrS(r.cm25, 2) + '</b>/order over ' + F.num(r.activeNights) + ' active store-night' + (r.activeNights === 1 ? '' : 's') + '.';
    if (stats) {
      stats.innerHTML = [
        ['Night orders', F.num(r.orders)],
        ['Orders / store-night', F.num(r.opn, 1)],
        ['Break-even orders/night', F.num(r.be, 1)],
        ['CM before store @₹25', F.inr(r.cmPre, 2)],
        ['Store cost / order', F.inr(r.storeCostPo, 2)],
        ['CM / order @₹25 fee', '<span class="' + (pos ? 'pos' : 'neg') + '">' + F.inrS(r.cm25, 2) + '</span>']
      ].map(function (x) { return '<div class="sd-stat"><div class="s-l">' + x[0] + '</div><div class="s-v">' + x[1] + '</div></div>'; }).join('');
    }
    var x = WEEK_SHORT.slice();
    var y = r.wkVol.slice();
    var colors = r.wkCmPo.map(function (v) { return isNaN(v) ? 'rgba(148,163,184,.25)' : (v >= 0 ? C.teal : C.red); });
    var hover = y.map(function (v, i) {
      if (!r.wkNights[i]) return '<b>' + WEEK_SHORT[i] + '</b><br>No orders in this selection<extra></extra>';
      return '<b>' + r.store_id + ' &middot; ' + WEEK_SHORT[i] + '</b><br>' + F.num(v) + ' night orders over ' + F.num(r.wkNights[i]) + ' nights (' + F.num(v / r.wkNights[i], 1) + '/night)<br>CM at ₹25 fee: ' + F.inrS(r.wkCmPo[i], 2) + '/order (' + F.inrS(r.wkCm[i], 0) + ' total)<extra></extra>';
    });
    Z.plot('chartStoreDetail', [{
      type: 'bar', x: x, y: y, marker: { color: colors, opacity: 0.88 }, text: y.map(function (v) { return v ? F.num(v) : ''; }), textposition: 'outside', cliponaxis: false, textfont: { size: 10, color: '#c3d0e4' }, customdata: hover, hovertemplate: '%{customdata}'
    }], {
      margin: { l: 48, r: 10, t: 18, b: 32 },
      xaxis: { type: 'category' },
      yaxis: { title: { text: 'Night orders', font: { size: 10.5, color: '#8fa3bf' } }, rangemode: 'tozero' }
    });
  }

  function renderStoreTable() {
    var wrap = document.getElementById('storeTableWrap'), foot = document.getElementById('storeFoot');
    if (!wrap) return;
    var data = computeStoreData();
    Z._storeData = data;
    if (!data.rows.length) {
      wrap.innerHTML = '<div class="loading">No night orders in this selection.</div>';
      if (foot) foot.textContent = '';
      Z.state.store = null;
      renderStoreDetail(data);
      return;
    }
    if (Z.state.store === null || !data.byStore[Z.state.store]) Z.state.store = data.rows[0].si;
    var posCount = data.rows.filter(function (r) { return r.cm25 > 0; }).length;
    var html = '<table class="data"><thead><tr><th>Store</th><th>City</th><th>Night orders</th><th>Store-nights</th><th>Orders / night</th><th>CM before store @₹25</th><th>Store cost / order</th><th>CM / order @₹25 fee</th><th>Break-even orders/night</th><th>Verdict</th></tr></thead><tbody>';
    data.rows.forEach(function (r) {
      var pos = r.cm25 > 0;
      html += '<tr class="clickable' + (r.si === Z.state.store ? ' selected' : '') + '" data-store="' + r.si + '">' +
        '<td><b>' + r.store_id + '</b></td><td>' + r.city + '</td><td>' + F.num(r.orders) + '</td><td>' + F.num(r.activeNights) + '</td><td>' + F.num(r.opn, 1) + '</td><td>' + F.inr(r.cmPre, 2) + '</td><td>' + F.inr(r.storeCostPo, 2) + '</td>' +
        '<td class="' + (pos ? 'pos' : 'neg') + '"><b>' + F.inrS(r.cm25, 2) + '</b></td><td>' + F.num(r.be, 1) + '</td>' +
        '<td><span class="pill ' + (pos ? 'pos' : 'neg') + '">' + (pos ? 'Profitable' : 'Loses money') + '</span></td></tr>';
    });
    html += '</tbody></table>';
    wrap.innerHTML = html;
    if (foot) {
      foot.innerHTML = '<b>' + posCount + ' of ' + data.rows.length + '</b> night store' + (data.rows.length === 1 ? '' : 's') + ' clear the ₹25-fee break-even (' + (data.rows.length - posCount) + ' lose money). CM before store @₹25 uses the control arm\'s per-order economics on each active store-night (averaged across nights, as in Q5b); store cost is ₹2,300 per active store-night spread over the selected orders; break-even = ₹2,300 ÷ CM before store. With all filters cleared this reproduces the 8-of-16 store scorecard. Click a row for its weekly profile.';
    }
    if (!wrap._bound) {
      wrap.addEventListener('click', function (ev) {
        var tr = ev.target.closest ? ev.target.closest('tr[data-store]') : null;
        if (!tr) return;
        Z.state.store = +tr.getAttribute('data-store');
        renderStoreTable();
      });
      wrap._bound = true;
    }
    renderStoreDetail(data);
  }

  Z.renderExperimentStatic = function () {
    renderExpCards(); renderWeeklyOrders(); renderWeeklyCm(); renderOutcomes(); renderChecks(); renderScenarios();
  };
  Z.renderers.push(renderStoreTable);
  Z.renderStores = renderStoreTable;
  Z.computeStoreData = computeStoreData;
})();
