"""
theme.py - Design system: CSS styles + JS scripts for the entire app.
These are plain strings (NOT f-strings) so CSS braces {} don't need escaping.
"""

CSS = """<style>
/* ════════════════════════════════════════════════════════════════
   FinTrack Design System - Premium Dark Sidebar + Modern UI
   ════════════════════════════════════════════════════════════════ */

/* ── CSS Variables ───────────────────────────────────────────── */
:root {
  --sidebar-w: 250px;
  --topbar-h: 64px;
  --sidebar-bg: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
  --sidebar-text: #94a3b8;
  --sidebar-hover: rgba(255,255,255,0.06);
  --sidebar-active: rgba(99,102,241,0.25);
  --body-bg: #f1f5f9;
  --card-bg: #ffffff;
  --card-shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04);
  --card-shadow-hover: 0 10px 25px rgba(0,0,0,0.08);
  --border: #e2e8f0;
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 16px;
  --radius-xl: 20px;
  --primary: #6366f1;
  --primary-light: #818cf8;
  --primary-dark: #4f46e5;
  --primary-glow: rgba(99,102,241,0.15);
  --income: #10b981;
  --income-light: rgba(16,185,129,0.12);
  --expense: #ef4444;
  --expense-light: rgba(239,68,68,0.12);
  --info: #06b6d4;
  --info-light: rgba(6,182,212,0.12);
  --warning: #f59e0b;
  --warning-light: rgba(245,158,11,0.12);
  --text: #0f172a;
  --text2: #64748b;
  --text3: #94a3b8;
  --gradient-primary: linear-gradient(135deg, #6366f1 0%, #818cf8 100%);
  --gradient-income: linear-gradient(135deg, #10b981 0%, #34d399 100%);
  --gradient-expense: linear-gradient(135deg, #ef4444 0%, #f87171 100%);
  --gradient-info: linear-gradient(135deg, #06b6d4 0%, #22d3ee 100%);
  --font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

/* ── Base ──────────────────────────────────────────────────── */
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: var(--font);
  background: var(--body-bg);
  color: var(--text);
  font-size: 14px;
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
a { text-decoration: none; color: var(--primary); }
a:hover { color: var(--primary-dark); }

/* ── App Layout ────────────────────────────────────────────── */
.app-layout { display: flex; min-height: 100vh; }

/* ── Sidebar ───────────────────────────────────────────────── */
.sidebar {
  width: var(--sidebar-w);
  min-height: 100vh;
  background: var(--sidebar-bg);
  display: flex;
  flex-direction: column;
  position: fixed;
  top: 0; left: 0;
  z-index: 100;
  overflow-y: auto;
  border-right: 1px solid rgba(255,255,255,0.05);
}
.sidebar-brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 1.5rem 1.25rem;
  font-size: 1.2rem;
  font-weight: 700;
  color: #fff;
  letter-spacing: -0.3px;
}
.sidebar-brand i {
  font-size: 1.6rem;
  background: var(--gradient-primary);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
.sidebar-brand span { background: none; -webkit-text-fill-color: #fff; }
.sidebar-nav-wrapper { flex: 1; padding: 0.5rem 0; }
.sidebar-nav { list-style: none; margin: 0; padding: 0 0.75rem; }
.sidebar-nav li { margin-bottom: 2px; }
.sidebar-link {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0.65rem 0.85rem;
  border-radius: 10px;
  color: var(--sidebar-text);
  font-size: 0.875rem;
  font-weight: 500;
  transition: all 0.2s ease;
  text-decoration: none;
}
.sidebar-link:hover {
  background: var(--sidebar-hover);
  color: #fff;
  transform: translateX(2px);
}
.sidebar-link.active {
  background: var(--sidebar-active);
  color: #fff;
  box-shadow: inset 3px 0 0 var(--primary-light);
}
.sidebar-link i {
  font-size: 1.1rem;
  width: 22px;
  text-align: center;
  flex-shrink: 0;
}
.sidebar-link.active i { color: var(--primary-light); }
.sidebar-divider { padding: 0 0.75rem; margin: 0.5rem 0; }
.sidebar-divider hr {
  border: none;
  border-top: 1px solid rgba(255,255,255,0.06);
  margin: 0;
}
.sidebar-section-label {
  padding: 0.5rem 0.85rem 0.25rem;
  font-size: 0.65rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 1px;
  color: rgba(255,255,255,0.25);
}
.sidebar-footer {
  padding: 0.75rem;
  border-top: 1px solid rgba(255,255,255,0.06);
}
.sidebar-user {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0.5rem 0.75rem;
  margin-bottom: 4px;
}
.user-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--gradient-primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 0.85rem;
  flex-shrink: 0;
  box-shadow: 0 2px 8px rgba(99,102,241,0.3);
}
.user-meta { display: flex; flex-direction: column; min-width: 0; }
.user-name { font-size: 0.825rem; font-weight: 600; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.user-email { font-size: 0.7rem; color: var(--sidebar-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* ── Main Content ──────────────────────────────────────────── */
.main-content {
  margin-left: var(--sidebar-w);
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: var(--topbar-h);
  padding: 0 1.5rem;
  background: rgba(255,255,255,0.85);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  z-index: 50;
}
.topbar-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text);
  letter-spacing: -0.3px;
  margin: 0;
}
.page-content { padding: 1.5rem; flex: 1; }

/* ── Cards ─────────────────────────────────────────────────── */
.card {
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--card-shadow);
  background: var(--card-bg);
  margin-bottom: 1rem;
  transition: box-shadow 0.2s;
}
.card:hover { box-shadow: var(--card-shadow-hover); }
.card-body { padding: 1.25rem; }
.card-title { font-size: 0.9rem; font-weight: 600; color: var(--text); margin-bottom: 1rem; }

/* ── KPI Cards ────────────────────────────────────────────── */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 1rem;
  margin-bottom: 1.5rem;
}
.kpi-card {
  background: var(--card-bg);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 1.25rem;
  display: flex;
  align-items: center;
  gap: 1rem;
  box-shadow: var(--card-shadow);
  transition: all 0.25s ease;
  position: relative;
  overflow: hidden;
}
.kpi-card::before {
  content: '';
  position: absolute;
  top: 0; left: 0;
  width: 4px;
  height: 100%;
  border-radius: 0 2px 2px 0;
}
.kpi-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--card-shadow-hover);
}
.kpi-card.balance-card::before { background: var(--gradient-primary); }
.kpi-card.income-card::before { background: var(--gradient-income); }
.kpi-card.expense-card::before { background: var(--gradient-expense); }
.kpi-card.net-card::before { background: var(--gradient-info); }
.kpi-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.35rem;
  flex-shrink: 0;
}
.bg-primary-soft { background: var(--primary-glow); }
.bg-success-soft { background: var(--income-light); }
.bg-danger-soft { background: var(--expense-light); }
.bg-info-soft { background: var(--info-light); }
.bg-warning-soft { background: var(--warning-light); }
.kpi-body { display: flex; flex-direction: column; gap: 2px; }
.kpi-label {
  font-size: 0.68rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.7px;
  color: var(--text2);
}
.kpi-value {
  font-size: 1.5rem;
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.5px;
}

/* ── Tables ───────────────────────────────────────────────── */
.table-wrap { overflow-x: auto; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
}
th {
  font-size: 0.68rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.7px;
  color: var(--text2);
  border-bottom: 2px solid var(--border);
  padding: 0.75rem 0.5rem;
  text-align: left;
  white-space: nowrap;
  background: #f8fafc;
}
td {
  padding: 0.75rem 0.5rem;
  border-bottom: 1px solid var(--border);
  color: var(--text);
  vertical-align: middle;
}
tr:last-child td { border-bottom: none; }
tbody tr:hover { background: #f8fafc; }
.type-badge {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
  flex-shrink: 0;
  transition: transform 0.2s;
}
tr:hover .type-badge { transform: scale(1.1); }
.type-badge.income { background: var(--income-light); color: var(--income); }
.type-badge.expense { background: var(--expense-light); color: var(--expense); }

/* ── Badges ───────────────────────────────────────────────── */
.badge {
  display: inline-block;
  padding: 0.25em 0.65em;
  font-size: 0.72rem;
  font-weight: 600;
  border-radius: 999px;
  white-space: nowrap;
}
.badge-success { background: #d1fae5; color: #065f46; }
.badge-danger { background: #fee2e2; color: #991b1b; }
.badge-info { background: #dbeafe; color: #1e40af; }
.badge-secondary { background: #f1f5f9; color: #475569; }
.badge-light {
  background: #f8fafc;
  color: var(--text2);
  border: 1px solid var(--border);
}

/* ── Buttons ──────────────────────────────────────────────── */
.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0.5rem 1rem;
  border-radius: var(--radius-sm);
  font-size: 0.875rem;
  font-weight: 500;
  border: 1px solid transparent;
  cursor: pointer;
  text-decoration: none;
  transition: all 0.2s ease;
  white-space: nowrap;
}
.btn-primary {
  background: var(--gradient-primary);
  color: #fff;
  box-shadow: 0 2px 8px rgba(99,102,241,0.3);
}
.btn-primary:hover {
  box-shadow: 0 4px 16px rgba(99,102,241,0.4);
  transform: translateY(-1px);
  color: #fff;
}
.btn-outline-primary {
  background: transparent;
  border-color: var(--primary);
  color: var(--primary);
}
.btn-outline-primary:hover {
  background: var(--primary);
  color: #fff;
  box-shadow: 0 2px 8px rgba(99,102,241,0.3);
}
.btn-outline-secondary {
  background: transparent;
  border-color: var(--border);
  color: var(--text2);
}
.btn-outline-secondary:hover {
  background: #f1f5f9;
  border-color: #cbd5e1;
  color: var(--text);
}
.btn-outline-danger {
  background: transparent;
  border-color: var(--expense);
  color: var(--expense);
}
.btn-outline-danger:hover {
  background: var(--expense);
  color: #fff;
}
.btn-sm { padding: 0.35rem 0.7rem; font-size: 0.8rem; }
.btn-xs { padding: 0.25rem 0.5rem; font-size: 0.7rem; }

/* ── Forms ────────────────────────────────────────────────── */
.form-group { margin-bottom: 1.25rem; }
.form-label {
  display: block;
  font-size: 0.8rem;
  font-weight: 600;
  color: #374151;
  margin-bottom: 6px;
}
.form-control, .form-select {
  width: 100%;
  padding: 0.6rem 0.85rem;
  font-size: 0.875rem;
  border: 1.5px solid var(--border);
  border-radius: var(--radius-sm);
  transition: all 0.2s;
  background: #fff;
  color: var(--text);
}
.form-control:focus, .form-select:focus {
  outline: none;
  border-color: var(--primary);
  box-shadow: 0 0 0 4px var(--primary-glow);
}
textarea.form-control { resize: vertical; min-height: 80px; }

/* ── Upload Zone ──────────────────────────────────────────── */
.upload-zone {
  border: 2px dashed #cbd5e1;
  border-radius: var(--radius-lg);
  padding: 3rem 1.5rem;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s ease;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  position: relative;
}
.upload-zone:hover {
  border-color: var(--primary);
  background: linear-gradient(135deg, #eef2ff 0%, #e0e7ff 100%);
  transform: scale(1.01);
}
.upload-zone.drag-over {
  border-color: var(--primary);
  background: linear-gradient(135deg, #eef2ff 0%, #dbeafe 100%);
  border-style: solid;
  transform: scale(1.02);
}
.upload-zone-icon {
  font-size: 3rem;
  color: var(--primary);
  display: block;
  margin-bottom: 1rem;
  opacity: 0.6;
}
.upload-zone:hover .upload-zone-icon { opacity: 1; }
.upload-zone-text {
  font-size: 0.95rem;
  font-weight: 500;
  color: var(--text);
  margin-bottom: 0.5rem;
}

/* ── Month Selector ───────────────────────────────────────── */
.month-nav { display: flex; align-items: center; gap: 6px; }
.month-select {
  min-width: 155px;
  height: 34px;
  padding: 0 2rem 0 0.75rem;
  font-size: 0.825rem;
  font-weight: 600;
  border-radius: var(--radius-sm);
  border: 1.5px solid var(--border);
  cursor: pointer;
  background: #fff;
  color: var(--text);
  -webkit-appearance: none;
  -moz-appearance: none;
  appearance: none;
  background-image: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 12 12"><path d="M3 4.5L6 7.5L9 4.5" stroke="%2364748b" stroke-width="1.5" fill="none"/></svg>');
  background-repeat: no-repeat;
  background-position: right 10px center;
  transition: border-color 0.2s;
}
.month-select:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 3px var(--primary-glow); }

/* ── Alerts / Flash ───────────────────────────────────────── */
.flash-stack { margin-bottom: 1rem; }
.alert {
  padding: 0.85rem 1rem;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 0.875rem;
  position: relative;
  animation: slideDown 0.3s ease;
}
@keyframes slideDown {
  from { opacity: 0; transform: translateY(-10px); }
  to { opacity: 1; transform: translateY(0); }
}
.alert-success { background: #d1fae5; color: #065f46; border: 1px solid #a7f3d0; }
.alert-danger { background: #fee2e2; color: #991b1b; border: 1px solid #fecaca; }
.alert-warning { background: #fef3c7; color: #92400e; border: 1px solid #fde68a; }
.alert-info { background: #dbeafe; color: #1e40af; border: 1px solid #bfdbfe; }
.alert .close {
  position: absolute;
  top: 0.5rem;
  right: 0.75rem;
  cursor: pointer;
  background: none;
  border: none;
  font-size: 1.2rem;
  color: inherit;
  opacity: 0.5;
  line-height: 1;
}
.alert .close:hover { opacity: 1; }

/* ── Empty State ──────────────────────────────────────────── */
.empty-state {
  text-align: center;
  padding: 3.5rem 1.5rem;
}
.empty-state i {
  font-size: 3rem;
  color: #cbd5e0;
  display: block;
  margin-bottom: 0.75rem;
}
.empty-state p { color: var(--text2); margin-bottom: 0.5rem; }

/* ── Charts ───────────────────────────────────────────────── */
.chart-row {
  display: grid;
  grid-template-columns: 2fr 1fr;
  gap: 1rem;
  margin-bottom: 1.5rem;
}
.chart-scroll-wrapper {
  width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
  -webkit-overflow-scrolling: touch;
  padding-bottom: 8px;
  margin-top: 8px;
}
.chart-scroll-wrapper canvas { display: block; }
.chart-scroll-wrapper::-webkit-scrollbar { height: 6px; }
.chart-scroll-wrapper::-webkit-scrollbar-track { background: var(--border); border-radius: 3px; }
.chart-scroll-wrapper::-webkit-scrollbar-thumb {
  background: var(--primary);
  border-radius: 3px;
  opacity: 0.7;
}
.chart-scroll-wrapper::-webkit-scrollbar-thumb:hover { background: var(--primary-dark); }

/* ── Auth Pages ───────────────────────────────────────────── */
.auth-wrapper {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
  padding: 1.5rem;
  position: relative;
  overflow: hidden;
}
.auth-wrapper::before {
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle at 30% 50%, rgba(99,102,241,0.06) 0%, transparent 50%),
              radial-gradient(circle at 70% 50%, rgba(16,185,129,0.04) 0%, transparent 50%);
  animation: authBg 20s ease infinite;
}
@keyframes authBg {
  0%, 100% { transform: translate(0, 0) rotate(0deg); }
  33% { transform: translate(5%, 5%) rotate(1deg); }
  66% { transform: translate(-5%, -5%) rotate(-1deg); }
}
.auth-card {
  background: #fff;
  border-radius: var(--radius-xl);
  padding: 2.5rem;
  width: 100%;
  max-width: 420px;
  box-shadow: 0 20px 60px rgba(0,0,0,0.3);
  position: relative;
  animation: cardIn 0.5s ease;
}
@keyframes cardIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}
.auth-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: 1.5rem;
}
.auth-brand i { font-size: 1.8rem; }
.auth-heading {
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 0.25rem;
  letter-spacing: -0.5px;
}
.auth-subheading {
  color: var(--text2);
  font-size: 0.9rem;
  margin-bottom: 1.75rem;
}
.auth-switch {
  text-align: center;
  font-size: 0.875rem;
  color: var(--text2);
  margin-top: 1.5rem;
}
.auth-switch a { color: var(--primary); font-weight: 600; }

/* ── Utilities ────────────────────────────────────────────── */
.text-muted { color: var(--text2); }
.text-success { color: var(--income); }
.text-danger { color: var(--expense); }
.text-primary { color: var(--primary); }
.text-info { color: var(--info); }
.fw-medium { font-weight: 500; }
.fw-semibold { font-weight: 600; }
.fw-bold { font-weight: 700; }
.small { font-size: 0.8rem; }
.text-truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.d-flex { display: flex; }
.gap-1 { gap: 0.25rem; }
.gap-2 { gap: 0.5rem; }
.gap-3 { gap: 1rem; }
.align-center { align-items: center; }
.justify-between { justify-content: space-between; }
.flex-wrap { flex-wrap: wrap; }
.flex-grow-1 { flex: 1; }
.mb-0 { margin-bottom: 0; }
.mb-2 { margin-bottom: 0.5rem; }
.mb-3 { margin-bottom: 1rem; }
.mb-4 { margin-bottom: 1.5rem; }
.mt-1 { margin-top: 0.25rem; }
.mt-2 { margin-top: 0.5rem; }
.mt-3 { margin-top: 1rem; }
.mt-4 { margin-top: 1.5rem; }
.mr-1 { margin-right: 0.25rem; }
.me-1 { margin-right: 0.25rem; }
.me-2 { margin-right: 0.5rem; }
.ms-1 { margin-left: 0.25rem; }
.ms-2 { margin-left: 0.5rem; }
.pe-3 { padding-right: 1rem; }
.ps-3 { padding-left: 1rem; }
.py-3 { padding-top: 1rem; padding-bottom: 1rem; }
.py-4 { padding-top: 1.5rem; padding-bottom: 1.5rem; }
.p-3 { padding: 1rem; }
.p-4 { padding: 1.5rem; }
.rounded { border-radius: var(--radius-sm); }
.rounded-lg { border-radius: var(--radius-md); }
.text-end { text-align: right; }
.text-center { text-align: center; }
.fs-5 { font-size: 1.25rem; }
.fs-4 { font-size: 1.5rem; }
.grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; }
.grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.75rem; }
.w-100 { width: 100%; }

/* ── Responsive ───────────────────────────────────────────── */
@media (max-width: 768px) {
  .sidebar { display: none; }
  .main-content { margin-left: 0; }
  .kpi-grid { grid-template-columns: 1fr 1fr; }
  .chart-row { grid-template-columns: 1fr; }
  .kpi-value { font-size: 1.2rem; }
}
@media (max-width: 480px) {
  .kpi-grid { grid-template-columns: 1fr; }
  .grid-2 { grid-template-columns: 1fr; }
  .page-content { padding: 1rem; }
}
</style>"""


JS_CHARTS = """<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<script>
Chart.defaults.font.family="'Inter',-apple-system,BlinkMacSystemFont,sans-serif";
Chart.defaults.font.size=12;
Chart.defaults.color='#64748b';
var BAR_GROUP_PX=78,CHART_H_PX=280;

/*
  Phase 7 fix: when renderer.py already baked ?individual=N into the URL,
  we must use '&month=' instead of '?month=' — otherwise the request
  becomes '/api/chart-data?individual=2?month=2026-06' which is malformed
  and silently returns empty data. That was the root cause of "no charts
  visible" when filtering to a specific individual.
*/
async function initCharts(apiUrl,selMonth){
  try{
    var url=apiUrl;
    if(selMonth){
      url+=(apiUrl.indexOf('?')>=0?'&':'?')+'month='+encodeURIComponent(selMonth);
    }
    var r=await fetch(url);
    if(!r.ok) throw new Error('HTTP '+r.status);
    var d=await r.json();
    buildBar(d.monthly||[]);buildDoughnut(d.categories||[]);
  }catch(e){console.error('[FinTrack] Chart error:',e)}
}

function buildBar(monthly){
  var c=document.getElementById('incomeChart'),w=document.getElementById('chartWrap');
  if(!c||!w) return;
  var ww=w.clientWidth||600,tw=Math.max(ww,monthly.length*BAR_GROUP_PX);
  c.width=tw;c.height=CHART_H_PX;
  var anySel=monthly.some(function(d){return d.selected;});
  var iFull='rgba(16,185,129,0.85)',iDim='rgba(16,185,129,0.25)';
  var eFull='rgba(239,68,68,0.85)',eDim='rgba(239,68,68,0.25)';
  var iCol=monthly.map(function(d){return(anySel&&!d.selected)?iDim:iFull;});
  var eCol=monthly.map(function(d){return(anySel&&!d.selected)?eDim:eFull;});
  new Chart(c,{type:'bar',data:{labels:monthly.map(function(d){return d.month;}),datasets:[{label:'Income',data:monthly.map(function(d){return d.income;}),backgroundColor:iCol,borderRadius:6,borderSkipped:false},{label:'Expenses',data:monthly.map(function(d){return d.expense;}),backgroundColor:eCol,borderRadius:6,borderSkipped:false}]},options:{responsive:false,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},plugins:{legend:{position:'top',labels:{usePointStyle:true,padding:16,font:{size:12}}},tooltip:{callbacks:{title:function(items){var d=monthly[items[0]?.dataIndex];return d?.selected?'\u25b6  '+items[0].label:items[0]?.label;},label:function(ctx){return' \u20b9'+ctx.parsed.y.toLocaleString('en-IN',{minimumFractionDigits:2});}}}},scales:{x:{grid:{display:false},ticks:{font:function(ctx){var d=monthly[ctx.index];return d?.selected?{weight:'700',size:12}:{weight:'400',size:11};},color:function(ctx){var d=monthly[ctx.index];return d?.selected?'#0f172a':'#64748b';}}},y:{beginAtZero:true,grid:{color:'rgba(0,0,0,0.05)'},ticks:{callback:function(val){return'\u20b9'+val.toLocaleString('en-IN');}}}}}});
  var si=0;for(var i=0;i<monthly.length;i++){if(monthly[i].selected){si=i;break;}}
  if(si>=0) w.scrollLeft=Math.max(0,si*BAR_GROUP_PX-ww/2+BAR_GROUP_PX/2);
}

function buildDoughnut(cats){
  var c=document.getElementById('catChart'),nd=document.getElementById('noCat');
  if(!c) return;
  if(!cats.length){c.style.display='none';if(nd)nd.style.display='flex';return;}
  var pal=['#6366f1','#ef4444','#10b981','#f59e0b','#8b5cf6','#06b6d4','#ec4899','#f97316'];
  new Chart(c,{type:'doughnut',data:{labels:cats.map(function(c){return c.name;}),datasets:[{data:cats.map(function(c){return c.total;}),backgroundColor:pal.slice(0,cats.length),borderWidth:4,borderColor:'#fff',hoverOffset:8}]},options:{responsive:true,cutout:'68%',plugins:{legend:{position:'bottom',labels:{usePointStyle:true,padding:16,font:{size:11}}},tooltip:{callbacks:{label:function(ctx){var t=ctx.dataset.data.reduce(function(a,b){return a+b;},0),p=((ctx.parsed/t)*100).toFixed(1),a=ctx.parsed.toLocaleString('en-IN',{minimumFractionDigits:2});return' \u20b9'+a+' ('+p+'%)';}}}}}});
}
</script>"""
