/* =====================================================================
   Zippto Night Owl — bonus: 4-week night-demand forecast + day-halo table.
   ===================================================================== */
(function () {
  'use strict';
  var Z = window.ZD, F = Z.fmt, M = Z.M;
  var C = { red: '#f87171', teal: '#2dd4bf', amber: '#f6b23e', blue: '#60a5fa' };
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var DOW = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  function dateFromIso(s) {
    var p = s.split('-');
    return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2]));
  }
  function addDays(d, n) { return new Date(d.getTime() + n * 86400000); }
  function shortDate(d) { return d.getUTCDate() + ' ' + MONTHS[d.getUTCMonth()]; }

  function renderForecastChart() {
    // Overall actuals: all cities, all weeks, both arms, night delivered.
    var all = Z.aggregate({ city: -1, week: 0, group: -1, store: -1, band: 0, ignoreBand: true, nightOnly: true });
    var launch = dateFromIso(M.launch); // 2026-09-28
    var xA = [], yA = [], hA = [];
    for (var d = 0; d < 56; d++) {
      xA.push(d); yA.push(all.byDayNight[d]);
      hA.push(shortDate(addDays(launch, d)));
    }
    var fd = M.forecast_daily || [];
    var xF = [], yF = [], lo80 = [], hi80 = [], lo95 = [], hi95 = [], hF = [];
    fd.forEach(function (r, i) {
      var dt = dateFromIso(r.date);
      xF.push(56 + i); yF.push(r.forecast_orders);
      lo80.push(r.lo80); hi80.push(r.hi80); lo95.push(r.lo95); hi95.push(r.hi95);
      hF.push(shortDate(dt) + ' (' + DOW[(dt.getUTCDay() + 6) % 7] + ')');
    });
    var ticks = [0, 7, 14, 21, 28, 35, 42, 49, 56, 63, 70, 77, 83];
    var ticktext = ticks.map(function (t) { return shortDate(addDays(launch, t)); });
    var maxY = Math.max.apply(null, yA.concat(hi95)) * 1.08;

    var traces = [
      { type: 'scatter', mode: 'lines', x: xF, y: lo95, line: { width: 0 }, hoverinfo: 'skip', showlegend: false },
      { type: 'scatter', mode: 'lines', x: xF, y: hi95, line: { width: 0 }, fill: 'tonexty', fillcolor: 'rgba(96,165,250,.11)', name: '95% interval', hoverinfo: 'skip', showlegend: true },
      { type: 'scatter', mode: 'lines', x: xF, y: lo80, line: { width: 0 }, hoverinfo: 'skip', showlegend: false },
      { type: 'scatter', mode: 'lines', x: xF, y: hi80, line: { width: 0 }, fill: 'tonexty', fillcolor: 'rgba(96,165,250,.18)', name: '80% interval', hoverinfo: 'skip', showlegend: true },
      {
        type: 'scatter', mode: 'lines', name: 'Actual (last 8 weeks)', x: xA, y: yA, line: { color: C.teal, width: 2 },
        customdata: hA, hovertemplate: '<b>%{customdata}</b> &middot; actual<br>%{y:.0f} night orders<extra></extra>'
      },
      {
        type: 'scatter', mode: 'lines', name: 'Forecast (28 nights)', x: xF, y: yF, line: { color: C.amber, width: 2.6, dash: 'dot' },
        customdata: hF, hovertemplate: '<b>%{customdata}</b> &middot; forecast<br>%{y:.1f} night orders<br>95% CI: %{customdata[1]:.0f}–%{customdata[2]:.0f}<extra></extra>'
      }
    ];
    // attach CI to customdata for forecast hover
    traces[5].customdata = fd.map(function (r, i) { return [hF[i], r.lo95, r.hi95]; });
    // shapes: boundary line between actual and forecast
    Z.plot('chartForecast', traces, {
      margin: { l: 52, r: 14, t: 34, b: 44 }, showlegend: false,
      xaxis: { tickmode: 'array', tickvals: ticks, ticktext: ticktext, range: [-1, 84], showgrid: false },
      yaxis: { title: { text: 'Night orders per night', font: { size: 11, color: '#8fa3bf' } }, range: [0, maxY] },
      shapes: [{ type: 'line', x0: 55.5, x1: 55.5, y0: 0, y1: 1, yref: 'paper', line: { color: 'rgba(148,163,184,.45)', width: 1, dash: 'dash' } }],
      annotations: [
        { x: 28, y: 1.045, yref: 'paper', text: '← Actual: 56 nights (28 Sep – 22 Nov)', showarrow: false, font: { size: 10.5, color: '#8fa3bf' }, xanchor: 'center' },
        { x: 70, y: 1.045, yref: 'paper', text: 'Forecast: 28 nights (23 Nov – 20 Dec) →', showarrow: false, font: { size: 10.5, color: '#f6b23e' }, xanchor: 'center' }
      ]
    });
  }

  function renderForecastTable() {
    var host = document.getElementById('forecastTable');
    if (!host) return;
    var fw = M.forecast_weekly || [];
    var weekLabels = ['Week 1 · 23–29 Nov', 'Week 2 · 30 Nov–6 Dec', 'Week 3 · 7–13 Dec', 'Week 4 · 14–20 Dec'];
    var totalRow = null;
    var html = '<table class="data"><thead><tr><th>Period</th><th>Forecast orders</th><th>80% CI</th><th>95% CI</th></tr></thead><tbody>';
    var cityRows = [];
    fw.forEach(function (r) {
      if (r.level === 'Total') {
        var isTotal = r.period.indexOf('4-week total') === 0;
        if (isTotal) totalRow = r; else {
          var idx = parseInt(r.period.replace('Week ', ''), 10) - 1;
          html += '<tr><td>' + (weekLabels[idx] || r.period) + '</td><td><b>' + F.num(r.forecast_orders) + '</b></td><td class="mut">' + F.num(r.lo80) + '–' + F.num(r.hi80) + '</td><td class="mut">' + F.num(r.lo95) + '–' + F.num(r.hi95) + '</td></tr>';
        }
      } else cityRows.push(r);
    });
    if (totalRow) {
      html += '<tr style="background:rgba(246,178,62,.08)"><td><b>4-week total</b></td><td><b class="amb">' + F.num(totalRow.forecast_orders) + '</b></td><td>' + F.num(totalRow.lo80) + '–' + F.num(totalRow.hi80) + '</td><td>' + F.num(totalRow.lo95) + '–' + F.num(totalRow.hi95) + '</td></tr>';
    }
    cityRows.forEach(function (r) {
      html += '<tr><td class="mut">&nbsp;&nbsp;' + r.level + '</td><td>' + F.num(r.forecast_orders) + '</td><td class="mut">' + F.num(r.lo80) + '–' + F.num(r.hi80) + '</td><td class="mut">' + F.num(r.lo95) + '–' + F.num(r.hi95) + '</td></tr>';
    });
    html += '</tbody></table>';
    host.innerHTML = html;

    var foot = document.getElementById('forecastFoot');
    if (foot && totalRow) {
      foot.innerHTML = '4-week total <b>' + F.num(totalRow.forecast_orders) + '</b> night orders (95% CI <b>' + F.num(totalRow.lo95) + '–' + F.num(totalRow.hi95) + '</b>; 80% CI ' + F.num(totalRow.lo80) + '–' + F.num(totalRow.hi80) + ') &middot; weekly run-rate ~' + F.num(totalRow.forecast_orders / 4) + ' orders, drifting −0.9%/week. Model: level (last 4 weeks = 510.0) × day-of-week factor × damped log-linear trend (−0.88%/week, φ = 0.8). Excludes holidays; assumes 16 stores and steady-state free-delivery mix.';
    }
    var bt = document.getElementById('forecastBacktest');
    if (bt) {
      var b = M.forecast.backtest;
      var cityTxt = b.city.map(function (c) { return c.city.slice(0, 3).toUpperCase() + ' ' + F.num(c.backtest_mape_pct, 1) + '%'; }).join(', ');
      bt.innerHTML = 'Backtest (train ≤ 8 Nov → test 9–22 Nov, 14 nights): <b>MAPE ' + F.num(b.mape_pct, 2) + '%</b> vs seasonal-naive ' + F.num(b.seasonal_naive_mape_pct, 2) + '% and flat-mean ' + F.num(b.flat_mean_mape_pct, 2) + '%; bias ' + F.signedNum(b.bias_orders_per_night, 1) + ' orders/night; daily 95% interval coverage ' + F.num(b.interval_95_coverage_daily * 100, 0) + '% (80%: ' + F.num(b.interval_80_coverage_daily * 100, 1) + '%). City 4-week backtest MAPE: ' + cityTxt + '.';
    }
  }

  function renderHaloTable() {
    var host = document.getElementById('haloTable');
    if (!host) return;
    var labels = [
      '1. Post-launch day orders / customer (descriptive)',
      '2. Pre-launch day orders / customer (selection check)',
      '3. Night users: day orders, pre → post change',
      '4. Other customers: day orders, pre → post change',
      '5. Raw DiD: night users vs others (day orders)',
      '6. Matched DiD (pre-order deciles)',
      '7. TWFE: weeks WITH vs WITHOUT a night order',
      '8. TWFE: day orders per extra night order in week',
      '9. Experiment: day orders / customer (causal)',
      '10. Experiment: day CM / customer, ₹ (causal)'
    ];
    var html = '<table class="data"><thead><tr><th style="white-space:normal">Lens</th><th>Night users</th><th>Others</th><th>Difference (95% CI)</th><th>p</th></tr></thead><tbody>';
    M.halo.forEach(function (r, i) {
      var money = (i === 9);
      function val(v) { return F.isNum(v) ? (money ? F.inr(v, 2) : F.num(v, 3)) : '—'; }
      var c1 = val(r.night_users), c2 = val(r.others), diff = '—', cls = 'mut';
      if (F.isNum(r.diff)) {
        if (money) diff = '<span class="' + (r.diff < 0 ? 'neg' : 'pos') + '">' + F.inrS(r.diff, 2) + '</span>';
        else diff = '<span class="' + (r.diff < 0 ? 'neg' : 'pos') + '">' + F.signedNum(r.diff, 4) + '</span>';
        if (F.isNum(r.ci_low) && F.isNum(r.ci_high)) {
          diff += ' <span class="mut">' + (money ? '[' + F.inrS(r.ci_low, 2) + ', ' + F.inrS(r.ci_high, 2) + ']' : '[' + F.signedNum(r.ci_low, 4) + ', ' + F.signedNum(r.ci_high, 4) + ']') + '</span>';
        }
      }
      html += '<tr><td style="white-space:normal;min-width:240px">' + labels[i] + '</td><td>' + c1 + '</td><td>' + c2 + '</td><td>' + diff + '</td><td>' + F.pval(r.p_value) + '</td></tr>';
    });
    html += '</tbody></table>';
    host.innerHTML = html;
  }

  Z.renderBonusStatic = function () {
    renderForecastChart(); renderForecastTable(); renderHaloTable();
  };
})();
