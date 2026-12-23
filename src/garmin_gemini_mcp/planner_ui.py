"""Orren Training HQ UI ('/planner') for Cryptid Running's Coach: Orren."""

from __future__ import annotations

PLANNER_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="theme-color" content="#2563eb" />
  <title>Orren Training HQ — Cryptid Running's Coach</title>
  <link rel="icon" type="image/png" href="/static/orren-logo.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      --bg: #f4f6fb;
      --surface: #ffffff;
      --surface-soft: #f8fafc;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --text: #0f172a;
      --muted: #475569;
      --primary: #2563eb;
      --primary-hover: #1d4ed8;
      --primary-soft: #eff6ff;
      --primary-border: #bfdbfe;

      /* Workout category accents */
      --cat-easy-ink: #047857;
      --cat-easy-bg: #ecfdf5;
      --cat-easy-bd: #a7f3d0;
      --cat-easy-bar: #10b981;

      --cat-quality-ink: #be123c;
      --cat-quality-bg: #fff1f2;
      --cat-quality-bd: #fecdd3;
      --cat-quality-bar: #f43f5e;

      --cat-long-ink: #b45309;
      --cat-long-bg: #fffbeb;
      --cat-long-bd: #fde68a;
      --cat-long-bar: #f59e0b;

      --cat-strength-ink: #4338ca;
      --cat-strength-bg: #eef2ff;
      --cat-strength-bd: #c7d2fe;
      --cat-strength-bar: #6366f1;

      --cat-cross-ink: #0f766e;
      --cat-cross-bg: #f0fdfa;
      --cat-cross-bd: #99f6e4;
      --cat-cross-bar: #14b8a6;

      --cat-rest-ink: #475569;
      --cat-rest-bg: #f8fafc;
      --cat-rest-bd: #cbd5e1;
      --cat-rest-bar: #94a3b8;

      --cat-race-ink: #1d4ed8;
      --cat-race-bg: #eff6ff;
      --cat-race-bd: #93c5fd;
      --cat-race-bar: #2563eb;

      /* Readiness & phase tokens */
      --ok-bg: #dcfce7;
      --ok-ink: #166534;
      --warn-bg: #fef3c7;
      --warn-ink: #92400e;
      --danger-bg: #fef2f2;
      --danger-border: #fecaca;
      --danger-ink: #991b1b;

      --phase-base-bg: #dbeafe;
      --phase-base-ink: #1e3a8a;
      --phase-threshold-bg: #fef3c7;
      --phase-threshold-ink: #78350f;
      --phase-peak-bg: #fee2e2;
      --phase-peak-ink: #7f1d1d;
      --phase-taper-bg: #dcfce7;
      --phase-taper-ink: #14532d;
    }

    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      line-height: 1.45;
      overflow-x: clip;
    }
    h1, h2, h3, h4, .brand-title {
      font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
      letter-spacing: -0.02em;
      margin: 0;
    }
    .mono {
      font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
      font-variant-numeric: tabular-nums;
    }

    /* Sticky Glass Header matching web_app.py */
    header {
      position: sticky;
      top: 0;
      z-index: 30;
      background: rgba(255, 255, 255, 0.88);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 0.65rem 1.1rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.7rem;
      flex-wrap: wrap;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 0.6rem;
      min-width: 0;
    }
    .back-link {
      display: inline-flex;
      align-items: center;
      gap: 0.25rem;
      text-decoration: none;
      color: var(--muted);
      font-size: 0.78rem;
      font-weight: 600;
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 0.34rem 0.62rem;
      background: var(--surface-soft);
      white-space: nowrap;
      flex-shrink: 0;
    }
    .back-link:hover { border-color: var(--border-strong); color: var(--text); }
    .logo-svg {
      flex-shrink: 0;
      object-fit: cover;
      image-rendering: pixelated;
      background: #f1f5f9;
      border: 1px solid var(--border);
      border-radius: 10px;
    }
    .brand-copy { min-width: 0; }
    .brand-title {
      font-weight: 800;
      font-size: 1rem;
      color: var(--text);
      line-height: 1.2;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .brand-sub {
      display: block;
      font-size: 0.72rem;
      font-weight: 500;
      color: var(--muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .header-actions {
      display: flex;
      align-items: center;
      gap: 0.45rem;
      flex-wrap: wrap;
      justify-content: flex-end;
    }

    button, .btn {
      font-family: inherit;
      font-size: 0.8rem;
      font-weight: 600;
      border-radius: 9px;
      padding: 0.4rem 0.74rem;
      cursor: pointer;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
      transition: background 0.12s ease, border-color 0.12s ease;
      white-space: nowrap;
    }
    button:hover { background: var(--surface-soft); }
    button:disabled { opacity: 0.6; cursor: wait; }
    button.primary {
      background: var(--primary);
      border-color: var(--primary);
      color: #fff;
    }
    button.primary:hover { background: var(--primary-hover); }
    button.ghost { background: var(--surface-soft); color: var(--muted); border-color: var(--border); }
    button.ghost:hover { color: var(--text); border-color: var(--border-strong); }
    button.xs { padding: 0.24rem 0.54rem; font-size: 0.74rem; border-radius: 7px; }

    .tone-badge-btn {
      display: inline-flex;
      align-items: center;
      gap: 0.3rem;
      font-size: 0.75rem;
      font-weight: 600;
      padding: 0.36rem 0.65rem;
      border-radius: 999px;
      background: var(--surface-soft);
      border: 1px solid var(--border-strong);
      color: var(--text);
    }
    .tone-badge-btn:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-soft); }

    /* Tone Dial Popover */
    #tone-popover {
      border: 1px solid var(--border-strong);
      border-radius: 14px;
      background: var(--surface);
      color: var(--text);
      padding: 0.9rem 1rem;
      width: 310px;
      max-width: calc(100vw - 24px);
      box-shadow: 0 12px 30px rgba(15, 23, 42, 0.16);
      margin: auto;
    }
    #tone-popover::backdrop { background: rgba(15, 23, 42, 0.22); }
    .tone-pop-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 0.6rem;
    }
    .tone-toggle-row { display: flex; gap: 0.45rem; margin-bottom: 0.65rem; }
    .tone-toggle-row button { flex: 1; font-size: 0.76rem; padding: 0.38rem 0.45rem; }
    .tone-toggle-row button.active {
      border-color: var(--primary);
      background: var(--primary-soft);
      color: var(--primary);
    }
    .tone-labels {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 0.72rem;
      color: var(--muted);
      margin-bottom: 0.35rem;
      gap: 0.3rem;
    }
    #tone-slider { width: 100%; accent-color: var(--primary); }

    /* Main Shell */
    .hq-shell {
      max-width: 1440px;
      margin: 0 auto;
      padding: 1rem;
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 1rem;
    }
    @media (min-width: 1080px) {
      .hq-shell.chat-open {
        grid-template-columns: minmax(0, 1fr) 360px;
        align-items: start;
      }
    }
    .hq-main { min-width: 0; display: flex; flex-direction: column; gap: 0.9rem; }

    #red-flag-banner {
      display: none;
      background: var(--danger-bg);
      border: 1px solid var(--danger-border);
      color: var(--danger-ink);
      border-radius: 12px;
      padding: 0.7rem 0.95rem;
      font-size: 0.84rem;
      font-weight: 600;
    }
    #red-flag-banner.visible { display: block; }

    /* Top Command Strip */
    #hq-command-strip {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 0.7rem;
    }
    @media (max-width: 860px) {
      #hq-command-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    .cmd-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 0.78rem 0.88rem;
      min-width: 0;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      gap: 0.28rem;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .cmd-card.clickable {
      cursor: pointer;
      text-align: left;
      width: 100%;
    }
    .cmd-card.clickable:hover { border-color: var(--primary-border); background: #fafcff; }
    .cmd-kicker {
      font-size: 0.69rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--muted);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.22rem 0.35rem;
    }
    .cmd-value {
      font-family: 'Plus Jakarta Sans', sans-serif;
      font-size: 1.05rem;
      font-weight: 800;
      color: var(--text);
      line-height: 1.2;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .cmd-sub {
      font-size: 0.74rem;
      color: var(--muted);
      line-height: 1.3;
      overflow: hidden;
      text-overflow: ellipsis;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
    }
    .vol-track {
      width: 100%;
      height: 7px;
      background: #e2e8f0;
      border-radius: 999px;
      overflow: hidden;
      margin-top: 0.18rem;
    }
    .vol-fill {
      height: 100%;
      background: var(--primary);
      border-radius: 999px;
      transition: width 0.25s ease;
    }
    .status-pill {
      display: inline-flex;
      align-items: center;
      font-size: 0.67rem;
      font-weight: 800;
      padding: 0.12rem 0.48rem;
      border-radius: 999px;
      letter-spacing: 0.03em;
    }
    .status-green, .status-ready { background: var(--ok-bg); color: var(--ok-ink); }
    .status-yellow { background: var(--warn-bg); color: var(--warn-ink); }
    .status-red { background: var(--danger-bg); color: var(--danger-ink); border: 1px solid var(--danger-border); }
    .sample-chip {
      font-size: 0.64rem;
      font-weight: 700;
      padding: 0.08rem 0.4rem;
      border-radius: 999px;
      background: #fef3c7;
      color: #92400e;
      text-transform: none;
      letter-spacing: 0;
    }

    /* Segmented 3-View Tabs */
    .hq-tabs {
      display: flex;
      gap: 0.35rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 0.3rem;
      width: 100%;
      max-width: 540px;
    }
    .hq-tab {
      flex: 1;
      border: 1px solid transparent;
      background: transparent;
      color: var(--muted);
      font-size: 0.82rem;
      font-weight: 700;
      padding: 0.46rem 0.6rem;
      border-radius: 9px;
      text-align: center;
    }
    .hq-tab:hover { color: var(--text); background: var(--surface-soft); }
    .hq-tab.active {
      background: var(--primary);
      color: #fff;
      border-color: var(--primary);
    }

    .view-panel { display: none; min-width: 0; }
    .view-panel.active { display: flex; flex-direction: column; gap: 0.75rem; }

    /* Week Navigation Bar */
    .week-nav {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.55rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 0.6rem 0.8rem;
    }
    .week-nav-left {
      display: flex;
      align-items: center;
      gap: 0.4rem;
      flex-wrap: wrap;
      min-width: 0;
      flex: 1 1 260px;
    }
    .week-nav select, .tier-wrap select {
      font-family: inherit;
      font-size: 0.81rem;
      font-weight: 600;
      padding: 0.36rem 0.55rem;
      border: 1px solid var(--border-strong);
      border-radius: 8px;
      background: var(--surface);
      color: var(--text);
      max-width: 100%;
    }
    .tier-wrap {
      display: flex;
      align-items: center;
      gap: 0.4rem;
      font-size: 0.76rem;
      font-weight: 600;
      color: var(--muted);
    }

    /* Color-Coded Expandable Workout Pills */
    .pills-stack { display: flex; flex-direction: column; gap: 0.55rem; }
    details.workout-pill {
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 5px solid var(--cat-easy-bar);
      border-radius: 13px;
      overflow: hidden;
      min-width: 0;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
      transition: box-shadow 0.14s ease, border-color 0.14s ease;
    }
    details.workout-pill[open] {
      box-shadow: 0 6px 18px rgba(15, 23, 42, 0.07);
    }
    details.workout-pill.cat-easy { border-left-color: var(--cat-easy-bar); }
    details.workout-pill.cat-quality { border-left-color: var(--cat-quality-bar); }
    details.workout-pill.cat-long { border-left-color: var(--cat-long-bar); }
    details.workout-pill.cat-strength { border-left-color: var(--cat-strength-bar); }
    details.workout-pill.cat-cross { border-left-color: var(--cat-cross-bar); }
    details.workout-pill.cat-rest { border-left-color: var(--cat-rest-bar); }
    details.workout-pill.cat-race { border-left-color: var(--cat-race-bar); }

    details.workout-pill summary {
      list-style: none;
      cursor: pointer;
      padding: 0.72rem 0.88rem;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.45rem 0.65rem;
      min-width: 0;
    }
    details.workout-pill summary::-webkit-details-marker { display: none; }
    details.workout-pill summary:hover { background: var(--surface-soft); }

    .pill-day-block {
      min-width: 108px;
      display: flex;
      align-items: center;
      gap: 0.35rem;
      flex-shrink: 0;
    }
    .pill-day-name {
      font-family: 'Plus Jakarta Sans', sans-serif;
      font-weight: 700;
      font-size: 0.88rem;
      color: var(--text);
    }
    .pill-date {
      font-size: 0.74rem;
      color: var(--muted);
    }
    .today-badge {
      font-size: 0.65rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      background: var(--primary);
      color: #fff;
      padding: 0.1rem 0.42rem;
      border-radius: 999px;
    }
    .cat-chip {
      display: inline-flex;
      align-items: center;
      font-size: 0.69rem;
      font-weight: 700;
      padding: 0.16rem 0.52rem;
      border-radius: 999px;
      border: 1px solid transparent;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .cat-easy .cat-chip, .chip-easy { background: var(--cat-easy-bg); color: var(--cat-easy-ink); border-color: var(--cat-easy-bd); }
    .cat-quality .cat-chip, .chip-quality { background: var(--cat-quality-bg); color: var(--cat-quality-ink); border-color: var(--cat-quality-bd); }
    .cat-long .cat-chip, .chip-long { background: var(--cat-long-bg); color: var(--cat-long-ink); border-color: var(--cat-long-bd); }
    .cat-strength .cat-chip, .chip-strength { background: var(--cat-strength-bg); color: var(--cat-strength-ink); border-color: var(--cat-strength-bd); }
    .cat-cross .cat-chip, .chip-cross { background: var(--cat-cross-bg); color: var(--cat-cross-ink); border-color: var(--cat-cross-bd); }
    .cat-rest .cat-chip, .chip-rest { background: var(--cat-rest-bg); color: var(--cat-rest-ink); border-color: var(--cat-rest-bd); }
    .cat-race .cat-chip, .chip-race { background: var(--cat-race-bg); color: var(--cat-race-ink); border-color: var(--cat-race-bd); }

    .pill-title {
      flex: 1 1 200px;
      min-width: 0;
      font-size: 0.86rem;
      font-weight: 500;
      color: var(--text);
      word-break: break-word;
    }
    .pill-right-meta {
      display: flex;
      align-items: center;
      gap: 0.4rem;
      margin-left: auto;
      font-size: 0.74rem;
      color: var(--muted);
      flex-shrink: 0;
    }
    .pill-caret {
      font-size: 0.72rem;
      color: var(--muted);
      transition: transform 0.15s ease;
    }
    details.workout-pill[open] .pill-caret { transform: rotate(180deg); }

    .pill-body {
      border-top: 1px solid var(--border);
      padding: 0.8rem 0.9rem;
      background: #fcfdff;
      display: flex;
      flex-direction: column;
      gap: 0.72rem;
    }
    .target-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 0.5rem;
    }
    .target-box {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.5rem 0.65rem;
      min-width: 0;
    }
    .target-label {
      font-size: 0.67rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
    }
    .target-val {
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--text);
      margin-top: 0.15rem;
      word-break: break-word;
    }
    .quick-log-grid {
      display: grid;
      grid-template-columns: 110px 150px minmax(0, 1fr);
      gap: 0.55rem;
      align-items: end;
    }
    @media (max-width: 640px) {
      .quick-log-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .quick-log-grid .notes-field { grid-column: 1 / -1; }
    }
    .field { display: flex; flex-direction: column; gap: 0.2rem; min-width: 0; }
    .field label { font-size: 0.72rem; font-weight: 600; color: var(--muted); }
    .field input {
      font-family: inherit;
      font-size: 0.82rem;
      padding: 0.38rem 0.5rem;
      border: 1px solid var(--border-strong);
      border-radius: 8px;
      background: var(--surface);
      color: var(--text);
      width: 100%;
      min-width: 0;
    }
    .coach-note-box {
      background: var(--primary-soft);
      border: 1px solid var(--primary-border);
      border-radius: 9px;
      padding: 0.45rem 0.65rem;
      font-size: 0.78rem;
      color: #1e3a8a;
    }
    .pill-actions {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.45rem;
    }
    .push-feedback {
      font-size: 0.78rem;
      padding: 0.42rem 0.65rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-soft);
      color: var(--text);
    }
    .push-feedback.ok { background: var(--ok-bg); border-color: #86efac; color: var(--ok-ink); }
    .push-feedback.warn { background: var(--warn-bg); border-color: #fcd34d; color: var(--warn-ink); }
    .push-feedback.err { background: var(--danger-bg); border-color: var(--danger-border); color: var(--danger-ink); }

    /* Block Roadmap View */
    .phase-section { display: flex; flex-direction: column; gap: 0.55rem; margin-bottom: 0.5rem; }
    .phase-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.5rem;
    }
    .phase-pill {
      display: inline-flex;
      align-items: center;
      font-size: 0.72rem;
      font-weight: 800;
      padding: 0.2rem 0.65rem;
      border-radius: 999px;
    }
    .phase-base { background: var(--phase-base-bg); color: var(--phase-base-ink); }
    .phase-threshold { background: var(--phase-threshold-bg); color: var(--phase-threshold-ink); }
    .phase-peak { background: var(--phase-peak-bg); color: var(--phase-peak-ink); }
    .phase-taper { background: var(--phase-taper-bg); color: var(--phase-taper-ink); }

    .roadmap-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
      gap: 0.65rem;
    }
    .week-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 13px;
      padding: 0.75rem 0.85rem;
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
      min-width: 0;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .week-card.current {
      border-color: var(--primary);
      box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.14);
    }
    .wk-card-top {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 0.4rem;
    }
    .wk-card-title {
      font-family: 'Plus Jakarta Sans', sans-serif;
      font-weight: 800;
      font-size: 0.92rem;
    }
    .wk-card-dates { font-size: 0.72rem; color: var(--muted); }
    .wk-day-dots {
      display: grid;
      grid-template-columns: repeat(7, minmax(0, 1fr));
      gap: 0.25rem;
    }
    .wk-dot {
      height: 24px;
      border-radius: 6px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.64rem;
      font-weight: 700;
      border: 1px solid transparent;
    }
    .wk-dot.easy { background: var(--cat-easy-bg); color: var(--cat-easy-ink); border-color: var(--cat-easy-bd); }
    .wk-dot.quality { background: var(--cat-quality-bg); color: var(--cat-quality-ink); border-color: var(--cat-quality-bd); }
    .wk-dot.long { background: var(--cat-long-bg); color: var(--cat-long-ink); border-color: var(--cat-long-bd); }
    .wk-dot.strength { background: var(--cat-strength-bg); color: var(--cat-strength-ink); border-color: var(--cat-strength-bd); }
    .wk-dot.cross { background: var(--cat-cross-bg); color: var(--cat-cross-ink); border-color: var(--cat-cross-bd); }
    .wk-dot.rest { background: var(--cat-rest-bg); color: var(--cat-rest-ink); border-color: var(--cat-rest-bd); }
    .wk-dot.race { background: var(--cat-race-bg); color: var(--cat-race-ink); border-color: var(--cat-race-bd); }
    .wk-highlights {
      font-size: 0.74rem;
      color: var(--muted);
      display: flex;
      flex-direction: column;
      gap: 0.2rem;
    }
    .wk-highlights strong { color: var(--text); }
    .wk-card-actions { display: flex; gap: 0.4rem; margin-top: auto; }

    /* Coach's Playbook View */
    .playbook-subtabs {
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
    }
    .pb-tab {
      font-size: 0.78rem;
      font-weight: 600;
      padding: 0.36rem 0.72rem;
      border-radius: 999px;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--muted);
    }
    .pb-tab.active {
      background: var(--primary-soft);
      color: var(--primary);
      border-color: var(--primary-border);
    }
    .pb-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 0.85rem 0.95rem;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
    }
    .pb-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
      gap: 0.6rem;
    }
    .info-tile {
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 11px;
      padding: 0.65rem 0.75rem;
      display: flex;
      flex-direction: column;
      gap: 0.25rem;
      min-width: 0;
    }
    .info-tile.zone-1 { border-left: 4px solid #60a5fa; }
    .info-tile.zone-2 { border-left: 4px solid #10b981; }
    .info-tile.zone-3 { border-left: 4px solid #f59e0b; }
    .info-tile.zone-4 { border-left: 4px solid #f97316; }
    .info-tile.zone-5 { border-left: 4px solid #ef4444; }
    .info-tile-head {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 0.4rem;
    }
    .info-tile-title { font-weight: 700; font-size: 0.86rem; color: var(--text); }
    .info-tile-meta { font-size: 0.76rem; color: var(--muted); line-height: 1.38; }
    .inline-hr-form {
      display: flex;
      flex-wrap: wrap;
      gap: 0.65rem;
      align-items: end;
    }
    .inline-hr-form .field { width: 155px; max-width: 100%; }
    .note-list { margin: 0; padding-left: 1.15rem; font-size: 0.8rem; color: var(--muted); }
    .note-list li { margin-bottom: 0.28rem; }

    .chk-group-title {
      font-size: 0.74rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      margin-top: 0.35rem;
    }
    .chk-row {
      display: flex;
      align-items: center;
      gap: 0.55rem;
      padding: 0.42rem 0.45rem;
      border-bottom: 1px solid var(--border);
      font-size: 0.83rem;
      min-width: 0;
    }
    .chk-row:last-child { border-bottom: none; }
    .chk-row input[type="checkbox"] { width: 17px; height: 17px; accent-color: var(--primary); flex-shrink: 0; }
    .chk-row span { flex: 1; min-width: 0; word-break: break-word; }
    .chk-row.done span { text-decoration: line-through; color: var(--muted); }

    /* Docked Orren Chat */
    #chat-dock {
      display: none;
      position: sticky;
      top: 72px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      flex-direction: column;
      max-height: calc(100vh - 92px);
      overflow: hidden;
      min-width: 0;
      box-shadow: 0 4px 16px rgba(15, 23, 42, 0.06);
    }
    #chat-dock.open { display: flex; }
    .chat-head {
      padding: 0.68rem 0.88rem;
      border-bottom: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      background: var(--surface-soft);
      font-weight: 700;
      font-size: 0.86rem;
    }
    .chat-head-left { display: flex; align-items: center; gap: 0.45rem; }
    .chat-head-logo {
      width: 24px;
      height: 24px;
      border-radius: 6px;
      image-rendering: pixelated;
      border: 1px solid var(--border);
    }
    #chat-msgs {
      padding: 0.78rem;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
      min-height: 220px;
      max-height: 55vh;
    }
    .msg {
      font-size: 0.82rem;
      padding: 0.52rem 0.68rem;
      border-radius: 11px;
      white-space: pre-wrap;
      word-break: break-word;
    }
    .msg.user { background: var(--primary); color: #fff; align-self: flex-end; max-width: 88%; }
    .msg.orren { background: #f1f5f9; color: var(--text); align-self: flex-start; max-width: 94%; }

    /* Before -> After Diff Card */
    .patch-card {
      background: var(--surface);
      border: 1px solid var(--primary-border);
      border-radius: 11px;
      padding: 0.62rem 0.7rem;
      font-size: 0.77rem;
      display: flex;
      flex-direction: column;
      gap: 0.45rem;
    }
    .patch-head { font-weight: 800; color: var(--primary); font-size: 0.76rem; text-transform: uppercase; letter-spacing: 0.03em; }
    .diff-row {
      display: flex;
      flex-direction: column;
      gap: 0.18rem;
      padding: 0.38rem 0.45rem;
      background: var(--surface-soft);
      border-radius: 8px;
      border: 1px solid var(--border);
    }
    .diff-field { font-weight: 700; color: var(--text); font-size: 0.74rem; }
    .diff-vals { display: flex; flex-wrap: wrap; align-items: center; gap: 0.3rem; font-size: 0.74rem; }
    .diff-before {
      background: #fee2e2;
      color: #991b1b;
      padding: 0.1rem 0.38rem;
      border-radius: 5px;
      text-decoration: line-through;
      word-break: break-word;
    }
    .diff-after {
      background: #dcfce7;
      color: #166534;
      padding: 0.1rem 0.38rem;
      border-radius: 5px;
      font-weight: 600;
      word-break: break-word;
    }
    .patch-actions { display: flex; gap: 0.4rem; }

    #ref-chip {
      display: none;
      margin: 0 0.75rem 0.4rem;
      padding: 0.36rem 0.56rem;
      background: var(--primary-soft);
      border: 1px solid var(--primary-border);
      border-radius: 8px;
      font-size: 0.74rem;
      align-items: center;
      justify-content: space-between;
      gap: 0.4rem;
    }
    #ref-chip.visible { display: flex; }
    #ref-chip-text { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .chat-input-row {
      padding: 0.6rem 0.75rem;
      border-top: 1px solid var(--border);
      display: flex;
      gap: 0.4rem;
      align-items: end;
    }
    #chat-input {
      flex: 1;
      min-width: 0;
      font-family: inherit;
      font-size: 0.82rem;
      padding: 0.45rem 0.58rem;
      border: 1px solid var(--border-strong);
      border-radius: 9px;
      resize: none;
      min-height: 40px;
      max-height: 110px;
    }

    #toast {
      position: fixed;
      bottom: 18px;
      left: 50%;
      transform: translateX(-50%);
      background: #0f172a;
      color: #fff;
      font-size: 0.78rem;
      font-weight: 600;
      padding: 0.46rem 0.9rem;
      border-radius: 999px;
      display: none;
      z-index: 60;
      box-shadow: 0 8px 22px rgba(15, 23, 42, 0.25);
    }
    #toast.visible { display: block; }

    @media (max-width: 680px) {
      header { padding: 0.55rem 0.75rem; gap: 0.45rem; }
      .brand { width: 100%; }
      .brand-title { font-size: 0.94rem; }
      .brand-sub { font-size: 0.69rem; }
      .header-actions { width: 100%; justify-content: flex-start; gap: 0.35rem; }
      .header-actions button { padding: 0.34rem 0.56rem; font-size: 0.74rem; }
      .hq-shell { padding: 0.72rem; gap: 0.75rem; }
      .cmd-card { padding: 0.65rem 0.72rem; }
      .cmd-value { font-size: 0.94rem; }
      .hq-tab { font-size: 0.76rem; padding: 0.42rem 0.4rem; }
      .pill-day-block { min-width: auto; }
      .pill-right-meta { margin-left: 0; width: 100%; justify-content: space-between; }
      #chat-dock { position: static; max-height: none; }
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <a href="/" class="back-link">&larr; Chat</a>
      <img class="logo-svg" src="/static/orren-logo.png" width="38" height="38" alt="Coach Orren pixel worm logo" />
      <div class="brand-copy">
        <span class="brand-title">Orren Training HQ</span>
        <span class="brand-sub">Cryptid Running's Coach &middot; Everyone can be their own legend.</span>
      </div>
    </div>
    <div class="header-actions">
      <button type="button" id="active-tone-badge" class="tone-badge-btn" popovertarget="tone-popover" title="Adjust Coach Tone Dial">Garmin/Strava 5/11</button>
      <button type="button" class="ghost" onclick="resetPlanner()">Reset Plan</button>
      <button type="button" class="primary" onclick="toggleChat()">Ask Orren</button>
    </div>
  </header>

  <div id="tone-popover" popover="auto" aria-label="Coach Tone Dial">
    <div class="tone-pop-head">
      <strong style="font-size:0.86rem;">Coach Tone Dial (0&ndash;11)</strong>
      <button type="button" class="xs ghost" popovertarget="tone-popover" popovertargetaction="hide">Done</button>
    </div>
    <div class="tone-toggle-row">
      <button type="button" id="tone-mode-apps" onclick="setToneMode('apps')">Garmin / Strava</button>
      <button type="button" id="tone-mode-legends" onclick="setToneMode('legends')">Goggins / Glaze</button>
    </div>
    <div class="tone-labels">
      <span id="tone-left-lbl">0: Naughty (Garmin)</span>
      <span id="tone-val-lbl" class="mono" style="color:var(--primary);font-weight:700;">5 / 11</span>
      <span id="tone-right-lbl">11: Nice (Strava)</span>
    </div>
    <input id="tone-slider" type="range" min="0" max="11" step="1" value="5" oninput="saveTonePrefs()" />
  </div>

  <div id="hq-shell" class="hq-shell">
    <div class="hq-main">
      <div id="red-flag-banner" role="alert"></div>

      <section id="hq-command-strip" aria-label="Training HQ Command Strip">
        <div class="cmd-card"><span class="cmd-kicker">Race Countdown</span><span class="cmd-value">Loading&hellip;</span><span class="cmd-sub">Syncing training plan</span></div>
        <div class="cmd-card"><span class="cmd-kicker">Weekly Volume</span><span class="cmd-value">&mdash;</span><span class="cmd-sub">Calculating target</span></div>
        <div class="cmd-card"><span class="cmd-kicker">Readiness</span><span class="cmd-value">&mdash;</span><span class="cmd-sub">Checking resting heart rate</span></div>
        <div class="cmd-card"><span class="cmd-kicker">Today's Workout</span><span class="cmd-value">&mdash;</span><span class="cmd-sub">Loading session</span></div>
      </section>

      <nav class="hq-tabs" aria-label="Training HQ Views">
        <button type="button" class="hq-tab active" data-view="week" onclick="setActiveView('week')">This Week</button>
        <button type="button" class="hq-tab" data-view="roadmap" onclick="setActiveView('roadmap')">Block Roadmap</button>
        <button type="button" class="hq-tab" data-view="playbook" onclick="setActiveView('playbook')">Coach's Playbook</button>
      </nav>

      <section id="view-week" class="view-panel active" aria-label="This Week workouts"></section>
      <section id="view-roadmap" class="view-panel" aria-label="16-Week Block Roadmap"></section>
      <section id="view-playbook" class="view-panel" aria-label="Coach's Playbook"></section>
    </div>

    <aside id="chat-dock" aria-label="Coach Orren chat">
      <div class="chat-head">
        <div class="chat-head-left">
          <img class="chat-head-logo" src="/static/orren-logo.png" alt="Orren" />
          <span>Coach Orren</span>
        </div>
        <button type="button" class="xs ghost" onclick="toggleChat(false)">Hide</button>
      </div>
      <div id="chat-msgs">
        <div class="msg orren">Tap <strong>Ask Orren</strong> on any workout, week, zone, or playbook item to drop it here. Ask a question or request a plan tweak and I will show a Before &rarr; After preview before saving.</div>
      </div>
      <div id="ref-chip">
        <span id="ref-chip-text"></span>
        <button type="button" class="xs ghost" onclick="clearRef()">&times;</button>
      </div>
      <form class="chat-input-row" onsubmit="sendPlannerChat(event)">
        <textarea id="chat-input" placeholder="Ask about or tweak your plan&hellip;"></textarea>
        <button type="submit" class="primary">Send</button>
      </form>
    </aside>
  </div>

  <div id="toast"></div>

  <script>
    const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const PHASE_ORDER = [
      { key: 'base', label: 'Base Building' },
      { key: 'threshold', label: 'Strength & Threshold' },
      { key: 'peak', label: 'Peak' },
      { key: 'taper', label: 'Taper' },
    ];
    const META_LABELS = {
      race_name: 'Race Name',
      race_date: 'Race Date',
      distance: 'Distance',
      tier: 'Plan Tier',
      rhr: 'Resting Heart Rate',
      max_hr: 'Maximum Heart Rate',
      baseline_rhr: 'Baseline Resting Heart Rate',
    };
    const DAILY_LABELS = {
      planned: 'Planned Workout',
      actual_mi: 'Actual Miles',
      avg_hr: 'Average Heart Rate',
      rpe: 'Effort (1–10)',
      resting_hr: 'Resting Heart Rate',
      fueling: 'Fueling Notes',
      hydration_oz: 'Hydration (oz)',
      sleep: 'Sleep Notes',
      notes: 'Session Notes',
      coach_comments: 'Coach Comments',
    };

    let plannerData = null;
    let activeView = 'week';
    let playbookTab = 'hr_zones';
    let selectedWeek = 1;
    let expandedDates = new Set();
    let pushFeedbackByDate = {};
    let selectedRef = null;
    let chatHistory = [];
    let hasInitializedDesktopChat = false;

    function esc(s) {
      return String(s == null ? '' : s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function toast(msg) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.classList.add('visible');
      setTimeout(() => el.classList.remove('visible'), 2200);
    }

    function formatShortDate(iso) {
      if (!iso || String(iso).length < 10) return iso || '';
      const parts = String(iso).slice(0, 10).split('-');
      const m = parseInt(parts[1], 10) - 1;
      const d = parseInt(parts[2], 10);
      if (isNaN(m) || isNaN(d) || !MONTH_NAMES[m]) return iso;
      return `${MONTH_NAMES[m]} ${d}`;
    }

    function localTodayIso() {
      const now = new Date();
      return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    }

    /* Tone Dial synced with web_app.py via localStorage 'coachTonePrefs' */
    function getTonePrefs() {
      try {
        const p = JSON.parse(localStorage.getItem('coachTonePrefs') || '{}');
        return {
          mode: p.mode === 'legends' ? 'legends' : 'apps',
          level: Number.isInteger(p.level) ? p.level : 5,
        };
      } catch (_err) {
        return { mode: 'apps', level: 5 };
      }
    }

    function renderToneUI() {
      const t = getTonePrefs();
      const appsBtn = document.getElementById('tone-mode-apps');
      const legBtn = document.getElementById('tone-mode-legends');
      if (appsBtn) appsBtn.classList.toggle('active', t.mode === 'apps');
      if (legBtn) legBtn.classList.toggle('active', t.mode === 'legends');
      const leftLbl = document.getElementById('tone-left-lbl');
      const rightLbl = document.getElementById('tone-right-lbl');
      const valLbl = document.getElementById('tone-val-lbl');
      const slider = document.getElementById('tone-slider');
      const badge = document.getElementById('active-tone-badge');
      if (leftLbl) leftLbl.textContent = t.mode === 'legends' ? '0: David Goggins' : '0: Naughty (Garmin)';
      if (rightLbl) rightLbl.textContent = t.mode === 'legends' ? '11: Andy Glaze' : '11: Nice (Strava)';
      if (valLbl) valLbl.textContent = `${t.level} / 11`;
      if (slider) slider.value = String(t.level);
      if (badge) badge.textContent = `${t.mode === 'legends' ? 'Goggins/Glaze' : 'Garmin/Strava'} ${t.level}/11`;
    }

    function setToneMode(mode) {
      const t = getTonePrefs();
      localStorage.setItem('coachTonePrefs', JSON.stringify({ mode, level: t.level }));
      renderToneUI();
    }

    function saveTonePrefs() {
      const t = getTonePrefs();
      const level = parseInt(document.getElementById('tone-slider').value, 10);
      localStorage.setItem('coachTonePrefs', JSON.stringify({ mode: t.mode, level: isNaN(level) ? 5 : level }));
      renderToneUI();
    }

    function toggleChat(forceOpen) {
      const dock = document.getElementById('chat-dock');
      const shell = document.getElementById('hq-shell');
      const open = forceOpen !== undefined ? forceOpen : !dock.classList.contains('open');
      dock.classList.toggle('open', open);
      shell.classList.toggle('chat-open', open);
      if (open && window.innerWidth < 1080) {
        dock.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }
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

    function setActiveView(view) {
      activeView = view;
      document.querySelectorAll('.hq-tab').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.view === view);
      });
      document.querySelectorAll('.view-panel').forEach(p => {
        p.classList.toggle('active', p.id === 'view-' + view);
      });
    }

    function setPlaybookTab(tab) {
      playbookTab = tab;
      renderPlaybook();
    }

    function openWeek(wk, focusDate) {
      const clamped = Math.max(1, Math.min(16, Number(wk) || 1));
      selectedWeek = clamped;
      if (focusDate) {
        expandedDates.add(focusDate);
      } else {
        const rows = (plannerData.state.daily_log || []).filter(r => r.week === clamped);
        const today = localTodayIso();
        const tRow = rows.find(r => r.date === today) || rows[0];
        if (tRow && tRow.date) expandedDates.add(tRow.date);
      }
      setActiveView('week');
      renderWeekView();
    }

    function jumpToTodayWorkout() {
      if (!plannerData || !plannerData.command_strip || !plannerData.command_strip.today_workout) return;
      const tw = plannerData.command_strip.today_workout;
      openWeek(tw.week || selectedWeek, tw.date);
      const el = document.querySelector(`details.workout-pill[data-date="${tw.date}"]`);
      if (el) {
        el.open = true;
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }

    function findDayRow(dateStr) {
      return ((plannerData && plannerData.state && plannerData.state.daily_log) || []).find(r => r.date === dateStr);
    }

    function askAboutDay(dateStr) {
      const r = findDayRow(dateStr);
      if (!r) return;
      selectRef('Week ' + r.week, `${r.day} ${formatShortDate(r.date)}`, r.planned);
    }

    function askAboutWeek(wk) {
      const w = ((plannerData && plannerData.schedule_weeks) || []).find(x => x.week === Number(wk));
      if (!w) return;
      selectRef('Roadmap', `Week ${w.week} (${w.phase})`, `${w.dates} — ${w.marathon_vol.intermediate} miles marathon / ${w.half_vol.intermediate} miles half`);
    }

    function askAboutZone(idx) {
      const z = ((plannerData && plannerData.hr_zones) || [])[idx];
      if (!z) return;
      selectRef('Heart Rate Zones', z.zone, `${z.label}: ${z.range} — ${z.purpose}`);
    }

    function askAboutExercise(idx) {
      const ex = (((plannerData && plannerData.state && plannerData.state.strength) || {}).exercises || [])[idx];
      if (!ex) return;
      selectRef('Strength', ex.exercise, `${ex.sets_reps} (${ex.load}) — ${ex.cues}`);
    }

    function askAboutFueling(kind, idx) {
      const f = (plannerData && plannerData.state && plannerData.state.fueling) || {};
      const item = kind === 'lr' ? (f.long_run_protocol || [])[idx] : (f.daily_targets || [])[idx];
      if (!item) return;
      if (kind === 'lr') {
        selectRef('Fueling', item.distance, `Pre: ${item.pre}; First: ${item.first}; Frequency: ${item.freq}`);
      } else {
        selectRef('Nutrition', item.day_type, `${item.targets} | Hydration: ${item.hydration}`);
      }
    }

    function askAboutChecklist(itemId) {
      const it = (((plannerData && plannerData.state && plannerData.state.checklist) || {}).items || []).find(x => x.id === itemId);
      if (!it) return;
      selectRef('Checklist', it.group, it.text);
    }

    function handlePillToggle(el) {
      const d = el.dataset.date;
      if (!d) return;
      if (el.open) expandedDates.add(d); else expandedDates.delete(d);
    }

    async function pushDayToGarmin(dateStr, forceDryRun) {
      const r = findDayRow(dateStr);
      if (!r || !r.garmin_workout) return;
      const dryRun = forceDryRun === true ? true : !plannerData.garmin_web_connected;
      pushFeedbackByDate[dateStr] = { cls: '', text: dryRun ? 'Generating Garmin workout preview…' : 'Pushing workout to Garmin Connect…' };
      renderWeekView();
      try {
        const res = await fetch('/api/workouts/push', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            workout: r.garmin_workout,
            schedule_date: r.date,
            dry_run: dryRun,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          pushFeedbackByDate[dateStr] = { cls: 'err', text: data.error || 'Could not push workout to Garmin.' };
        } else if (data.status === 'preview') {
          const hint = plannerData.garmin_web_connected
            ? ''
            : ' Connect Garmin Web/SSO in Account & Setup on the main Chat page to schedule directly on your watch.';
          pushFeedbackByDate[dateStr] = {
            cls: 'warn',
            text: `Preview ready: "${data.workout_name}" (${data.step_count} step${data.step_count === 1 ? '' : 's'}) scheduled for ${formatShortDate(r.date)}.${hint}`,
          };
        } else {
          pushFeedbackByDate[dateStr] = {
            cls: 'ok',
            text: `Pushed "${data.workout_name}" to Garmin Connect for ${formatShortDate(r.date)}!`,
          };
          toast('Workout pushed to Garmin');
        }
      } catch (_err) {
        pushFeedbackByDate[dateStr] = { cls: 'err', text: 'Network error while contacting Garmin push endpoint.' };
      }
      renderWeekView();
    }

    async function loadPlanner() {
      const res = await fetch('/api/planner');
      if (!res.ok) {
        toast('Could not load Training HQ');
        return;
      }
      plannerData = await res.json();
      const cs = plannerData.command_strip || {};
      selectedWeek = cs.current_week || 1;
      if (cs.today_workout && cs.today_workout.date) {
        expandedDates.add(cs.today_workout.date);
      } else {
        const firstRow = (plannerData.state.daily_log || []).find(r => r.week === selectedWeek);
        if (firstRow) expandedDates.add(firstRow.date);
      }
      if (!hasInitializedDesktopChat) {
        hasInitializedDesktopChat = true;
        if (window.innerWidth >= 1080) {
          toggleChat(true);
        }
      }
      renderAll();
    }

    async function savePatch(patch, quiet) {
      const res = await fetch('/api/planner', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(patch),
      });
      if (!res.ok) {
        toast('Could not save changes');
        return false;
      }
      plannerData = await res.json();
      renderAll();
      if (!quiet) toast('Saved');
      return true;
    }

    async function resetPlanner() {
      if (!confirm('Reset Orren Training HQ to default workouts from your active goal race?')) return;
      const res = await fetch('/api/planner/reset', { method: 'POST' });
      if (!res.ok) { toast('Reset failed'); return; }
      plannerData = await res.json();
      pushFeedbackByDate = {};
      expandedDates.clear();
      const cs = plannerData.command_strip || {};
      selectedWeek = cs.current_week || 1;
      if (cs.today_workout && cs.today_workout.date) expandedDates.add(cs.today_workout.date);
      renderAll();
      toast('Plan reset to defaults');
    }

    function renderCommandStrip() {
      const cs = plannerData.command_strip || {};
      const rf = plannerData.red_flag || {};
      const rfEl = document.getElementById('red-flag-banner');
      if (rf.triggered) {
        rfEl.textContent = 'Recovery Alert: ' + rf.message;
        rfEl.classList.add('visible');
      } else {
        rfEl.classList.remove('visible');
      }

      const statusRaw = String(cs.readiness_status || 'READY').toUpperCase();
      const statusCls = statusRaw === 'RED' ? 'status-red' : (statusRaw === 'YELLOW' ? 'status-yellow' : (statusRaw === 'GREEN' ? 'status-green' : 'status-ready'));
      const tw = cs.today_workout;
      const sampleTag = plannerData.sample_mode ? '<span class="sample-chip">Sample</span>' : '';
      const pct = Math.max(0, Math.min(100, Number(cs.weekly_volume_pct || 0)));

      document.getElementById('hq-command-strip').innerHTML = `
        <div class="cmd-card">
          <div class="cmd-kicker"><span>Race Countdown</span>${sampleTag}</div>
          <div class="cmd-value">${esc(cs.countdown_label || 'Add a race date')}</div>
          <div class="cmd-sub">${esc(cs.race_name || 'Goal Race')} &middot; ${esc(cs.distance || 'Marathon')}${cs.race_date ? ' &middot; ' + esc(formatShortDate(cs.race_date)) : ''}</div>
        </div>
        <div class="cmd-card">
          <div class="cmd-kicker"><span>Week ${esc(cs.current_week || 1)} &middot; ${esc(cs.current_phase || '')}</span><span class="mono">${pct}%</span></div>
          <div class="cmd-value mono">${esc(cs.weekly_actual_miles || 0)} / ${esc(cs.weekly_target_miles || 0)} mi</div>
          <div class="vol-track"><div class="vol-fill" style="width:${pct}%"></div></div>
        </div>
        <div class="cmd-card">
          <div class="cmd-kicker"><span>Readiness</span><span class="status-pill ${statusCls}">${esc(statusRaw)}</span></div>
          <div class="cmd-value mono">${esc(cs.resting_hr || 48)} bpm RHR</div>
          <div class="cmd-sub">${esc(cs.readiness_label || '')}</div>
        </div>
        <button type="button" class="cmd-card clickable" onclick="jumpToTodayWorkout()">
          <div class="cmd-kicker"><span>Today's Workout</span>${tw ? `<span class="cat-chip chip-${esc(tw.category)}">${esc(tw.category_label)}</span>` : ''}</div>
          <div class="cmd-value" style="font-size:0.9rem;">${tw ? esc(tw.planned) : 'Rest &amp; Recovery'}</div>
          <div class="cmd-sub">${tw ? esc(tw.hr_target) : 'Click to open This Week'}</div>
        </button>
      `;
    }

    function renderWeekView() {
      const container = document.getElementById('view-week');
      const weeks = plannerData.schedule_weeks || [];
      const tier = (plannerData.state.meta || {}).tier || 'intermediate';
      const todayIso = localTodayIso();

      const weekOptions = weeks.map(w =>
        `<option value="${w.week}" ${w.week === selectedWeek ? 'selected' : ''}>Week ${w.week} &mdash; ${esc(w.phase)}</option>`
      ).join('');

      const rows = (plannerData.state.daily_log || []).filter(r => r.week === selectedWeek);
      const pillsHtml = rows.map(r => {
        const cat = r.category || 'easy';
        const catLabel = r.category_label || 'Workout';
        const isToday = r.date === todayIso;
        const isOpen = expandedDates.has(r.date);
        const fb = pushFeedbackByDate[r.date];
        const actualBadge = r.actual_mi != null ? `<span class="mono" style="color:var(--ok-ink);font-weight:700;">${esc(r.actual_mi)} mi logged</span>` : '';
        const pushBtnLabel = plannerData.garmin_web_connected ? 'Push to Garmin' : 'Push to Garmin (Preview)';
        const pushControls = r.garmin_workout
          ? `<button type="button" class="xs primary" onclick="pushDayToGarmin('${esc(r.date)}', false)">${pushBtnLabel}</button>
             ${plannerData.garmin_web_connected ? `<button type="button" class="xs ghost" onclick="pushDayToGarmin('${esc(r.date)}', true)">Preview Steps</button>` : ''}`
          : '';
        const actualsTile = (r.actual_mi != null || r.avg_hr != null)
          ? `<div class="target-box">
               <div class="target-label">Synced Actuals</div>
               <div class="target-val mono">${r.actual_mi != null ? esc(r.actual_mi) + ' miles' : '—'}${r.avg_hr != null ? ' &middot; ' + esc(r.avg_hr) + ' bpm avg' : ''}</div>
             </div>`
          : '';

        return `<details class="workout-pill cat-${esc(cat)}" data-date="${esc(r.date)}" ${isOpen ? 'open' : ''} ontoggle="handlePillToggle(this)">
          <summary>
            <div class="pill-day-block">
              <span class="pill-day-name">${esc(r.day)}</span>
              <span class="pill-date mono">${esc(formatShortDate(r.date))}</span>
              ${isToday ? '<span class="today-badge">Today</span>' : ''}
            </div>
            <span class="cat-chip">${esc(catLabel)}</span>
            <span class="pill-title">${esc(r.planned)}</span>
            <div class="pill-right-meta">
              ${actualBadge || `<span>${esc(r.hr_target || '')}</span>`}
              <span class="pill-caret">&#9662;</span>
            </div>
          </summary>
          <div class="pill-body">
            <div class="target-grid">
              <div class="target-box">
                <div class="target-label">Heart Rate Target</div>
                <div class="target-val">${esc(r.hr_target || 'Recovery')}</div>
              </div>
              <div class="target-box">
                <div class="target-label">Pace / Effort Guidance</div>
                <div class="target-val">${esc(r.pace_target || 'Easy effort')}</div>
              </div>
              ${actualsTile}
            </div>
            <div class="quick-log-grid">
              <div class="field">
                <label for="rpe-${esc(r.date)}">Effort (1&ndash;10)</label>
                <input id="rpe-${esc(r.date)}" type="number" min="1" max="10" placeholder="—" value="${r.rpe != null ? esc(r.rpe) : ''}" onchange="savePatch({daily_updates:[{date:'${esc(r.date)}',rpe:this.value||null}]})" />
              </div>
              <div class="field">
                <label for="rhr-${esc(r.date)}">Resting HR (bpm)</label>
                <input id="rhr-${esc(r.date)}" type="number" min="30" max="120" placeholder="—" value="${r.resting_hr != null ? esc(r.resting_hr) : ''}" onchange="savePatch({daily_updates:[{date:'${esc(r.date)}',resting_hr:this.value||null}]})" />
              </div>
              <div class="field notes-field">
                <label for="notes-${esc(r.date)}">Session Notes</label>
                <input id="notes-${esc(r.date)}" type="text" placeholder="How did it feel? Any soreness or weather notes?" value="${esc(r.notes || '')}" onchange="savePatch({daily_updates:[{date:'${esc(r.date)}',notes:this.value}]})" />
              </div>
            </div>
            ${r.coach_comments ? `<div class="coach-note-box"><strong>Coach Orren:</strong> ${esc(r.coach_comments)}</div>` : ''}
            <div class="pill-actions">
              ${pushControls}
              <button type="button" class="xs" onclick="askAboutDay('${esc(r.date)}')">Ask Orren</button>
            </div>
            ${fb ? `<div class="push-feedback ${esc(fb.cls)}">${esc(fb.text)}</div>` : ''}
          </div>
        </details>`;
      }).join('');

      container.innerHTML = `
        <div class="week-nav">
          <div class="week-nav-left">
            <button type="button" class="xs ghost" ${selectedWeek <= 1 ? 'disabled' : ''} onclick="openWeek(${selectedWeek - 1})">&larr; Previous</button>
            <select aria-label="Select training week" onchange="openWeek(Number(this.value))">${weekOptions}</select>
            <button type="button" class="xs ghost" ${selectedWeek >= 16 ? 'disabled' : ''} onclick="openWeek(${selectedWeek + 1})">Next &rarr;</button>
          </div>
          <label class="tier-wrap">Plan Tier
            <select onchange="savePatch({meta:{tier:this.value}})">
              <option value="beginner" ${tier === 'beginner' ? 'selected' : ''}>Beginner</option>
              <option value="intermediate" ${tier === 'intermediate' ? 'selected' : ''}>Intermediate</option>
              <option value="advanced" ${tier === 'advanced' ? 'selected' : ''}>Advanced</option>
            </select>
          </label>
        </div>
        <div class="pills-stack">${pillsHtml}</div>
      `;
    }

    function renderRoadmap() {
      const container = document.getElementById('view-roadmap');
      const weeks = plannerData.schedule_weeks || [];
      const meta = plannerData.state.meta || {};
      const tier = meta.tier || 'intermediate';
      const isHalf = String(meta.distance || '').toLowerCase().includes('half');
      const currentWeek = (plannerData.command_strip && plannerData.command_strip.current_week) || 1;
      const maxTarget = Math.max(...weeks.map(w => (isHalf ? w.half_vol[tier] : w.marathon_vol[tier]) || 0), 1);

      const sections = PHASE_ORDER.map(ph => {
        const phaseWeeks = weeks.filter(w => w.phase_key === ph.key);
        if (!phaseWeeks.length) return '';
        const cards = phaseWeeks.map(w => {
          const targetVol = (isHalf ? w.half_vol[tier] : w.marathon_vol[tier]) || 0;
          const pct = Math.min(100, Math.round((targetVol / maxTarget) * 100));
          const dots = (w.days || []).map(d => {
            const c = d.category || 'easy';
            const abbr = String(d.day || '').slice(0, 1);
            return `<div class="wk-dot ${esc(c)}" title="${esc(d.day)}: ${esc(d.planned)}">${esc(abbr)}</div>`;
          }).join('');
          const qualityDay = (w.days || []).find(d => d.category === 'quality');
          const longDay = (w.days || []).find(d => d.category === 'long' || d.category === 'race');
          const dateParts = String(w.dates || '').split(' to ');
          const dateLabel = dateParts.length === 2 ? `${formatShortDate(dateParts[0])} – ${formatShortDate(dateParts[1])}` : w.dates;
          return `<article class="week-card ${w.week === currentWeek ? 'current' : ''}">
            <div class="wk-card-top">
              <div>
                <div class="wk-card-title">Week ${w.week}${w.week === currentWeek ? ' <span class="today-badge">Now</span>' : ''}</div>
                <div class="wk-card-dates mono">${esc(dateLabel)}</div>
              </div>
              <span class="mono" style="font-size:0.8rem;font-weight:700;color:var(--primary);">${targetVol} mi</span>
            </div>
            <div class="vol-track"><div class="vol-fill" style="width:${pct}%"></div></div>
            <div class="wk-day-dots">${dots}</div>
            <div class="wk-highlights">
              ${qualityDay ? `<div><strong>Key:</strong> ${esc(qualityDay.planned)}</div>` : ''}
              ${longDay ? `<div><strong>${longDay.category === 'race' ? 'Race' : 'Long'}:</strong> ${esc(longDay.planned)}</div>` : ''}
            </div>
            <div class="wk-card-actions">
              <button type="button" class="xs primary" onclick="openWeek(${w.week})">Open Week</button>
              <button type="button" class="xs ghost" onclick="askAboutWeek(${w.week})">Ask Orren</button>
            </div>
          </article>`;
        }).join('');
        return `<section class="phase-section">
          <div class="phase-head">
            <span class="phase-pill phase-${esc(ph.key)}">${esc(ph.label)}</span>
            <span style="font-size:0.75rem;color:var(--muted);">${phaseWeeks.length} week${phaseWeeks.length === 1 ? '' : 's'}</span>
          </div>
          <div class="roadmap-grid">${cards}</div>
        </section>`;
      }).join('');

      container.innerHTML = sections;
    }

    function renderPlaybook() {
      const container = document.getElementById('view-playbook');
      const tabs = [
        { id: 'hr_zones', label: 'Heart Rate Zones' },
        { id: 'strength', label: 'Strength & Mobility' },
        { id: 'fueling', label: 'Fueling & Hydration' },
        { id: 'checklist', label: 'Race Week Checklist' },
      ];
      const subBar = `<div class="playbook-subtabs">` + tabs.map(t =>
        `<button type="button" class="pb-tab ${t.id === playbookTab ? 'active' : ''}" onclick="setPlaybookTab('${t.id}')">${esc(t.label)}</button>`
      ).join('') + `</div>`;

      let bodyHtml = '';
      if (playbookTab === 'hr_zones') {
        const m = plannerData.state.meta || {};
        const cards = (plannerData.hr_zones || []).map((z, idx) =>
          `<div class="info-tile zone-${idx + 1}">
            <div class="info-tile-head">
              <span class="info-tile-title">${esc(z.zone)} &middot; ${esc(z.label)}</span>
              <span class="mono" style="font-size:0.8rem;font-weight:700;">${esc(z.range)}</span>
            </div>
            <div class="info-tile-meta">${esc(z.purpose)}</div>
            <div><button type="button" class="xs ghost" onclick="askAboutZone(${idx})">Ask Orren</button></div>
          </div>`
        ).join('');
        bodyHtml = `<div class="pb-card">
          <h3>Karvonen Heart Rate Zones</h3>
          <div class="inline-hr-form">
            <div class="field">
              <label for="pb-rhr">Resting Heart Rate</label>
              <input id="pb-rhr" type="number" min="30" max="110" value="${esc(m.rhr || 48)}" onchange="savePatch({meta:{rhr:Number(this.value),baseline_rhr:Number(this.value)}})" />
            </div>
            <div class="field">
              <label for="pb-maxhr">Maximum Heart Rate</label>
              <input id="pb-maxhr" type="number" min="120" max="230" value="${esc(m.max_hr || 182)}" onchange="savePatch({meta:{max_hr:Number(this.value)}})" />
            </div>
          </div>
          <div class="pb-grid">${cards}</div>
        </div>`;
      } else if (playbookTab === 'strength') {
        const st = plannerData.state.strength || {};
        const exCards = (st.exercises || []).map((e, idx) =>
          `<div class="info-tile">
            <div class="info-tile-title">${esc(e.exercise)}</div>
            <div class="mono" style="font-size:0.75rem;color:var(--primary);font-weight:600;">${esc(e.sets_reps)} &middot; ${esc(e.load)}</div>
            <div class="info-tile-meta">${esc(e.cues)}</div>
            <div class="info-tile-meta"><strong>Progression:</strong> ${esc(e.progression)}</div>
            <div><button type="button" class="xs ghost" onclick="askAboutExercise(${idx})">Ask Orren</button></div>
          </div>`
        ).join('');
        const progCards = (st.progression || []).map(p =>
          `<div class="info-tile">
            <div class="info-tile-head">
              <span class="info-tile-title">${esc(p.weeks)}</span>
              <span class="mono" style="font-size:0.74rem;font-weight:600;">${esc(p.sets_reps)}</span>
            </div>
            <div class="info-tile-meta">${esc(p.notes)}</div>
          </div>`
        ).join('');
        const safety = (st.safety || []).map(s => `<li>${esc(s)}</li>`).join('');
        bodyHtml = `<div class="pb-card">
          <h3>Strength &amp; Mobility Exercises</h3>
          <div class="pb-grid">${exCards}</div>
          <h4 style="margin-top:0.35rem;">Phase Progression</h4>
          <div class="pb-grid">${progCards}</div>
          <h4 style="margin-top:0.35rem;">Safety Guardrails</h4>
          <ul class="note-list">${safety}</ul>
        </div>`;
      } else if (playbookTab === 'fueling') {
        const f = plannerData.state.fueling || {};
        const dailyCards = (f.daily_targets || []).map((r, idx) =>
          `<div class="info-tile">
            <div class="info-tile-title">${esc(r.day_type)}</div>
            <div class="info-tile-meta">${esc(r.targets)}</div>
            <div class="info-tile-meta"><strong>Hydration:</strong> ${esc(r.hydration)}</div>
            <div><button type="button" class="xs ghost" onclick="askAboutFueling('daily', ${idx})">Ask Orren</button></div>
          </div>`
        ).join('');
        const lrCards = (f.long_run_protocol || []).map((r, idx) =>
          `<div class="info-tile">
            <div class="info-tile-title">${esc(r.distance)}</div>
            <div class="info-tile-meta"><strong>Before:</strong> ${esc(r.pre)}</div>
            <div class="info-tile-meta"><strong>First fuel:</strong> ${esc(r.first)} &middot; <strong>Frequency:</strong> ${esc(r.freq)}</div>
            <div class="info-tile-meta"><strong>Electrolytes:</strong> ${esc(r.electrolytes)}</div>
            <div class="info-tile-meta"><strong>After:</strong> ${esc(r.post)}</div>
            <div><button type="button" class="xs ghost" onclick="askAboutFueling('lr', ${idx})">Ask Orren</button></div>
          </div>`
        ).join('');
        const prodCards = (f.products || []).map(p =>
          `<div class="info-tile">
            <div class="info-tile-title">${esc(p.product)}</div>
            <div class="mono" style="font-size:0.78rem;">${esc(p.carbs_g)} grams carbs &middot; ${esc(p.sodium_mg)} mg sodium</div>
          </div>`
        ).join('');
        const gi = (f.gi_rules || []).map(g => `<li>${esc(g)}</li>`).join('');
        bodyHtml = `<div class="pb-card">
          <h3>Daily Nutrition Targets</h3>
          <div class="pb-grid">${dailyCards}</div>
          <h4 style="margin-top:0.35rem;">Long Run &amp; Race Day Fueling</h4>
          <div class="pb-grid">${lrCards}</div>
          <h4 style="margin-top:0.35rem;">Common Fuel Reference</h4>
          <div class="pb-grid">${prodCards}</div>
          <h4 style="margin-top:0.35rem;">Stomach Comfort Rules</h4>
          <ul class="note-list">${gi}</ul>
        </div>`;
      } else {
        const c = plannerData.state.checklist || {};
        const items = c.items || [];
        const doneCount = items.filter(it => it.done).length;
        const groups = {};
        items.forEach(it => { (groups[it.group] = groups[it.group] || []).push(it); });
        const listHtml = Object.entries(groups).map(([grp, list]) => {
          const rows = list.map(it =>
            `<div class="chk-row ${it.done ? 'done' : ''}">
              <input type="checkbox" ${it.done ? 'checked' : ''} onchange="savePatch({checklist_updates:[{id:'${esc(it.id)}',done:this.checked}]}, true)" />
              <span>${esc(it.text)}</span>
              <button type="button" class="xs ghost" onclick="askAboutChecklist('${esc(it.id)}')">Ask</button>
            </div>`
          ).join('');
          return `<div class="chk-group-title">${esc(grp)}</div>${rows}`;
        }).join('');
        const paceCards = (c.pacing_plan || []).map(p =>
          `<div class="info-tile">
            <div class="info-tile-title">${esc(p.segment)}</div>
            <div style="font-size:0.78rem;font-weight:600;color:var(--primary);">${esc(p.target)}</div>
            <div class="info-tile-meta">${esc(p.notes)}</div>
          </div>`
        ).join('');
        const safety = (c.safety || []).map(s => `<li>${esc(s)}</li>`).join('');
        bodyHtml = `<div class="pb-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
            <h3>Race Week Checklist</h3>
            <span class="mono" style="font-size:0.8rem;font-weight:700;color:var(--primary);">${doneCount} / ${items.length} complete</span>
          </div>
          ${listHtml}
          <h4 style="margin-top:0.35rem;">Race Day Pacing Plan</h4>
          <div class="pb-grid">${paceCards}</div>
          <h4 style="margin-top:0.35rem;">Safety Reminders</h4>
          <ul class="note-list">${safety}</ul>
        </div>`;
      }

      container.innerHTML = subBar + bodyHtml;
    }

    function renderAll() {
      if (!plannerData) return;
      renderToneUI();
      renderCommandStrip();
      renderWeekView();
      renderRoadmap();
      renderPlaybook();
    }

    /* Readable Before -> After Diff Card for plan_patch */
    function buildPatchDiffRows(patch) {
      const rows = [];
      const state = (plannerData && plannerData.state) || {};
      const meta = state.meta || {};
      const dailyByDate = Object.fromEntries((state.daily_log || []).map(r => [r.date, r]));
      const chkById = Object.fromEntries((((state.checklist || {}).items) || []).map(it => [it.id, it]));

      if (patch.meta && typeof patch.meta === 'object') {
        Object.entries(patch.meta).forEach(([k, val]) => {
          if (val == null || !(k in META_LABELS)) return;
          rows.push({
            label: `Plan · ${META_LABELS[k]}`,
            before: meta[k] != null ? String(meta[k]) : 'Not set',
            after: String(val),
          });
        });
      }
      if (Array.isArray(patch.daily_updates)) {
        patch.daily_updates.forEach(upd => {
          if (!upd || typeof upd !== 'object' || !upd.date) return;
          const existing = dailyByDate[upd.date] || {};
          const dayLabel = existing.day ? `${existing.day} ${formatShortDate(upd.date)}` : formatShortDate(upd.date);
          Object.entries(upd).forEach(([k, val]) => {
            if (k === 'date' || !(k in DAILY_LABELS)) return;
            rows.push({
              label: `${dayLabel} · ${DAILY_LABELS[k]}`,
              before: existing[k] != null && existing[k] !== '' ? String(existing[k]) : 'Empty',
              after: val != null && val !== '' ? String(val) : 'Cleared',
            });
          });
        });
      }
      if (Array.isArray(patch.checklist_updates)) {
        patch.checklist_updates.forEach(upd => {
          if (!upd || !upd.id) return;
          const item = chkById[upd.id];
          rows.push({
            label: `Checklist · ${item ? item.text : upd.id}`,
            before: item && item.done ? 'Done' : 'Not done',
            after: upd.done ? 'Done' : 'Not done',
          });
        });
      }
      return rows;
    }

    function addMsg(role, text, patch) {
      const box = document.getElementById('chat-msgs');
      const div = document.createElement('div');
      div.className = 'msg ' + role;
      div.textContent = text;
      box.appendChild(div);

      if (patch && typeof patch === 'object') {
        const diffRows = buildPatchDiffRows(patch);
        const card = document.createElement('div');
        card.className = 'patch-card';
        const head = document.createElement('div');
        head.className = 'patch-head';
        head.textContent = 'Proposed Plan Update';
        card.appendChild(head);

        if (diffRows.length) {
          diffRows.forEach(dr => {
            const row = document.createElement('div');
            row.className = 'diff-row';
            row.innerHTML = `<div class="diff-field">${esc(dr.label)}</div>
              <div class="diff-vals">
                <span class="diff-before">${esc(dr.before)}</span>
                <span>&rarr;</span>
                <span class="diff-after">${esc(dr.after)}</span>
              </div>`;
            card.appendChild(row);
          });
        } else {
          const note = document.createElement('div');
          note.className = 'info-tile-meta';
          note.textContent = 'Minor plan adjustment ready to apply.';
          card.appendChild(note);
        }

        const actions = document.createElement('div');
        actions.className = 'patch-actions';
        const applyBtn = document.createElement('button');
        applyBtn.type = 'button';
        applyBtn.className = 'xs primary';
        applyBtn.textContent = 'Apply Changes';
        applyBtn.onclick = async () => {
          applyBtn.disabled = true;
          const ok = await savePatch(patch);
          if (ok) {
            card.innerHTML = '<div class="patch-head" style="color:var(--ok-ink);">Changes Applied &#10003;</div>';
          } else {
            applyBtn.disabled = false;
          }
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
      const tone = getTonePrefs();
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
            tone_mode: tone.mode,
            tone_level: tone.level,
            history: chatHistory.slice(-6),
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          addMsg('orren', data.error || 'Error contacting Coach Orren.');
          return;
        }
        const reply = data.reply || '';
        chatHistory.push({ role: 'user', text: shown }, { role: 'assistant', text: reply });
        addMsg('orren', reply, data.plan_patch || null);
      } catch (_err) {
        addMsg('orren', 'Network error — please try again.');
      }
    }

    renderToneUI();
    loadPlanner();
  </script>
</body>
</html>
"""
