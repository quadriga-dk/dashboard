// activities.js  –  Data loading & chart rendering for activities.html

const DATA_BASE = 'data/';

// ── helpers ──────────────────────────────────────────────────────────────────

async function loadJSON(filename) {
  const res = await fetch(DATA_BASE + filename);
  if (!res.ok) throw new Error(`Could not fetch ${filename}`);
  return res.json();
}

// Project palette – matches styles.css tokens and charts.js PALETTE/BLOOM_COLORS
// Does NOT use the category-number colors (those mean specific Bloom/competency things)
const COMM_PALETTE = [
  '#769dd1',   // PALETTE.indigo
  '#b1c9ef',   // PALETTE.indigo
  '#818bac',   // quadriga-main-45
  '#9fc796',   // green tone
  '#f5c998',   // yellow tone
  '#9cb8de',   // quadriga-main-web
  '#8e83a5',   // muted purple
  '#8ebeca',   // soft teal
  '#e89f7f',   // warm orange
  '#d9de9c',   // soft red
  '#abb0bc',   // default grey
  '#6d597a',   // deeper muted purple
  '#e7a9c0',   // soft pink (matches --card-bg-pink)
  '#c58a5a',   // amber / brown
  '#9cd9de',   // deeper green (matches --card-bg-green)
  '#a19cde',   // deeper teal / cyan
  '#5b6b8c',   // slate blue
  '#d8de9c',   // soft muted light blue (lightest, closes the palette softly)
];

// ── KPI counter-up ────────────────────────────────────────────────────────────
function setKPI(id, value) {
  const el = document.getElementById(id);
  if (!el) return;
  const target = parseInt(value, 10);
  if (isNaN(target)) { el.textContent = value; return; }
  let current = 0;
  const step = Math.ceil(target / 40);
  const timer = setInterval(() => {
    current = Math.min(current + step, target);
    el.textContent = current;
    if (current >= target) clearInterval(timer);
  }, 30);
}

// ── Donut chart ───────────────────────────────────────────────────────────────
function renderDonut(elId, labels, series, colors, height = 350) {
  const el = document.getElementById(elId);
  if (!el) return;
  new ApexCharts(el, {
    chart: { type: 'donut', height: height, fontFamily: 'inherit' },
    series, labels,
    colors: colors || COMM_PALETTE,
    legend: { 
      show: true,
      position: 'right',
      offsetY: 0,
      fontSize: '12px',
      formatter: function (seriesName, opts) {
        const count = opts.w.globals.series[opts.seriesIndex];
        return `${seriesName} (${count})`;
      },
      itemMargin: { vertical: 4 },
      markers: { width: 12, height: 12, radius: 12 }
    },
    plotOptions: { pie: { donut: { size: '55%',
      labels: { show: true, total: { show: true, label: 'Gesamt', color: '#00305e', fontSize: '13px', fontWeight: 700 } }
    } } },
    dataLabels: { enabled: false },
    stroke: { width: 0 },
    tooltip: { y: { formatter: v => v } }
  }).render();
}

// ── Horizontal bar chart ──────────────────────────────────────────────────────
function renderHBar(elId, categories, data, color, height) {
  const el = document.getElementById(elId);
  if (!el) return;
  const paired = categories.map((c, i) => ({ c, v: data[i] })).sort((a, b) => b.v - a.v);
  new ApexCharts(el, {
    chart: { type: 'bar', height: height || Math.max(200, paired.length * 38), fontFamily: 'inherit', toolbar: { show: false } },
    plotOptions: { bar: { horizontal: true, borderRadius: 4, barHeight: '60%', dataLabels: { position: 'center' } } },
    series: [{ name: 'Anzahl', data: paired.map(p => p.v) }],
    xaxis: { categories: paired.map(p => p.c), labels: { style: { fontSize: '11px' } } },
    yaxis: { labels: { style: { fontSize: '11px', colors: '#2c3e50' }, maxWidth: 220 } },
    colors: [color || '#00305e'],
    dataLabels: { enabled: true, style: { fontSize: '11px', colors: ['#ffffff'] }, offsetX: 0, dropShadow: { enabled: false } },
    grid: { borderColor: '#f0f0f0', xaxis: { lines: { show: true } } },
    tooltip: { y: { formatter: v => `${v}` } }
  }).render();
}

// Height ApexCharts uses for a horizontal bar of `counts` many categories.
// Used to size the neighbouring donut so the two cards have matching height
// and there is no empty strip under the shorter of the two charts.
function barHeight(counts) {
  const n = Object.keys(counts).length;
  return Math.max(200, n * 38);
}

// ── Area timeline chart ───────────────────────────────────────────────────────
function renderTimeline(elId, yearData, color) {
  const el = document.getElementById(elId);
  if (!el) return;
  new ApexCharts(el, {
    chart: { type: 'area', height: 200, fontFamily: 'inherit', toolbar: { show: false } },
    series: [{ name: 'Anzahl', data: yearData.map(d => d.count) }],
    xaxis: { categories: yearData.map(d => d.year), labels: { style: { fontSize: '11px' } } },
    yaxis: { min: 0, tickAmount: 3, labels: { style: { fontSize: '11px' } } },
    colors: [color || '#00305e'],
    fill: { type: 'gradient', gradient: { shadeIntensity: 1, opacityFrom: 0.35, opacityTo: 0.05, stops: [0, 100] } },
    stroke: { curve: 'smooth', width: 2.5 },
    markers: { size: 4, hover: { size: 6 } },
    dataLabels: { enabled: true, style: { fontSize: '11px' }, background: { enabled: false }, offsetY: -8 },
    grid: { borderColor: '#f0f0f0' },
    tooltip: { y: { formatter: v => v } }
  }).render();
}

// ── Stacked bar chart ─────────────────────────────────────────────────────────
function renderStackedBar(elId, years, seriesData, height = 260) {
  const el = document.getElementById(elId);
  if (!el) return;
  new ApexCharts(el, {
    chart: { type: 'bar', height: height, fontFamily: 'inherit', toolbar: { show: false }, stacked: true },
    plotOptions: { 
      bar: { 
        borderRadius: 3, 
        columnWidth: '55%',
        dataLabels: {
          total: { enabled: true, style: { fontSize: '11px', color: '#2c3e50', fontWeight: 600 } }
        }
      } 
    },
    series: seriesData,
    xaxis: { categories: years, labels: { style: { fontSize: '11px' } } },
    yaxis: { labels: { style: { fontSize: '11px' } } },
    colors: COMM_PALETTE,
    legend: { position: 'bottom', fontSize: '11px', itemMargin: { horizontal: 6, vertical: 4 } },
    dataLabels: { enabled: false },
    grid: { borderColor: '#f0f0f0' },
    tooltip: { y: { formatter: v => v } }
  }).render();
}

// ── Tag cloud ─────────────────────────────────────────────────────────────────
function renderTagCloud(elId, values, cssClass) {
  const el = document.getElementById(elId);
  if (!el) return;
  el.innerHTML = values.length
    ? values.map(v => `<span class="comm-tag ${cssClass}">${v}</span>`).join('')
    : '<span class="text-muted small">Keine Daten</span>';
}

// ── Main ──────────────────────────────────────────────────────────────────────
const SECTION_BEITRAEGE = 'Beiträge auf Veranstaltungen Dritter';
const SECTION_EIGENE    = 'Eigene Veranstaltungen';

async function initActivities() {
  try {
    const [stats, pubStats] = await Promise.all([
      loadJSON('register-stats.json'),
      loadJSON('publikationen-stats.json')
    ]);

    // ── KPIs ────────────────────────────────────────────────────────────────
    setKPI('kpi-beitraege', stats.bySection[SECTION_BEITRAEGE]);
    setKPI('kpi-veranstaltungen', stats.bySection[SECTION_EIGENE]);
    setKPI('kpi-teilnehmende', stats.totalParticipants);
    setKPI('kpi-publikationen', pubStats.total);

    // ── Beiträge auf Veranstaltungen Dritter ────────────────────────────────
    // Beitragsformat (Register N) – horizontal bar
    const beitragFormatCounts = stats.byFormat[SECTION_BEITRAEGE];
    const beitragFormatEntries = Object.entries(beitragFormatCounts).sort((a, b) => b[1] - a[1]);
    renderHBar('chart-veranstal-format', beitragFormatEntries.map(e => e[0]), beitragFormatEntries.map(e => e[1]), '#e89f7f'); // warm orange

    // Veranstaltungstyp (Register M) – donut  (height matches the adjacent bar)
    const beitragTypCounts = stats.byEventType[SECTION_BEITRAEGE];
    renderDonut('chart-veranstal-typ', Object.keys(beitragTypCounts), Object.values(beitragTypCounts), COMM_PALETTE, barHeight(beitragFormatCounts));

    // Veranstalter (normiert) (Register I) – tag cloud (Beiträge auf Dritter)
    renderTagCloud('tags-veranstalter', stats.veranstalter, 'tag-web');

    // ── Eigene Veranstaltungen (inkl. Ko-Organisation) ─────────────────────
    // Beitragsformat (Register N) – horizontal bar
    const eigenFormatCounts = stats.byFormat[SECTION_EIGENE];
    const eigenFormatEntries = Object.entries(eigenFormatCounts).sort((a, b) => b[1] - a[1]);
    renderHBar('chart-eigene-format', eigenFormatEntries.map(e => e[0]), eigenFormatEntries.map(e => e[1]), '#9fc796'); // green

    // Veranstaltungstyp (Register M) – donut (height matches the adjacent bar)
    const eigenTypCounts = stats.byEventType[SECTION_EIGENE];
    renderDonut('chart-eigene-typ', Object.keys(eigenTypCounts), Object.values(eigenTypCounts), COMM_PALETTE, barHeight(eigenFormatCounts));

    // Kooperationspartner (normiert) (Register K) – tag cloud (Eigene Veranstaltungen)
    renderTagCloud('tags-kooperationspartner', stats.kooperationspartner, 'tag-indigo');

    // ── Publikationen (from publikationen-stats.json) ─────────────────────
    // Donut: Publikationstyp (col F)
    const pubTypeCounts = pubStats.byType;
    renderDonut('chart-pub-typ',
      Object.keys(pubTypeCounts).map(k => k),
      Object.values(pubTypeCounts), COMM_PALETTE, 420);

    // Stacked bar: per year, per Kategorie (col G x col B)
    const pubCross = pubStats.byYearCategory || {};
    const pubCats = Object.keys(pubCross);
    const pubYears = [...new Set(pubCats.flatMap(c => Object.keys(pubCross[c] || {})))].sort();
    const pubSeries = pubCats.map(cat => ({
      name: cat,
      data: pubYears.map(y => (pubCross[cat][y] || 0))
    }));
    renderStackedBar('chart-pub-year', pubYears, pubSeries, 350);

    document.getElementById('comm-loading').classList.add('d-none');

  } catch (err) {
    console.error('Activities page error:', err);
    const el = document.getElementById('comm-loading');
    if (el) { el.textContent = 'Fehler beim Laden: ' + err.message; el.className = 'alert alert-danger'; }
  }
}

document.addEventListener('DOMContentLoaded', initActivities);
