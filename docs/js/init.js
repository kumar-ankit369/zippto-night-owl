/* =====================================================================
   Zippto Night Owl — page bootstrap: filters, DQ log, initial renders.
   ===================================================================== */
(function () {
  'use strict';
  var Z = window.ZD, F = Z.fmt, M = Z.M;

  function populateWeeks() {
    var sel = document.getElementById('fWeek');
    if (!sel) return;
    M.week_labels.forEach(function (label, i) {
      var opt = document.createElement('option');
      opt.value = String(i + 1);
      opt.textContent = label;
      sel.appendChild(opt);
    });
  }

  function renderDQ() {
    var table = document.getElementById('dqTable'), list = document.getElementById('dqList');
    if (table) {
      var html = '<table class="data"><thead><tr><th>#</th><th style="white-space:normal">Issue</th><th>Before</th><th>Affected</th><th>After</th><th style="white-space:normal">Fix</th></tr></thead><tbody>';
      M.dq.forEach(function (r) {
        html += '<tr><td>' + r.step + '</td><td style="white-space:normal;min-width:190px">' + F.esc(r.issue) + '</td><td>' + F.num(r.rows_before) + '</td><td>' + F.num(r.rows_affected) + '</td><td>' + F.num(r.rows_after) + '</td><td style="white-space:normal;min-width:220px" class="mut">' + F.esc(r.fix) + '</td></tr>';
      });
      html += '</tbody></table>';
      table.innerHTML = html;
    }
    if (list) {
      list.innerHTML = M.dq.map(function (r) {
        return '<li><b>Step ' + r.step + ' — ' + F.esc(r.issue) + '.</b> ' + F.num(r.rows_before) + ' → <b>' + F.num(r.rows_after) + '</b> rows (' + F.num(r.rows_affected) + ' affected). <i>Fix:</i> ' + F.esc(r.fix) + ' <span class="mut"><i>Evidence:</i> ' + F.esc(r.evidence) + '</span></li>';
      }).join('');
    }
  }

  function renderAll() {
    Z.renderKPIs();
    (Z.renderers || []).forEach(function (fn) {
      try { fn(); } catch (e) { console.error(e); }
    });
  }

  function bindFilters() {
    var ids = [['fCity', 'city'], ['fBand', 'band'], ['fWeek', 'week'], ['fGroup', 'group']];
    ids.forEach(function (pair) {
      var el = document.getElementById(pair[0]);
      if (!el) return;
      el.addEventListener('change', function () {
        Z.state[pair[1]] = el.value;
        if (pair[1] === 'city') Z.state.store = null;
        renderAll();
      });
    });
    var reset = document.getElementById('resetFilters');
    if (reset) reset.addEventListener('click', function () {
      ['fCity', 'fBand', 'fWeek', 'fGroup'].forEach(function (id) { var el = document.getElementById(id); if (el) el.value = 'all'; });
      Z.state.city = 'all'; Z.state.band = 'all'; Z.state.week = 'all'; Z.state.group = 'all'; Z.state.store = null;
      renderAll();
    });
  }

  function init() {
    populateWeeks();
    bindFilters();
    renderDQ();
    try { Z.renderExperimentStatic(); } catch (e) { console.error('experiment static render', e); }
    try { Z.renderBonusStatic(); } catch (e) { console.error('bonus render', e); }
    try { Z.initChat(); } catch (e) { console.error('chat init', e); }
    renderAll();
    if (!window.Plotly) {
      var note = document.getElementById('filterNote');
      if (note) note.innerHTML = '<b>Charts need the Plotly CDN</b> — numbers still work.';
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
