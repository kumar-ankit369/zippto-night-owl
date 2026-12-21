/* =====================================================================
   Zippto Night Owl — M2 unit-economics charts (hourly, waterfall, bands,
   city x fee-arm). All computed live from the filtered order arrays.
   ===================================================================== */
(function () {
  'use strict';
  var Z = window.ZD, F = Z.fmt, M = Z.M;
  var C = { red: '#f87171', teal: '#2dd4bf', amber: '#f6b23e', blue: '#60a5fa', violet: '#a78bfa', grid: 'rgba(148,163,184,.10)' };
  var SHORT_BANDS = ['Night\n00–04', 'Morning\n06–12', 'Afternoon\n12–16', 'Evening\n16–20', 'Late\n20–24'];

  // ------------------------------------------------------------------ hourly CM
  function renderHourly() {
    var s = Z.baseAgg({ ignoreBand: true });
    var hours = [], cm = [], colors = [], hover = [];
    var nightLo = Infinity, nightHi = -Infinity, dayBest = -Infinity, dayBestH = -1;
    for (var h = 0; h < 24; h++) {
      var b = s.byHour[h];
      if (!b.n) continue;
      var cmPo = b.cm / b.n;
      hours.push(h < 10 ? '0' + h : '' + h);
      cm.push(cmPo);
      colors.push(h <= 3 ? C.red : (h >= 20 ? C.amber : C.teal));
      hover.push({
        orders: F.num(b.n), aov: F.inr(b.gmv / b.n, 0), netrev: F.inr(b.netRev / b.n, 2, true),
        rider: F.inr(b.rider / b.n, 2), pkg: F.inr(b.pkg / b.n, 2), store: F.inr(b.storeCost / b.n, 2),
        cm: F.inrS(cmPo, 2)
      });
      if (h <= 3) { nightLo = Math.min(nightLo, cmPo); nightHi = Math.max(nightHi, cmPo); }
      else if (cmPo > dayBest) { dayBest = cmPo; dayBestH = h; }
    }
    Z.plot('chartHourly', [{
      type: 'bar', x: hours, y: cm, marker: { color: colors, opacity: 0.9, line: { width: 0 } },
      customdata: hover,
      hovertemplate: '<b>%{x}:00 IST</b> &middot; CM %{customdata.cm}/order<br>Orders %{customdata.orders} &middot; AOV %{customdata.aov}<br>Net revenue %{customdata.netrev} &middot; rider %{customdata.rider} &middot; packaging %{customdata.pkg}<br>Store cost %{customdata.store}<extra></extra>'
    }], {
      xaxis: { type: 'category', title: { text: 'Hour of day (IST)', font: { size: 11, color: '#8fa3bf' } }, tickangle: 0 },
      yaxis: { title: { text: 'CM / order (₹)', font: { size: 11, color: '#8fa3bf' } }, tickprefix: '₹', zeroline: true }
    });
    var foot = document.getElementById('hourlyFoot');
    if (foot) {
      if (!hours.length) { foot.textContent = 'No delivered orders match these filters.'; return; }
      var parts = [];
      if (isFinite(nightLo)) parts.push('Night hours <b>00–03</b>: ' + F.inr(nightLo, 2) + ' to ' + F.inr(nightHi, 2) + ' per order (rider ₹58 + store cost).');
      parts.push('Hours <b>04–05</b> have no delivered orders (service closed).');
      if (dayBestH >= 0) parts.push('Best daypart hour: <b>' + (dayBestH < 10 ? '0' : '') + dayBestH + ':00</b> at <b>' + F.inrS(dayBest, 2) + '</b>/order.');
      foot.innerHTML = parts.join(' ');
    }
  }

  // ------------------------------------------------------------------ waterfall
  function renderWaterfall() {
    var s = Z.baseAgg();
    var host = document.getElementById('chartWaterfall');
    var foot = document.getElementById('waterfallFoot');
    if (!s.nDel) {
      if (window.Plotly && host) Plotly.purge(host);
      if (host) host.innerHTML = '<div class="loading">No delivered orders match these filters.</div>';
      if (foot) foot.textContent = '';
      return;
    }
    var gmvPo = s.aov, refPo = s.refund / s.nDel, discPo = s.discount / s.nDel;
    var ngmvPo = s.ngmvPo, commPo = 0.22 * (ngmvPo - discPo), feePo = s.fee / s.nDel;
    var nrPo = s.netRevPo, riderPo = s.rider / s.nDel, pkgPo = s.pkg / s.nDel, storePo = s.storePo, cmPo = s.cmPo;
    var x = ['GMV', 'Refunds', 'Discounts', '22% commission', 'Delivery fee', 'Net revenue', 'Rider', 'Packaging', 'Store cost', 'CM / order'];
    var y = [gmvPo, refPo, -discPo, commPo, feePo, nrPo, -riderPo, -pkgPo, -storePo, cmPo];
    var measure = ['absolute', 'relative', 'relative', 'relative', 'relative', 'total', 'relative', 'relative', 'relative', 'total'];
    var txt = y.map(function (v, i) {
      if (i === 0 || i === 5 || i === 9) return F.inrS(v, Math.abs(v) >= 100 ? 0 : 1);
      return (v < 0 ? '−' : '+') + '₹' + Math.abs(v).toLocaleString('en-IN', { maximumFractionDigits: Math.abs(v) >= 100 ? 0 : 1 });
    });
    var hover = x.map(function (label, i) {
      return '<b>' + label + '</b>: ' + F.inrS(y[i], 2) + ' per order';
    });
    Z.plot('chartWaterfall', [{
      type: 'waterfall', x: x, y: y, measure: measure, text: txt, textposition: 'outside', cliponaxis: false,
      textfont: { size: 10.5, color: '#c3d0e4' }, customdata: hover,
      hovertemplate: '%{customdata}<extra></extra>',
      increasing: { marker: { color: C.teal } }, decreasing: { marker: { color: C.red } },
      totals: { marker: { color: C.blue } },
      connector: { line: { color: 'rgba(148,163,184,.35)', width: 1, dash: 'dot' } }
    }], {
      margin: { l: 50, r: 10, t: 26, b: 62 },
      xaxis: { type: 'category', tickangle: -32, tickfont: { size: 10.2, color: '#8fa3bf' } },
      yaxis: { title: { text: '₹ per order', font: { size: 11, color: '#8fa3bf' } }, tickprefix: '₹', zeroline: true },
      waterfallgap: 0.32
    });
    if (foot) {
      foot.innerHTML = 'Scope: <b>' + F.num(s.nDel) + '</b> delivered orders. Start GMV <b>' + F.inr(gmvPo, 0) + '</b> → net revenue <b>' + F.inr(nrPo, 2) + '</b> → contribution margin <b>' + F.inrS(cmPo, 2) + '</b>/order (' + F.pct(nrPo ? cmPo / nrPo * 100 : NaN, 1, true) + ' of net revenue, ' + F.pct(gmvPo ? cmPo / gmvPo * 100 : NaN, 1, true) + ' of GMV).';
    }
  }

  // ------------------------------------------------------------------ bands
  function renderBands() {
    var s = Z.baseAgg({ ignoreBand: true });
    var labels = [], cm = [], colors = [], hovers = [], counts = [];
    var selBand = Z.state.band === 'all' ? -1 : +Z.state.band;
    var nightVal = null, dayVals = [];
    for (var b = 0; b < 5; b++) {
      var k = s.byBand[b];
      labels.push(SHORT_BANDS[b]);
      counts.push(k.n);
      if (!k.n) { cm.push(null); colors.push('rgba(148,163,184,.25)'); hovers.push({ orders: '0', cm: '—' }); continue; }
      var v = k.cm / k.n;
      cm.push(v);
      colors.push(v < 0 ? C.red : C.teal);
      hovers.push({
        orders: F.num(k.n), cm: F.inrS(v, 2), aov: F.inr(k.gmv / k.n, 0), netrev: F.inrS(k.netRev / k.n, 2),
        rider: F.inr(k.rider / k.n, 2), pkg: F.inr(k.pkg / k.n, 2), store: F.inr(k.storeCost / k.n, 2)
      });
      if (b === 0) nightVal = v; else dayVals.push(v);
    }
    var texts = cm.map(function (v) { return v === null ? '' : F.inrS(v, 2); });
    var markerLine = { color: labels.map(function (_, i) { return i === selBand ? C.amber : 'rgba(0,0,0,0)'; }), width: labels.map(function (_, i) { return i === selBand ? 2.5 : 0; }) };
    var lo = Math.min.apply(null, cm.filter(function (v) { return v !== null; }).concat([0]));
    var hi = Math.max.apply(null, cm.filter(function (v) { return v !== null; }).concat([0]));
    var pad = Math.max(8, (hi - lo) * 0.16);
    Z.plot('chartBands', [{
      type: 'bar', x: labels, y: cm, marker: { color: colors, opacity: 0.82, line: markerLine },
      text: texts, textposition: 'outside', cliponaxis: false, textfont: { size: 11, color: '#dbe5f3' },
      customdata: hovers,
      hovertemplate: '<b>%{x}</b><br>CM %{customdata.cm}/order &middot; %{customdata.orders} orders<br>Net revenue %{customdata.netrev} &middot; AOV %{customdata.aov}<br>Rider %{customdata.rider} &middot; packaging %{customdata.pkg} &middot; store cost %{customdata.store}<extra></extra>'
    }], {
      margin: { l: 54, r: 12, t: 26, b: 48 },
      xaxis: { type: 'category', tickfont: { size: 10.5 } },
      yaxis: { title: { text: 'CM / order (₹)', font: { size: 11, color: '#8fa3bf' } }, tickprefix: '₹', zeroline: true, range: [lo - pad, hi + pad] }
    });
  }

  // ------------------------------------------------------------------ night CM by city x fee arm
  function renderCityArm() {
    var s = Z.baseAgg({ ignoreBand: true, band: 0, nightOnly: true });
    var cities = Z.CITY_NAMES;
    var labels = [], ctrl = [], free = [], hovC = [], hovF = [], ctrlN = [], freeN = [];
    var ctrlPositive = 0, freePositive = 0, ctrlShown = 0, freeShown = 0;
    for (var ci = 0; ci < 4; ci++) {
      if (Z.state.city !== 'all' && +Z.state.city !== ci) continue;
      var c = s.byCityArm[ci * 2], f = s.byCityArm[ci * 2 + 1];
      labels.push(cities[ci]);
      ctrlN.push(c.n); freeN.push(f.n);
      if (c.n) {
        var cv = c.cm / c.n; ctrl.push(cv); ctrlShown++; if (cv > 0) ctrlPositive++;
        hovC.push('<b>' + cities[ci] + ' &middot; control (₹25 fee)</b><br>CM ' + F.inrS(cv, 2) + '/order &middot; ' + F.num(c.n) + ' orders<br>Net revenue ' + F.inrS(c.netRev / c.n, 2) + ' &middot; rider ₹58 &middot; store cost ' + F.inr(c.storeCost / c.n, 2) + '<extra></extra>');
      } else { ctrl.push(null); hovC.push('<b>' + cities[ci] + ' &middot; control</b><br>No night orders in this selection<extra></extra>'); }
      if (f.n) {
        var fv = f.cm / f.n; free.push(fv); freeShown++; if (fv > 0) freePositive++;
        hovF.push('<b>' + cities[ci] + ' &middot; free delivery (₹0 fee)</b><br>CM ' + F.inrS(fv, 2) + '/order &middot; ' + F.num(f.n) + ' orders<br>Net revenue ' + F.inrS(f.netRev / f.n, 2) + ' &middot; rider ₹58 &middot; store cost ' + F.inr(f.storeCost / f.n, 2) + '<extra></extra>');
      } else { free.push(null); hovF.push('<b>' + cities[ci] + ' &middot; free delivery</b><br>No night orders in this selection<extra></extra>'); }
    }
    var all = ctrl.concat(free).filter(function (v) { return v !== null; });
    var lo = Math.min.apply(null, all.concat([0])), hi = Math.max.apply(null, all.concat([0]));
    var pad = Math.max(10, (hi - lo) * 0.16);
    var traces = [
      {
        type: 'bar', name: 'Control (₹25 fee)', x: labels, y: ctrl,
        marker: { color: C.amber, opacity: 0.9 }, customdata: hovC, hovertemplate: '%{customdata}<extra></extra>',
        text: ctrl.map(function (v) { return v === null ? '' : F.inrS(v, 1); }), textposition: 'outside', cliponaxis: false, textfont: { size: 10.5, color: '#f3d9a4' }
      },
      {
        type: 'bar', name: 'Free delivery (₹0 fee)', x: labels, y: free,
        marker: { color: C.blue, opacity: 0.85 }, customdata: hovF, hovertemplate: '%{customdata}<extra></extra>',
        text: free.map(function (v) { return v === null ? '' : F.inrS(v, 1); }), textposition: 'outside', cliponaxis: false, textfont: { size: 10.5, color: '#a9c9f7' }
      }
    ];
    Z.plot('chartCityArm', traces, {
      barmode: 'group', bargap: 0.3, bargroupgap: 0.12,
      margin: { l: 56, r: 12, t: 30, b: 42 },
      showlegend: true,
      legend: { orientation: 'h', x: 0, y: 1.12, font: { size: 11, color: '#b6c4d9' }, bgcolor: 'rgba(0,0,0,0)' },
      xaxis: { type: 'category' },
      yaxis: { title: { text: 'Night CM / order (₹)', font: { size: 11, color: '#8fa3bf' } }, tickprefix: '₹', zeroline: true, range: [lo - pad, hi + pad] }
    });
    var foot = document.getElementById('cityArmFoot');
    if (foot) {
      if (!labels.length || !(ctrlShown + freeShown)) { foot.textContent = 'No night orders match these filters.'; return; }
      foot.innerHTML = 'At the <b>₹25</b> fee the control arm is CM-positive in <b>' + ctrlPositive + ' of ' + ctrlShown + '</b> cities shown; free delivery is positive in <b>' + freePositive + ' of ' + freeShown + '</b> (all night orders pay a ₹58 rider surcharge and night store cost).';
    }
  }

  Z.renderers.push(renderHourly, renderWaterfall, renderBands, renderCityArm);
  Z.renderEconomics = function () { renderHourly(); renderWaterfall(); renderBands(); renderCityArm(); };
})();
