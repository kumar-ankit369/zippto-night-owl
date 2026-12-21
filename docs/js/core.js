/* =====================================================================
   Zippto Night Owl — core: decode, filters, aggregation, formatting.
   All order-level numbers are computed in the browser from typed arrays
   built by dashboard/build_static.py. Shared by every dashboard module.
   ===================================================================== */
(function () {
  'use strict';

  var D = window.ZIPPTO_DATA;
  if (!D) {
    document.addEventListener('DOMContentLoaded', function () {
      document.body.insertAdjacentHTML('afterbegin', '<p style="padding:30px;color:#f87171">Data bundle failed to load (docs/data/orders_bundle.js).</p>');
    });
    return;
  }
  var M = D.meta, K = M.constants;
  var CITY_NAMES = M.cities;
  var N = D.orders.n;
  var NCUST = D.customers.n;
  var STORE_IDS = M.store_ids, NSTORE = STORE_IDS.length;
  var STORE_CITY = new Uint8Array(NSTORE), STORE_NIGHT = new Uint8Array(NSTORE);
  var storeById = {};
  D.stores.forEach(function (s) { storeById[s.store_id] = s; });
  STORE_IDS.forEach(function (id, i) {
    var s = storeById[id];
    STORE_CITY[i] = CITY_NAMES.indexOf(s.city);
    STORE_NIGHT[i] = s.night_enabled ? 1 : 0;
  });

  // ------------------------------------------------------------------ decode
  function decode(info) {
    var bin = atob(info.b64);
    var bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    switch (info.dtype) {
      case 'u1': return bytes;
      case '<u2': return new Uint16Array(bytes.buffer, 0, bytes.length >> 1);
      case '<u4': return new Uint32Array(bytes.buffer, 0, bytes.length >> 2);
      case '<f4': return new Float32Array(bytes.buffer, 0, bytes.length >> 2);
      default: throw new Error('unknown dtype ' + info.dtype);
    }
  }
  var O = {}, CU = {};
  Object.keys(D.orders).forEach(function (k) { if (k !== 'n') O[k] = decode(D.orders[k]); });
  Object.keys(D.customers).forEach(function (k) { if (k !== 'n') CU[k] = decode(D.customers[k]); });

  // ------------------------------------------------------------------ state
  var state = { city: 'all', band: 'all', week: 'all', group: 'all', store: null };

  function makeFilter(extra) {
    var f = {
      city: state.city === 'all' ? -1 : +state.city,
      band: state.band === 'all' ? -1 : +state.band,
      week: state.week === 'all' ? 0 : +state.week,
      group: state.group === 'all' ? -1 : +state.group,
      store: -1,
      nightOnly: false,
      ignoreBand: false
    };
    if (extra) for (var k in extra) f[k] = extra[k];
    return f;
  }

  function passes(i, f) {
    if (f.city >= 0 && O.city[i] !== f.city) return false;
    if (f.week > 0 && O.week[i] !== f.week) return false;
    if (f.group >= 0 && O.grp[i] !== f.group) return false;
    if (f.store >= 0 && O.store[i] !== f.store) return false;
    if (f.nightOnly && O.hour[i] > 3) return false;
    if (!f.ignoreBand && f.band >= 0 && O.band[i] !== f.band) return false;
    return true;
  }

  // ------------------------------------------------------------------ aggregate
  function newBucket() {
    return { n: 0, gmv: 0, refund: 0, discount: 0, fee: 0, netRev: 0, rider: 0, pkg: 0, storeCost: 0, cmPre: 0, cm: 0 };
  }
  function newStoreBucket() {
    var b = newBucket();
    b.cmPre25 = 0; b.cm25 = 0; b.fee25 = 0; b.sn = 0; b.nCanc = 0; b.activeNights = 0;
    return b;
  }
  function addTo(a, gmv, ref, disc, fee, netRev, rider, pkg, sc, cmPre, cm) {
    a.n++; a.gmv += gmv; a.refund += ref; a.discount += disc; a.fee += fee; a.netRev += netRev;
    a.rider += rider; a.pkg += pkg; a.storeCost += sc; a.cmPre += cmPre; a.cm += cm;
  }

  function aggregate(f) {
    var sn = new Int32Array(NSTORE * 56);
    var i;
    // First pass: delivered night orders per store-night for the selection.
    for (i = 0; i < N; i++) {
      if (O.status[i] !== 1 || O.hour[i] > 3) continue;
      if (!passes(i, f)) continue;
      sn[O.store[i] * 56 + O.day[i]]++;
    }

    var byBand = [], byHour = [], byCity = [], byStore = [], byCityArm = [];
    var b, c;
    for (b = 0; b < 6; b++) byBand.push(newBucket());
    for (b = 0; b < 24; b++) byHour.push(newBucket());
    for (b = 0; b < 4; b++) byCity.push(newBucket());
    for (b = 0; b < NSTORE; b++) byStore.push(newStoreBucket());
    for (b = 0; b < 8; b++) byCityArm.push(newBucket());

    var nAll = 0, nDel = 0, nCanc = 0, nNight = 0, nDay = 0, nNightCanc = 0;
    var gmv = 0, refund = 0, discount = 0, fee = 0, netGmv = 0, netRev = 0, rider = 0, pkg = 0, storeCost = 0, cmPre = 0, cm = 0;
    var nightCm = 0, nightGmv = 0, dayCm = 0, nightNRev = 0, nightCanc = 0;
    var refundOrders = 0, onTime = 0, onTimeN = 0, delMinSum = 0, promSum = 0;
    var custCounts = new Int32Array(NCUST);
    var byDayNight = new Float64Array(56), byDayDel = new Float64Array(56), byDayGmv = new Float64Array(56);
    var byHourN = new Float64Array(24);

    for (i = 0; i < N; i++) {
      if (!passes(i, f)) continue;
      nAll++;
      var st = O.status[i], h = O.hour[i], ci = O.city[i], grp = O.grp[i], band = O.band[i], si = O.store[i], di = O.day[i];
      if (st !== 1) {
        nCanc++;
        if (h <= 3) { nNightCanc++; byStore[si].nCanc++; }
        continue;
      }
      var g = O.gmv[i], rf = O.refund[i], dc = O.discount[i], fe = O.fee[i];
      var ng = g + rf;
      var nr = 0.22 * (ng - dc) + fe;
      var rd = O.rider[i], pk = 7;
      var sc = 0;
      if (h <= 3) { var cnt = sn[si * 56 + di]; sc = cnt > 0 ? 2300 / cnt : 0; }
      var cp = nr - rd - pk;
      var cmo = cp - sc;

      nDel++;
      if (h <= 3) { nNight++; nightCm += cmo; nightGmv += g; nightNRev += nr; } else { nDay++; dayCm += cmo; }
      gmv += g; refund += rf; discount += dc; fee += fe; netGmv += ng; netRev += nr;
      rider += rd; pkg += pk; storeCost += sc; cmPre += cp; cm += cmo;
      if (rf < 0) refundOrders++;
      var dm = O.delMin[i], pr = O.prom[i];
      if (dm < 200) { onTimeN++; delMinSum += dm; promSum += pr; if (dm <= pr) onTime++; }
      custCounts[O.cust[i]]++;
      byDayDel[di]++; byDayGmv[di] += g;
      byHourN[h]++;
      addTo(byBand[band], g, rf, dc, fe, nr, rd, pk, sc, cp, cmo);
      addTo(byHour[h], g, rf, dc, fe, nr, rd, pk, sc, cp, cmo);
      addTo(byCity[ci], g, rf, dc, fe, nr, rd, pk, sc, cp, cmo);
      if (h <= 3) {
        byDayNight[di]++;
        addTo(byCityArm[ci * 2 + grp], g, rf, dc, fe, nr, rd, pk, sc, cp, cmo);
        var sb = byStore[si];
        addTo(sb, g, rf, dc, fe, nr, rd, pk, sc, cp, cmo);
        var nr25 = 0.22 * (ng - dc) + 25;
        var cp25 = nr25 - rd - pk;
        sb.fee25 += 25; sb.cmPre25 += cp25; sb.cm25 += cp25 - sc;
      }
    }

    // store-night counts for stores (active store-nights in selection) and day-index lists
    var activeNightsByStore = new Int32Array(NSTORE), nightsByStore = [];
    for (var s = 0; s < NSTORE; s++) {
      var nights = [];
      for (var d = 0; d < 56; d++) {
        var k = sn[s * 56 + d];
        if (k > 0) { activeNightsByStore[s]++; nights.push([d, k]); }
      }
      byStore[s].activeNights = activeNightsByStore[s];
      nightsByStore.push(nights);
    }

    var activeCust = 0, repeatCust = 0, nightCust = 0;
    // Cust-level repeat: 2+ delivered orders in selection. One pass over custCounts.
    for (i = 0; i < NCUST; i++) if (custCounts[i] > 0) { activeCust++; if (custCounts[i] >= 2) repeatCust++; }

    var nightShare = nDel > 0 ? nNight / nDel * 100 : NaN;
    return {
      f: f, nAll: nAll, nDel: nDel, nCanc: nCanc, nNight: nNight, nDay: nDay, nNightCanc: nNightCanc,
      gmv: gmv, refund: refund, discount: discount, fee: fee, netGmv: netGmv, netRev: netRev,
      rider: rider, pkg: pkg, storeCost: storeCost, cmPre: cmPre, cm: cm,
      nightCm: nightCm, nightGmv: nightGmv, nightNRev: nightNRev, dayCm: dayCm, nightCanc: nightCanc,
      aov: nDel ? gmv / nDel : NaN, netRevPo: nDel ? netRev / nDel : NaN, ngmvPo: nDel ? netGmv / nDel : NaN,
      cmPo: nDel ? cm / nDel : NaN, cmPrePo: nDel ? cmPre / nDel : NaN, storePo: nDel ? storeCost / nDel : NaN,
      nightShare: nightShare, nightGmvShare: nDel ? nightGmv / gmv * 100 : NaN,
      refundOrders: refundOrders, refundRate: nDel ? refundOrders / nDel * 100 : NaN,
      cancelRate: (nDel + nCanc) ? nCanc / (nDel + nCanc) * 100 : NaN,
      onTimeN: onTimeN, onTimeRate: onTimeN ? onTime / onTimeN * 100 : NaN,
      avgDelMin: onTimeN ? delMinSum / onTimeN : NaN, avgProm: onTimeN ? promSum / onTimeN : NaN,
      activeCust: activeCust, repeatCust: repeatCust, repeatRate: activeCust ? repeatCust / activeCust * 100 : NaN,
      byBand: byBand, byHour: byHour, byCity: byCity, byStore: byStore, byCityArm: byCityArm,
      byDayNight: byDayNight, byDayDel: byDayDel, byDayGmv: byDayGmv, byHourN: byHourN, nightsByStore: nightsByStore
    };
  }

  function baseAgg(extra) { return aggregate(makeFilter(extra)); }

  // ------------------------------------------------------------------ formatting
  function isNum(x) { return x !== null && x !== undefined && !isNaN(x) && isFinite(x); }
  function num(x, d) {
    if (!isNum(x)) return '—';
    d = d === undefined ? 0 : d;
    return Number(x).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function signedNum(x, d) {
    if (!isNum(x)) return '—';
    d = d === undefined ? 0 : d;
    return (x < 0 ? '−' : '+') + Math.abs(x).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function inr(x, d, sign) {
    if (!isNum(x)) return '—';
    d = d === undefined ? 0 : d;
    var pre = x < 0 ? '−₹' : (sign ? '+₹' : '₹');
    return pre + Math.abs(x).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d });
  }
  function inrS(x, d) { return inr(x, d === undefined ? 2 : d, true); }
  function compact(x, sign) {
    if (!isNum(x)) return '—';
    var a = Math.abs(x), pre = x < 0 ? '−₹' : (sign ? '+₹' : '₹');
    if (a >= 1e7) return pre + (a / 1e7).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' Cr';
    if (a >= 1e5) return pre + (a / 1e5).toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' L';
    return inr(x, 0, sign);
  }
  function lakh(x, d, sign) {
    if (!isNum(x)) return '—';
    d = d === undefined ? 2 : d;
    var pre = x < 0 ? '−₹' : (sign ? '+₹' : '₹');
    return pre + Math.abs(x / 1e5).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d }) + ' L';
  }
  function pct(x, d, sign) {
    if (!isNum(x)) return '—';
    d = d === undefined ? 1 : d;
    return (sign ? (x < 0 ? '−' : '+') : '') + Math.abs(x).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d }) + '%';
  }
  function pp(x, d) {
    if (!isNum(x)) return '—';
    d = d === undefined ? 2 : d;
    return (x < 0 ? '−' : '+') + Math.abs(x).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d }) + ' pp';
  }
  function pval(p) {
    if (!isNum(p)) return '—';
    if (p < 0.0001) return '<0.0001';
    if (p < 0.001) return '<0.001';
    return p.toFixed(3);
  }
  function ci(lo, hi, d, money) {
    if (!isNum(lo) || !isNum(hi)) return '—';
    var f = money ? function (v) { return inr(v, d === undefined ? 2 : d, true); } : function (v) { return (v < 0 ? '−' : '+') + Math.abs(v).toLocaleString('en-IN', { minimumFractionDigits: d === undefined ? 2 : d, maximumFractionDigits: d === undefined ? 2 : d }); };
    return '[' + f(lo) + ', ' + f(hi) + ']';
  }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) { return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]; });
  }

  // ------------------------------------------------------------------ Plotly helpers
  function axis(extra) {
    return Object.assign({
      gridcolor: 'rgba(148,163,184,.10)', zerolinecolor: 'rgba(148,163,184,.32)',
      linecolor: 'rgba(148,163,184,.20)', tickfont: { color: '#8fa3bf', size: 11 }, automargin: true
    }, extra || {});
  }
  function plot(id, traces, layout, config) {
    var el = document.getElementById(id);
    if (!el) return;
    if (!window.Plotly) { el.innerHTML = '<div class="loading">Chart library failed to load (needs internet for the Plotly CDN).</div>'; return; }
    var base = {
      paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
      font: { family: 'Inter, ui-sans-serif, system-ui, sans-serif', color: '#c3d0e4', size: 11.5 },
      margin: { l: 54, r: 16, t: 14, b: 42 },
      hoverlabel: { bgcolor: '#13213a', bordercolor: 'rgba(148,163,184,.35)', font: { color: '#e6edf7', family: 'Inter, sans-serif', size: 12 } },
      showlegend: false, bargap: 0.28
    };
    var lay = Object.assign(base, layout);
    ['xaxis', 'yaxis', 'yaxis2'].forEach(function (ax) {
      if (lay[ax]) lay[ax] = axis(lay[ax]);
      else if (ax !== 'yaxis2') lay[ax] = axis();
    });
    if (layout.margin) lay.margin = Object.assign(base.margin, layout.margin);
    Plotly.react(el, traces, lay, Object.assign({ responsive: true, displaylogo: false, modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d', 'toImage'] }, config || {}));
  }

  // ------------------------------------------------------------------ KPI rendering
  function kpi(label, value, sub, cls) {
    return '<div class="kpi ' + (cls || '') + '"><div class="k-label">' + label + '</div><div class="k-value">' + value + '</div><div class="k-sub">' + sub + '</div></div>';
  }
  function renderKPIs() {
    var s = baseAgg();
    var g = baseAgg({ ignoreBand: true });
    var host = document.getElementById('kpiPrimary');
    if (!host) return;
    var dayCmGen = g.cm - g.nightCm;
    var cmCls = s.cmPo >= 0 ? 'teal' : 'red';
    host.innerHTML = [
      kpi('Delivered orders', num(s.nDel), 'Night <b>' + num(g.nNight) + '</b> (' + pct(g.nNight / g.nDel * 100, 1) + ' of scope) &middot; ' + num(s.nCanc) + ' cancelled', ''),
      kpi('GMV', compact(s.gmv), 'Net of refunds ' + compact(s.netGmv) + ' &middot; discounts ' + compact(s.discount), ''),
      kpi('AOV (GMV / order)', inr(s.aov, 0), 'Net GMV/order ' + inr(s.ngmvPo, 0) + ' &middot; net revenue ' + inr(s.netRevPo, 0), ''),
      kpi('Contribution margin / order', inrS(s.cmPo, 2), 'Total ' + lakh(s.cm, 2, true) + ' &middot; pre-store ' + inrS(s.cmPrePo, 2), cmCls),
      kpi('Repeat rate', pct(s.repeatRate, 1), num(s.repeatCust) + ' of ' + num(s.activeCust) + ' customers ordered 2+ times', 'amber'),
      kpi('On-time delivery', pct(s.onTimeRate, 1), 'Avg ' + (isNum(s.avgDelMin) ? s.avgDelMin.toFixed(1) : '—') + ' min vs promise ' + (isNum(s.avgProm) ? s.avgProm.toFixed(1) : '—') + ' min', '')
    ].join('');
    var sec = document.getElementById('kpiSecondary');
    if (sec) {
      sec.innerHTML = [
        kpi('Net revenue', compact(s.netRev), inr(s.netRevPo, 2) + ' / order &middot; ' + pct((isNum(s.gmv) && s.gmv) ? s.netRev / s.gmv * 100 : NaN, 1) + ' of GMV', 'small'),
        kpi('Net GMV after refunds', compact(s.netGmv), 'Refunds ' + lakh(s.refund, 2) + ' &middot; fee income ' + compact(s.fee), 'small'),
        kpi('Refund rate', pct(s.refundRate, 2), num(s.refundOrders) + ' delivered orders refunded' + (s.refundOrders ? ' &middot; avg ' + inr(s.refund / s.refundOrders, 0) : ''), 'small red'),
        kpi('Cancellation rate', pct(s.cancelRate, 2), num(s.nCanc) + ' cancelled &middot; excluded from GMV/CM', 'small'),
        kpi('CM total (scope)', lakh(s.cm, 2, true), 'Night ' + lakh(g.nightCm, 2, true) + ' &middot; day ' + lakh(dayCmGen, 2, true), 'small ' + (s.cm >= 0 ? 'teal' : 'red'))
      ].join('');
    }
    // filter note
    var note = document.getElementById('filterNote');
    if (note) {
      var bits = [];
      bits.push('<b>' + num(s.nDel) + '</b> delivered orders');
      if (g.nCanc) bits.push(num(g.nCanc) + ' cancelled');
      bits.push(g.nNight ? '<b>' + num(g.nNight) + '</b> night' : 'no night orders');
      codeSel(bits);
      note.innerHTML = bits.join(' &middot; ');
    }
    function codeSel(bits) {
      if (state.city !== 'all') bits.push(CITY_NAMES[+state.city]);
      if (state.week !== 'all') bits.push('Week ' + state.week);
      if (state.group !== 'all') bits.push(+state.group === 0 ? 'Control' : 'Free delivery');
      if (state.band !== 'all') bits.push(['Night 00–04', 'Morning 06–12', 'Afternoon 12–16', 'Evening 16–20', 'Late 20–24'][+state.band] || 'band ' + state.band);
      if (state.city === 'all' && state.week === 'all' && state.group === 'all' && state.band === 'all') bits.push('all cities &middot; 8 weeks');
    }
  }

  // ------------------------------------------------------------------ exports
  window.ZD = {
    D: D, M: M, K: K, O: O, CU: CU, N: N, NCUST: NCUST, CITY_NAMES: CITY_NAMES,
    STORE_IDS: STORE_IDS, NSTORE: NSTORE, STORE_CITY: STORE_CITY, STORE_NIGHT: STORE_NIGHT,
    BAND_LABELS: ['Night 00–04', 'Morning 06–12', 'Afternoon 12–16', 'Evening 16–20', 'Late 20–24', 'Closed 04–06'],
    state: state, makeFilter: makeFilter, aggregate: aggregate, baseAgg: baseAgg,
    fmt: { num: num, signedNum: signedNum, inr: inr, inrS: inrS, compact: compact, lakh: lakh, pct: pct, pp: pp, pval: pval, ci: ci, esc: esc, isNum: isNum },
    axis: axis, plot: plot, renderKPIs: renderKPIs, renderers: []
  };
})();
