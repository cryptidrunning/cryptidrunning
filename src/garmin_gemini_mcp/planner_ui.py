"""Dedicated Planning Dashboard HTML UI ('/planner') for Cryptid Running's Coach: Orren."""

from __future__ import annotations

PLANNER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Planning Dashboard — Coach Orren</title>
  <link rel="icon" type="image/png" href="/static/orren-logo.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: #f8fafc;
      --surface: #ffffff;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --text: #0f172a;
      --muted: #475569;
      --primary: #2563eb;
      --primary-hover: #1d4ed8;
      --phase-base: #dbeafe;
      --phase-base-ink: #1e3a8a;
      --phase-threshold: #fef3c7;
      --phase-threshold-ink: #78350f;
      --phase-peak: #fee2e2;
      --phase-peak-ink: #7f1d1d;
      --phase-taper: #dcfce7;
      --phase-taper-ink: #14532d;
      --danger-bg: #fef2f2;
      --danger-border: #fecaca;
      --danger-ink: #991b1b;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
      overflow-x: clip;
    }
    header {
      position: sticky;
      top: 0;
      z-index: 20;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      padding: 0.7rem 1rem;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.6rem;
    }
    .hdr-left { display: flex; align-items: center; flex-wrap: wrap; gap: 0.65rem; min-width: 0; }
    .hdr-left a {
      text-decoration: none;
      color: var(--muted);
      font-size: 0.82rem;
      font-weight: 600;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.3rem 0.6rem;
      background: var(--bg);
      white-space: nowrap;
      flex-shrink: 0;
    }
    .hdr-left h1 {
      font-family: 'Plus Jakarta Sans', sans-serif;
      font-size: 1.05rem;
      margin: 0;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .race-badge {
      font-size: 0.76rem;
      font-weight: 600;
      color: var(--primary);
      background: #eff6ff;
      border: 1px solid #bfdbfe;
      padding: 0.18rem 0.55rem;
      border-radius: 999px;
      white-space: nowrap;
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .hdr-actions { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; }
    button, .btn {
      font-family: inherit;
      font-size: 0.8rem;
      font-weight: 600;
      border-radius: 8px;
      padding: 0.38rem 0.72rem;
      cursor: pointer;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
    }
    button.primary {
      background: var(--primary);
      border-color: var(--primary);
      color: #fff;
    }
    button.primary:hover { background: var(--primary-hover); }
    button.ghost { background: var(--bg); color: var(--muted); }
    button.xs { padding: 0.18rem 0.45rem; font-size: 0.72rem; border-radius: 6px; }

    #customize-bar {
      display: none;
      background: #f1f5f9;
      border-bottom: 1px solid var(--border);
      padding: 0.6rem 1rem;
      gap: 0.5rem;
      flex-wrap: wrap;
      align-items: center;
    }
    #customize-bar.open { display: flex; }
    .cust-chip {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
      background: var(--surface);
      border: 1px solid var(--border-strong);
      border-radius: 999px;
      padding: 0.22rem 0.6rem;
      font-size: 0.78rem;
      font-weight: 500;
      cursor: pointer;
    }

    .layout-shell {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 1rem;
      max-width: 1480px;
      margin: 0 auto;
      padding: 1rem;
    }
    @media (min-width: 1080px) {
      .layout-shell.chat-open { grid-template-columns: minmax(0, 1fr) 360px; align-items: start; }
    }

    #red-flag-banner {
      display: none;
      grid-column: 1 / -1;
      background: var(--danger-bg);
      border: 1px solid var(--danger-border);
      color: var(--danger-ink);
      border-radius: 10px;
      padding: 0.65rem 0.9rem;
      font-size: 0.85rem;
      font-weight: 600;
    }
    #red-flag-banner.visible { display: block; }

    #windows-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 1rem;
    }
    @media (min-width: 860px) {
      #windows-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .win-card.wide { grid-column: 1 / -1; }
    }

    .win-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      min-width: 0;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .win-card.hidden { display: none; }
    .win-card.drag-over { outline: 2px dashed var(--primary); }
    .win-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.5rem;
      padding: 0.65rem 0.85rem;
      background: #f8fafc;
      border-bottom: 1px solid var(--border);
      cursor: grab;
    }
    .win-title {
      font-family: 'Plus Jakarta Sans', sans-serif;
      font-size: 0.92rem;
      font-weight: 700;
      display: flex;
      align-items: center;
      gap: 0.45rem;
      min-width: 0;
    }
    .win-controls { display: flex; align-items: center; gap: 0.25rem; flex-shrink: 0; }
    .win-body { padding: 0.75rem 0.85rem; overflow-x: auto; -webkit-overflow-scrolling: touch; }
    .win-card.collapsed .win-body { display: none; }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.78rem;
    }
    th, td {
      border-bottom: 1px solid var(--border);
      padding: 0.42rem 0.48rem;
      text-align: left;
      vertical-align: top;
    }
    th {
      font-size: 0.72rem;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      color: var(--muted);
      background: #f8fafc;
      position: sticky;
      top: 0;
    }
    tr.phase-base td:first-child, .pill-base { background: var(--phase-base); color: var(--phase-base-ink); }
    tr.phase-threshold td:first-child, .pill-threshold { background: var(--phase-threshold); color: var(--phase-threshold-ink); }
    tr.phase-peak td:first-child, .pill-peak { background: var(--phase-peak); color: var(--phase-peak-ink); }
    tr.phase-taper td:first-child, .pill-taper { background: var(--phase-taper); color: var(--phase-taper-ink); }
    .phase-pill {
      display: inline-block;
      font-size: 0.68rem;
      font-weight: 700;
      border-radius: 999px;
      padding: 0.1rem 0.45rem;
    }
    .selectable {
      cursor: pointer;
      border-radius: 6px;
      transition: background 0.12s ease;
    }
    .selectable:hover { background: #eff6ff; }
    .ask-link {
      display: inline-block;
      margin-left: 0.3rem;
      font-size: 0.68rem;
      font-weight: 600;
      color: var(--primary);
      opacity: 0.75;
    }
    .selectable:hover .ask-link { opacity: 1; text-decoration: underline; }
    .mono { font-family: 'JetBrains Mono', monospace; font-size: 0.74rem; }

    .inline-form {
      display: flex;
      flex-wrap: wrap;
      gap: 0.6rem;
      align-items: end;
      margin-bottom: 0.65rem;
    }
    .inline-form label { display: flex; flex-direction: column; gap: 0.2rem; font-size: 0.74rem; color: var(--muted); font-weight: 600; }
    .inline-form input, .inline-form select {
      font-family: inherit;
      font-size: 0.8rem;
      padding: 0.28rem 0.45rem;
      border: 1px solid var(--border-strong);
      border-radius: 7px;
      width: 96px;
    }
    .inline-form select { width: 126px; }
    .sub-head {
      font-size: 0.76rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      margin: 0.85rem 0 0.35rem;
    }
    .sub-head:first-child { margin-top: 0; }
    .chk-row {
      display: flex;
      align-items: center;
      gap: 0.45rem;
      padding: 0.3rem 0.25rem;
      border-bottom: 1px solid var(--border);
      font-size: 0.8rem;
    }
    .chk-row input[type="checkbox"] { width: 16px; height: 16px; accent-color: var(--primary); }
    .chk-row.done span { text-decoration: line-through; color: var(--muted); }
    .note-list { margin: 0.25rem 0 0; padding-left: 1.1rem; font-size: 0.78rem; color: var(--muted); }
    .note-list li { margin-bottom: 0.25rem; }

    .week-filter-row {
      display: flex;
      flex-wrap: wrap;
      gap: 0.3rem;
      margin-bottom: 0.6rem;
    }
    .wk-btn.active { background: var(--primary); color: #fff; border-color: var(--primary); }

    /* Docked Orren Chat */
    #chat-dock {
      display: none;
      position: sticky;
      top: 66px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      flex-direction: column;
      max-height: calc(100vh - 86px);
      overflow: hidden;
      min-width: 0;
      box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
    }
    #chat-dock.open { display: flex; }
    .chat-head {
      padding: 0.65rem 0.85rem;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: #f8fafc;
      font-weight: 700;
      font-size: 0.88rem;
    }
    #chat-msgs {
      padding: 0.75rem;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
      min-height: 220px;
      max-height: 55vh;
    }
    .msg {
      font-size: 0.82rem;
      padding: 0.5rem 0.65rem;
      border-radius: 10px;
      white-space: pre-wrap;
      word-break: break-word;
    }
    .msg.user { background: var(--primary); color: #fff; align-self: flex-end; max-width: 88%; }
    .msg.orren { background: #f1f5f9; color: var(--text); align-self: flex-start; max-width: 94%; }
    .patch-card {
      background: #eff6ff;
      border: 1px solid #bfdbfe;
      border-radius: 9px;
      padding: 0.55rem;
      font-size: 0.76rem;
    }
    .patch-card .actions { display: flex; gap: 0.4rem; margin-top: 0.45rem; }
    #ref-chip {
      display: none;
      margin: 0 0.75rem;
      padding: 0.35rem 0.55rem;
      background: #eff6ff;
      border: 1px solid #bfdbfe;
      border-radius: 8px;
      font-size: 0.74rem;
      align-items: center;
      justify-content: space-between;
      gap: 0.4rem;
    }
    #ref-chip.visible { display: flex; }
    .chat-input-row {
      padding: 0.6rem 0.75rem;
      border-top: 1px solid var(--border);
      display: flex;
      gap: 0.4rem;
    }
    #chat-input {
      flex: 1;
      min-width: 0;
      font-family: inherit;
      font-size: 0.82rem;
      padding: 0.45rem 0.55rem;
      border: 1px solid var(--border-strong);
      border-radius: 8px;
      resize: none;
      min-height: 40px;
      max-height: 110px;
    }
    #toast {
      position: fixed;
      bottom: 16px;
      left: 50%;
      transform: translateX(-50%);
      background: #0f172a;
      color: #fff;
      font-size: 0.78rem;
      font-weight: 600;
      padding: 0.45rem 0.85rem;
      border-radius: 999px;
      display: none;
      z-index: 50;
    }
    #toast.visible { display: block; }
    @media (max-width: 600px) {
      header { padding: 0.55rem 0.75rem; gap: 0.45rem; }
      .hdr-left { width: 100%; gap: 0.45rem; row-gap: 0.35rem; }
      .hdr-left h1 { font-size: 0.98rem; }
      .race-badge { font-size: 0.72rem; padding: 0.15rem 0.5rem; }
      .hdr-actions { width: 100%; gap: 0.35rem; }
      .hdr-actions button { flex: 1 1 auto; padding: 0.34rem 0.48rem; font-size: 0.74rem; text-align: center; white-space: nowrap; }
      .layout-shell { padding: 0.75rem; gap: 0.75rem; }
      .win-head { padding: 0.55rem 0.7rem; }
      .win-title { font-size: 0.86rem; }
      .win-body { padding: 0.65rem 0.7rem; }
      #chat-dock { position: static; max-height: none; }
    }
  </style>
</head>
<body>
  <header>
    <div class="hdr-left">
      <a href="/">← Orren</a>
      <h1>Planning Dashboard</h1>
      <span id="race-badge" class="race-badge">Loading…</span>
    </div>
    <div class="hdr-actions">
      <button type="button" class="ghost" onclick="toggleCustomize()">Customize Windows</button>
      <button type="button" class="ghost" onclick="resetPlanner()">Reset Defaults</button>
      <button type="button" class="primary" onclick="toggleChat()">Chat with Orren</button>
    </div>
  </header>

  <div id="customize-bar" aria-label="Customize dashboard windows"></div>

  <div id="layout-shell" class="layout-shell chat-open">
    <div id="red-flag-banner" role="alert"></div>

    <main id="windows-grid" aria-label="Planning windows"></main>

    <aside id="chat-dock" class="open" aria-label="Orren planner chat">
      <div class="chat-head">
        <span>Coach Orren (Planner)</span>
        <button type="button" class="xs ghost" onclick="toggleChat()">Hide</button>
      </div>
      <div id="chat-msgs">
        <div class="msg orren">Click any workout, HR zone, strength row, fueling row, or checklist item to drop it here — ask questions or tell me to tweak it.</div>
      </div>
      <div id="ref-chip">
        <span id="ref-chip-text"></span>
        <button type="button" class="xs ghost" onclick="clearRef()">×</button>
      </div>
      <form class="chat-input-row" onsubmit="sendPlannerChat(event)">
        <textarea id="chat-input" placeholder="Ask about or modify this plan…"></textarea>
        <button type="submit" class="primary">Send</button>
      </form>
    </aside>
  </div>

  <div id="toast"></div>

  <script>
    const WINDOW_META = [
      { id: 'schedule', title: '16-Week Training Schedule', wide: true },
      { id: 'daily_log', title: 'Daily Log & Telemetry', wide: true },
      { id: 'hr_zones', title: 'Karvonen HR Zones', wide: false },
      { id: 'strength', title: 'Strength & Mobility', wide: false },
      { id: 'fueling', title: 'Fueling & Hydration', wide: true },
      { id: 'checklist', title: 'Race Week Checklist', wide: false },
    ];

    let plannerData = null;
    let selectedRef = null;
    let selectedLogWeek = 1;
    let chatHistory = [];
    let dragId = null;

    function esc(s) {
      return String(s == null ? '' : s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }
    function toast(msg) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.add('visible');
      setTimeout(() => el.classList.remove('visible'), 2000);
    }
    function toggleCustomize() {
      document.getElementById('customize-bar').classList.toggle('open');
    }
    function toggleChat(forceOpen) {
      const dock = document.getElementById('chat-dock');
      const shell = document.getElementById('layout-shell');
      const open = forceOpen !== undefined ? forceOpen : !dock.classList.contains('open');
      dock.classList.toggle('open', open);
      shell.classList.toggle('chat-open', open);
    }
    function selectRef(section, label, text) {
      selectedRef = { section, label, text };
      document.getElementById('ref-chip-text').textContent = `[${section} · ${label}] ${text}`;
      document.getElementById('ref-chip').classList.add('visible');
      toggleChat(true);
      document.getElementById('chat-input').focus();
    }
    function clearRef() {
      selectedRef = null;
      document.getElementById('ref-chip').classList.remove('visible');
    }

    async function loadPlanner() {
      const res = await fetch('/api/planner');
      if (!res.ok) {
        toast('Could not load planner');
        return;
      }
      plannerData = await res.json();
      const todayIso = new Date().toISOString().slice(0, 10);
      const match = (plannerData.state.daily_log || []).find(r => r.date === todayIso);
      if (match) selectedLogWeek = match.week;
      renderAll();
    }

    async function savePatch(patch, quiet) {
      const res = await fetch('/api/planner', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(patch),
      });
      if (!res.ok) {
        toast('Save failed');
        return false;
      }
      plannerData = await res.json();
      renderAll();
      if (!quiet) toast('Saved');
      return true;
    }

    async function resetPlanner() {
      if (!confirm('Reset the Planning Dashboard to defaults from your active A-race?')) return;
      const res = await fetch('/api/planner/reset', { method: 'POST' });
      if (!res.ok) { toast('Reset failed'); return; }
      plannerData = await res.json();
      renderAll();
      toast('Planner reset to defaults');
    }

    function getLayout() {
      const l = (plannerData && plannerData.state && plannerData.state.layout) || {};
      return {
        order: Array.isArray(l.order) && l.order.length ? l.order : WINDOW_META.map(w => w.id),
        hidden: Array.isArray(l.hidden) ? l.hidden : [],
        collapsed: Array.isArray(l.collapsed) ? l.collapsed : [],
      };
    }

    function moveWindow(id, delta) {
      const layout = getLayout();
      const arr = [...layout.order];
      const idx = arr.indexOf(id);
      const target = idx + delta;
      if (idx < 0 || target < 0 || target >= arr.length) return;
      [arr[idx], arr[target]] = [arr[target], arr[idx]];
      savePatch({ layout: { ...layout, order: arr } }, true);
    }

    function toggleHidden(id) {
      const layout = getLayout();
      const set = new Set(layout.hidden);
      if (set.has(id)) set.delete(id); else set.add(id);
      savePatch({ layout: { ...layout, hidden: Array.from(set) } }, true);
    }

    function toggleCollapsed(id) {
      const layout = getLayout();
      const set = new Set(layout.collapsed);
      if (set.has(id)) set.delete(id); else set.add(id);
      savePatch({ layout: { ...layout, collapsed: Array.from(set) } }, true);
    }

    function renderCustomizeBar() {
      const bar = document.getElementById('customize-bar');
      const layout = getLayout();
      bar.innerHTML = '<span style="font-size:0.75rem;font-weight:700;color:var(--muted);">Show Windows:</span>' +
        WINDOW_META.map(w => {
          const checked = !layout.hidden.includes(w.id) ? 'checked' : '';
          return `<label class="cust-chip"><input type="checkbox" ${checked} onchange="toggleHidden('${w.id}')" /> ${esc(w.title)}</label>`;
        }).join('');
    }

    function renderScheduleBody() {
      const tier = (plannerData.state.meta || {}).tier || 'intermediate';
      const weeks = plannerData.schedule_weeks || [];
      const rows = weeks.map(w => {
        const vol = (w.marathon_vol && w.marathon_vol[tier]) || '';
        const hvol = (w.half_vol && w.half_vol[tier]) || '';
        const dayCells = (w.days || []).map(d => {
          const txt = esc(d.planned);
          const refText = String(d.planned || '').replace(/'/g, "\\'").replace(/\n/g, ' ');
          return `<td class="selectable" onclick="selectRef('Schedule','Wk ${w.week} ${d.day}','${refText}')">${txt}<span class="ask-link">Ask</span></td>`;
        }).join('');
        return `<tr class="phase-${esc(w.phase_key)}">
          <td><strong>Wk ${w.week}</strong><br><span class="phase-pill pill-${esc(w.phase_key)}">${esc(w.phase)}</span></td>
          <td class="mono">${esc(w.dates)}</td>
          ${dayCells}
          <td class="mono">${vol}/${hvol} mi</td>
        </tr>`;
      }).join('');
      return `<div class="inline-form">
        <label>Plan Tier
          <select onchange="savePatch({meta:{tier:this.value}})">
            <option value="beginner" ${tier === 'beginner' ? 'selected' : ''}>Beginner</option>
            <option value="intermediate" ${tier === 'intermediate' ? 'selected' : ''}>Intermediate</option>
            <option value="advanced" ${tier === 'advanced' ? 'selected' : ''}>Advanced</option>
          </select>
        </label>
        <span style="font-size:0.74rem;color:var(--muted);">Single source of truth mirrored from Daily Log. Click any cell to ask/edit with Orren.</span>
      </div>
      <table>
        <thead><tr><th>Week</th><th>Dates</th><th>Mon</th><th>Tue</th><th>Wed</th><th>Thu</th><th>Fri</th><th>Sat</th><th>Sun</th><th>M / HM Vol</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
    }

    function renderDailyLogBody() {
      const log = plannerData.state.daily_log || [];
      const wkBtns = Array.from({ length: 16 }, (_, i) => i + 1).map(w =>
        `<button type="button" class="xs wk-btn ${w === selectedLogWeek ? 'active' : ''}" onclick="selectedLogWeek=${w};renderAll()">W${w}</button>`
      ).join('');
      const rows = log.filter(r => r.week === selectedLogWeek).map(r => {
        const refText = String(r.planned || '').replace(/'/g, "\\'").replace(/\n/g, ' ');
        return `<tr>
          <td class="mono">${esc(r.date)}<br><strong>${esc(r.day)}</strong></td>
          <td class="selectable" onclick="selectRef('Daily Log','${r.date} ${r.day}','${refText}')">${esc(r.planned)}<span class="ask-link">Ask</span></td>
          <td class="mono">${r.actual_mi != null ? esc(r.actual_mi) + ' mi' : '—'}</td>
          <td class="mono">${r.avg_hr != null ? esc(r.avg_hr) : '—'}</td>
          <td><input type="number" min="1" max="10" style="width:52px;font-size:0.74rem;" value="${r.rpe != null ? esc(r.rpe) : ''}" onchange="savePatch({daily_updates:[{date:'${r.date}',rpe:this.value||null}]})" /></td>
          <td><input type="number" min="30" max="120" style="width:56px;font-size:0.74rem;" value="${r.resting_hr != null ? esc(r.resting_hr) : ''}" onchange="savePatch({daily_updates:[{date:'${r.date}',resting_hr:this.value||null}]})" /></td>
          <td><input type="text" style="width:140px;font-size:0.74rem;" placeholder="Notes / injury" value="${esc(r.notes || '')}" onchange="savePatch({daily_updates:[{date:'${r.date}',notes:this.value}]})" /></td>
          <td style="color:var(--muted);">${esc(r.coach_comments || '—')}</td>
        </tr>`;
      }).join('');
      return `<div class="week-filter-row">${wkBtns}</div>
      <table>
        <thead><tr><th>Date</th><th>Planned Workout</th><th>Actual</th><th>Avg HR</th><th>RPE</th><th>RHR</th><th>Notes / Flags</th><th>Coach Comments</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
    }

    function renderHrZonesBody() {
      const m = plannerData.state.meta || {};
      const rows = (plannerData.hr_zones || []).map(z => {
        const refText = `${z.zone} ${z.label}: ${z.range} (${z.purpose})`.replace(/'/g, "\\'");
        return `<tr class="selectable" onclick="selectRef('HR Zones','${z.zone}','${refText}')">
          <td><strong>${esc(z.zone)}</strong><span class="ask-link">Ask</span></td>
          <td>${esc(z.label)}</td>
          <td class="mono">${esc(z.range)}</td>
          <td style="color:var(--muted);">${esc(z.purpose)}</td>
        </tr>`;
      }).join('');
      return `<div class="inline-form">
        <label>Resting HR <input type="number" min="30" max="110" value="${esc(m.rhr || 48)}" onchange="savePatch({meta:{rhr:Number(this.value),baseline_rhr:Number(this.value)}})" /></label>
        <label>Max HR <input type="number" min="120" max="230" value="${esc(m.max_hr || 182)}" onchange="savePatch({meta:{max_hr:Number(this.value)}})" /></label>
      </div>
      <table>
        <thead><tr><th>Zone</th><th>Garmin Label</th><th>Range</th><th>Purpose</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
    }

    function renderStrengthBody() {
      const st = plannerData.state.strength || {};
      const exRows = (st.exercises || []).map(e => {
        const refText = `${e.exercise} ${e.sets_reps} (${e.load}) — ${e.cues}`.replace(/'/g, "\\'");
        return `<tr class="selectable" onclick="selectRef('Strength','${esc(e.exercise)}','${refText}')">
          <td><strong>${esc(e.exercise)}</strong><span class="ask-link">Ask</span></td>
          <td class="mono">${esc(e.sets_reps)}</td>
          <td>${esc(e.load)}</td>
          <td style="color:var(--muted);">${esc(e.cues)}</td>
        </tr>`;
      }).join('');
      const progRows = (st.progression || []).map(p =>
        `<tr><td><strong>${esc(p.weeks)}</strong></td><td class="mono">${esc(p.sets_reps)}</td><td style="color:var(--muted);">${esc(p.notes)}</td></tr>`
      ).join('');
      const safety = (st.safety || []).map(s => `<li>${esc(s)}</li>`).join('');
      return `<div class="sub-head">Exercises</div>
        <table><thead><tr><th>Exercise</th><th>Sets×Reps</th><th>Load</th><th>Cues</th></tr></thead><tbody>${exRows}</tbody></table>
        <div class="sub-head">Week-by-Week Progression</div>
        <table><thead><tr><th>Weeks</th><th>Sets×Reps</th><th>Notes</th></tr></thead><tbody>${progRows}</tbody></table>
        <div class="sub-head">Safety Reminders</div><ul class="note-list">${safety}</ul>`;
    }

    function renderFuelingBody() {
      const f = plannerData.state.fueling || {};
      const dailyRows = (f.daily_targets || []).map(r => {
        const refText = `${r.day_type}: ${r.targets} | ${r.hydration}`.replace(/'/g, "\\'");
        return `<tr class="selectable" onclick="selectRef('Fueling','${esc(r.day_type)}','${refText}')"><td><strong>${esc(r.day_type)}</strong><span class="ask-link">Ask</span></td><td>${esc(r.targets)}</td><td>${esc(r.hydration)}</td></tr>`;
      }).join('');
      const lrRows = (f.long_run_protocol || []).map(r => {
        const refText = `${r.distance}: pre ${r.pre}; fuel ${r.freq}; electrolytes ${r.electrolytes}`.replace(/'/g, "\\'");
        return `<tr class="selectable" onclick="selectRef('Fueling LR','${esc(r.distance)}','${refText}')"><td><strong>${esc(r.distance)}</strong><span class="ask-link">Ask</span></td><td>${esc(r.pre)}</td><td>${esc(r.first)}</td><td>${esc(r.freq)}</td><td>${esc(r.electrolytes)}</td><td>${esc(r.post)}</td></tr>`;
      }).join('');
      const prodRows = (f.products || []).map(p =>
        `<tr><td>${esc(p.product)}</td><td class="mono">${esc(p.carbs_g)} g</td><td class="mono">${esc(p.sodium_mg)} mg</td></tr>`
      ).join('');
      const gi = (f.gi_rules || []).map(g => `<li>${esc(g)}</li>`).join('');
      return `<div class="sub-head">Daily Nutrition Targets</div>
        <table><thead><tr><th>Day Type</th><th>Macros / Targets</th><th>Hydration</th></tr></thead><tbody>${dailyRows}</tbody></table>
        <div class="sub-head">Long Run &amp; Race Fueling Protocol</div>
        <table><thead><tr><th>Distance</th><th>Pre-Run</th><th>First Fuel</th><th>Frequency</th><th>Electrolytes</th><th>Post-Run</th></tr></thead><tbody>${lrRows}</tbody></table>
        <div class="sub-head">Product Carb &amp; Sodium Reference</div>
        <table><thead><tr><th>Product</th><th>Carbs</th><th>Sodium</th></tr></thead><tbody>${prodRows}</tbody></table>
        <div class="sub-head">GI Prevention</div><ul class="note-list">${gi}</ul>`;
    }

    function renderChecklistBody() {
      const c = plannerData.state.checklist || {};
      const groups = {};
      (c.items || []).forEach(it => { (groups[it.group] = groups[it.group] || []).push(it); });
      const html = Object.entries(groups).map(([grp, items]) => {
        const list = items.map(it => {
          const refText = String(it.text || '').replace(/'/g, "\\'");
          return `<div class="chk-row ${it.done ? 'done' : ''}">
            <input type="checkbox" ${it.done ? 'checked' : ''} onchange="savePatch({checklist_updates:[{id:'${esc(it.id)}',done:this.checked}]}, true)" />
            <span class="selectable" style="flex:1;" onclick="selectRef('Checklist','${esc(grp)}','${refText}')">${esc(it.text)}<span class="ask-link">Ask</span></span>
          </div>`;
        }).join('');
        return `<div class="sub-head">${esc(grp)}</div>${list}`;
      }).join('');
      const paceRows = (c.pacing_plan || []).map(p =>
        `<tr><td><strong>${esc(p.segment)}</strong></td><td>${esc(p.target)}</td><td style="color:var(--muted);">${esc(p.notes)}</td></tr>`
      ).join('');
      return `${html}<div class="sub-head">Pacing Plan</div><table><thead><tr><th>Segment</th><th>Target</th><th>Notes</th></tr></thead><tbody>${paceRows}</tbody></table>`;
    }

    const RENDERERS = {
      schedule: renderScheduleBody,
      daily_log: renderDailyLogBody,
      hr_zones: renderHrZonesBody,
      strength: renderStrengthBody,
      fueling: renderFuelingBody,
      checklist: renderChecklistBody,
    };

    function renderAll() {
      if (!plannerData) return;
      const meta = plannerData.state.meta || {};
      const badge = document.getElementById('race-badge');
      badge.textContent = `${meta.race_name || 'Goal Race'}${meta.race_date ? ' · ' + meta.race_date : ''}${plannerData.sample_mode ? ' (Sample)' : ''}`;

      const rf = plannerData.red_flag || {};
      const rfEl = document.getElementById('red-flag-banner');
      if (rf.triggered) {
        rfEl.textContent = 'RED FLAG: ' + rf.message;
        rfEl.classList.add('visible');
      } else {
        rfEl.classList.remove('visible');
      }

      renderCustomizeBar();

      const layout = getLayout();
      const grid = document.getElementById('windows-grid');
      const byId = Object.fromEntries(WINDOW_META.map(w => [w.id, w]));
      grid.innerHTML = layout.order.map(id => {
        const w = byId[id];
        if (!w) return '';
        const hiddenCls = layout.hidden.includes(id) ? 'hidden' : '';
        const colCls = layout.collapsed.includes(id) ? 'collapsed' : '';
        const wideCls = w.wide ? 'wide' : '';
        const body = RENDERERS[id] ? RENDERERS[id]() : '';
        return `<section class="win-card ${wideCls} ${hiddenCls} ${colCls}" data-win-id="${id}" draggable="true"
          ondragstart="dragId='${id}'" ondragover="event.preventDefault();this.classList.add('drag-over')"
          ondragleave="this.classList.remove('drag-over')"
          ondrop="event.preventDefault();this.classList.remove('drag-over');onDropWin('${id}')">
          <div class="win-head">
            <div class="win-title">⠿ ${esc(w.title)}</div>
            <div class="win-controls">
              <button type="button" class="xs ghost" title="Move up" onclick="moveWindow('${id}',-1)">↑</button>
              <button type="button" class="xs ghost" title="Move down" onclick="moveWindow('${id}',1)">↓</button>
              <button type="button" class="xs ghost" title="Collapse" onclick="toggleCollapsed('${id}')">${layout.collapsed.includes(id) ? '+' : '−'}</button>
              <button type="button" class="xs ghost" title="Hide" onclick="toggleHidden('${id}')">×</button>
            </div>
          </div>
          <div class="win-body">${body}</div>
        </section>`;
      }).join('');
    }

    function onDropWin(targetId) {
      if (!dragId || dragId === targetId) return;
      const layout = getLayout();
      const arr = layout.order.filter(x => x !== dragId);
      const tIdx = arr.indexOf(targetId);
      arr.splice(tIdx < 0 ? arr.length : tIdx, 0, dragId);
      dragId = null;
      savePatch({ layout: { ...layout, order: arr } }, true);
    }

    function addMsg(role, text, patch) {
      const box = document.getElementById('chat-msgs');
      const div = document.createElement('div');
      div.className = 'msg ' + role;
      div.textContent = text;
      box.appendChild(div);
      if (patch && typeof patch === 'object') {
        const card = document.createElement('div');
        card.className = 'patch-card';
        card.innerHTML = '<strong>Suggested Planner Update</strong><div class="mono" style="margin-top:0.25rem;max-height:110px;overflow:auto;">' +
          esc(JSON.stringify(patch, null, 2)) + '</div>';
        const actions = document.createElement('div');
        actions.className = 'actions';
        const applyBtn = document.createElement('button');
        applyBtn.type = 'button';
        applyBtn.className = 'xs primary';
        applyBtn.textContent = 'Apply to Planner';
        applyBtn.onclick = async () => {
          const ok = await savePatch(patch);
          if (ok) card.innerHTML = '<strong>Applied to Planner ✓</strong>';
        };
        const discBtn = document.createElement('button');
        discBtn.type = 'button';
        discBtn.className = 'xs ghost';
        discBtn.textContent = 'Discard';
        discBtn.onclick = () => card.remove();
        actions.appendChild(applyBtn);
        actions.appendChild(discBtn);
        card.appendChild(actions);
        box.appendChild(card);
      }
      box.scrollTop = box.scrollHeight;
    }

    async function sendPlannerChat(ev) {
      ev.preventDefault();
      const inp = document.getElementById('chat-input');
      const text = inp.value.trim();
      if (!text) return;
      const shown = selectedRef ? `[${selectedRef.section} · ${selectedRef.label}] ${text}` : text;
      addMsg('user', shown);
      inp.value = '';
      const refSnapshot = selectedRef;
      clearRef();
      try {
        const res = await fetch('/api/coach', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            prompt: text,
            context_ref: refSnapshot,
            planner_mode: true,
            history: chatHistory.slice(-6),
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          addMsg('orren', data.error || 'Error contacting Orren.');
          return;
        }
        const reply = data.reply || '';
        chatHistory.push({ role: 'user', text: shown }, { role: 'assistant', text: reply });
        addMsg('orren', reply, data.plan_patch || null);
      } catch (_err) {
        addMsg('orren', 'Network error — please try again.');
      }
    }

    loadPlanner();
  </script>
</body>
</html>
"""
