/* Draws the charts on the latest snapshot page from the figures in <script id="latest-data">.
   Those figures are rewritten by the refresh job, so the charts always match the tables. */
(function () {
  var el = document.getElementById('latest-data');
  if (!el || typeof Chart === 'undefined') return;
  var d = JSON.parse(el.textContent);
  var RED = '#C8141B', BLUE = '#2E75B6', GOLD = '#B8860B', GREY = '#595959', TEAL = '#1B7F79';
  function opts(title, extra) {
    var o = { responsive: true, maintainAspectRatio: false,
      plugins: { title: { display: true, text: title }, legend: { position: 'bottom' } } };
    for (var k in (extra || {})) o[k] = extra[k];
    return o;
  }
  function make(id, cfg) { var c = document.getElementById(id); if (c) new Chart(c, cfg); }

  make('lc-aum', { data: { labels: d.m, datasets: [
      { type: 'bar', label: 'Net flow (₹ cr)', data: d.nf, backgroundColor: d.nf.map(function (v) { return v < 0 ? RED : BLUE; }), yAxisID: 'y' },
      { type: 'line', label: 'Industry AUM (₹ L cr)', data: d.aum, borderColor: GREY, backgroundColor: GREY, yAxisID: 'y1' }] },
    options: opts('AUM and net flows, last 13 months', { scales: { y: { title: { display: true, text: '₹ crore' } },
      y1: { position: 'right', grid: { drawOnChartArea: false }, title: { display: true, text: '₹ lakh crore' } } } }) });

  make('lc-class', { type: 'bar', data: { labels: d.m, datasets: [
      { label: 'Equity', data: d.eqnf, backgroundColor: BLUE }, { label: 'Debt', data: d.debtnf, backgroundColor: GREY },
      { label: 'Hybrid', data: d.hynf, backgroundColor: TEAL }, { label: 'Passive', data: d.pasnf, backgroundColor: GOLD }] },
    options: opts('Net flows by asset class (₹ crore)') });

  make('lc-sip', { type: 'bar', data: { labels: d.sipm, datasets: [
      { label: 'SIP contribution (₹ cr)', data: d.sipc, backgroundColor: BLUE }] },
    options: opts('Monthly SIP contribution (₹ crore)', { scales: { y: { min: Math.floor(Math.min.apply(null, d.sipc) * 0.9 / 1000) * 1000 } } }) });

  make('lc-movers', { type: 'bar', data: { labels: d.mvl, datasets: [
      { label: 'Change in net flow (₹ cr)', data: d.mvs, backgroundColor: d.mvs.map(function (v) { return v < 0 ? RED : BLUE; }) }] },
    options: opts('Biggest swings in category net flows (₹ crore)', { indexAxis: 'y' }) });

  make('lc-kotak', { type: 'line', data: { labels: d.kq, datasets: [
      { label: 'Kotak share of industry QAAUM (%)', data: d.ks, borderColor: RED, backgroundColor: RED }] },
    options: opts('Kotak AMC share of industry average AUM (%)') });

  make('lc-pms', { type: 'line', data: { labels: d.pm, datasets: [
      { label: 'Discretionary', data: d.pdisc, borderColor: BLUE, backgroundColor: BLUE },
      { label: 'Non-discretionary', data: d.pnon, borderColor: TEAL, backgroundColor: TEAL },
      { label: 'Advisory', data: d.padv, borderColor: GOLD, backgroundColor: GOLD },
      { label: 'Co-investment', data: d.pco, borderColor: GREY, backgroundColor: GREY }] },
    options: opts('PMS industry AUM by service type (₹ lakh crore)') });
})();
