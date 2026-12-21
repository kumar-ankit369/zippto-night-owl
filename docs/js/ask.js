/* =====================================================================
   Zippto Night Owl — "Ask the data" deterministic offline intent router.
   No API keys, no LLM calls, no invented numbers: every answer is assembled
   from validated results in the bundle (answers/results.json,
   experiment_results.json) or recomputed live from the order arrays.
   Chat answers always use the full cleaned dataset (all cities, all 8 weeks,
   both arms), independent of the dashboard filters above.
   ===================================================================== */
(function () {
  'use strict';
  var Z = window.ZD, F = Z.fmt, M = Z.M, E = M.experiment, O = E.outcomes, W = E.weekly;
  var NIGHT = M.pnl.night, DAY = M.pnl.day, POST = M.pnl.post_launch, CLEAN = M.cleaning;
  var Q5 = M.sql_headlines.q5_breakeven, STORES0 = M.sql_headlines.q5b_stores;
  var TOTAL_NIGHT_ORDERS = 29343, STORE_NIGHTS = 896;

  function bl(items) { return '<ul>' + items.map(function (s) { return '<li>' + s + '</li>'; }).join('') + '</ul>'; }
  function a(x, d) { return F.inr(x, d === undefined ? 2 : d); }
  function as(x, d) { return F.inrS(x, d === undefined ? 2 : d); }
  function lk(x, d, s) { return F.lakh(x, d === undefined ? 2 : d, s); }
  function pc(x, d, s) { return F.pct(x, d === undefined ? 1 : d, s); }

  // ------------------------------------------------------------------ detection helpers
  function re(s) { return new RegExp(s, 'i'); }
  function detectCity(t) {
    if (/\b(bengaluru|bangalore|blr)\b/.test(t)) return 0;
    if (/\b(mumbai|bombay|mum)\b/.test(t)) return 1;
    if (/\b(gurugram|gurgaon|gur)\b/.test(t)) return 2;
    if (/\b(hyderabad|hyd)\b/.test(t)) return 3;
    return -1;
  }
  function storeCode(t) {
    var m = /\bs?\s*(ben|gur|hyd|mum)\s*-?\s*(\d{2})\b/.exec(t);
    if (!m) return null;
    return 'S' + m[1].toUpperCase() + m[2];
  }
  function saveState(fn) {
    var s = Z.state, old = { city: s.city, week: s.week, group: s.group, band: s.band, store: s.store };
    s.city = 'all'; s.week = 'all'; s.group = 'all'; s.band = 'all';
    try { return fn(); } finally { s.city = old.city; s.week = old.week; s.group = old.group; s.band = old.band; s.store = old.store; }
  }
  function storeDataDefault() { return saveState(function () { return Z.computeStoreData(); }); }

  function cityStats(ci) {
    var s = Z.aggregate({ city: ci, week: 0, group: -1, store: -1, band: 0, ignoreBand: true, nightOnly: true });
    var c = s.byCityArm[ci * 2], f = s.byCityArm[ci * 2 + 1];
    return {
      city: Z.CITY_NAMES[ci], orders: s.nDel, share: s.nDel / TOTAL_NIGHT_ORDERS * 100, aov: s.aov,
      refundRate: s.refundRate, onTime: s.onTimeRate, avgDel: s.avgDelMin, netRevPo: s.netRevPo,
      storePo: s.storeCost / s.nDel, cmPrePo: s.cmPre / s.nDel, cmPo: s.cm / s.nDel,
      ctrlOrders: c.n, ctrlCm: c.n ? c.cm / c.n : NaN, ctrlCmPre: c.n ? c.cmPre / c.n : NaN,
      ctrlStorePo: c.n ? c.storeCost / c.n : NaN, ctrlBe: c.n ? 2300 / (c.cmPre / c.n) : NaN,
      freeOrders: f.n, freeCm: f.n ? f.cm / f.n : NaN, freeStorePo: f.n ? f.storeCost / f.n : NaN,
      beBlended: s.cmPre > 0 ? 2300 / (s.cmPre / s.nDel) : NaN
    };
  }

  // ------------------------------------------------------------------ answers
  function helpAnswer() {
    return '<b>I answer questions about the Zippto Night Owl data — no API key, no guessing.</b>' +
      bl([
        'Ask about <b>night profitability</b>, unit economics, why night loses money, hour bands, cities or stores.',
        'Ask about the <b>42,000-customer free-delivery experiment</b>: conversion, frequency, AOV, margin, novelty and whether it could be wrong.',
        'Ask about <b>refunds, cancellations, on-time delivery, discounts, repeat rates</b> or <b>data cleaning</b>.',
        'Ask for the <b>day halo</b>, the <b>4-week forecast</b> or the <b>recommendation</b>.',
        'Answers use the full cleaned dataset (all 4 cities, 56 nights, both arms), independent of the filters above.'
      ]) +
      'Try one of the suggestion chips below.';
  }

  function summaryAnswer() {
    var tcm = O.total_cm_per_customer, noc = O.night_orders_per_customer;
    return '<b>Executive summary — six numbers tell the story.</b>' + bl([
      '<b>Night is a real occasion but a loss-maker:</b> 29,343 night orders = ' + pc(NIGHT.orders / POST.orders * 100, 1) + ' of delivered orders and ' + pc(NIGHT.gmv / POST.gmv * 100, 1) + ' of GMV, yet CM is <span class="neg">' + as(NIGHT.cm_per_order) + '/order</span> and <span class="neg">' + lk(NIGHT.cm) + '</span> in 56 nights (day: <span class="pos">+' + lk(DAY.cm) + '</span>).',
      '<b>Free delivery bought frequency, not customers:</b> night orders/customer +' + pc(noc.rel_lift_pct, 1) + ' (p&lt;0.0001) but trial conversion only +0.35 pp (p ' + F.pval(O.night_trial_conversion.p_value) + '); total CM/customer <span class="neg">' + as(tcm.diff) + '</span> (95% CI ' + as(tcm.ci_low) + ' to ' + as(tcm.ci_high) + ').',
      '<b>It was novelty:</b> the weekly night-order lift faded from +37.9% in week 1 to +0.9% in week 8 (trend p ≈ 5×10⁻¹⁴), while the margin hole stayed at −₹3.2 to −₹3.4 per free-arm customer every week.',
      '<b>Break-even is a density question:</b> at the ₹25 night fee a store-night needs <b>38.9 orders</b>; all 8 Bengaluru/Mumbai stores clear it, all 8 Gurugram/Hyderabad stores average 22–24 and lose ₹37–46/order even with the fee.',
      '<b>No day halo:</b> night users are already heavier day users before launch (+0.055 orders); causal tests show no day lift (experiment day orders +0.033, p ' + F.pval(O.day_orders_per_customer.p_value) + '). Night demand is additive.',
      '<b>Decision:</b> end blanket free night delivery, charge ₹25, keep Bengaluru + Mumbai and fix density or pause Gurugram + Hyderabad. That turns −₹7.15 L into <b>+₹0.98 L</b> on 19,043 orders in 56 nights. Forecast for the next 4 weeks: <b>' + F.num(13993.7) + ' night orders</b> (95% CI 13,441–14,564).'
    ]);
  }

  function recommendationAnswer() {
    var sc = E.scenarios, A = sc[0], B = sc[1], C = sc[2];
    return '<b>Recommendation: stop blanket free night delivery immediately, keep night where density works.</b>' + bl([
      '<b>1. Restore the ₹25 night fee for everyone.</b> On today\'s order mix that lifts 56-night night CM from <span class="neg">' + lk(A.cm) + '</span> to <span class="neg">' + lk(B.cm) + '</span> (from ' + as(A.cm_per_order) + ' to ' + as(B.cm_per_order) + '/order) — it recovers ~₹3.94 L.',
      '<b>2. Focus night on Bengaluru + Mumbai.</b> With ₹25 fee and only the 8 BLR/MUM stores, night CM becomes <span class="pos">' + lk(C.cm, 2, true) + '</span> on ' + F.num(C.orders) + ' orders (' + as(C.cm_per_order) + '/order) versus the status quo ' + lk(A.cm) + '.',
      '<b>3. Fix or pause Gurugram + Hyderabad at night.</b> Those 8 stores average 22–24 orders/night against a ~39-order break-even at the ₹25 fee and lose ' + lk(sc[3].cm) + ' under the status quo (' + as(sc[3].cm_per_order) + '/order). Do not subsidise them with free delivery; either consolidate demand into fewer night stores or pause night service there.',
      '<b>4. Keep NIGHT15, for now.</b> It is modest (18.1% of night orders, 2.28% of night GMV) and does not lift AOV, so it is not the problem — but review it after the fee change.',
      '<b>What to watch:</b> night refunds are 4.62% vs 2.99% day and are <i>not</i> explained by late delivery (refund rate is flat across lateness). Switching off free delivery could dip total demand ~5% for 1–2 weeks before settling at the control level.'
    ]);
  }

  function risksAnswer() {
    return '<b>Risks to the decision — what could go wrong and how to manage it.</b>' + bl([
      '<b>Demand dip when free delivery ends:</b> the control arm kept ordering at ~1,760 night orders/week by week 8, so a return to the ₹25 fee should land near the control run-rate — but expect a novelty reversal of up to ~5–10% for 1–2 weeks. <i>Mitigation:</i> announce the fee change, keep NIGHT15, watch weekly night orders and conversion for a month.',
      '<b>Gurugram/Hyderabad exit risk:</b> pausing night in 8 stores removes 8,724 night orders (' + pc(8724 / TOTAL_NIGHT_ORDERS * 100, 1) + ' of night orders) and their customers; if those customers reduce daytime orders the day CM of ~₹137 L is the buffer. Test consolidation into fewer night stores before a full exit, and keep a day-only presence.',
      '<b>Refunds at night are higher (4.62% vs 2.99%) and not explained by late delivery:</b> average refund −₹279, −₹3.79 L GMV. <i>Mitigation:</i> investigate refund reasons and store/rider quality at night; the fee change does not fix this and the scenario CM of +₹0.98 L assumes refund rates stay at current levels.',
      '<b>Experiment limits:</b> 8-week window, no pre-period night baseline, trial conversion underpowered (MDE 1.12 pp). The frequency lift had decayed to +0.9% by week 8; we cannot rule out a slow habit effect beyond 8 weeks, but the per-order loss is immediate and certain (−₹24.57/order, p&lt;0.0001).',
      '<b>Cost & data assumptions:</b> store cost is ₹2,300/store-night allocated per delivered night order — if the true avoidable cost is lower (e.g. staff already on shift), the case for closing stores is weaker; no items, marketing or overhead data exist, so this is contribution margin, not net profit. Forecast excludes the holiday season and assumes the same 16 stores.',
      '<b>Execution:</b> the scenario math assumes the ₹25 fee is fully collected (100% compliance observed in the experiment) and that demand in BLR/Mumbai holds at the control run-rate. Monitor fee leakage and night cancellations (4.10% vs 2.49% day).'
    ]);
  }

  function robustnessAnswer() {
    var rb = E.robustness, cup = E.cuped, adj = E.adjusted;
    var b2 = E.balance[2], b3 = E.balance[3];
    return '<b>Could the experiment be wrong? The headline is robust, with four honest caveats.</b>' +
      '<b>What holds up:</b>' + bl([
        '<b>Randomisation:</b> 20,902 control vs 21,098 free (SRM χ² ' + F.num(E.srm.chi2, 2) + ', p ' + F.pval(E.srm.p_value) + '); city mix p ' + F.pval(E.city_balance.p_value) + '; all covariate |SMD| &lt; 0.05 (largest: any pre-order ' + b2.smd.toFixed(3) + ', tenure ' + b3.smd.toFixed(3) + ').',
        '<b>Manipulation check:</b> 100% of free-arm night orders paid ₹0 and 0% of control night orders did; day fee was ₹15 in both arms. Night orders did not exist before launch, so nobody could be pre-selected into night buying.',
        '<b>Same answer under every check:</b> CUPED ' + F.signedNum(cup.diff, 4) + ' (vs raw +0.0966); OLS with covariates: night orders +' + F.num(adj.night_orders.coef, 4) + ', total CM ' + as(adj.total_cm.coef) + '; pre-active customers +' + F.num(rb.pre_active_customers.diff, 4) + ' (p ' + F.pval(rb.pre_active_customers.p_value) + '); permutation p&lt;0.001; AOV winsorised +' + a(rb.aov_winsorised.diff) + ' (p ' + F.pval(rb.aov_winsorised.p_value) + '); order-level money outcomes use customer-cluster-robust SEs.',
        '<b>Cleaning check:</b> raw uncleaned data gives only +' + F.num(rb.raw_uncleaned_night_orders_per_customer.lift_pct, 1) + '% lift (vs +' + F.num(O.night_orders_per_customer.rel_lift_pct, 1) + '% clean) — dirty data would have hidden the effect, not created it.'
      ]) +
      '<b>What could still be wrong / limits:</b>' + bl([
        '<b>No pre-period night baseline:</b> night launched with the experiment, so we cannot run a pre-trend or difference-in-differences on night orders. Covariate balance and the manipulation check are the substitutes.',
        '<b>Trial conversion is underpowered:</b> MDE ' + F.num(E.mde_conv_pp, 2) + ' pp vs observed +0.35 pp — the data rule out a trial lift larger than ~+1.14 pp, but cannot rule out a small new-buyer effect.',
        '<b>8-week window:</b> we can say the frequency lift was novelty to week 8 (and it falls to ~0 by W8), but cannot rule out a slow habit effect beyond 8 weeks. The cost is immediate and linear; the benefit is already gone by week 8.',
        '<b>Model assumptions:</b> store cost is a fixed ₹2,300/store-night allocated per delivered night order; no items/basket, marketing or fully loaded overhead data exist, and this is contribution margin, not net profit.'
      ]);
  }

  function dataQualityAnswer() {
    var nv = CLEAN.naive, dup = CLEAN.dup_breakdown;
    return '<b>Cleaning cascade (340,249 raw rows → 173,726 post-launch delivered orders in the dashboard):</b>' + bl([
      '<b>Test orders:</b> dropped <b>' + F.num(CLEAN.test_rows) + '</b> rows with is_test = TRUE (GMV = ₹1 probes) → ' + F.num(CLEAN.raw_rows - CLEAN.test_rows) + '.',
      '<b>Duplicates:</b> removed <b>' + F.num(CLEAN.dedup_removed) + '</b> duplicate order_ids (1,543 app-vs-legacy_pos copies 5h30m apart, 1,127 exact copies, 1,015 city-spelling copies; 0 GMV conflicts; 123 duplicate refund rows) → ' + F.num(CLEAN.raw_rows - CLEAN.test_rows - CLEAN.dedup_removed) + ' unique orders.',
      '<b>Timezone mix:</b> legacy_pos timestamps were UTC, app timestamps IST; added +05:30 to <b>' + F.num(CLEAN.utc_rows) + '</b> legacy rows. Without this, ' + F.num(nv.naive_night_delivered) + ' delivered rows look like night orders (' + F.num(nv.prelaunch_misclassified) + ' of them before launch) and the free-arm zero-fee share is ' + pc(nv.naive_free_zero_share * 100, 1) + ' instead of 100%.',
      '<b>City spellings:</b> 13 variants mapped to 4 canonical cities (' + F.num(CLEAN.noncanon) + ' rows touched); 0 mismatches vs stores or riders after mapping.',
      '<b>Refunds as negative rows:</b> ' + F.num(CLEAN.refund_rows) + ' <code>-R</code> rows matched to delivered base orders and netted into net GMV (' + lk(CLEAN.refund_amt_total) + ', mean 60% of base GMV, +6h lag). Before the fix, ' + F.num(CLEAN.phantom_night_refunds) + ' refund rows landed in 00–04 by their own timestamp (' + F.num(CLEAN.phantom_prelaunch) + ' before launch, ' + F.num(CLEAN.phantom_closed_store) + ' at night-closed stores) — the only source of phantom “night orders”.',
      '<b>Cancelled orders:</b> ' + F.num(CLEAN.cancelled_n) + ' cancelled rows with ' + lk(CLEAN.cancelled_gmv) + ' booked GMV kept for cancellation KPIs but excluded from GMV, net revenue and margin.',
      '<b>Store cost & integrity:</b> ' + F.num(CLEAN.store_nights) + ' store-nights (56 nights × 16 stores; min ' + CLEAN.min_store_night + ' orders/night) = ' + lk(CLEAN.store_cost_total) + '; Nov 23 edge night excluded; 0 night orders at closed stores, 0 pre-launch night orders, 0 city/rider mismatches, 0 NULL delivered_minutes on delivered rows.'
    ]) + 'Full issue log with rows before/after: <code>answers/dq_audit.csv</code> and the report’s DQ section.';
  }

  function formulaAnswer() {
    return '<b>How contribution margin (CM) is computed:</b>' + bl([
      '<code>net_gmv = gmv + refund_amt</code> (refund rows are negative and matched to the base delivered order; they are never counted as orders).',
      '<code>net_revenue = 0.22 × (net_gmv − discount) + delivery_fee</code>: Zippto keeps a 22% commission on the post-refund, post-discount order value and all of the delivery fee. The 78% is restaurant pass-through.',
      '<code>rider_cost</code> by IST hour: <b>₹58</b> for 00–03 (night surcharge), <b>₹42</b> for 04–05 and 22–23, <b>₹34</b> for 06–21. <code>packaging = ₹7</code> per order.',
      '<code>store_cost = ₹2,300 ÷ delivered night orders at that store on that night</code>; ₹0 in the day. 56 nights × 16 night-enabled stores = 896 store-nights = <b>' + lk(CLEAN.store_cost_total, 2) + '</b>; every store-night had ≥10 orders. The truncated 23 Nov night is excluded.',
      '<code>CM = net_revenue − rider − packaging − store_cost</code>. Night: ' + a(NIGHT.net_revenue_po) + ' − ' + a(58) + ' − ' + a(7) + ' − ' + a(NIGHT.store_cost_po) + ' = <span class="neg">' + as(NIGHT.cm_per_order) + '</span>/order. Before store cost it is ' + as(NIGHT.cm_before_store_po) + '.',
      '<b>Exclusions & assumptions:</b> cancelled orders carry zero revenue and zero cost (kept only for cancellation rate); no items, marketing, rent or overhead data beyond the ₹2,300 store-night cost; this is contribution margin, not fully loaded profit.'
    ]);
  }

  function forecastAnswer(cityIdx) {
    var fw = M.forecast_weekly, total = fw.filter(function (r) { return r.period.indexOf('4-week total') === 0 && r.level === 'Total'; })[0];
    var weeks = fw.filter(function (r) { return r.level === 'Total' && r.period.indexOf('Week ') === 0; });
    var cities = fw.filter(function (r) { return r.level !== 'Total'; });
    var bt = M.forecast.backtest;
    var wkLabels = ['Week 1 (23–29 Nov)', 'Week 2 (30 Nov–6 Dec)', 'Week 3 (7–13 Dec)', 'Week 4 (14–20 Dec)'];
    var items = [];
    if (cityIdx >= 0) {
      var cr = cities.filter(function (r) { return r.level === Z.CITY_NAMES[cityIdx]; })[0];
      if (cr) items.push('<b>' + cr.level + ' 4-week forecast:</b> ' + F.num(cr.forecast_orders) + ' night orders (95% CI ' + F.num(cr.lo95) + '–' + F.num(cr.hi95) + '; 80% CI ' + F.num(cr.lo80) + '–' + F.num(cr.hi80) + ').');
    }
    items.push('<b>Total next 4 weeks (23 Nov – 20 Dec 2026): ' + F.num(total.forecast_orders) + ' night orders</b> — 95% CI <b>' + F.num(total.lo95) + '–' + F.num(total.hi95) + '</b>, 80% CI ' + F.num(total.lo80) + '–' + F.num(total.hi80) + '.');
    items.push('Weekly: ' + weeks.map(function (r, i) { return wkLabels[i].replace(' (', ' ').replace(')', '') + ' <b>' + F.num(r.forecast_orders) + '</b> [' + F.num(r.lo95) + '–' + F.num(r.hi95) + ']'; }).join('; ') + '.');
    items.push('By city, 4-week totals: ' + cities.map(function (r) { return r.level + ' <b>' + F.num(r.forecast_orders) + '</b> [' + F.num(r.lo95) + '–' + F.num(r.hi95) + ']'; }).join('; ') + '.');
    items.push('<b>Method:</b> level (mean of last 4 weeks, 510.0/night) × day-of-week factor × damped log-linear trend (−0.88%/week fitted on the last 6 weeks, φ = 0.8); 20,000 simulated paths for intervals.');
    items.push('<b>Backtest</b> (train ≤ 8 Nov, test 9–22 Nov): MAPE <b>' + F.num(bt.mape_pct, 2) + '%</b> vs seasonal-naive ' + F.num(bt.seasonal_naive_mape_pct, 2) + '% and flat-mean ' + F.num(bt.flat_mean_mape_pct, 2) + '%; bias ' + F.signedNum(bt.bias_orders_per_night, 1) + ' orders/night; 95% daily coverage ' + pc(bt.interval_95_coverage_daily * 100, 0) + ', 80% coverage ' + pc(bt.interval_80_coverage_daily * 100, 1) + '.');
    items.push('<b>Caveats:</b> if free delivery is switched off on 23 Nov, expect a short-lived dip of up to ~5% for a week or two; the horizon excludes Christmas/New Year; it assumes the same 16 night-enabled stores.');
    return '<b>Four-week night-demand forecast.</b>' + bl(items);
  }

  function haloAnswer() {
    var h = M.halo, h9 = h[8], h10 = h[9];
    return '<b>No — there is no causal “day halo”: night demand is additive, not shifted from daytime.</b>' + bl([
      '<b>Descriptive looks flat:</b> post-launch day orders per customer are 3.44 for night users vs 3.44 for everyone else (+0.002).',
      '<b>Selection shows up before night existed:</b> in the 8 weeks <i>before</i> launch, future night users already placed +0.055 more day orders than others (3.454 vs 3.399). They are heavier users to begin with.',
      '<b>Difference-in-differences ≈ 0:</b> raw DiD ' + F.signedNum(h[4].diff, 4) + ' day orders (95% CI ' + F.signedNum(h[4].ci_low, 4) + ' to ' + F.signedNum(h[4].ci_high, 4) + ', p ' + F.pval(h[4].p_value) + '); matched on pre-order deciles ' + F.signedNum(h[5].diff, 4) + ' [' + F.signedNum(h[5].ci_low, 4) + ', ' + F.signedNum(h[5].ci_high, 4) + '].',
      '<b>Within the same customer (TWFE, 8,968 × 8 panel):</b> weeks with a night order have the same day orders as weeks without (' + F.signedNum(h[6].diff, 4) + ', CI ' + F.signedNum(h[6].ci_low, 4) + ' to ' + F.signedNum(h[6].ci_high, 4) + ', p ' + F.pval(h[6].p_value) + '); each extra night order is uncorrelated with same-week day orders (+' + F.num(h[7].diff, 4) + ', p ' + F.pval(h[7].p_value) + ').',
      '<b>The randomised experiment seals it:</b> free delivery changed day orders by +' + F.num(h9.diff, 4) + ' [' + F.signedNum(h9.ci_low, 4) + ', ' + F.signedNum(h9.ci_high, 4) + '], p ' + F.pval(h9.p_value) + ', and day CM by ' + as(h10.diff) + ' [' + as(h10.ci_low) + ', ' + as(h10.ci_high) + '], p ' + F.pval(h10.p_value) + ' — both indistinguishable from zero.',
      '<b>So what:</b> do not justify free night delivery as a daytime acquisition cost — it does not bring extra day orders. Equally, night orders are genuinely incremental occasions, which is why their ₹24 loss is real and should be priced away.'
    ]);
  }

  function breakEvenAnswer(cityIdx) {
    function q5(name) { for (var i = 0; i < Q5.length; i++) if (Q5[i].fee_regime === name) return Q5[i]; return null; }
    var ctrl = q5('control'), free = q5('free_delivery'), blend = q5('blended (actual mix)');
    var items = [
      '<b>Formula:</b> break-even orders per store-night = ₹2,300 ÷ CM before store per order.',
      '<b>At the ₹25 control fee:</b> ' + a(ctrl.cm_before_store_po) + ' before store → <b>' + F.num(ctrl.breakeven_orders_per_store_night, 1) + ' orders/store-night</b>.',
      '<b>At free delivery (₹0 fee):</b> ' + a(free.cm_before_store_po) + ' → <b>' + F.num(free.breakeven_orders_per_store_night, 1) + ' orders/store-night</b>.',
      '<b>Blended today:</b> ' + a(blend.cm_before_store_po) + ' → <b>' + F.num(blend.breakeven_orders_per_store_night, 1) + '</b> needed vs <b>32.8 actual</b> (29,343 orders ÷ 896 store-nights).',
      '<b>Stores (Q5b):</b> <b>8 of 16</b> clear the control-fee break-even — all 4 Bengaluru (44–46 orders/night; CM ' + as(6.49) + ' to ' + as(10.30) + '/order) and all 4 Mumbai (39–41 orders/night; CM ' + as(0.54) + ' to ' + as(3.32) + '). All 8 Gurugram/Hyderabad stores sit at 22–24 orders/night and lose ₹37–46/order even at the ₹25 fee.',
      '<b>City actual-mix break-even:</b> Bengaluru ' + F.num(q5('Bengaluru (actual mix)').breakeven_orders_per_store_night, 1) + ', Mumbai ' + F.num(q5('Mumbai (actual mix)').breakeven_orders_per_store_night, 1) + ', Gurugram ' + F.num(q5('Gurugram (actual mix)').breakeven_orders_per_store_night, 1) + ', Hyderabad ' + F.num(q5('Hyderabad (actual mix)').breakeven_orders_per_store_night, 1) + ' orders/store-night.'
    ];
    if (cityIdx >= 0) {
      var nm = Z.CITY_NAMES[cityIdx];
      var r = q5(nm + ' (actual mix)');
      if (r) items.splice(1, 0, '<b>' + nm + ':</b> blended actual-mix break-even is ' + a(r.cm_before_store_po) + ' CM before store → <b>' + F.num(r.breakeven_orders_per_store_night, 1) + ' orders/store-night</b>.');
    }
    return '<b>Break-even volume per night store.</b>' + bl(items);
  }

  function storeGeneralAnswer() {
    var rows = storeDataDefault().rows;
    var pos = rows.filter(function (r) { return r.cm25 > 0; }), neg = rows.filter(function (r) { return r.cm25 <= 0; });
    var best = rows[0], worst = rows[rows.length - 1];
    var listPos = pos.slice().sort(function (x, y) { return y.cm25 - x.cm25; }).map(function (r) { return r.store_id + ' <span class="pos">' + as(r.cm25) + '</span>'; }).join(', ');
    var listNeg = neg.slice().sort(function (x, y) { return x.cm25 - y.cm25; }).map(function (r) { return r.store_id + ' <span class="neg">' + as(r.cm25) + '</span>'; }).join(', ');
    return '<b>' + pos.length + ' of ' + rows.length + ' night stores clear the ₹25-fee break-even; ' + neg.length + ' lose money.</b>' + bl([
      '<b>Profitable (' + pos.length + '):</b> ' + listPos + '. Orders/store-night range ' + F.num(Math.min.apply(null, pos.map(function (r) { return r.opn; })), 1) + '–' + F.num(Math.max.apply(null, pos.map(function (r) { return r.opn; })), 1) + '.',
      '<b>Losing money (' + neg.length + '):</b> ' + listNeg + '. Every Gurugram and Hyderabad store averages 22–24 orders/night against a 37–41 break-even.',
      '<b>Best:</b> ' + best.store_id + ' (' + best.city + ') ' + as(best.cm25) + '/order at ₹25 fee on ' + F.num(best.orders) + ' orders (' + F.num(best.opn, 1) + '/night). <b>Worst:</b> ' + worst.store_id + ' (' + worst.city + ') ' + as(worst.cm25) + '/order on ' + F.num(worst.orders) + ' orders (' + F.num(worst.opn, 1) + '/night).',
      '<b>All 896 store-nights were active</b> (minimum 10 orders in any store-night), so the ₹2,300 is incurred on every night regardless — there is no night where closing after the fact would have saved money.',
      '<b>Implication:</b> keep the 8 Bengaluru/Mumbai stores at the ₹25 fee; fix density (consolidate demand into fewer stores) or pause night in Gurugram/Hyderabad. Ask me about a store ID (e.g. SBEN01, SMUM03, SGUR00) for its profile.'
    ]);
  }

  function storeSpecificAnswer(code) {
    var rows = storeDataDefault().rows;
    var r = null;
    for (var i = 0; i < rows.length; i++) if (rows[i].store_id === code) r = rows[i];
    if (!r) return '<b>' + code + ' is not a night-enabled store in the 56-night window.</b> Only 16 stores run night: SBEN00–03, SMUM00–03, SGUR00–03, SHYD00–03. Stores ending 04–06 were not night-enabled (0 night orders).';
    var pos = r.cm25 > 0;
    var weeks = r.wkVol.map(function (v, i) { return 'W' + (i + 1) + ' ' + F.num(v); }).join(', ');
    return '<b>' + r.store_id + ' (' + r.city + ') — ' + (pos ? '<span class="pos">clears break-even</span>' : '<span class="neg">loses money</span>') + ' at the ₹25-fee benchmark.</b>' + bl([
      '<b>Night orders:</b> ' + F.num(r.orders) + ' over ' + F.num(r.activeNights) + ' active store-nights = <b>' + F.num(r.opn, 1) + ' orders/night</b>. Weekly: ' + weeks + '.',
      '<b>Unit economics at ₹25 fee:</b> CM before store ' + a(r.cmPre) + ' − store cost ' + a(r.storeCostPo) + ' (= ₹2,300 ÷ ' + F.num(r.opn, 1) + ' orders) = <b>' + (pos ? '<span class="pos">' : '<span class="neg">') + as(r.cm25) + '</span>/order</b>.',
      '<b>Break-even:</b> ' + F.num(r.be, 1) + ' orders/store-night needed at that CM before store; actual ' + F.num(r.opn, 1) + '.',
      '<b>Verdict:</b> ' + (pos ? 'profitable at the ₹25 fee; free delivery turns this store negative (about −' + a(Math.abs(r.cm25) + 25) + '/order). Keep it at the ₹25 fee.' : 'structurally below break-even even at the ₹25 fee; needs roughly ' + F.num(Math.max(0, r.be - r.opn), 1) + ' more orders/night to break even — consolidate demand or pause night here.')
    ]);
  }

  function cityAnswer(ci) {
    var cs = cityStats(ci);
    var verdict = cs.ctrlCm > 0
      ? '<span class="pos">clears break-even at the ₹25 fee</span> (control arm ' + as(cs.ctrlCm) + '/order); free delivery drags it to ' + as(cs.freeCm) + '.'
      : '<span class="neg">loses money even at the ₹25 fee</span> (control arm ' + as(cs.ctrlCm) + '/order; free ' + as(cs.freeCm) + ') because store cost is ' + a(cs.storePo) + '/order on ~' + F.num(cs.orders / 224, 1) + ' orders/store-night.';
    return '<b>' + cs.city + ' night economics:</b>' + bl([
      '<b>Volume:</b> ' + F.num(cs.orders) + ' night orders (' + pc(cs.share, 1) + ' of all night orders), AOV ' + a(cs.aov, 0) + ', net revenue ' + a(cs.netRevPo) + '/order.',
      '<b>Margin:</b> blended CM <b>' + as(cs.cmPo) + '/order</b>; CM before store ' + as(cs.cmPrePo) + ' − store cost ' + a(cs.storePo) + '. ' + cs.city + ' ' + verdict,
      '<b>Fee arms:</b> control (₹25) ' + as(cs.ctrlCm) + '/order on ' + F.num(cs.ctrlOrders) + ' orders; free delivery (₹0) ' + as(cs.freeCm) + '/order on ' + F.num(cs.freeOrders) + ' orders.',
      '<b>Break-even:</b> ' + F.num(cs.ctrlBe, 1) + ' orders/store-night at control-fee economics (actual-mix blended ' + F.num(cs.beBlended, 1) + ').',
      '<b>Service & refunds:</b> on-time ' + pc(cs.onTime, 1) + ' (avg ' + F.num(cs.avgDel, 1) + ' min vs 15-min promise); ' + pc(cs.refundRate, 2) + ' of delivered orders refunded.'
    ]);
  }

  function cityGeneralAnswer() {
    var items = [];
    for (var ci = 0; ci < 4; ci++) {
      var cs = cityStats(ci);
      items.push('<b>' + cs.city + ':</b> ' + F.num(cs.orders) + ' night orders (' + pc(cs.share, 1) + ') · blended CM ' + as(cs.cmPo) + ' · control ' + as(cs.ctrlCm) + ' · free ' + as(cs.freeCm) + ' · store cost ' + a(cs.storePo) + '/order · break-even ' + F.num(cs.beBlended, 1) + ' orders/night.');
    }
    items.push('<b>Pattern:</b> Bengaluru and Mumbai have the density to clear the ₹25-fee break-even (' + as(cityStats(0).ctrlCm) + ' and ' + as(cityStats(1).ctrlCm) + '/order in control); Gurugram and Hyderabad are ~23 orders/night against a ~38–42 break-even and lose ' + as(cityStats(2).ctrlCm) + ' and ' + as(cityStats(3).ctrlCm) + '/order even with the fee.');
    items.push('<b>Free delivery makes every city worse</b> (−₹15.56 to −₹67.59/order); blending the two arms turns Bengaluru and Mumbai marginally negative, which is why restoring the fee comes first.');
    return '<b>Night contribution margin by city.</b>' + bl(items);
  }

  // ---- experiment answers
  function expSummaryAnswer() {
    return experimentSummary();
  }
  function experimentSummary() {
    var trial = O.night_trial_conversion, noc = O.night_orders_per_customer, aov = E.order_level.gmv, cm = E.order_level.cm, ncm = O.night_cm_per_customer, tcm = O.total_cm_per_customer, dayO = O.day_orders_per_customer, dayCm = O.day_cm_per_customer;
    var w1 = W[0], w8 = W[7];
    return '<b>Free-delivery experiment (42,000 customers, 8 weeks, ITT): frequency up, margin down, novelty fades.</b>' + bl([
      '<b>Design:</b> 20,902 control (₹25 night fee) vs 21,098 free delivery (₹0 night fee); day fee ₹15 in both arms. 100% fee compliance in both arms; SRM p ' + F.pval(E.srm.p_value) + '.',
      '<b>Trial conversion (≥1 night order):</b> ' + pc(trial.rate_treat * 100, 2) + ' vs ' + pc(trial.rate_control * 100, 2) + ' → <b>' + F.pp(trial.diff * 100, 2) + '</b> (95% CI ' + F.pp(trial.ci_low * 100, 2) + ' to ' + F.pp(trial.ci_high * 100, 2) + ', p ' + F.pval(trial.p_value) + ') — not significant; the test was underpowered for small trial effects (MDE ' + F.num(E.mde_conv_pp, 2) + ' pp).',
      '<b>Frequency:</b> ' + F.num(noc.mean_treat, 3) + ' vs ' + F.num(noc.mean_control, 3) + ' night orders/customer → <b>' + F.signedNum(noc.diff, 4) + '</b> (' + pc(noc.rel_lift_pct, 1, true) + ', CI ' + F.num(noc.ci_low, 4) + ' to ' + F.num(noc.ci_high, 4) + ', p&lt;0.0001). Per night-active customer +' + F.num(O.night_orders_per_night_active_customer.diff, 3) + ' orders; active weeks +' + F.num(O.night_active_weeks_per_customer.diff, 3) + '.',
      '<b>AOV:</b> ' + a(aov.control_mean, 2) + ' vs ' + a(aov.treat_mean, 2) + ' → <b>' + as(aov.diff, 2) + '</b> (95% CI ' + as(aov.ci_low) + ' to ' + as(aov.ci_high) + ', p ' + F.pval(aov.p_value) + ') — no AOV effect.',
      '<b>Margin:</b> CM per night order fell from ' + as(cm.control_mean) + ' to ' + as(cm.treat_mean) + ' → <b>' + as(cm.diff) + '</b> (CI ' + as(cm.ci_low) + ' to ' + as(cm.ci_high) + ', p&lt;0.0001). Per assigned customer: night CM <span class="neg">' + as(ncm.diff) + '</span> (CI ' + as(ncm.ci_low) + ' to ' + as(ncm.ci_high) + '), total CM <span class="neg">' + as(tcm.diff) + '</span> (CI ' + as(tcm.ci_low) + ' to ' + as(tcm.ci_high) + ', p&lt;0.001). Day orders +' + F.num(dayO.diff, 4) + ' (p ' + F.pval(dayO.p_value) + ') and day CM ' + as(dayCm.diff) + ' (p ' + F.pval(dayCm.p_value) + '): no day halo.',
      '<b>Novelty:</b> weekly night-order lift fell from +' + F.num(w1.night_orders_lift_pct, 1) + '% in W1 (diff +' + F.num(w1.orders_per_customer_diff, 4) + ') to +' + F.num(w8.night_orders_lift_pct, 1) + '% in W8 (diff ' + F.signedNum(w8.orders_per_customer_diff, 4) + ', p ' + F.pval(w8.orders_p) + '); trend −0.00337/week (p≈5×10⁻¹⁴). Free-arm night CM stayed at ' + F.inr(-3.21, 2) + ' to ' + F.inr(-3.43, 2) + ' per customer every week vs ' + F.inr(-0.59, 2) + ' to ' + F.inr(-1.13, 2) + ' in control.',
      '<b>Verdict:</b> free delivery bought a temporary frequency bump at roughly ₹25/order and did not create durable demand. End it.'
    ]);
  }

  function expConversionAnswer() {
    var t = O.night_trial_conversion, noc = O.night_orders_per_customer;
    return '<b>Conversion / trial: no detectable lift — the test was underpowered for small effects.</b>' + bl([
      '<b>Trial conversion</b> (share of assigned customers placing ≥1 night order in 8 weeks): <b>' + pc(t.rate_treat * 100, 2) + '</b> free vs <b>' + pc(t.rate_control * 100, 2) + '</b> control = <b>' + F.pp(t.diff * 100, 2) + '</b> (95% CI ' + F.pp(t.ci_low * 100, 2) + ' to ' + F.pp(t.ci_high * 100, 2) + ', p ' + F.pval(t.p_value) + '; relative +' + F.num(t.rel_lift_pct, 1) + '%).',
      '<b>Power:</b> with 42,000 customers the minimum detectable effect on trial conversion was <b>' + F.num(E.mde_conv_pp, 2) + ' pp</b>; observed +0.35 pp. So the data rule out a trial lift above ~+1.14 pp, but a small new-buyer effect is not excluded.',
      '<b>Where the effect really showed up:</b> frequency — ' + F.num(noc.mean_treat, 3) + ' vs ' + F.num(noc.mean_control, 3) + ' night orders per assigned customer (+' + F.num(noc.diff, 4) + ', ' + pc(noc.rel_lift_pct, 1, true) + ', p&lt;0.0001); ' + F.num(O.night_orders_per_night_active_customer.mean_treat, 3) + ' vs ' + F.num(O.night_orders_per_night_active_customer.mean_control, 3) + ' per night-active customer (+' + F.num(O.night_orders_per_night_active_customer.diff, 3) + ').',
      '<b>Interpretation:</b> free delivery acted mostly on how often existing night buyers order, and that frequency lift decayed to ~0 by week 8 (W1 +37.9% → W8 +0.9%). It did not meaningfully widen the night-buyer base.'
    ]);
  }

  function expAovAnswer() {
    var g = E.order_level.gmv, w = E.robustness.aov_winsorised, nr = E.order_level.net_revenue;
    return '<b>AOV: free delivery had no effect on order value.</b>' + bl([
      '<b>Night-order AOV:</b> ' + a(g.treat_mean, 2) + ' free vs ' + a(g.control_mean, 2) + ' control → <b>' + as(g.diff, 2) + '</b> (95% CI ' + as(g.ci_low, 2) + ' to ' + as(g.ci_high, 2) + ', p ' + F.pval(g.p_value) + ').',
      '<b>Outlier check:</b> winsorised AOV difference ' + as(w.diff, 2) + ' (CI ' + as(w.ci_low, 2) + ' to ' + as(w.ci_high, 2) + ', p ' + F.pval(w.p_value) + ') — the null result is not driven by outliers.',
      '<b>Why margin still collapsed:</b> net revenue per night order fell by ' + a(Math.abs(nr.diff), 2) + ' (' + a(nr.control_mean, 2) + ' → ' + a(nr.treat_mean, 2) + ') versus the full ₹25 fee given up — only ~₹0.43 was recovered through higher commission base.',
      '<b>Outside the experiment:</b> NIGHT15 orders have AOV ₹472.33 vs ₹475.68 without the promo (no AOV lift), and night AOV (₹475) is structurally ~18% below daytime bands (₹573–579).'
    ]);
  }

  function expFrequencyAnswer() {
    var noc = O.night_orders_per_customer, perAct = O.night_orders_per_night_active_customer, wk = O.night_active_weeks_per_customer, tot = O.total_orders_per_customer, day = O.day_orders_per_customer;
    var w1 = W[0], w8 = W[7];
    return '<b>Frequency: free delivery lifted night ordering +14.9% across the 8 weeks — then it faded.</b>' + bl([
      '<b>Night orders per assigned customer:</b> ' + F.num(noc.mean_treat, 4) + ' free vs ' + F.num(noc.mean_control, 4) + ' control → <b>+' + F.num(noc.diff, 4) + '</b> (95% CI ' + F.num(noc.ci_low, 4) + ' to ' + F.num(noc.ci_high, 4) + ', p&lt;0.0001; +' + F.num(noc.rel_lift_pct, 1) + '%).',
      '<b>Among night-active customers:</b> ' + F.num(perAct.mean_treat, 3) + ' vs ' + F.num(perAct.mean_control, 3) + ' night orders (+' + F.num(perAct.diff, 3) + ', CI ' + F.num(perAct.ci_low, 3) + ' to ' + F.num(perAct.ci_high, 3) + '); active weeks ' + F.num(wk.mean_treat, 3) + ' vs ' + F.num(wk.mean_control, 3) + ' (+' + F.num(wk.diff, 3) + ').',
      '<b>Total orders per customer:</b> ' + F.num(tot.mean_treat, 3) + ' vs ' + F.num(tot.mean_control, 3) + ' (+' + F.num(tot.diff, 3) + ', p ' + F.pval(tot.p_value) + '); the extra orders are almost entirely night orders (day +' + F.num(day.diff, 3) + ', p ' + F.pval(day.p_value) + ').',
      '<b>But it is novelty:</b> weekly night orders/customer lift fell from +' + F.num(w1.night_orders_lift_pct, 1) + '% in W1 (diff +' + F.num(w1.orders_per_customer_diff, 4) + ') to +' + F.num(w8.night_orders_lift_pct, 1) + '% in W8 (diff ' + F.signedNum(w8.orders_per_customer_diff, 4) + ', p ' + F.pval(w8.orders_p) + '); weekly trend −0.00337 orders/customer/week (p≈5×10⁻¹⁴).',
      '<b>So:</b> the frequency lift is real in the data, but it is a temporary response to a zero fee, not a durable habit.'
    ]);
  }

  function expMarginAnswer() {
    var cm = E.order_level.cm, nr = E.order_level.net_revenue, bp = E.order_level.cm_before_store, ncm = O.night_cm_per_customer, tcm = O.total_cm_per_customer, dayCm = O.day_cm_per_customer;
    var w1 = W[0], w8 = W[7];
    return '<b>Margin: free delivery destroyed about ₹25 of contribution margin per night order and did not buy enough volume to recover it.</b>' + bl([
      '<b>Per night order:</b> CM ' + as(bp.control_mean) + ' → ' + as(bp.treat_mean) + ' before store (' + as(bp.diff) + '); after store ' + as(cm.control_mean) + ' → ' + as(cm.treat_mean) + ' = <b>' + as(cm.diff) + '</b> (95% CI ' + as(cm.ci_low) + ' to ' + as(cm.ci_high) + ', customer-cluster p&lt;0.0001).',
      '<b>Mechanism:</b> net revenue/order fell by ' + a(Math.abs(nr.diff)) + ' (' + a(nr.control_mean) + ' → ' + a(nr.treat_mean) + ') because the ₹25 fee went to zero and AOV did not rise (+' + a(E.order_level.gmv.diff) + ', p ' + F.pval(E.order_level.gmv.p_value) + ').',
      '<b>Per assigned customer (8 weeks):</b> night CM <span class="neg">' + as(ncm.diff) + '</span> (CI ' + as(ncm.ci_low) + ' to ' + as(ncm.ci_high) + '); total CM (night + day) <span class="neg">' + as(tcm.diff) + '</span> (CI ' + as(tcm.ci_low) + ' to ' + as(tcm.ci_high) + ', p&lt;0.001). Day CM ' + as(dayCm.diff) + ' (CI ' + as(dayCm.ci_low) + ' to ' + as(dayCm.ci_high) + ', p ' + F.pval(dayCm.p_value) + ') gives no offset.',
      '<b>Scale:</b> across 21,098 free-delivery customers, total CM is about <b>' + lk(tcm.diff * 21098, 2, true) + '</b> lower over 8 weeks; night CM alone is ' + lk(-5.63e5) + ' in the free arm vs ' + lk(-1.52e5) + ' in control.',
      '<b>Why volume did not save it:</b> free-arm night orders rose 14.9% (+2,165 orders), but each extra order lost money; and the frequency lift decayed to ~0 by week 8 while the per-order loss persisted (weekly free-arm night CM ' + F.inr(w1.cm_per_customer_t, 2) + ' in W1 to ' + F.inr(w8.cm_per_customer_t, 2) + ' in W8 per customer).'
    ]);
  }

  function expNoveltyAnswer() {
    var lines = W.map(function (r) {
      return 'W' + r.exp_week + ' ' + F.signedNum(r.orders_per_customer_diff, 4) + ' (' + pc(r.night_orders_lift_pct, 1, true) + ', p ' + F.pval(r.orders_p) + ')';
    }).join('; ');
    var w1 = W[0], w8 = W[7];
    return '<b>Novelty: yes — the lift was largest in week 1 and statistically zero by week 8, while the cost never faded.</b>' + bl([
      '<b>Weekly difference in night orders per customer (free − control):</b> ' + lines + '.',
      '<b>Trend:</b> ' + F.signedNum(E.trend.coef, 5) + ' orders/customer/week (95% CI ' + F.signedNum(E.trend.ci_low, 5) + ' to ' + F.signedNum(E.trend.ci_high, 5) + ', p≈5×10⁻¹⁴); joint W1–W6 p≈2×10⁻¹⁷. The first-two-week average diff is +' + F.num(E.w1_w2_avg, 4) + ' vs +' + F.num(E.w7_w8_avg, 4) + ' in weeks 7–8.',
      '<b>Orders per week converged:</b> control night orders rose from ' + F.num(w1.night_orders_c) + ' (W1) to ' + F.num(w8.night_orders_c) + ' (W8) while free fell from ' + F.num(w1.night_orders_t) + ' to ' + F.num(w8.night_orders_t) + ' — by W8 the arms are at the same run-rate (~1,760–1,780/week; lift +' + F.num(w8.night_orders_lift_pct, 1) + '%).',
      '<b>Trial conversion lift also faded:</b> +' + F.num(w1.conv_diff_pp, 2) + ' pp in W1 [' + F.num(w1.conv_ci_low_pp, 2) + ', ' + F.num(w1.conv_ci_high_pp, 2) + '] to ' + F.signedNum(w8.conv_diff_pp, 2) + ' pp in W8 [' + F.signedNum(w8.conv_ci_low_pp, 2) + ', ' + F.signedNum(w8.conv_ci_high_pp, 2) + '].',
      '<b>The cost did not fade:</b> free-arm night CM per customer was ' + F.inr(w1.cm_per_customer_t, 2) + ' in W1 … ' + F.inr(w8.cm_per_customer_t, 2) + ' in W8, versus ' + F.inr(w1.cm_per_customer_c, 2) + ' … ' + F.inr(w8.cm_per_customer_c, 2) + ' in control — a persistent ~₹2.2–2.8/customer/week gap.',
      '<b>Caveat:</b> measured over 8 weeks. We cannot rule out a slow habit effect beyond week 8, but the benefit is already flat by week 8 while the loss is immediate.'
    ]);
  }

  // ---- other metric answers
  function slaAnswer() {
    var b = M.halo;
    return '<b>On-time performance: night looks better because the promise is looser — and lateness does not drive refunds.</b>' + bl([
      '<b>Night (00–04):</b> on-time <b>80.3%</b>, average delivery 12.5 min against a <b>15-min</b> promise; by city 79.9%–80.7%.',
      '<b>Daytime bands:</b> on-time 66.3%–67.3%, average 9.1 min against a <b>10-min</b> promise — night orders are actually slower in absolute minutes.',
      '<b>Lateness vs refunds (delivered orders, all days):</b> on-time 3.35% refunded, 1–2 min late 3.08%, 3–5 min late 3.08%, &gt;5 min late 3.01%. Refund rate does not rise with lateness (it is slightly lower).',
      '<b>So:</b> night refunds (4.62% vs 2.99% day) are a product/quality/fraud question, not an SLA penalty. Do not tighten the night promise to “fix” refunds; keep the 15-min promise and investigate the refund reasons.'
    ]);
  }

  function refundAnswer() {
    return '<b>Refunds: night refunds are 1.5× more common than daytime, costing ' + lk(-379000) + ' of GMV in 56 nights.</b>' + bl([
      '<b>Rate:</b> <b>4.62%</b> of delivered night orders were refunded (1,357 orders) vs <b>2.99%</b> in the day (4,320 orders).',
      '<b>Size:</b> average refund −₹279.29 (mean 60% of base GMV); total −' + lk(378998) + ' = 2.72% of night GMV. After refunds night net GMV is ' + a(NIGHT.net_gmv_po) + '/order.',
      '<b>Margin impact:</b> refunds reduce net revenue by 22% of the refunded amount — about ' + lk(83380) + ' of night net revenue (₹0.83 L), already included in the ' + as(NIGHT.cm_per_order) + '/order CM.',
      '<b>Not caused by late delivery:</b> refund rate is 3.35% for on-time orders and 3.01% for orders &gt;5 min late (night: ~4.7% on-time vs ~2.9% &gt;5 min late). So the night refund gap is not an SLA story.',
      '<b>Cleaning note:</b> refund rows are negative-GMV <code>-R</code> rows matched to their base delivered order; counting them as orders or by their own timestamps would create 2,946 phantom night refunds (1,461 before launch, 1,251 at closed stores). They are not night orders.'
    ]);
  }

  function cancelAnswer() {
    return '<b>Cancellations: night orders cancel at 4.10% vs 2.49% in the day.</b>' + bl([
      '<b>Night:</b> 1,253 cancelled of 30,596 attempted (delivered + cancelled) = <b>4.10%</b>. <b>Day:</b> 3,684 of 148,067 = <b>2.49%</b>.',
      '<b>Money:</b> cancelled orders carry ' + lk(4844611.57) + ' of booked GMV, all excluded from GMV, net revenue and margin because the order was never fulfilled (and none had refunds attached).',
      '<b>Why it matters:</b> night has both a higher cancellation rate and a higher refund rate, so the quality-of-experience gap is not only in the delivered orders. Investigate whether payment failures, store closures or rider unavailability drive night cancellations.'
    ]);
  }

  function discountAnswer() {
    return '<b>Discounts: modest, entirely NIGHT15, and not the reason night loses money.</b>' + bl([
      '<b>Night promo usage:</b> 18.1% of night orders (5,317 of 29,343) used a promo — all NIGHT15 — at an average of ₹59.82 off; total spend <b>' + lk(318079) + '</b> = <b>2.28%</b> of night GMV.',
      '<b>Day comparison:</b> 17.9% of day orders discounted (SAVE15), avg ₹65.54, ₹16.93 L = 2.04% of day GMV. Night discounting is similar in % terms and slightly higher as a share of GMV.',
      '<b>No AOV lift:</b> NIGHT15 orders average ₹472.33 vs ₹475.68 with no promo — the discount does not buy bigger baskets.',
      '<b>Context:</b> the average night discount is ' + a(NIGHT.discount / NIGHT.orders) + '/order vs the ' + as(-NIGHT.cm_per_order) + '/order loss and the ₹25 fee given away by free delivery. NIGHT15 is not the problem; free delivery and low store density are.'
    ]);
  }

  function repeatAnswer() {
    var hu = 8968, hr = M.sql_headlines.q9b_return[0];
    return '<b>Retention: night users are the most engaged customers — but they were already heavier users before night existed.</b>' + bl([
      '<b>Night users:</b> ' + F.num(hu) + ' customers placed ≥1 night order; they average <b>6.71 orders</b> in 8 weeks (0.84/week, 3.27 night orders, 6.3 active days), repeat rate 98.0%, and average GMV ₹3,531.',
      '<b>Day-only users:</b> ' + F.num(28612) + ' customers average 3.97 orders (0.50/week, 3.8 active days), repeat rate 80.1%, GMV ₹2,284.',
      '<b>They come back:</b> ' + F.num(hr.returned_in_later_week) + ' of ' + F.num(hr.night_users) + ' night users (' + F.num(hr.return_rate_pct, 1) + '%) placed another order in a later week.',
      '<b>But correlation ≠ causation:</b> future night users already placed +0.055 more day orders than others in the 8 weeks <i>before</i> night launched (3.454 vs 3.399), and the experiment shows no day halo. Their value is a reason to keep a night offer, not to subsidise it at −₹24/order.'
    ]);
  }

  function totalAnswer() {
    var pm = M.pnl.pre_launch;
    return '<b>Whole-business contribution margin since launch.</b>' + bl([
      '<b>Post-launch (56 nights):</b> total CM <b class="pos">+' + lk(POST.cm) + '</b> on ' + F.num(POST.orders) + ' delivered orders, ' + lk(POST.gmv) + ' GMV and ' + lk(POST.net_revenue) + ' net revenue.',
      '<b>Daytime:</b> +' + lk(DAY.cm) + ' on ' + F.num(DAY.orders) + ' orders (' + as(DAY.cm_per_order) + '/order; AOV ' + a(DAY.aov, 0) + ').',
      '<b>Night:</b> <span class="neg">' + lk(NIGHT.cm) + '</span> on ' + F.num(NIGHT.orders) + ' orders (' + as(NIGHT.cm_per_order) + '/order; AOV ' + a(NIGHT.aov, 0) + ') — a ' + lk(-NIGHT.cm) + ' drag, about ' + pc(-NIGHT.cm / DAY.cm * 100, 1) + ' of daytime CM.',
      '<b>Pre-launch comparison (8 weeks before 28 Sep):</b> ' + F.num(pm.orders) + ' day-only delivered orders, AOV ' + a(pm.aov, 0) + ', CM +' + lk(pm.cm) + ' (' + as(pm.cm_per_order) + '/order). Post-launch daytime CM is +' + lk(DAY.cm) + ' — so daytime did not collapse after night launched.',
      '<b>Read:</b> the core daytime business is healthy; night is small in revenue (14.2% of net revenue) but destroys ' + pc(-NIGHT.cm / DAY.cm * 100, 1) + ' of its CM.'
    ]);
  }

  function hourlyAnswer() {
    var s = Z.aggregate({ city: -1, week: 0, group: -1, store: -1, band: -1, ignoreBand: true, nightOnly: false });
    var hours = s.byHour;
    var nightTxt = [];
    for (var h = 0; h <= 3; h++) { var b = hours[h]; nightTxt.push((h < 10 ? '0' : '') + h + ':00 → ' + F.num(b.n) + ' orders, CM ' + as(b.cm / b.n)); }
    var bands = s.byBand, bandTxt = [], names = ['Night 00–04', 'Morning 06–12', 'Afternoon 12–16', 'Evening 16–20', 'Late 20–24'];
    for (var k = 0; k < 5; k++) { var q = bands[k]; bandTxt.push(names[k] + ' <b>' + as(q.cm / q.n) + '</b> (' + F.num(q.n) + ' orders, AOV ' + a(q.gmv / q.n, 0) + ')'); }
    return '<b>Contribution margin by hour band and by night hour.</b>' + bl([
      '<b>Night hours (IST):</b> ' + nightTxt.join('; ') + '. Every night hour loses ~₹24–25/order.',
      '<b>Daytime bands:</b> ' + bandTxt.slice(1).join('; ') + '. Hours 04–05 (04:00–06:00) are closed and have zero delivered orders.',
      '<b>All bands:</b> ' + bandTxt.join('; ') + '.',
      '<b>Shape:</b> night has a lower AOV (₹475 vs ₹573–579), a ₹58 rider cost (vs ₹34), and store cost (~₹70/order) that the day does not carry. Late 20–24 is slightly less profitable than other day bands because of the ₹42 rider cost for 22–23 and AOV mix.'
    ]);
  }

  function definitionAnswer() {
    return '<b>Definitions used throughout.</b>' + bl([
      '<b>Night</b> = orders placed 00:00–04:00 IST. Service is closed 04:00–06:00 IST (zero delivered orders there). Hours 20:00–24:00 are “Late”, not night.',
      '<b>Launch / experiment period:</b> 28 Sep 2026 00:00 IST to 22 Nov 2026 23:59 IST = 56 nights, 8 experiment weeks. Data starts 3 Aug 2026 06:00 IST (8-week pre-period); the last raw timestamp is 23 Nov 05:03 IST, but that truncated 57th night has no delivered night orders and is excluded.',
      '<b>Scope:</b> 4 cities (Bengaluru, Mumbai, Gurugram, Hyderabad); 16 night-enabled stores (4 per city); 42,000 assigned customers (20,902 control, 21,098 free delivery); 1,598 never ordered.',
      '<b>Night share of orders</b> uses delivered orders only. “Post-launch” in the dashboard = all orders after 28 Sep; the PDF/report often quotes the 56-night core window, which is the same set of delivered night orders.'
    ]);
  }

  function aovAnswer() {
    var bands = Z.aggregate({ city: -1, week: 0, group: -1, store: -1, band: -1, ignoreBand: true, nightOnly: false }).byBand;
    var names = ['Night 00–04', 'Morning 06–12', 'Afternoon 12–16', 'Evening 16–20', 'Late 20–24'];
    var day = [];
    for (var k = 1; k < 5; k++) day.push(names[k] + ' ' + a(bands[k].gmv / bands[k].n, 0));
    return '<b>AOV: night orders are ~18% smaller than daytime orders.</b>' + bl([
      '<b>Night AOV:</b> ' + a(NIGHT.aov) + ' (GMV) → net GMV after refunds ' + a(NIGHT.net_gmv_po) + '; average discount ' + a(NIGHT.discount / NIGHT.orders) + '; delivery fee ' + a(NIGHT.delivery_fee / NIGHT.orders) + '; net revenue ' + a(NIGHT.net_revenue_po) + '/order.',
      '<b>Daytime bands:</b> ' + day.join(' · ') + '. Daytime average AOV ' + a(DAY.aov, 0) + '.',
      '<b>Why night AOV is lower:</b> late-night baskets are smaller and the mix skews to individual occasions. The lower AOV feeds a 22% commission so night earns less gross profit per order before any cost differences.',
      '<b>Not a promo problem:</b> NIGHT15 users have AOV ₹472.33 vs ₹475.68 without; and in the experiment free delivery changed AOV by only +' + a(E.order_level.gmv.diff) + ' (p ' + F.pval(E.order_level.gmv.p_value) + ').'
    ]);
  }

  function whyLosingAnswer() {
    return '<b>Why night loses money: three cost gaps and a pricing giveaway — not discounts.</b>' + bl([
      '<b>Start:</b> night AOV ' + a(NIGHT.aov) + ' → net GMV ' + a(NIGHT.net_gmv_po) + ' (refunds −' + a(-NIGHT.refunds / NIGHT.orders) + '/order) → 22% commission ' + a(0.22 * (NIGHT.net_gmv_po - NIGHT.discount / NIGHT.orders)) + ' + delivery fee ' + a(NIGHT.delivery_fee / NIGHT.orders) + ' = <b>net revenue ' + a(NIGHT.net_revenue_po) + '</b>.',
      '<b>1. Rider surcharge:</b> ₹58 at night vs ₹34 in the day (+₹24), because of the 00–04 surcharge. Cost line: ' + as(-58) + '/order.',
      '<b>2. Store density:</b> ₹2,300 per night-enabled store per night spread over only 32.8 orders/store-night = <b>' + a(NIGHT.store_cost_po) + '/order</b> — the single biggest cost. At the ₹25 fee a store needs ' + F.num(Q5.filter(function (r) { return r.fee_regime === 'control'; })[0].breakeven_orders_per_store_night, 1) + ' orders/night. All 8 Gurugram/Hyderabad stores do 22–24 orders and lose ₹37–46/order even with the fee.',
      '<b>3. Free delivery:</b> half of all night customers paid ₹0 (the free-delivery arm), dragging the average fee down to ' + a(NIGHT.delivery_fee / NIGHT.orders) + ' vs ₹15 in the day. In the experiment, free delivery cut CM by ' + as(E.order_level.cm.diff) + '/order and did not buy durable volume.',
      '<b>Not the cause:</b> discounts are only ' + pc(NIGHT.discount / NIGHT.gmv * 100, 2) + ' of night GMV; AOV is lower but not catastrophic; lateness does not drive refunds; the basic product is not broken — before store cost night is <span class="pos">' + as(NIGHT.cm_before_store_po) + '/order</span>.',
      '<b>Fix order:</b> restore the ₹25 fee first, then fix density in Gurugram/Hyderabad (consolidate or exit). With both, night CM becomes +₹0.98 L instead of −₹7.15 L.'
    ]);
  }

  function profitabilityAnswer() {
    return '<b>No — night orders are not contribution-margin positive in aggregate.</b>' + bl([
      '<b>Per order:</b> CM is <b class="neg">' + as(NIGHT.cm_per_order) + '</b> (' + pc(NIGHT.cm_per_order / NIGHT.aov * 100, 1) + ' of GMV): net revenue ' + a(NIGHT.net_revenue_po) + ' − rider ₹58 − packaging ₹7 − store cost ' + a(NIGHT.store_cost_po) + '. Before store cost, night is <span class="pos">' + as(NIGHT.cm_before_store_po) + '/order</span>.',
      '<b>Total:</b> 29,343 night orders in 56 nights lost <b class="neg">' + lk(Math.abs(NIGHT.cm)) + '</b>; daytime earned <b class="pos">+' + lk(DAY.cm) + '</b> (' + as(DAY.cm_per_order) + '/order; all day bands +₹92.95 to +₹96.50). Post-launch total CM is +' + lk(POST.cm) + '.',
      '<b>Not every store is a loser:</b> 8 of 16 stores clear break-even at the ₹25 fee — all 4 Bengaluru (CM ' + as(6.49) + ' to ' + as(10.30) + '/order in the control arm) and all 4 Mumbai (' + as(0.54) + ' to ' + as(3.32) + '/order). All 8 Gurugram/Hyderabad stores lose ₹37–46/order even at the ₹25 fee.',
      '<b>Break-even:</b> at the ₹25 fee a store-night needs ' + F.num(Q5.filter(function (r) { return r.fee_regime === 'control'; })[0].breakeven_orders_per_store_night, 1) + ' orders (CM before store ₹59.13); at free delivery ' + F.num(Q5.filter(function (r) { return r.fee_regime === 'free_delivery'; })[0].breakeven_orders_per_store_night, 1) + '; blended actual ' + F.num(Q5.filter(function (r) { return r.fee_regime === 'blended (actual mix)'; })[0].breakeven_orders_per_store_night, 1) + ' vs 32.8 actual.',
      '<b>What would make it positive:</b> charging ₹25 to everyone cuts the loss to ' + lk(E.scenarios[1].cm) + '; focusing on BLR + Mumbai at ₹25 turns it into <span class="pos">+' + lk(E.scenarios[2].cm) + '</span> on 19,043 orders.'
    ]);
  }

  function sizeAnswer() {
    return '<b>How big is night? ' + pc(NIGHT.orders / POST.orders * 100, 1) + ' of post-launch delivered orders, ' + pc(NIGHT.gmv / POST.gmv * 100, 1) + ' of GMV, ' + pc(NIGHT.net_revenue / POST.net_revenue * 100, 1) + ' of net revenue — and a negative share of profit.</b>' + bl([
      '<b>Night:</b> ' + F.num(NIGHT.orders) + ' delivered orders, GMV ' + lk(NIGHT.gmv) + ' (' + a(NIGHT.aov) + ' AOV), net revenue ' + lk(NIGHT.net_revenue) + ', CM <span class="neg">' + lk(NIGHT.cm) + '</span> (' + as(NIGHT.cm_per_order) + '/order).',
      '<b>Day:</b> ' + F.num(DAY.orders) + ' delivered orders, GMV ' + lk(DAY.gmv) + ' (' + a(DAY.aov, 0) + ' AOV), net revenue ' + lk(DAY.net_revenue) + ', CM <span class="pos">+' + lk(DAY.cm) + '</span> (' + as(DAY.cm_per_order) + '/order).',
      '<b>Post-launch total:</b> ' + F.num(POST.orders) + ' delivered orders, GMV ' + lk(POST.gmv) + ', net revenue ' + lk(POST.net_revenue) + ', CM +' + lk(POST.cm) + '. Add ' + F.num(CLEAN.cancelled_n) + ' cancelled orders (not in GMV/CM) → ' + F.num(POST.orders + CLEAN.cancelled_n) + ' post-launch orders attempted.',
      '<b>Customers:</b> 8,968 customers placed at least one night order (21.4% of 42,000 assigned), contributing 3.27 night orders each on average; 6.71 total orders vs 3.97 for day-only users.'
    ]);
  }

  // ------------------------------------------------------------------ router
  function route(raw) {
    var ql = String(raw || '').toLowerCase().replace(/[’]/g, "'").trim();
    var t = ' ' + ql.replace(/[^a-z0-9\u20b9%&.\- ]+/g, ' ').replace(/\s+/g, ' ') + ' ';
    if (!t.trim()) return helpAnswer();
    var ci = detectCity(t);
    var code = storeCode(ql);

    // 1. greeting / help / thanks
    if (/^\s*(hi|hey|hello|yo|namaste|hola)\b/.test(t) || re('what can you (do|answer)|how (do|can) i (use|ask)|^\\s*(help|thanks|thank you|cool|great|awesome)\\b|capabilit|who are you').test(t)) return helpAnswer();

    // 2. could the experiment be wrong / robustness
    if (re('wrong|valid|robust|trust|reliable|believ|confound|srm|sample.?ratio|balance check|manipulation|randomi[sz]ation check|is the (experiment|test|result) (sound|right|ok|okay)|could .* (experiment|test|result).* (wrong|fail)|experiment.* (bias|failed|flaw)').test(t) && re('experiment|test|result|free|random|trial|srm|it\\b').test(t)) return robustnessAnswer();
    if (re('^\\s*(could|is|was|how).*(wrong|valid|robust|trust|bias)').test(t) && re('experiment|result|finding').test(t)) return robustnessAnswer();

    // 2b. risks / caveats
    if (re('\\brisks?\\b|caveats?|what could go wrong|downside|limitation|weakness|concern|what.*(worry|watch out)').test(t)) return risksAnswer();

    // 3. recommendation / decision / memo
    if (re('recommend|decision|memo|what should (we|zippto|the company|management) do|what would you do|should (we|zippto)|action plan|next steps|advice|strategy|exit|shut ?down|pause|stop (the )?(experiment|free|night|subsid)|keep (night|free)|charge (a )?fee|₹25 fee|rs 25 fee').test(t)) return recommendationAnswer();

    // 4. data quality / cleaning
    if (re('clean|data quality|\\bdq\\b|duplicate|time ?zone|utc|\\bist\\b|test order|phantom|spelling|dirty|audit|negative (gmv|row|refund)|refund rows?|-r\\b|how did you (fix|prepare|handle|treat).*(data|refund|order|time)|rows (before|after)|340,?249').test(t)) return dataQualityAnswer();

    // 5. forecast
    if (re('forecast|next (4|four|two|2|3|three) weeks|next month|december|coming weeks|predict|projection|demand.*(next|4|four|coming|week)|how many.*(night )?orders.*(next|coming|expect|need|staff|week)|staffing|how many orders (will|should|do we expect)|run.?rate').test(t)) return forecastAnswer(ci);

    // 6. day halo / incremental
    if (re('halo|cannibal|shift(ed|ing)?|displac|substitut|daytime|during the day|day orders?|day users?|day[ -]?part|spillover|incremental|additive|also order.*(day|more)|more.*during the day').test(t)) return haloAnswer();

    // 7. city / store / break-even (specific first)
    if (code) return storeSpecificAnswer(code);
    if (re('break.?even|breakeven|2300|2,300|orders per (store.?)?night|store.?night.*(need|require)|how many orders.*(store|night)').test(t)) return breakEvenAnswer(ci);
    if (re('\\bstores?\\b|store.?night|outlets?|which stores').test(t) && !re('how (was|is|are|do).*(compute|calculat)|formula|allocat|store cost|store.?night cost').test(t)) return storeGeneralAnswer();
    if (ci >= 0) return cityAnswer(ci);
    if (re('\\bcities\\b|\\bcity\\b|which city|best city|worst city|compare.*(city|cities)|by city').test(t)) return cityGeneralAnswer();

    // 8. formula / assumptions
    if (re('how (was|is|are|were|do|did|you).*(compute|calculat|deriv|built|get)|formula|definition|define|assumption|allocat|22%|commission|unit economics|what is (cm|contribution margin)|explain.*(margin|cm|store cost)|how does .*margin work|store cost|cost structure|what (are|is) the costs|cost lines').test(t)) return formulaAnswer();

    // 9. experiment block
    if (re('experiment|free[ -]?delivery|free night|zero fee|randomi|a/?b test|control arm|treatment|\\bitt\\b|subsid|free fee|fee experiment').test(t)) {
      if (re('novel|fade|decay|wear off|week ?[1-8]\\b|\\bw[1-8]\\b|long.?term|steady state|persist|over time|by week|first week|last week').test(t)) return expNoveltyAnswer();
      if (re('conversion|trial|new (night )?(customer|buyer|user)|acquire|first (night )?order|reach').test(t)) return expConversionAnswer();
      if (re('aov|basket|order value|ticket|spend more').test(t)) return expAovAnswer();
      if (re('frequency|how often|order more|orders per|volume|per customer').test(t)) return expFrequencyAnswer();
      if (re('margin|profit|\\bcm\\b|cost|lose|loss|money|rupee|earn|impact|destroy|aov').test(t)) return expMarginAnswer();
      return expSummaryAnswer();
    }
    // free-delivery / zero-fee phrasing without "experiment"
    if (re('free delivery|free-delivery|zero fee|free night|₹0 fee|rs 0').test(t)) {
      if (re('novel|fade|decay|week ?[1-8]|w[1-8]').test(t)) return expNoveltyAnswer();
      if (re('aov|basket|order value').test(t)) return expAovAnswer();
      if (re('conversion|trial').test(t)) return expConversionAnswer();
      return expMarginAnswer();
    }

    // 10. SLA / lateness
    if (re('on.?time|\\bsla\\b|late delivery|late deliveries|lateness|delivery time|promised? (time|minutes)|how fast|delay|late.*refund|refund.*late').test(t)) return slaAnswer();

    // 11. refunds / cancellations
    if (re('refund').test(t)) return refundAnswer();
    if (re('cancel').test(t)) return cancelAnswer();

    // 12. discounts
    if (re('discount|promo|night15|save15|coupon|voucher|offer').test(t)) return discountAnswer();

    // 13. repeat / retention
    if (re('repeat|retention|retain|loyal|come back|return(s|ing|ed)? (rate|later|to|in)|churn|how many customers|night users|active customers|engaged|how many people').test(t)) return repeatAnswer();

    // 14. total / overall / day
    if (re('whole[- ]business|overall|total (company|contribution |cm|margin|profit|gmv|orders|revenue)|company.*(profit|margin|cm)|daytime|day (business|profit|margin|cm|orders|revenue|economics)|\\bday\\b.*(profit|margin|\\bcm\\b|business|orders|revenue)|post.?launch.*(total|cm|margin|profit)|pre.?launch|before (the )?launch').test(t)) return totalAnswer();

    // 15. hourly / bands
    if (re('\\bhours?\\b|hour band|by band|bands?\\b|time of day|which time|best time|worst time|evening|morning|afternoon|midnight|late night hours|per hour|hourly').test(t)) return hourlyAnswer();

    // 16. definitions / scope
    if (re('what (counts|is|are).*(night|late)|definition|which hours|what hours|cutoff|time window|launch date|when did night|scope of the data|what period|date range|how long').test(t)) return definitionAnswer();

    // 17. AOV / unit price
    if (re('\\baov\\b|average order|basket|ticket|order value|average spend|order size').test(t)) return aovAnswer();

    // 18. why losing
    if (re('\\bwhy\\b').test(t) && re('lose|losing|loss|negative|unprofitable|money|margin|profit|bad|fail').test(t)) return whyLosingAnswer();

    // 19. profitability / margin / unit economics
    if (re('profitab|profit|margin|contribut|\\bcm\\b|making money|lose money|loss|unit economics|p&l|pnl|viable|worth (it|keeping)|economics|pre.?store|before store|overhead|bleed').test(t)) return profitabilityAnswer();

    // 20. size / orders / GMV
    if (re('how big|\\bsize\\b|share of|how many (night )?orders|total orders|night orders|\\bgmv\\b|revenue|volume|scale|grow').test(t)) return sizeAnswer();

    // 21. executive summary
    if (re('summar|key findings|tldr|tl;dr|overview|what did you find|main findings|conclusion|executive|everything|whole story').test(t)) return summaryAnswer();

    // fallbacks: if mentions night or orders, give summary
    if (re('night|order|zippto').test(t)) return summaryAnswer();

    return '<b>I’m a deterministic router over the cleaned Zippto data, so I did not recognise that phrasing.</b> I can answer questions about: ' +
      'night profitability · unit economics / why night loses money · hour bands · cities · stores &amp; break-even · the free-delivery experiment (conversion, frequency, AOV, margin, novelty, robustness) · ' +
      'refunds · cancellations · on-time delivery · discounts · repeat rates · data cleaning · day halo · 4-week forecast · the recommendation. ' +
      'Try one of the chips below, or mention a city (Bengaluru, Mumbai, Gurugram, Hyderabad) or a store ID (e.g. SBEN01, SMUM03, SGUR00).';
  }

  // ------------------------------------------------------------------ chat UI
  var SUGGESTS = [
    'Are night orders profitable?',
    'Why are night orders losing money?',
    'What did free delivery do to margin?',
    'Could the experiment result be wrong?',
    'Which stores clear break-even?',
    'Do night users order more during the day?',
    'What is the 4-week night forecast?',
    'How was contribution margin computed?'
  ];
  var SIDE = [
    ['Are night orders margin-positive?', '<b>No.</b> ' + as(NIGHT.cm_per_order) + '/order; ' + lk(NIGHT.cm) + ' over 56 nights. Before store cost: +' + a(NIGHT.cm_before_store_po) + '.'],
    ['Why does night lose money?', '₹58 rider (+₹24 vs day), ' + a(NIGHT.store_cost_po) + ' store cost per order on 32.8 orders/store-night, and free delivery cutting average fee to ' + a(NIGHT.delivery_fee / NIGHT.orders) + '.'],
    ['Did free delivery work?', 'Frequency +' + pc(O.night_orders_per_customer.rel_lift_pct, 1) + ', trial +0.35 pp (n.s.), CM/order ' + as(E.order_level.cm.diff) + ', total CM/customer ' + as(O.total_cm_per_customer.diff) + '. Faded to +' + F.num(W[7].night_orders_lift_pct, 1) + '% by week 8.'],
    ['What should Zippto do?', 'End blanket free delivery, charge ₹25, keep BLR + Mumbai (CM +' + lk(E.scenarios[2].cm) + ' on 19,043 orders), fix density or pause GUR + HYD.'],
    ['How many night orders next 4 weeks?', F.num(M.forecast_weekly[4].forecast_orders) + ' (95% CI ' + F.num(M.forecast_weekly[4].lo95) + '–' + F.num(M.forecast_weekly[4].hi95) + '), weekly run-rate ~3,500.']
  ];

  function addMsg(who, html) {
    var log = document.getElementById('chatLog');
    if (!log) return;
    var div = document.createElement('div');
    div.className = 'msg ' + who;
    div.innerHTML = html;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
  }

  function ask(text) {
    var q = String(text || '').trim();
    if (!q) return;
    addMsg('user', F.esc(q));
    var answer;
    try { answer = route(q); } catch (e) { answer = 'Something went wrong while computing that answer: ' + F.esc(e.message); }
    addMsg('bot', answer);
  }

  function initChat() {
    var form = document.getElementById('chatForm'), input = document.getElementById('chatInput');
    var chips = document.getElementById('suggests'), side = document.getElementById('askSideList');
    if (!form || !input) return;
    addMsg('bot', 'Hi — ask me anything about the Zippto night data. I compute live from the cleaned order-level bundle or quote the validated experiment/forecast results, so every number traces back to the data. What would you like to know?');
    form.addEventListener('submit', function (e) { e.preventDefault(); var v = input.value; input.value = ''; ask(v); });
    if (chips) {
      chips.innerHTML = SUGGESTS.map(function (s) { return '<button type="button" class="suggest">' + F.esc(s) + '</button>'; }).join('');
      chips.addEventListener('click', function (e) {
        var b = e.target.closest ? e.target.closest('button.suggest') : null;
        if (!b) return;
        ask(b.textContent);
      });
    }
    if (side) {
      side.innerHTML = SIDE.map(function (it) { return '<div class="qa"><div class="q">' + it[0] + '</div><div class="a">' + it[1] + '</div></div>'; }).join('');
    }
  }

  Z.ask = ask;
  Z.initChat = initChat;
  Z._route = route;
})();
