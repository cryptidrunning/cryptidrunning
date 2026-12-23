"""Polished minimalist Starlette UI ('Cryptid Running's Coach: Orren') with messenger chat, quota countdown, and Account & Setup drawer."""

from __future__ import annotations

import hmac
import html
import json
from pathlib import Path
import re
from typing import Any, Callable

from google import genai
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.routing import Route

from .analytics import analyze_running_history, build_post_run_debrief, build_rpg_stats, build_year_in_sport
from .auth0_web import Auth0WebAuth
from .config import Settings
from .connector import GarminConnector
from .models import WorkoutSpec
from .oauth import Auth0TokenVerifier
from .personal_api import GarminPersonalAPIClient
from .planner_ui import PLANNER_HTML
from .planning_dashboard import (
    apply_plan_patch,
    attach_cycle_races_to_weeks,
    build_command_strip_summary,
    build_default_planner_state,
    build_dial_back_patch,
    classify_workout_day,
    compute_karvonen_zones,
    compute_rhr_red_flag,
    derive_pace_hints,
    derive_schedule_weeks,
    estimate_recent_weekly_miles,
    generate_personalized_plan,
    merge_activities_into_daily_log,
)
from .sample_data import (
    get_sample_activities,
    get_sample_hrv,
    get_sample_sleep,
    get_sample_training_readiness,
)
from .skills import build_coach_prompt, list_skills
from .user_store import EncryptedUserStore, UserCredentials, classify_question_signal
from .web_client import GarminWebClient
from .workout_library import (
    WORKOUT_TYPE_LABELS,
    build_workout_spec_from_editor,
    compute_duration_minutes,
    get_merged_workout_library,
)

INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="description" content="Science-based Garmin Connect and Gemini running coach with recovery insights and structured workouts." />
  <meta name="theme-color" content="#2563eb" />
  <meta property="og:title" content="Cryptid Running's Coach: Orren" />
  <meta property="og:description" content="Everyone can be their own legend. Sync Garmin runs, sleep &amp; HRV recovery with Gemini coaching." />
  <meta property="og:type" content="website" />
  <meta property="og:image" content="https://cryptidrunning.onrender.com/static/orren-logo.png" />
  <link rel="icon" type="image/png" href="/static/orren-logo.png" />
  <link rel="apple-touch-icon" href="/static/orren-logo.png" />
  <title>Cryptid Running's Coach: Orren</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {
      color-scheme: light;
      --bg: #f3f5f9;
      --surface: #ffffff;
      --surface-soft: #f8fafc;
      --border: #e2e8f0;
      --border-strong: #cbd5e1;
      --text: #0f172a;
      --muted: #64748b;
      --primary: #2563eb;
      --primary-dark: #1d4ed8;
      --accent: #0ea5e9;
      --ok-bg: #ecfdf5;
      --ok-text: #047857;
      --ok-dot: #10b981;
      --warn-bg: #fffbeb;
      --warn-text: #b45309;
      --warn-dot: #f59e0b;
      --err-bg: #fef2f2;
      --err-text: #b91c1c;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
      --shadow-md: 0 8px 28px rgba(15, 23, 42, 0.07);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background:
        radial-gradient(ellipse 80% 40% at 50% 0%, rgba(37, 99, 235, 0.06), transparent 65%),
        var(--bg);
      color: var(--text);
      line-height: 1.5;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      overflow-x: clip;
      -webkit-font-smoothing: antialiased;
    }
    h1, h2, h3, .brand-title {
      font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
      letter-spacing: -0.02em;
    }
    .mono, .stat-val, .quota-pill {
      font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, monospace;
      font-variant-numeric: tabular-nums;
    }

    /* Sticky Glass Header */
    header {
      position: sticky;
      top: 0;
      z-index: 30;
      background: rgba(255, 255, 255, 0.88);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 0.7rem 1.25rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem;
      flex-wrap: wrap;
    }
    .brand { display: flex; align-items: center; gap: 0.65rem; min-width: 0; }
    .brand-title { font-weight: 800; font-size: 0.98rem; color: var(--text); display: block; line-height: 1.2; }
    .brand-sub { display: block; font-size: 0.73rem; font-weight: 500; color: var(--muted); }
    .logo-svg {
      flex-shrink: 0;
      object-fit: cover;
      image-rendering: pixelated;
      background: #f1f5f9;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0;
    }
    .header-actions { display: flex; align-items: center; gap: 0.45rem; flex-wrap: wrap; justify-content: flex-end; }
    .status-dot {
      display: inline-block;
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: var(--warn-dot);
      margin-right: 0.35rem;
    }
    .ok .status-dot, .synced .status-dot { background: var(--ok-dot); }
    .api-check, .pill {
      display: inline-flex;
      align-items: center;
      font-size: 0.75rem;
      font-weight: 600;
      padding: 0.28rem 0.6rem;
      border-radius: 999px;
      background: var(--surface-soft);
      color: var(--muted);
      border: 1px solid var(--border);
    }
    .api-check.ok, .pill.synced { background: var(--ok-bg); color: var(--ok-text); border-color: #a7f3d0; }
    .pill { background: var(--warn-bg); color: var(--warn-text); border-color: #fde68a; }
    .pill.clickable { cursor: pointer; }
    .pill.clickable:hover { filter: brightness(0.97); }

    /* Main Canvas */
    main {
      flex: 1;
      width: 100%;
      min-width: 0;
      max-width: 780px;
      margin: 0 auto;
      padding: 1.5rem 1rem 3.5rem;
      display: flex;
      flex-direction: column;
      gap: 1.15rem;
    }

    /* Beta Auth0 1-Click Google Gate */
    .auth-gate-card {
      display: none;
      max-width: 440px;
      margin: 2.25rem auto;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 2rem 1.6rem;
      text-align: center;
      box-shadow: var(--shadow-md);
    }
    .auth-gate-card.visible { display: block; }
    .auth-gate-card h1 {
      margin: 0 0 0.5rem;
      font-size: 1.38rem;
      font-family: 'Plus Jakarta Sans', 'Inter', sans-serif;
      color: var(--text);
    }
    .auth-gate-card p {
      margin: 0 0 1.4rem;
      font-size: 0.92rem;
      color: var(--muted);
      line-height: 1.5;
    }
    .google-btn {
      width: 100%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 0.6rem;
      background: #ffffff;
      color: #0f172a;
      border: 1px solid var(--border-strong);
      border-radius: 10px;
      padding: 0.72rem 1.1rem;
      font-size: 0.94rem;
      font-weight: 600;
      text-decoration: none;
      box-shadow: 0 1px 2px rgba(15, 23, 42, 0.06);
      cursor: pointer;
    }
    .google-btn:hover { background: #f8fafc; border-color: #94a3b8; }
    .auth-gate-links {
      margin-top: 0.9rem;
      font-size: 0.82rem;
      color: var(--muted);
      display: flex;
      justify-content: center;
      gap: 0.6rem;
      align-items: center;
    }
    .auth-gate-links a { color: var(--primary); text-decoration: none; font-weight: 500; }
    .auth-gate-links a:hover { text-decoration: underline; }

    /* 60-Second Onboarding Checklist (auto-hides once Garmin is synced) */
    .onboarding-card {
      display: none;
      background: var(--surface);
      border: 1px solid #bfdbfe;
      border-radius: 16px;
      padding: 0.95rem 1.15rem;
      box-shadow: var(--shadow-sm);
    }
    .onboarding-card.visible { display: block; }
    .onboarding-head { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem; margin-bottom: 0.55rem; }
    .onboarding-head h2 { margin: 0; font-size: 0.94rem; }
    .onboarding-steps { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 0.45rem; }
    .onboarding-step {
      display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 0.6rem;
      font-size: 0.85rem; padding: 0.42rem 0.65rem; border-radius: 10px;
      background: var(--surface-soft); border: 1px solid var(--border);
    }
    .onboarding-step.done { background: var(--ok-bg); border-color: #a7f3d0; color: var(--ok-text); }
    .onboarding-step button { padding: 0.28rem 0.65rem; font-size: 0.77rem; }

    /* Buttons */
    button {
      font: inherit;
      font-weight: 600;
      font-size: 0.88rem;
      padding: 0.5rem 0.95rem;
      border-radius: 9px;
      border: 1px solid transparent;
      background: linear-gradient(135deg, var(--primary), var(--primary-dark));
      color: #ffffff;
      cursor: pointer;
      transition: transform 0.08s ease, box-shadow 0.15s ease, background 0.15s ease;
    }
    button:hover { box-shadow: 0 3px 10px rgba(37, 99, 235, 0.25); }
    button:active { transform: translateY(1px); }
    button:disabled { opacity: 0.6; cursor: not-allowed; box-shadow: none; }
    button.secondary {
      background: var(--surface);
      color: var(--text);
      border-color: var(--border-strong);
      box-shadow: var(--shadow-sm);
    }
    button.secondary:hover { background: var(--surface-soft); box-shadow: var(--shadow-sm); }

    /* Unified Messenger Card */
    .messenger {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 18px;
      box-shadow: var(--shadow-md);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .messenger-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 0.75rem;
      padding: 0.7rem 1rem;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
    }
    .messenger-title { display: flex; align-items: center; gap: 0.55rem; min-width: 0; flex-wrap: wrap; }
    .messenger-name { font-family: 'Plus Jakarta Sans', sans-serif; font-weight: 700; font-size: 0.95rem; }
    .messenger-tone {
      font-size: 0.72rem;
      font-weight: 600;
      color: var(--muted);
      background: var(--surface-soft);
      border: 1px solid var(--border);
      padding: 0.14rem 0.5rem;
      border-radius: 999px;
    }
    .quota-pill {
      font-size: 0.73rem;
      font-weight: 600;
      padding: 0.22rem 0.6rem;
      border-radius: 999px;
      background: #eff6ff;
      color: var(--primary-dark);
      border: 1px solid #bfdbfe;
      white-space: nowrap;
    }
    .quota-pill.unlimited { background: var(--ok-bg); color: var(--ok-text); border-color: #a7f3d0; }
    .quota-pill.low { background: var(--warn-bg); color: var(--warn-text); border-color: #fde68a; }
    .quota-pill.empty { background: var(--err-bg); color: var(--err-text); border-color: #fecaca; }

    .messenger-thread {
      padding: 1rem;
      min-height: 200px;
      max-height: 410px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 0.75rem;
      background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
    }
    .chat-msg {
      padding: 0.7rem 0.95rem;
      border-radius: 16px;
      font-size: 0.93rem;
      line-height: 1.52;
      box-shadow: var(--shadow-sm);
    }
    .chat-msg.user {
      background: linear-gradient(135deg, #2563eb, #1d4ed8);
      color: #ffffff;
      align-self: flex-end;
      max-width: 82%;
      border-bottom-right-radius: 5px;
    }
    .chat-msg.user .chat-role { color: #bfdbfe; }
    .chat-msg.coach {
      background: var(--surface);
      border: 1px solid var(--border);
      align-self: flex-start;
      max-width: 92%;
      color: var(--text);
      border-bottom-left-radius: 5px;
    }
    .chat-role {
      font-size: 0.68rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--muted);
      margin-bottom: 0.2rem;
    }
    .chat-body p { margin: 0 0 0.45rem; }
    .chat-body p:last-child { margin-bottom: 0; }
    .chat-body ul { margin: 0.25rem 0 0.45rem; padding-left: 1.15rem; }
    .chat-body li { margin-bottom: 0.25rem; }
    .chat-body code {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.84em;
      background: #f1f5f9;
      padding: 0.1rem 0.35rem;
      border-radius: 5px;
      color: #0f172a;
    }
    .workout-push-card {
      margin-top: 0.65rem;
      padding: 0.7rem 0.85rem;
      background: #f8fafc;
      border: 1px solid #bfdbfe;
      border-radius: 12px;
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
    }
    .workout-push-head {
      display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap;
    }
    .workout-push-title { font-weight: 700; font-size: 0.86rem; color: var(--text); }
    .workout-push-actions { display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; }
    .workout-push-actions input[type="date"] {
      font: inherit; font-size: 0.78rem; padding: 0.25rem 0.45rem;
      border: 1px solid var(--border-strong); border-radius: 7px; background: var(--surface);
    }
    .workout-push-actions button { padding: 0.3rem 0.68rem; font-size: 0.78rem; }
    .workout-preview-box {
      display: none; font-size: 0.78rem; color: #334155;
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 8px; padding: 0.5rem 0.65rem;
    }
    .workout-preview-box.open { display: block; }
    .workout-preview-box ul { margin: 0.25rem 0 0; padding-left: 1.1rem; }
    .typing-dots { display: inline-flex; gap: 4px; align-items: center; padding: 0.2rem 0; }
    .typing-dots span {
      width: 6px; height: 6px; border-radius: 50%; background: var(--muted);
      animation: bounce 1.1s infinite ease-in-out;
    }
    .typing-dots span:nth-child(2) { animation-delay: 0.16s; }
    .typing-dots span:nth-child(3) { animation-delay: 0.32s; }
    @keyframes bounce {
      0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
      40% { transform: translateY(-4px); opacity: 1; }
    }

    .messenger-chips {
      display: flex;
      flex-wrap: nowrap;
      overflow-x: auto;
      gap: 0.4rem;
      padding: 0.55rem 0.85rem;
      background: var(--surface);
      border-top: 1px solid var(--border);
      scrollbar-width: none;
    }
    .messenger-chips::-webkit-scrollbar { display: none; }
    .chip {
      background: var(--surface-soft);
      color: #334155;
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 0.3rem 0.75rem;
      font-size: 0.78rem;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
      box-shadow: none;
    }
    .chip:hover { border-color: var(--primary); color: var(--primary); background: #eff6ff; box-shadow: none; }
    .chip.active { background: #eff6ff; border-color: var(--primary); color: var(--primary); }

    .chat-form {
      display: flex;
      gap: 0.5rem;
      background: var(--surface);
      border-top: 1px solid var(--border);
      padding: 0.6rem 0.85rem;
      align-items: center;
    }
    .chat-form input {
      flex: 1;
      min-width: 0;
      border: 1px solid var(--border-strong);
      border-radius: 999px;
      outline: none;
      font: inherit;
      font-size: 0.94rem;
      padding: 0.58rem 1rem;
      background: var(--surface-soft);
      color: var(--text);
      transition: border-color 0.15s, background 0.15s;
    }
    .chat-form input:focus { border-color: var(--primary); background: var(--surface); }
    .chat-form button { border-radius: 999px; padding: 0.58rem 1.25rem; }

    /* In Focus & At a Glance Runner Card */
    .profile-card {
      display: none;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 1.05rem 1.15rem;
      box-shadow: var(--shadow-sm);
    }
    .profile-card.visible { display: block; }
    .profile-head {
      display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.35rem;
      margin-bottom: 0.8rem;
    }
    .profile-head h2 { margin: 0; font-size: 0.92rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); }
    .focus-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
      gap: 0.75rem;
      margin-bottom: 0.8rem;
    }
    .focus-tile {
      background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
      border: 1px solid var(--border);
      border-top: 3px solid var(--primary);
      border-radius: 12px;
      padding: 0.85rem 0.95rem;
    }
    .focus-tile.vo2 { border-top-color: #10b981; }
    .focus-tile.ef { border-top-color: #0ea5e9; }
    .stat-label { font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }
    .stat-val { font-size: 1.4rem; font-weight: 700; color: var(--text); margin-top: 0.18rem; line-height: 1.2; }
    .spark-wrap { margin-top: 0.45rem; display: flex; align-items: flex-end; gap: 3px; height: 24px; }
    .spark-bar { flex: 1; background: #bfdbfe; border-radius: 2px 2px 0 0; min-height: 3px; }
    .spark-bar:last-child { background: var(--primary); }

    .profile-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
      gap: 0.6rem;
    }
    .stat {
      background: var(--surface-soft); border: 1px solid var(--border); border-radius: 10px;
      padding: 0.65rem 0.75rem;
    }
    .stat .stat-val { font-size: 1.05rem; }
    .efforts-row { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.75rem; }
    .effort-tag {
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.74rem; font-weight: 600; color: var(--primary-dark);
      background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 999px;
      padding: 0.22rem 0.6rem;
    }

    /* Expandable HTML5 Cards (Cycles & Field Guide) */
    .library { display: flex; flex-direction: column; gap: 0.55rem; }
    .lib-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 13px;
      padding: 0.8rem 1.05rem;
      box-shadow: var(--shadow-sm);
      transition: border-color 0.15s;
    }
    .lib-card[open] { border-color: #bfdbfe; }
    .lib-card > summary {
      font-family: 'Plus Jakarta Sans', sans-serif;
      font-weight: 700;
      font-size: 0.92rem;
      cursor: pointer;
      list-style: none;
      display: flex;
      justify-content: space-between;
      align-items: center;
      color: var(--text);
    }
    .lib-card > summary::-webkit-details-marker { display: none; }
    .lib-card > summary::after {
      content: "+";
      font-family: 'JetBrains Mono', monospace;
      font-size: 1rem;
      color: var(--muted);
      font-weight: 600;
    }
    .lib-card[open] > summary::after { content: "−"; color: var(--primary); }
    .lib-body { margin-top: 0.75rem; font-size: 0.89rem; color: #475569; border-top: 1px solid var(--border); padding-top: 0.75rem; }
    .lib-body ul { margin: 0.35rem 0 0; padding-left: 1.15rem; }
    .lib-body li { margin-bottom: 0.35rem; }
    .calc-row { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; margin: 0.6rem 0; }
    .calc-row input, .calc-row select {
      font: inherit; font-size: 0.86rem; padding: 0.42rem 0.65rem;
      border: 1px solid var(--border-strong); border-radius: 8px; background: var(--surface); color: var(--text);
    }
    .calc-out {
      background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 9px;
      padding: 0.65rem 0.85rem; color: var(--text); font-weight: 600; font-size: 0.86rem;
    }
    .vdot-results { margin-top: 0.65rem; display: flex; flex-direction: column; gap: 0.65rem; }
    .vdot-score {
      display: inline-flex; align-items: center; gap: 0.5rem;
      background: linear-gradient(135deg, #eff6ff, #dbeafe); border: 1px solid #93c5fd;
      border-radius: 10px; padding: 0.5rem 0.85rem; font-weight: 700; color: var(--primary-dark);
    }
    .vdot-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; background: var(--surface-soft); border-radius: 8px; overflow: hidden; border: 1px solid var(--border); }
    .vdot-table th, .vdot-table td { padding: 0.42rem 0.6rem; text-align: left; border-bottom: 1px solid var(--border); }
    .vdot-table th { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted); background: #f1f5f9; }
    .vdot-table tr:last-child td { border-bottom: none; }
    .help-subcard { margin-top: 0.6rem; padding-top: 0.6rem; border-top: 1px solid var(--border); }
    .help-subcard:first-child { margin-top: 0; padding-top: 0; border-top: none; }

    /* Cycles & Death Clock */
    .cycle-bar { display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: center; margin-bottom: 0.75rem; }
    .cycle-bar select { font: inherit; font-size: 0.86rem; padding: 0.42rem 0.65rem; border: 1px solid var(--border-strong); border-radius: 8px; background: var(--surface); color: var(--text); }
    .prio-badge { font-size: 0.73rem; font-weight: 700; padding: 0.2rem 0.6rem; border-radius: 999px; }
    .prio-A { background: #dbeafe; color: #1e40af; }
    .prio-B { background: #fef3c7; color: #92400e; }
    .prio-C { background: #f1f5f9; color: #334155; }
    .block-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.5rem; }
    .block-item {
      background: var(--surface-soft); border: 1px solid var(--border); border-left: 3px solid var(--primary);
      border-radius: 9px; padding: 0.65rem 0.85rem;
    }
    .block-top { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 0.4rem; }
    .block-name { font-weight: 700; font-size: 0.88rem; color: var(--text); }
    .block-dates { font-size: 0.76rem; color: var(--muted); font-weight: 600; }
    .block-focus { font-size: 0.83rem; color: #475569; margin-top: 0.2rem; }
    .session-list { list-style: none; margin: 0.55rem 0 0; padding: 0; display: flex; flex-direction: column; gap: 0.45rem; }
    .session-item {
      background: var(--surface); border: 1px solid var(--border); border-radius: 8px;
      padding: 0.5rem 0.65rem; display: flex; flex-direction: column; gap: 0.35rem;
    }
    .session-head { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .session-title { font-size: 0.82rem; font-weight: 700; color: var(--text); }
    .session-summary { font-size: 0.77rem; color: var(--muted); }
    .session-actions { display: flex; align-items: center; gap: 0.35rem; flex-wrap: wrap; }
    .session-actions input[type="date"] { font: inherit; font-size: 0.75rem; padding: 0.24rem 0.4rem; border: 1px solid var(--border-strong); border-radius: 6px; background: var(--surface); color: var(--text); }
    .session-actions button { padding: 0.25rem 0.58rem; font-size: 0.74rem; }
    .cycle-pills { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 0.65rem; }
    .race-setup-card {
      background: #f8fafc;
      border: 1px dashed var(--border-strong);
      border-radius: 10px;
      padding: 0.9rem;
      margin-bottom: 0.65rem;
    }
    .race-setup-card h4 { margin: 0 0 0.25rem; font-size: 0.92rem; color: var(--text); }
    .race-setup-card p { margin: 0 0 0.65rem; font-size: 0.8rem; color: var(--muted); }
    .race-form-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 0.5rem;
      align-items: end;
    }
    .race-field { display: flex; flex-direction: column; gap: 0.2rem; position: relative; }
    .race-field label { font-size: 0.72rem; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }
    .race-field input, .race-field select {
      border: 1px solid var(--border-strong);
      border-radius: 8px;
      padding: 0.45rem 0.6rem;
      font-size: 0.84rem;
      background: #fff;
      color: var(--text);
    }
    .race-suggestions {
      position: absolute;
      top: 100%;
      left: 0;
      right: 0;
      background: #fff;
      border: 1px solid var(--border-strong);
      border-radius: 8px;
      box-shadow: 0 8px 20px rgba(15, 23, 42, 0.12);
      z-index: 30;
      max-height: 220px;
      overflow-y: auto;
      display: none;
    }
    .race-suggestion-item {
      padding: 0.45rem 0.65rem;
      cursor: pointer;
      border-bottom: 1px solid var(--border);
      font-size: 0.82rem;
    }
    .race-suggestion-item:last-child { border-bottom: none; }
    .race-suggestion-item:hover { background: #eff6ff; }
    .race-suggestion-meta { font-size: 0.72rem; color: var(--muted); }
    .wl-controls {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
      gap: 0.5rem;
      margin-bottom: 0.75rem;
    }
    .wl-controls select {
      border: 1px solid var(--border-strong);
      border-radius: 8px;
      padding: 0.42rem 0.55rem;
      font-size: 0.82rem;
      background: #fff;
      color: var(--text);
    }
    .wl-scale-hint {
      font-size: 0.78rem;
      color: var(--muted);
      margin: 0 0 0.65rem;
    }
    .wl-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 0.65rem;
    }
    .wl-card {
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 0.75rem 0.85rem;
      display: flex;
      flex-direction: column;
      gap: 0.45rem;
    }
    .wl-card-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.4rem; }
    .wl-title { font-weight: 700; font-size: 0.88rem; color: var(--text); }
    .wl-badges { display: flex; flex-wrap: wrap; gap: 0.3rem; }
    .wl-badge {
      font-size: 0.69rem;
      font-weight: 700;
      padding: 0.14rem 0.45rem;
      border-radius: 999px;
      border: 1px solid var(--border-strong);
      background: #fff;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.03em;
    }
    .wl-badge.personal { background: #eff6ff; color: #1d4ed8; border-color: #bfdbfe; }
    .wl-badge.duration { background: #ecfdf5; color: #047857; border-color: #a7f3d0; }
    .wl-notes { font-size: 0.79rem; color: #475569; margin: 0; line-height: 1.38; }
    .wl-steps { font-size: 0.76rem; color: var(--muted); }
    .wl-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 0.35rem;
      align-items: center;
      margin-top: auto;
      padding-top: 0.35rem;
      border-top: 1px solid var(--border);
    }
    .wl-actions input[type="date"] {
      border: 1px solid var(--border-strong);
      border-radius: 7px;
      padding: 0.28rem 0.42rem;
      font-size: 0.75rem;
      background: #fff;
      color: var(--text);
    }
    .wl-actions button, .wl-gcal-link {
      padding: 0.28rem 0.56rem;
      font-size: 0.74rem;
      border-radius: 7px;
      font-weight: 600;
      cursor: pointer;
    }
    .wl-gcal-link {
      text-decoration: none;
      border: 1px solid var(--border-strong);
      background: #fff;
      color: var(--text);
      display: inline-flex;
      align-items: center;
    }
    .wl-gcal-link:hover { border-color: var(--primary); color: var(--primary); }
    dialog.wl-editor {
      width: min(500px, 96vw);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 1.15rem 1.25rem;
      background: var(--surface);
      color: var(--text);
      box-shadow: 0 20px 50px rgba(15, 23, 42, 0.2);
    }
    dialog.wl-editor:modal { overscroll-behavior: contain; }
    dialog.wl-editor::backdrop {
      background: rgba(15, 23, 42, 0.45);
      backdrop-filter: blur(2px);
      overflow: hidden;
      overscroll-behavior: contain;
    }
    .wl-stepper { display: inline-flex; align-items: center; gap: 0.35rem; }
    .wl-stepper button { padding: 0.2rem 0.55rem; font-size: 0.85rem; }
    .cycle-pill {
      display: inline-flex; align-items: center; gap: 0.35rem;
      padding: 0.3rem 0.65rem; border-radius: 999px; border: 1px solid var(--border-strong);
      background: var(--surface); color: var(--text); font-size: 0.78rem; font-weight: 600; cursor: pointer;
    }
    .cycle-pill.active { background: var(--primary); border-color: var(--primary); color: #fff; }
    .debrief-card {
      display: none;
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 4px solid #10b981;
      border-radius: 14px;
      padding: 0.85rem 1rem;
      margin-bottom: 0.9rem;
      box-shadow: var(--shadow-sm);
    }
    .debrief-card.visible { display: block; }
    .debrief-card.yellow { border-left-color: #d97706; }
    .debrief-head { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 0.35rem; }
    .debrief-title { font-size: 0.88rem; font-weight: 700; color: var(--text); }
    .debrief-pill { font-size: 0.7rem; font-weight: 700; padding: 0.16rem 0.5rem; border-radius: 999px; text-transform: uppercase; letter-spacing: 0.04em; flex-shrink: 0; white-space: nowrap; }
    .debrief-pill.green { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
    .debrief-pill.yellow { background: #fffbeb; color: #92400e; border: 1px solid #fcd34d; }
    .debrief-line { font-size: 0.82rem; color: #334155; margin: 0.22rem 0; line-height: 1.4; }
    .debrief-actions { display: flex; gap: 0.45rem; margin-top: 0.5rem; flex-wrap: wrap; }
    .debrief-actions button { padding: 0.26rem 0.65rem; font-size: 0.75rem; }
    .telemetry-kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.5rem; margin: 0.6rem 0; }
    .telemetry-kpi { background: var(--surface-soft); border: 1px solid var(--border); border-radius: 8px; padding: 0.5rem; text-align: center; }
    .telemetry-kpi .num { font-size: 1.05rem; font-weight: 700; color: var(--text); }
    .telemetry-kpi .lbl { font-size: 0.7rem; color: var(--muted); }
    .death-clock-wrap {
      display: none;
      margin-top: 0.75rem;
      padding: 0.85rem 1rem;
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 12px;
      align-items: center;
      gap: 1rem;
      flex-wrap: wrap;
    }
    .death-clock-wrap.visible { display: flex; }
    .clock-meta { flex: 1; min-width: 190px; font-size: 0.85rem; color: var(--muted); }
    .clock-meta strong { color: var(--text); }
    .clock-legend { display: flex; flex-wrap: wrap; gap: 0.65rem; margin-top: 0.35rem; font-size: 0.78rem; }
    .dot-age { color: #0f172a; font-weight: 700; }
    .dot-fit { color: #2563eb; font-weight: 700; }
    .dot-est { color: #047857; font-weight: 700; }

    /* Account & Setup Native Modal Drawer */
    dialog.drawer {
      position: fixed;
      inset: 0 0 0 auto;
      margin: 0;
      width: min(450px, 100vw);
      max-width: 100vw;
      height: 100dvh;
      max-height: 100dvh;
      background: var(--surface);
      border: none;
      border-left: 1px solid var(--border);
      padding: 1.4rem;
      overflow-y: auto;
      color: var(--text);
      box-shadow: -12px 0 32px rgba(15, 23, 42, 0.14);
    }
    dialog.drawer:modal {
      overscroll-behavior: contain;
    }
    dialog.drawer::backdrop {
      background: rgba(15, 23, 42, 0.45);
      backdrop-filter: blur(2px);
      overflow: hidden;
      overscroll-behavior: contain;
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
      }
    }
    .drawer-head {
      display: flex; justify-content: space-between; align-items: center;
      border-bottom: 1px solid var(--border); padding-bottom: 0.85rem; margin-bottom: 1.25rem;
    }
    .drawer-head h2 { margin: 0; font-size: 1.1rem; }
    .section { margin-bottom: 1.35rem; padding-bottom: 1.15rem; border-bottom: 1px solid var(--border); }
    .section:last-child { border-bottom: none; }
    .section h3 { margin: 0 0 0.35rem; font-size: 0.94rem; }
    .field { margin-bottom: 0.8rem; }
    .field label { display: block; font-weight: 600; font-size: 0.85rem; margin-bottom: 0.2rem; }
    .field .help { display: block; font-size: 0.8rem; color: var(--muted); margin-bottom: 0.35rem; }
    .field input, .field textarea {
      width: 100%; font: inherit; font-size: 0.9rem;
      padding: 0.55rem 0.7rem; border: 1px solid var(--border-strong); border-radius: 9px;
      color: var(--text); background: var(--surface);
    }
    .mcp-row { display: flex; gap: 0.5rem; align-items: center; }
    .mcp-row code {
      flex: 1; background: var(--surface-soft); border: 1px solid var(--border);
      padding: 0.5rem 0.65rem; border-radius: 8px; font-size: 0.78rem; word-break: break-all;
      font-family: 'JetBrains Mono', monospace;
    }
    .msg { font-size: 0.84rem; margin-top: 0.45rem; color: var(--ok-text); font-weight: 500; }
    .msg.err { color: var(--err-text); }
    .sync-badge-ok {
      display: inline-flex; align-items: center; gap: 0.4rem;
      background: var(--ok-bg); color: var(--ok-text); border: 1px solid #a7f3d0;
      border-radius: 999px; padding: 0.28rem 0.7rem; font-size: 0.82rem; font-weight: 700;
      animation: popIn 0.28s cubic-bezier(0.22, 1, 0.36, 1);
    }
    @keyframes popIn {
      0% { opacity: 0; transform: scale(0.85); }
      100% { opacity: 1; transform: scale(1); }
    }
    .toggle-list { display: grid; grid-template-columns: 1fr 1fr; gap: 0.45rem; margin-top: 0.4rem; }
    .toggle-list label { display: flex; align-items: center; gap: 0.4rem; font-weight: 500; font-size: 0.84rem; cursor: pointer; }
    .toggle-list input { width: auto; }
    details summary { cursor: pointer; font-weight: 600; font-size: 0.88rem; color: var(--text); }

    /* Minimalist Today Console & Modern HTML5 Enhancements */
    .mono, .stat-val, .wl-badge.duration, #wl-ed-total, .debrief-metrics-inline, .vdot-results, .calc-out {
      font-variant-numeric: tabular-nums;
    }
    .messenger-chips { scroll-snap-type: x proximity; -webkit-overflow-scrolling: touch; }
    .messenger-chips .chip { scroll-snap-align: start; flex-shrink: 0; }
    .chip-more {
      border-style: dashed;
      background: transparent;
      color: var(--primary);
    }
    .tone-badge-btn {
      border: 1px solid var(--border);
      background: var(--surface-soft);
      color: var(--muted);
      border-radius: 999px;
      padding: 0.14rem 0.55rem;
      font-size: 0.72rem;
      font-weight: 600;
      cursor: pointer;
    }
    .tone-badge-btn:hover { border-color: var(--primary); color: var(--primary); }

    /* Popover menus (Status & + Skills) with @starting-style transitions */
    .status-popover, .skills-popover {
      border: 1px solid var(--border);
      border-radius: 14px;
      background: var(--surface);
      color: var(--text);
      box-shadow: 0 14px 36px rgba(15, 23, 42, 0.16);
      padding: 0.85rem;
      margin: 0;
      opacity: 1;
      transform: translateY(0) scale(1);
      transition: opacity 0.18s ease, transform 0.18s ease, display 0.18s allow-discrete, overlay 0.18s allow-discrete;
    }
    .status-popover {
      position: fixed;
      inset: 60px 16px auto auto;
      width: min(290px, calc(100vw - 32px));
    }
    .skills-popover {
      position: fixed;
      inset: auto 16px 88px auto;
      width: min(260px, calc(100vw - 32px));
    }
    .status-popover:not(:popover-open), .skills-popover:not(:popover-open) {
      display: none;
    }
    @starting-style {
      .status-popover:popover-open, .skills-popover:popover-open {
        opacity: 0;
        transform: translateY(-6px) scale(0.97);
      }
    }
    .status-pop-row { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 0.65rem; }
    .status-pop-actions { display: flex; flex-direction: column; gap: 0.4rem; }
    .status-pop-actions button, .status-pop-actions a {
      width: 100%;
      text-align: center;
      text-decoration: none;
    }
    .skills-pop-list { display: flex; flex-direction: column; gap: 0.4rem; }
    .skills-pop-list .chip { text-align: left; border-radius: 10px; padding: 0.48rem 0.7rem; }

    /* Smooth <dialog> open/close via @starting-style */
    dialog.drawer, dialog.wl-editor {
      opacity: 1;
      transform: translateX(0);
      transition: opacity 0.2s ease, transform 0.2s ease, display 0.2s allow-discrete, overlay 0.2s allow-discrete;
    }
    @starting-style {
      dialog.drawer[open] { opacity: 0; transform: translateX(18px); }
      dialog.wl-editor[open] { opacity: 0; transform: translateY(10px) scale(0.98); }
    }

    /* 1-Line Debrief Strip */
    .debrief-card { padding: 0.5rem 0.75rem; border-radius: 12px; margin-bottom: 0.65rem; }
    .debrief-strip {
      display: flex;
      align-items: center;
      gap: 0.45rem;
      min-width: 0;
    }
    .debrief-title {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      min-width: 0;
      flex: 1;
      font-size: 0.82rem;
    }
    .debrief-strip-actions { display: inline-flex; align-items: center; gap: 0.3rem; flex-shrink: 0; }
    .debrief-strip-actions button { padding: 0.2rem 0.52rem; font-size: 0.72rem; }
    .debrief-details { margin-top: 0.5rem; padding-top: 0.45rem; border-top: 1px solid var(--border); }
    .debrief-details[hidden] { display: none; }

    /* Filter chips + Container Queries for Workout Library */
    .wl-chip-row {
      display: flex;
      flex-wrap: nowrap;
      overflow-x: auto;
      gap: 0.35rem;
      padding-bottom: 0.45rem;
      margin-bottom: 0.4rem;
      scrollbar-width: none;
    }
    .wl-chip-row::-webkit-scrollbar { display: none; }
    .wl-chip {
      border: 1px solid var(--border-strong);
      background: #fff;
      color: var(--muted);
      border-radius: 999px;
      padding: 0.24rem 0.65rem;
      font-size: 0.75rem;
      font-weight: 600;
      white-space: nowrap;
      cursor: pointer;
      flex-shrink: 0;
    }
    .wl-chip.active { background: var(--primary); border-color: var(--primary); color: #fff; }
    .wl-grid { container-type: inline-size; }
    @container (max-width: 420px) {
      .wl-grid { grid-template-columns: 1fr; }
    }
    .cycle-progress-wrap { margin: 0.4rem 0 0.65rem; display: none; align-items: center; gap: 0.55rem; font-size: 0.76rem; color: var(--muted); }
    .cycle-progress-wrap.visible { display: flex; }
    progress.cycle-progress {
      flex: 1;
      height: 7px;
      border-radius: 999px;
      overflow: hidden;
      accent-color: var(--primary);
    }
    .lib-card[open] > summary { color: var(--primary); }
    .guide-bundle { margin-top: 0.6rem; border-top: 1px solid var(--border); padding-top: 0.55rem; }
    .guide-item { margin-top: 0.55rem; font-size: 0.83rem; }
    .guide-item h4 { margin: 0 0 0.25rem; font-size: 0.84rem; color: var(--text); }
    .guide-item ul { margin: 0; padding-left: 1.15rem; }
    @media (max-width: 560px) {
      header { padding: 0.58rem 0.85rem; gap: 0.45rem; flex-wrap: nowrap; }
      .brand { flex: 1 1 auto; gap: 0.5rem; }
      .brand > div { min-width: 0; }
      .logo-svg { width: 34px; height: 34px; }
      .brand-title { font-size: 0.86rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .brand-sub { font-size: 0.68rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .header-actions { flex-shrink: 0; }
      .pill { max-width: 142px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding: 0.24rem 0.52rem; font-size: 0.72rem; }
      main { padding: 0.95rem 0.8rem 2.75rem; gap: 0.85rem; }
      .onboarding-card { padding: 0.8rem 0.9rem; }
      .onboarding-step { flex-direction: column; align-items: stretch; gap: 0.5rem; }
      .debrief-card { margin-bottom: 0; padding: 0.48rem 0.65rem; }
      .debrief-strip { gap: 0.35rem; }
      .debrief-strip-actions button { padding: 0.18rem 0.45rem; font-size: 0.7rem; }
      .messenger-bar { padding: 0.6rem 0.8rem; gap: 0.45rem; }
      .messenger-thread { padding: 0.8rem; min-height: 165px; }
      .chat-form { padding: 0.5rem 0.65rem; gap: 0.4rem; }
      .chat-form input { font-size: 0.9rem; padding: 0.52rem 0.85rem; }
      .chat-form button { padding: 0.52rem 0.95rem; flex-shrink: 0; }
      .profile-card { padding: 0.9rem; }
      .focus-grid { grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 0.6rem; }
      .race-form-grid { grid-template-columns: minmax(0, 1fr); }
      .race-form-grid .race-field { grid-column: 1 / -1 !important; min-width: 0 !important; }
    }
    @media (max-width: 350px) {
      header { flex-wrap: wrap; }
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <img class="logo-svg" src="/static/orren-logo.png" width="40" height="40" alt="Coach Orren pixel worm logo" />
      <div>
        <span class="brand-title">Cryptid Running's Coach: Orren</span>
        <span class="brand-sub">Everyone can be their own legend.</span>
      </div>
    </div>
    <div class="header-actions">
      <span id="auth0-controls" style="display:none; align-items:center; gap:0.4rem;"></span>
      <button type="button" id="status-pill" class="pill clickable" popovertarget="status-popover"><span class="status-dot"></span>Status</button>
    </div>
  </header>

  <div id="status-popover" class="status-popover" popover="auto" aria-label="Connections and Account">
    <div class="status-pop-row">
      <span id="garmin-api-check" class="api-check"><span class="status-dot"></span>Garmin</span>
      <span id="gemini-api-check" class="api-check"><span class="status-dot"></span>Gemini</span>
    </div>
    <div id="status-pop-account" style="font-size:0.8rem; color:var(--muted); margin-bottom:0.6rem;"></div>
    <div class="status-pop-actions">
      <button type="button" id="setup-btn" onclick="openSetupFromPopover()">Account &amp; Setup</button>
      <a href="/profile" id="status-pop-profile" class="secondary" style="display:none; padding:0.4rem 0.75rem; border:1px solid var(--border-strong); border-radius:9px; font-size:0.82rem; font-weight:600; color:var(--text);">Profile</a>
      <button type="button" id="status-pop-logout" class="secondary" style="display:none;" onclick="window.location.href='/logout'">Log Out</button>
    </div>
  </div>

  <main>
    <section id="auth-gate-card" class="auth-gate-card" aria-label="Sign In to Coach Orren">
      <h1>Welcome to Coach Orren</h1>
      <p>Sign-in in one tap to sync your Garmin runs, sleep &amp; HRV recovery, and push structured workouts straight to your watch.</p>
      <div id="auth-gate-actions"></div>
    </section>

    <section id="onboarding-card" class="onboarding-card" aria-label="Quick Start Checklist">
      <div class="onboarding-head">
        <h2>Get Started in 60 Seconds</h2>
        <span style="font-size:0.76rem; color:var(--muted);">Auto-hides once Garmin syncs</span>
      </div>
      <ul id="onboarding-steps" class="onboarding-steps"></ul>
    </section>

    <section id="debrief-card" class="debrief-card" aria-label="Latest Run Debrief">
      <div class="debrief-strip">
        <span id="debrief-pill" class="debrief-pill green">GREEN</span>
        <span id="debrief-title" class="debrief-title">Latest Run Debrief</span>
        <div class="debrief-strip-actions">
          <button type="button" class="secondary" id="debrief-expand-btn" aria-expanded="false" aria-controls="debrief-details" onclick="toggleDebriefDetails()">Details</button>
          <button type="button" onclick="askAboutDebrief()">Ask</button>
          <button type="button" class="secondary" aria-label="Dismiss debrief" onclick="dismissDebrief()">&times;</button>
        </div>
      </div>
      <div id="debrief-details" class="debrief-details" hidden>
        <p id="debrief-metrics" class="debrief-line debrief-metrics-inline"></p>
        <p id="debrief-recovery" class="debrief-line"></p>
        <p id="debrief-next" class="debrief-line"><strong>Next:</strong> </p>
      </div>
    </section>

    <section class="messenger" aria-label="Coach Orren Chat">
      <div class="messenger-bar">
        <div class="messenger-title">
          <span class="messenger-name">Coach Orren</span>
          <button type="button" id="active-tone-badge" class="tone-badge-btn" title="Adjust Coach Tone Dial" onclick="openToneSettings()">Garmin/Strava 5/11</button>
        </div>
        <span id="quota-badge" class="quota-pill unlimited" title="Remaining daily web chat messages">Unlimited</span>
      </div>

      <div id="coach-reply" class="messenger-thread" aria-live="polite">
        <div class="chat-msg coach">
          <div class="chat-role">Orren</div>
          <div class="chat-body"><p>Ready when you are. Pick a coaching skill below or ask about your Garmin runs, recovery, or next block.</p></div>
        </div>
      </div>

      <div id="skill-chips" class="messenger-chips" aria-label="Coaching skills">
        <button type="button" class="chip" onclick="selectSkill('weekly_checkin', this)">Check-In</button>
        <button type="button" class="chip" onclick="selectSkill('plan_architect', this)">Build Plan</button>
        <button type="button" class="chip" onclick="selectSkill('workout_pusher', this)">Push Week</button>
        <button type="button" class="chip chip-more" popovertarget="more-skills-popover">+ Skills</button>
      </div>

      <div id="more-skills-popover" class="skills-popover" popover="auto" aria-label="More coaching skills">
        <div style="font-size:0.74rem; font-weight:700; color:var(--muted); text-transform:uppercase; letter-spacing:0.04em; margin-bottom:0.45rem;">More Skills</div>
        <div class="skills-pop-list">
          <button type="button" class="chip" onclick="selectSkill('intake_form', this)">Intake Form</button>
          <button type="button" class="chip" onclick="selectSkill('baseline_audit', this)">Baseline Audit</button>
          <button type="button" class="chip" onclick="selectSkill('trail_ultra', this)">Trail &amp; Ultra</button>
          <button type="button" class="chip" onclick="selectSkill('adaptive_reschedule', this)">Reschedule Week</button>
        </div>
      </div>

      <form class="chat-form" onsubmit="askCoach(event)">
        <input
          id="prompt"
          type="text"
          placeholder="Message Orren..."
          autocomplete="off"
          required
        />
        <button type="submit" id="ask-btn">Send</button>
      </form>
    </section>

    <section id="runner-profile" class="profile-card" aria-label="Runner Profile">
      <div class="profile-head">
        <h2>In Focus &amp; At a Glance</h2>
        <span id="profile-meta" style="font-size:0.78rem; color:var(--muted);"></span>
      </div>
      <div id="focus-grid" class="focus-grid"></div>
      <details>
        <summary style="font-size:0.84rem; color:var(--muted);">At a Glance &amp; Best Efforts</summary>
        <div id="profile-grid" class="profile-grid" style="margin-top:0.65rem;"></div>
        <div id="profile-efforts" class="efforts-row"></div>
        <div id="death-clock" class="death-clock-wrap" aria-label="Death Clock"></div>
      </details>
    </section>

    <section class="library" aria-label="Plan and Races, Workouts, and Calculators and Guides">
      <details class="lib-card" id="cycles-card" name="orren-tools">
        <summary>Plan &amp; Races (A/B/C)</summary>
        <div class="lib-body">
          <div style="display:flex;justify-content:flex-end;margin-bottom:0.55rem;">
            <a href="/planner" style="display:inline-flex;align-items:center;gap:0.35rem;text-decoration:none;font-size:0.8rem;font-weight:700;color:var(--primary);background:#eff6ff;border:1px solid #bfdbfe;border-radius:8px;padding:0.32rem 0.7rem;">Open Orren Training HQ &#8599;</a>
          </div>
          <div id="cycle-empty-setup" class="race-setup-card" style="display:none;">
            <h4>Set Up Your Race Schedule</h4>
            <p>Add your upcoming A (goal), B (tune-up), or C (fun) races. Start typing a race name to auto-fill distance, website, and date.</p>
            <div class="race-form-grid">
              <div class="race-field">
                <label for="setup-cycle-prio">Priority</label>
                <select id="setup-cycle-prio">
                  <option value="A">A Race (Full Build)</option>
                  <option value="B">B Race (Tune-Up)</option>
                  <option value="C">C Race (Fun / Standalone)</option>
                </select>
              </div>
              <div class="race-field" style="grid-column: span 2; min-width: 220px;">
                <label for="setup-cycle-name">Race Name</label>
                <input id="setup-cycle-name" type="text" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="setup-race-suggestions" placeholder="Start typing a race (e.g. Chicago Marathon, 5K...)" autocomplete="off" oninput="lookupRaces(this.value, 'setup')" />
                <div id="setup-race-suggestions" class="race-suggestions" role="listbox" aria-label="Race suggestions"></div>
              </div>
              <div class="race-field">
                <label for="setup-cycle-distance">Distance</label>
                <input id="setup-cycle-distance" type="text" list="race-distance-presets" placeholder="e.g. Half Marathon, 50K" />
              </div>
              <div class="race-field" style="grid-column: span 2; min-width: 220px;">
                <label for="setup-cycle-url">Race Website</label>
                <input id="setup-cycle-url" type="url" placeholder="https://..." />
              </div>
              <div class="race-field">
                <label for="setup-cycle-date">Race Date</label>
                <input id="setup-cycle-date" type="date" />
              </div>
              <div class="race-field">
                <button type="button" onclick="addCycle('setup')">Save Race</button>
              </div>
            </div>
          </div>
          <div id="cycle-active-view">
            <div id="cycle-pills" class="cycle-pills"></div>
            <div class="cycle-bar">
              <select id="cycle-select" onchange="renderSelectedCycle()"></select>
              <span id="cycle-prio" class="prio-badge prio-A">A Race</span>
              <span id="cycle-race-meta" style="font-size:0.8rem; color:var(--muted);"></span>
              <button type="button" class="secondary" id="cycle-delete-btn" onclick="deleteSelectedCycle()" style="margin-left:auto; padding:0.25rem 0.6rem; font-size:0.74rem;">Remove</button>
            </div>
            <div id="cycle-progress-wrap" class="cycle-progress-wrap">
              <span id="cycle-progress-lbl">Countdown</span>
              <progress id="cycle-countdown-bar" class="cycle-progress" max="112" value="0"></progress>
              <span id="cycle-progress-days" class="mono"></span>
            </div>
            <ul id="block-list" class="block-list"></ul>
            <details style="margin-top:0.8rem;">
              <summary style="font-size:0.83rem; color:var(--primary);">+ Add Training Cycle / Race</summary>
              <div class="race-form-grid" style="margin-top:0.5rem;">
                <div class="race-field">
                  <label for="new-cycle-prio">Priority</label>
                  <select id="new-cycle-prio">
                    <option value="A">A Race (Full Build)</option>
                    <option value="B">B Race (Tune-Up)</option>
                    <option value="C">C Race (Fun / Standalone)</option>
                  </select>
                </div>
                <div class="race-field" style="grid-column: span 2; min-width: 200px;">
                  <label for="new-cycle-name">Race Name</label>
                  <input id="new-cycle-name" type="text" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="new-race-suggestions" placeholder="Start typing a race..." autocomplete="off" oninput="lookupRaces(this.value, 'new')" />
                  <div id="new-race-suggestions" class="race-suggestions" role="listbox" aria-label="Race suggestions"></div>
                </div>
                <div class="race-field">
                  <label for="new-cycle-distance">Distance</label>
                  <input id="new-cycle-distance" type="text" list="race-distance-presets" placeholder="e.g. Marathon, 10K" />
                </div>
                <div class="race-field" style="grid-column: span 2; min-width: 200px;">
                  <label for="new-cycle-url">Race Website</label>
                  <input id="new-cycle-url" type="url" placeholder="https://..." />
                </div>
                <div class="race-field">
                  <label for="new-cycle-date">Race Date</label>
                  <input id="new-cycle-date" type="date" />
                </div>
                <div class="race-field">
                  <button type="button" onclick="addCycle('new')">Add Race</button>
                </div>
              </div>
            </details>
          </div>
          <datalist id="race-distance-presets">
            <option value="Mile"></option>
            <option value="5K"></option>
            <option value="10K"></option>
            <option value="Half Marathon"></option>
            <option value="Marathon"></option>
            <option value="50K"></option>
            <option value="50 Mile"></option>
            <option value="100K"></option>
            <option value="100 Mile"></option>
          </datalist>
        </div>
      </details>

      <details class="lib-card" id="workout-library-card" name="orren-tools">
        <summary>Workouts</summary>
        <div class="lib-body">
          <div class="wl-chip-row" role="group" aria-label="Filter workouts by type">
            <button type="button" class="wl-chip active" data-wl-type="all" onclick="setWlTypeChip('all', this)">All</button>
            <button type="button" class="wl-chip" data-wl-source="personal" onclick="toggleWlPersonalChip(this)">My Workouts</button>
            <button type="button" class="wl-chip" data-wl-type="threshold" onclick="setWlTypeChip('threshold', this)">Threshold</button>
            <button type="button" class="wl-chip" data-wl-type="speed" onclick="setWlTypeChip('speed', this)">Speed</button>
            <button type="button" class="wl-chip" data-wl-type="recovery" onclick="setWlTypeChip('recovery', this)">Easy</button>
            <button type="button" class="wl-chip" data-wl-type="heart_rate" onclick="setWlTypeChip('heart_rate', this)">Zone 2</button>
            <button type="button" class="wl-chip" data-wl-type="progression" onclick="setWlTypeChip('progression', this)">Steady</button>
          </div>
          <div class="wl-controls">
            <select id="wl-filter-source" aria-label="Filter by source" onchange="renderWorkoutLibrary()" hidden>
              <option value="all">All Sources</option>
              <option value="standard">Standard Templates</option>
              <option value="personal">My Workouts</option>
            </select>
            <select id="wl-filter-type" aria-label="Filter by workout type" onchange="renderWorkoutLibrary()" hidden>
              <option value="all">All Types</option>
              <option value="threshold">Threshold</option>
              <option value="speed">Speed / Intervals</option>
              <option value="recovery">Easy / Recovery</option>
              <option value="heart_rate">Heart Rate (Zone 2)</option>
              <option value="progression">Progression / Steady</option>
            </select>
            <select id="wl-filter-duration" aria-label="Filter by duration" onchange="renderWorkoutLibrary()">
              <option value="all">All Durations</option>
              <option value="short">35 min or less</option>
              <option value="medium">36–50 min</option>
              <option value="long">51+ min</option>
            </select>
            <select id="wl-sort" aria-label="Sort workouts" onchange="renderWorkoutLibrary()">
              <option value="duration_asc">Sort: Duration (Short &rarr; Long)</option>
              <option value="duration_desc">Sort: Duration (Long &rarr; Short)</option>
              <option value="type">Sort: Type</option>
              <option value="title">Sort: Title (A–Z)</option>
              <option value="personal_first">Sort: My Workouts First</option>
            </select>
          </div>
          <p id="wl-scale-hint" class="wl-scale-hint">Pre-loaded with 15 standard templates (3 per type: 30 / 45 / 60 min). Quick-edit any template to save your own copy.</p>
          <div id="wl-list" class="wl-grid"></div>
        </div>
      </details>

      <details class="lib-card" id="running-help-card" name="orren-tools">
        <summary>Calculators &amp; Guides</summary>
        <div class="lib-body">
          <div class="help-subcard">
            <h4 style="margin:0 0 0.25rem; font-size:0.9rem;">Race &amp; Training Pace Calculator (VDOT-Style)</h4>
            <p style="margin:0 0 0.5rem; font-size:0.82rem;">Enter a recent race result for equivalent race times and training paces.</p>
            <div class="calc-row">
              <select id="vdot-dist" aria-label="Race distance" onchange="calcVdot()">
                <option value="1609.344">Mile</option>
                <option value="5000" selected>5K</option>
                <option value="10000">10K</option>
                <option value="21097.5">Half Marathon</option>
                <option value="42195">Marathon</option>
              </select>
              <input id="vdot-time" type="text" inputmode="numeric" value="18:30" placeholder="HH:MM:SS or MM:SS" style="width:130px;" class="mono" oninput="calcVdot()" />
              <button type="button" onclick="calcVdot()">Calculate</button>
            </div>
            <output id="vdot-out" for="vdot-dist vdot-time" class="vdot-results" style="display:block;"></output>
          </div>

          <div class="help-subcard">
            <h4 style="margin:0 0 0.25rem; font-size:0.9rem;">Daily Nutrition &amp; Race Fueling (Per-Hour)</h4>
            <p style="margin:0 0 0.45rem; font-size:0.82rem;">Carbs before quality sessions, ~1.6–2.0 g/kg/day protein, gut-train long runs.</p>
            <div class="calc-row">
              <input id="calc-wt" type="number" inputmode="decimal" value="160" min="80" max="300" style="width:90px;" aria-label="Body weight" oninput="calcFuel()" />
              <select id="calc-unit" aria-label="Weight unit" onchange="calcFuel()">
                <option value="lb" selected>lb</option>
                <option value="kg">kg</option>
              </select>
              <select id="calc-int" aria-label="Session intensity" onchange="calcFuel()">
                <option value="easy">Easy / Trail (&lt;90 min)</option>
                <option value="long" selected>Long Run / Marathon Pace</option>
                <option value="race">Hard Race / Ultra (&gt;2.5 hr)</option>
              </select>
            </div>
            <output id="calc-out" for="calc-wt calc-unit calc-int" class="calc-out mono" style="display:block;"></output>
          </div>

          <details class="guide-bundle">
            <summary style="font-size:0.86rem; color:var(--primary);">Training, Strength &amp; Supplement Guides</summary>
            <div class="guide-item">
              <h4>Training Structure by Distance</h4>
              <ul>
                <li><strong>80/20 Aerobic Foundation:</strong> Most miles easy &amp; conversational (Zone 1–2).</li>
                <li><strong>Sub-Threshold (Norwegian Style):</strong> 1–2 controlled sessions/week (3–5 &times; 6–10 min) just below threshold.</li>
                <li><strong>5K / 10K:</strong> Short VO2 max reps (3–4 min) and light strides/hill sprints.</li>
                <li><strong>Half &amp; Marathon:</strong> Race-pace blocks inside long runs + 12–14 day taper.</li>
                <li><strong>Trail &amp; Ultra:</strong> Effort/HR pacing, weekly vert, occasional back-to-back long runs.</li>
              </ul>
            </div>
            <div class="guide-item">
              <h4>Strength &amp; Conditioning (2 &times; 20–30 min/wk)</h4>
              <ul>
                <li><strong>Heavy Durability (3&times;5–6):</strong> Trap-bar deadlift, Bulgarian split squat, calf/soleus raises.</li>
                <li><strong>Elasticity &amp; Pop:</strong> 4–6 &times; 15s hill sprints or flat strides twice weekly.</li>
              </ul>
            </div>
            <div class="guide-item">
              <h4>Evidence-Based Supplements</h4>
              <ul>
                <li><strong>Caffeine (3–6 mg/kg, 45–60 min pre-race):</strong> Lowers RPE and boosts endurance.</li>
                <li><strong>Sodium (500–1,000 mg/hr in heat):</strong> Supports fluid retention on long/hot runs.</li>
                <li><strong>Nitrates / Beetroot (300–500 mg, 2–3 hr pre-race):</strong> Modest O2-cost gain for 5K–HM.</li>
                <li><strong>Creatine (3–5 g/day):</strong> Strength &amp; repeat-sprint power (minor water weight).</li>
                <li><strong>Iron &amp; Vitamin D:</strong> Supplement only if labs show deficiency.</li>
              </ul>
            </div>
          </details>
        </div>
      </details>
    </section>
  </main>

  <dialog id="workout-editor-dialog" class="wl-editor" closedby="any" aria-labelledby="wl-editor-title">
    <div class="drawer-head" style="margin-bottom:0.85rem; padding-bottom:0.6rem;">
      <h2 id="wl-editor-title" style="font-size:1.05rem;">Quick Edit Workout</h2>
      <button type="button" class="secondary" onclick="closeWorkoutEditor()">Close</button>
    </div>
    <p style="font-size:0.79rem; color:var(--muted); margin:0 0 0.7rem;">Saving creates a new workout tagged <strong>My Workout</strong> — the original template stays intact.</p>
    <div class="field">
      <label for="wl-ed-title">Workout Title</label>
      <input id="wl-ed-title" type="text" placeholder="e.g. Tuesday Cruise Threshold" />
    </div>
    <div class="race-form-grid" style="margin-bottom:0.7rem;">
      <div class="race-field">
        <label for="wl-ed-type">Type</label>
        <select id="wl-ed-type">
          <option value="threshold">Threshold</option>
          <option value="speed">Speed / Intervals</option>
          <option value="recovery">Easy / Recovery</option>
          <option value="heart_rate">Heart Rate (Zone 2)</option>
          <option value="progression">Progression / Steady</option>
        </select>
      </div>
      <div class="race-field">
        <label for="wl-ed-zone">Target HR Zone</label>
        <select id="wl-ed-zone">
          <option value="">No Target</option>
          <option value="1">Zone 1 (Recovery)</option>
          <option value="2">Zone 2 (Aerobic)</option>
          <option value="3">Zone 3 (Tempo/Steady)</option>
          <option value="4">Zone 4 (Threshold)</option>
          <option value="5">Zone 5 (VO2 / Speed)</option>
        </select>
      </div>
      <div class="race-field">
        <label for="wl-ed-mode">Main Set</label>
        <select id="wl-ed-mode" onchange="syncEditorModeUI()">
          <option value="repeat">Repeated Intervals</option>
          <option value="steady">Steady Continuous</option>
        </select>
      </div>
    </div>
    <div class="race-form-grid" style="margin-bottom:0.7rem;">
      <div class="race-field">
        <label for="wl-ed-warmup">Warm-up (min)</label>
        <div class="wl-stepper">
          <button type="button" class="secondary" onclick="bumpEditorField('wl-ed-warmup', -5, 0, 60)">&minus;</button>
          <input id="wl-ed-warmup" type="number" min="0" max="60" value="10" style="width:68px;" oninput="updateEditorTotal()" />
          <button type="button" class="secondary" onclick="bumpEditorField('wl-ed-warmup', 5, 0, 60)">+</button>
        </div>
      </div>
      <div class="race-field">
        <label for="wl-ed-cooldown">Cool-down (min)</label>
        <div class="wl-stepper">
          <button type="button" class="secondary" onclick="bumpEditorField('wl-ed-cooldown', -5, 0, 60)">&minus;</button>
          <input id="wl-ed-cooldown" type="number" min="0" max="60" value="10" style="width:68px;" oninput="updateEditorTotal()" />
          <button type="button" class="secondary" onclick="bumpEditorField('wl-ed-cooldown', 5, 0, 60)">+</button>
        </div>
      </div>
    </div>
    <div id="wl-ed-repeat-row" class="race-form-grid" style="margin-bottom:0.7rem;">
      <div class="race-field">
        <label for="wl-ed-reps">Reps</label>
        <div class="wl-stepper">
          <button type="button" class="secondary" onclick="bumpEditorField('wl-ed-reps', -1, 1, 50)">&minus;</button>
          <input id="wl-ed-reps" type="number" min="1" max="50" value="4" style="width:68px;" oninput="updateEditorTotal()" />
          <button type="button" class="secondary" onclick="bumpEditorField('wl-ed-reps', 1, 1, 50)">+</button>
        </div>
      </div>
      <div class="race-field">
        <label for="wl-ed-rep-min">Rep (min)</label>
        <input id="wl-ed-rep-min" type="number" min="0.5" max="60" step="0.5" value="4" oninput="updateEditorTotal()" />
      </div>
      <div class="race-field">
        <label for="wl-ed-rec-min">Recovery (min)</label>
        <input id="wl-ed-rec-min" type="number" min="0" max="20" step="0.5" value="1" oninput="updateEditorTotal()" />
      </div>
    </div>
    <div id="wl-ed-steady-row" class="field" style="display:none; margin-bottom:0.7rem;">
      <label for="wl-ed-steady-min">Main Set Duration (min)</label>
      <input id="wl-ed-steady-min" type="number" min="1" max="240" value="30" oninput="updateEditorTotal()" />
    </div>
    <div class="field">
      <label for="wl-ed-notes">Notes / Garmin Description</label>
      <textarea id="wl-ed-notes" rows="2" placeholder="Pacing cues, terrain, fueling, or reminders..."></textarea>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; gap:0.6rem; flex-wrap:wrap; margin-top:0.75rem;">
      <output id="wl-ed-total" class="mono" style="font-size:0.86rem; font-weight:700; color:var(--ok-text);">Total: 0 min</output>
      <div style="display:flex; gap:0.45rem;">
        <button type="button" class="secondary" onclick="closeWorkoutEditor()">Cancel</button>
        <button type="button" onclick="saveWorkoutFromEditor()">Save as New Workout</button>
      </div>
    </div>
    <div id="wl-ed-status" class="msg"></div>
  </dialog>

  <dialog id="drawer" class="drawer" closedby="any" aria-labelledby="drawer-title">
    <div class="drawer-head">
      <h2 id="drawer-title">Account &amp; Setup</h2>
      <button type="button" class="secondary" onclick="toggleDrawer(false)">Close</button>
    </div>

    <div id="auth0-account-section" class="section" style="display:none;"></div>

    <div class="section">
      <h3>1. Garmin Connection</h3>
      <div class="field">
        <label for="api-key">Personal API Key (Recommended)</label>
        <span class="help">Read-only and revocable anytime—no Garmin password needed. Generate one at <a href="https://connect.garmin.com/app/settings/personalApiToken" target="_blank" rel="noopener noreferrer" style="color:var(--primary); font-weight:600; text-decoration:underline;">connect.garmin.com/app/settings/personalApiToken</a>.</span>
        <input id="api-key" type="password" placeholder="GCDC_..." />
      </div>
      <div class="field">
        <label for="api-exp">Key Expiration Date (Optional)</label>
        <span class="help">Used to remind you before your key expires.</span>
        <input id="api-exp" type="date" />
      </div>
      <button onclick="saveApiKey()">Save API Key</button>
      <div id="api-key-status" class="msg"></div>
      <details style="margin-top:0.85rem;">
        <summary style="font-size:0.83rem; color:var(--muted);">Optional: Garmin Web/SSO Login (Workouts &amp; Calendar)</summary>
        <p class="help" style="margin:0.5rem 0 0.85rem;">
          Only needed if you want to schedule structured workouts or read Training Readiness/Calendar.
          Your password is used once to obtain a session token and is never stored.
        </p>
        <div class="field">
          <label for="email">Garmin Account Email</label>
          <span class="help">The email address you use to sign in to connect.garmin.com.</span>
          <input id="email" type="email" placeholder="you@example.com" />
        </div>
        <div class="field">
          <label for="password">Garmin Account Password</label>
          <span class="help">Used only for this sign-in handshake.</span>
          <input id="password" type="password" placeholder="••••••••" />
        </div>
        <button onclick="login()">Sign In to Garmin</button>
        <div id="mfa-box" class="field" style="display:none; margin-top:0.85rem;">
          <label for="mfa">Two-Factor (MFA) Code</label>
          <span class="help">Enter the 6-digit code sent by Garmin.</span>
          <div class="mcp-row">
            <input id="mfa" type="text" inputmode="numeric" placeholder="123456" />
            <button onclick="submitMfa()">Verify</button>
          </div>
        </div>
        <div id="auth-status" class="msg"></div>
      </details>
    </div>

    <div class="section">
      <h3>2. Connect to Gemini (MCP URL &mdash; Unlimited)</h3>
      <span class="help" style="display:block; margin-bottom:0.5rem;">
        Paste this URL into <strong>Gemini &gt; Menu &gt; More &gt; Customize &gt; Connectors &gt; (+) or Add</strong>.
        Uses your own Google account with <strong>zero message limits</strong>. Requires an <strong>https://</strong> URL.
      </span>
      <div class="mcp-row">
        <code id="mcp-url"></code>
        <button class="secondary" onclick="copyMcpUrl()">Copy</button>
      </div>
      <details style="margin-top:0.85rem;">
        <summary style="font-size:0.83rem; color:var(--muted);">Optional: Bring Your Own Gemini API Key (Unlimited Web Chat)</summary>
        <div class="field" style="margin-top:0.5rem; margin-bottom:0.5rem;">
          <label for="byok-gemini">Personal Gemini API Key</label>
          <span class="help">Get a free key at <strong>aistudio.google.com/apikey</strong> to bypass any shared daily chat cap. Stored encrypted at rest.</span>
          <input id="byok-gemini" type="password" placeholder="AIza... or AQ...." />
        </div>
        <div class="mcp-row">
          <button type="button" onclick="saveByokKey()">Save Gemini Key</button>
          <button type="button" class="secondary" onclick="clearByokKey()">Clear</button>
        </div>
        <div id="byok-status" class="msg"></div>
      </details>
    </div>

    <div class="section">
      <h3>3. Athlete Coaching Profile (Optional)</h3>
      <div class="field">
        <label for="athlete-profile">Goals, HR Zones &amp; Weekly Schedule Anchors</label>
        <span class="help">Paste your race goals, LTHR/zones, PRs, and weekly run clubs so every coaching skill remembers your context.</span>
        <textarea id="athlete-profile" rows="4" placeholder="A Goal: Half Marathon...&#10;LTHR: 168 bpm...&#10;Tue 6PM Run Club, Sun AM Long Run..."></textarea>
      </div>
      <button onclick="saveProfile()">Save Coaching Profile</button>
      <div id="profile-status" class="msg"></div>
    </div>

    <div class="section">
      <h3>4. Coach Tone Dial (0 &ndash; 11)</h3>
      <span class="help" style="display:block; margin-bottom:0.5rem;">Choose your coach's voice scale and dial from 0 (Naughty) to 11 (Nice).</span>
      <div class="field" style="display:flex; gap:0.5rem; align-items:center;">
        <button type="button" id="tone-mode-apps" class="secondary" style="flex:1; font-size:0.82rem; padding:0.45rem;" onclick="setToneMode('apps')">Garmin &harr; Strava</button>
        <button type="button" id="tone-mode-legends" class="secondary" style="flex:1; font-size:0.82rem; padding:0.45rem;" onclick="setToneMode('legends')">Goggins &harr; Andy Glaze</button>
      </div>
      <div class="field" style="margin-bottom:0;">
        <div style="display:flex; justify-content:space-between; font-size:0.78rem; font-weight:600; color:var(--muted); margin-bottom:0.25rem;">
          <span id="tone-left-lbl">0: Naughty (Garmin)</span>
          <span id="tone-val-lbl" class="mono" style="color:var(--primary);">5 / 11</span>
          <span id="tone-right-lbl">11: Nice (Strava)</span>
        </div>
        <input id="tone-slider" type="range" min="0" max="11" step="1" value="5" style="padding:0;" oninput="saveTonePrefs()" />
      </div>
    </div>

    <div class="section">
      <h3>5. Runner Card Display (In Focus &amp; At a Glance)</h3>
      <span class="help" style="display:block;">Choose which metrics appear on your landing page card.</span>
      <div class="toggle-list">
        <label><input type="checkbox" id="vis-weekly" checked onchange="saveCardPrefs()" /> Weekly Avg (In Focus)</label>
        <label><input type="checkbox" id="vis-vo2" checked onchange="saveCardPrefs()" /> Peak VO2 Max (In Focus)</label>
        <label><input type="checkbox" id="vis-ef" checked onchange="saveCardPrefs()" /> Aerobic Eff. (In Focus)</label>
        <label><input type="checkbox" id="vis-longest" checked onchange="saveCardPrefs()" /> Longest Run</label>
        <label><input type="checkbox" id="vis-climb" checked onchange="saveCardPrefs()" /> Total Climb</label>
        <label><input type="checkbox" id="vis-efforts" checked onchange="saveCardPrefs()" /> Best Efforts</label>
        <label><input type="checkbox" id="vis-deathclock" onchange="saveCardPrefs()" /> Death Clock (Easter Egg)</label>
      </div>
      <div class="field" style="margin-top:0.65rem; margin-bottom:0;">
        <label for="vis-age">Your Age (for Death Clock)</label>
        <input id="vis-age" type="number" min="15" max="100" value="35" style="width:110px;" oninput="saveCardPrefs()" />
      </div>
    </div>

    <div class="section" id="owner-telemetry-section" style="display:none;">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem;">
        <h3 style="margin:0;">6. Owner Telemetry (7-Day, Zero PII)</h3>
        <button type="button" class="secondary" style="padding:0.25rem 0.6rem; font-size:0.74rem;" onclick="loadOwnerTelemetry()">Refresh</button>
      </div>
      <span class="help" style="display:block; margin-top:0.25rem;">Aggregated counts only — no emails, user IDs, or raw prompts.</span>
      <div id="owner-telemetry-body" class="help" style="margin-top:0.5rem;">Click Refresh to load signals.</div>
    </div>
  </dialog>

  <script>
    let activeSkillId = null;
    const skillSamplePrompts = {
      intake_form: 'Start my runner intake interview so you can build my athlete profile for road, trail, or ultra coaching.',
      baseline_audit: 'Run a 4-year baseline audit of my Garmin history, HR zones, VO2 max, and recent 4-week volume.',
      plan_architect: 'Design a periodized training block for my A/B/C race goals around my weekly schedule anchors.',
      weekly_checkin: 'Review my Garmin activities and recovery since last week and evaluate how execution went.',
      workout_pusher: 'Build next week\\'s structured Garmin workouts with HR zones and preview them before pushing.',
      trail_ultra: 'Build a trail/ultra training block focused on HR effort, weekly vertical gain, and back-to-back long runs.',
      adaptive_reschedule: 'My week got disrupted—help me rebalance my remaining runs without losing momentum or overdoing it.'
    };

    function escapeHtml(str) {
      return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function renderSafeMarkdown(text) {
      const lines = escapeHtml(text).split(/\\r?\\n/);
      let html = '';
      let inList = false;
      for (const rawLine of lines) {
        const line = rawLine.trim();
        const fmt = line
          .replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>')
          .replace(/`([^`]+)`/g, '<code>$1</code>');
        if (/^[-*]\\s+/.test(line)) {
          if (!inList) { html += '<ul>'; inList = true; }
          html += '<li>' + fmt.replace(/^[-*]\\s+/, '') + '</li>';
        } else {
          if (inList) { html += '</ul>'; inList = false; }
          if (line.length > 0) html += '<p>' + fmt + '</p>';
        }
      }
      if (inList) html += '</ul>';
      return html || '<p></p>';
    }

    function updateQuotaBadge(limit, used, hasByok) {
      const el = document.getElementById('quota-badge');
      if (!el) return;
      el.className = 'quota-pill';
      if (hasByok) {
        el.classList.add('unlimited');
        el.textContent = 'Unlimited (BYOK)';
        return;
      }
      if (!limit || limit <= 0) {
        el.classList.add('unlimited');
        el.textContent = 'Unlimited';
        return;
      }
      const remaining = Math.max(0, limit - (used || 0));
      el.textContent = `${remaining}/${limit} left today`;
      if (remaining === 0) el.classList.add('empty');
      else if (remaining <= 3) el.classList.add('low');
    }

    function selectSkill(skillId, btn) {
      const pop = document.getElementById('more-skills-popover');
      if (pop && typeof pop.hidePopover === 'function' && pop.matches(':popover-open')) {
        pop.hidePopover();
      }
      if (activeSkillId === skillId) {
        activeSkillId = null;
        btn.classList.remove('active');
        return;
      }
      activeSkillId = skillId;
      document.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
      btn.classList.add('active');
      const input = document.getElementById('prompt');
      if (!input.value.trim()) input.value = skillSamplePrompts[skillId] || '';
      input.focus();
    }

    function openSetupFromPopover() {
      const pop = document.getElementById('status-popover');
      if (pop && typeof pop.hidePopover === 'function' && pop.matches(':popover-open')) pop.hidePopover();
      toggleDrawer(true);
    }

    function openToneSettings() {
      toggleDrawer(true);
      const slider = document.getElementById('tone-slider');
      if (slider) slider.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    function toggleDebriefDetails() {
      const details = document.getElementById('debrief-details');
      const btn = document.getElementById('debrief-expand-btn');
      if (!details || !btn) return;
      const isHidden = details.hasAttribute('hidden');
      if (isHidden) {
        details.removeAttribute('hidden');
        btn.setAttribute('aria-expanded', 'true');
        btn.textContent = 'Hide';
      } else {
        details.setAttribute('hidden', '');
        btn.setAttribute('aria-expanded', 'false');
        btn.textContent = 'Details';
      }
    }

    function runWithViewTransition(fn) {
      if (typeof document.startViewTransition === 'function' && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        document.startViewTransition(fn);
      } else {
        fn();
      }
    }

    function setWlTypeChip(typeVal, btn) {
      document.querySelectorAll('.wl-chip[data-wl-type]').forEach(c => c.classList.remove('active'));
      if (btn) btn.classList.add('active');
      const typeSel = document.getElementById('wl-filter-type');
      if (typeSel) typeSel.value = typeVal;
      runWithViewTransition(renderWorkoutLibrary);
    }

    function toggleWlPersonalChip(btn) {
      const srcSel = document.getElementById('wl-filter-source');
      if (!srcSel || !btn) return;
      const active = srcSel.value === 'personal';
      srcSel.value = active ? 'all' : 'personal';
      btn.classList.toggle('active', !active);
      runWithViewTransition(renderWorkoutLibrary);
    }

    async function saveProfile() {
      const el = document.getElementById('profile-status');
      const res = await fetch('/api/profile', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ athlete_profile: document.getElementById('athlete-profile').value })
      });
      const data = await res.json();
      el.className = data.error ? 'msg err' : 'msg';
      el.textContent = data.error || 'Coaching profile saved!';
    }

    document.getElementById('mcp-url').textContent = window.location.origin + '/mcp';

    function fetchWithTimeout(url, options = {}, timeoutMs = 15000) {
      const signal = typeof AbortSignal !== 'undefined' && typeof AbortSignal.timeout === 'function'
        ? (options.signal ? AbortSignal.any([options.signal, AbortSignal.timeout(timeoutMs)]) : AbortSignal.timeout(timeoutMs))
        : options.signal;
      return fetch(url, { ...options, signal });
    }

    function toggleDrawer(open) {
      const drawer = document.getElementById('drawer');
      if (!drawer) return;
      if (open) {
        if (!drawer.open) drawer.showModal();
      } else {
        if (drawer.open) drawer.close();
      }
    }

    // Progressive-enhancement fallback for click-outside dismiss on browsers without <dialog closedby="any">
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      const outside = (e, dialog) => {
        const r = dialog.getBoundingClientRect();
        return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
      };
      for (const dialog of document.querySelectorAll('dialog[closedby="any"]')) {
        let pressedOutside = false;
        dialog.addEventListener('pointerdown', (e) => { pressedOutside = outside(e, dialog); });
        dialog.addEventListener('pointerup', (e) => { if (pressedOutside && outside(e, dialog)) dialog.close(); });
      }
    }

    function copyMcpUrl() {
      navigator.clipboard.writeText(document.getElementById('mcp-url').textContent);
    }

    async function refreshHealth() {
      const res = await fetch('/api/health');
      const d = await res.json();
      const pill = document.getElementById('status-pill');
      const gCheck = document.getElementById('garmin-api-check');
      const gemCheck = document.getElementById('gemini-api-check');

      const garminOk = !!d.garmin_api_ok;
      const geminiOk = !!d.gemini_api_ok;

      gCheck.classList.toggle('ok', garminOk);
      gCheck.innerHTML = `<span class="status-dot"></span>Garmin ${garminOk ? '✓' : '✕'}`;

      gemCheck.classList.toggle('ok', geminiOk);
      gemCheck.innerHTML = `<span class="status-dot"></span>Gemini ${geminiOk ? '✓' : '✕'}`;

      updateQuotaBadge(d.daily_chat_limit, d.daily_chat_used, d.has_byok_gemini_key);

      const auth0Ctrl = document.getElementById('auth0-controls');
      const auth0Sec = document.getElementById('auth0-account-section');
      const authGate = document.getElementById('auth-gate-card');
      const authGateActions = document.getElementById('auth-gate-actions');
      const setupBtn = document.getElementById('setup-btn');
      const messengerEl = document.querySelector('.messenger');
      const profileEl = document.getElementById('runner-profile');
      const libraryEl = document.querySelector('.library');
      const googleConn = d.auth0_google_connection || '';
      const googleHref = googleConn ? '/login?connection=' + encodeURIComponent(googleConn) : '/login';
      const googleIconSvg = '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/></svg>';

      const gated = !!d.auth0_web_login_enabled && !d.auth0_authenticated;
      if (authGate) authGate.classList.toggle('visible', gated);
      if (messengerEl) messengerEl.style.display = gated ? 'none' : '';
      if (profileEl) profileEl.style.display = gated ? 'none' : '';
      if (libraryEl) libraryEl.style.display = gated ? 'none' : '';
      if (gCheck) gCheck.style.display = gated ? 'none' : '';
      if (gemCheck) gemCheck.style.display = gated ? 'none' : '';
      if (pill) pill.style.display = gated ? 'none' : '';
      if (setupBtn) setupBtn.style.display = gated ? 'none' : '';

      const obCard = document.getElementById('onboarding-card');
      const obList = document.getElementById('onboarding-steps');
      const debriefCard = document.getElementById('debrief-card');
      const ownerSec = document.getElementById('owner-telemetry-section');

      if (gated) {
        if (obCard) obCard.classList.remove('visible');
        if (debriefCard) debriefCard.classList.remove('visible');
        if (ownerSec) ownerSec.style.display = 'none';
        if (authGateActions) {
          if (googleConn) {
            authGateActions.innerHTML = `<a href="${googleHref}" class="google-btn">${googleIconSvg}<span>Continue with Google</span></a><div class="auth-gate-links"><a href="/login">Sign in with email</a><span>&middot;</span><a href="/login?screen_hint=signup">Create account</a></div>`;
          } else {
            authGateActions.innerHTML = `<a href="/login" class="google-btn"><span>Sign In</span></a><div class="auth-gate-links"><a href="/login?screen_hint=signup">Create account</a></div>`;
          }
        }
        if (auth0Ctrl) {
          auth0Ctrl.style.display = 'inline-flex';
          auth0Ctrl.innerHTML = googleConn
            ? `<button type="button" style="padding:0.32rem 0.78rem; font-size:0.78rem;" onclick="window.location.href='${googleHref}'">Continue with Google</button>`
            : `<button type="button" style="padding:0.32rem 0.78rem; font-size:0.78rem;" onclick="window.location.href='/login'">Sign In</button>`;
        }
        if (auth0Sec) {
          auth0Sec.style.display = 'block';
          auth0Sec.innerHTML = googleConn
            ? `<h3>Account Sign In</h3><span class="help" style="display:block; margin-bottom:0.6rem;">Sign in with Google or Auth0 to sync your Garmin key and coaching profile securely across devices.</span><a href="${googleHref}" class="google-btn" style="margin-bottom:0.55rem;">${googleIconSvg}<span>Continue with Google</span></a><div style="display:flex; gap:0.5rem;"><button type="button" class="secondary" onclick="window.location.href='/login'">Email Sign In</button><button type="button" class="secondary" onclick="window.location.href='/login?screen_hint=signup'">Create Account</button></div>`
            : `<h3>Account Sign In</h3><span class="help" style="display:block; margin-bottom:0.6rem;">Sign in with Auth0 to sync your Garmin key and coaching profile securely across devices.</span><div style="display:flex; gap:0.5rem;"><button type="button" onclick="window.location.href='/login'">Sign In</button><button type="button" class="secondary" onclick="window.location.href='/login?screen_hint=signup'">Create Account</button></div>`;
        }
        return;
      }

      const auth0PopAccount = document.getElementById('status-pop-account');
      const auth0PopProfile = document.getElementById('status-pop-profile');
      const auth0PopLogout = document.getElementById('status-pop-logout');
      if (d.auth0_web_login_enabled && d.auth0_authenticated && d.auth0_user) {
        const u = d.auth0_user;
        const label = u.name || u.email || u.nickname || 'Account';
        if (auth0Ctrl) {
          auth0Ctrl.style.display = 'none';
          auth0Ctrl.replaceChildren();
        }
        if (auth0PopAccount) {
          auth0PopAccount.textContent = u.email ? `${label} · ${u.email}` : label;
        }
        if (auth0PopProfile) auth0PopProfile.style.display = 'block';
        if (auth0PopLogout) auth0PopLogout.style.display = 'block';
        if (auth0Sec) {
          auth0Sec.style.display = 'block';
          auth0Sec.innerHTML = `<h3>Account (Signed In)</h3><div style="font-size:0.86rem; color:var(--text); margin-bottom:0.6rem;"><strong>${escapeHtml(label)}</strong>${u.email ? ' &bull; ' + escapeHtml(u.email) : ''}</div><div style="display:flex; gap:0.5rem;"><a href="/profile" class="secondary" style="text-decoration:none; display:inline-block; padding:0.42rem 0.85rem; border:1px solid var(--border-strong); border-radius:9px; font-size:0.84rem; font-weight:600; color:var(--text);">Profile</a><button type="button" class="secondary" onclick="window.location.href='/logout'">Log Out</button></div>`;
        }
      } else {
        if (auth0Ctrl) { auth0Ctrl.style.display = 'none'; auth0Ctrl.replaceChildren(); }
        if (auth0PopAccount) auth0PopAccount.textContent = '';
        if (auth0PopProfile) auth0PopProfile.style.display = 'none';
        if (auth0PopLogout) auth0PopLogout.style.display = 'none';
        if (auth0Sec) { auth0Sec.style.display = 'none'; auth0Sec.replaceChildren(); }
      }

      pill.classList.toggle('synced', garminOk);
      if (garminOk) {
        const userLabel = d.garmin_user_name || 'Garmin User';
        const syncTime = d.last_synced_at
          ? new Date(d.last_synced_at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
          : new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
        pill.innerHTML = `<span class="status-dot"></span>${escapeHtml(userLabel)} &bull; ${syncTime}`;
        loadRunnerProfile();
      } else if (d.sample_mode) {
        pill.innerHTML = '<span class="status-dot"></span>Sample Data';
        loadRunnerProfile();
      } else {
        pill.innerHTML = `<span class="status-dot"></span>${d.auth0_web_login_enabled ? 'Connect Garmin' : 'Login'}`;
      }

      if (obCard && obList) {
        if (garminOk) {
          obCard.classList.remove('visible');
        } else if (d.sample_mode) {
          obCard.classList.add('visible');
          obList.innerHTML =
            `<li class="onboarding-step"><span>Exploring 14-day synthetic runner data (runs, sleep, HRV). Connect Garmin anytime for your real stats.</span><div style="display:flex;gap:0.4rem;flex-shrink:0;"><button type="button" onclick="toggleDrawer(true)">Connect Garmin</button><button type="button" class="secondary" onclick="setSampleMode(false)">Exit Sample</button></div></li>`;
        } else {
          obCard.classList.add('visible');
          const authDone = !d.auth0_web_login_enabled || !!d.auth0_authenticated;
          const signedInLabel = (d.auth0_user && (d.auth0_user.name || d.auth0_user.email)) || 'your account';
          const step1 = d.auth0_web_login_enabled
            ? `<li class="onboarding-step ${authDone ? 'done' : ''}"><span>${authDone ? '✓ Signed in as ' + escapeHtml(signedInLabel) : '1. Sign in to sync your profile across devices'}</span>${authDone ? '' : `<button type="button" onclick="window.location.href='${googleHref}'">Sign In</button>`}</li>`
            : '';
          obList.innerHTML = step1 +
            `<li class="onboarding-step"><span>${d.auth0_web_login_enabled ? '2.' : '1.'} Connect Garmin (paste your read-only Personal API Key)</span><div style="display:flex;gap:0.4rem;flex-shrink:0;"><button type="button" onclick="toggleDrawer(true)">Connect Garmin</button><button type="button" class="secondary" onclick="setSampleMode(true)">Try Sample Data</button></div></li>` +
            `<li class="onboarding-step"><span>${d.auth0_web_login_enabled ? '3.' : '2.'} Optional: Connect Garmin Web/SSO to push workouts to your watch</span><button type="button" class="secondary" onclick="toggleDrawer(true)">Connect</button></li>`;
        }
      }

      loadCycles();
      loadWorkoutLibrary();
      loadLatestDebrief();

      if (ownerSec) {
        if (d.is_owner) {
          ownerSec.style.display = 'block';
          loadOwnerTelemetry();
        } else {
          ownerSec.style.display = 'none';
        }
      }
    }

    let latestDebriefData = null;

    async function setSampleMode(enabled) {
      try {
        const res = await fetchWithTimeout('/api/sample-mode', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ enabled: !!enabled }),
        }, 10000);
        if (!res.ok) return;
        if (!enabled) {
          cachedProfile = null;
          latestDebriefData = null;
          const prof = document.getElementById('runner-profile');
          if (prof) prof.classList.remove('visible');
          const deb = document.getElementById('debrief-card');
          if (deb) deb.classList.remove('visible');
        }
        await refreshHealth();
      } catch (_err) {}
    }

    async function loadLatestDebrief() {
      const card = document.getElementById('debrief-card');
      if (!card) return;
      try {
        const res = await fetchWithTimeout('/api/debrief/latest', {}, 15000);
        if (!res.ok) { card.classList.remove('visible'); return; }
        const d = await res.json();
        if (!d || !d.available) { card.classList.remove('visible'); return; }
        latestDebriefData = d;
        const isYellow = d.readiness_status === 'YELLOW';
        card.classList.toggle('yellow', isYellow);
        card.classList.add('visible');
        document.getElementById('debrief-title').textContent = `Latest Run: ${d.activity_name || 'Run'}${d.date ? ' (' + d.date + ')' : ''}`;
        const pill = document.getElementById('debrief-pill');
        pill.className = 'debrief-pill ' + (isYellow ? 'yellow' : 'green');
        pill.textContent = isYellow ? 'EASY / CAUTION' : 'GREEN';
        const bits = [`${d.distance_mi} mi`, `${d.duration_min} min`];
        if (d.pace_per_mi) bits.push(d.pace_per_mi);
        if (d.avg_hr) bits.push(`${d.avg_hr} bpm`);
        document.getElementById('debrief-metrics').textContent = `${bits.join(' · ')} — ${d.execution_delta || ''}`;
        document.getElementById('debrief-recovery').textContent = `Recovery: ${d.recovery_context || ''}`;
        document.getElementById('debrief-next').innerHTML = `<strong>Next:</strong> ${escapeHtml(d.next_step || '')}`;
      } catch (_) {
        card.classList.remove('visible');
      }
    }

    function dismissDebrief() {
      const card = document.getElementById('debrief-card');
      if (card) card.classList.remove('visible');
    }

    function askAboutDebrief() {
      const input = document.getElementById('prompt');
      if (!input) return;
      const name = (latestDebriefData && latestDebriefData.activity_name) || 'my latest run';
      input.value = `Give me a deeper coaching read on ${name} and adjust my next workout based on today's recovery.`;
      input.focus();
    }

    async function loadOwnerTelemetry() {
      const box = document.getElementById('owner-telemetry-body');
      if (!box) return;
      try {
        const res = await fetch('/api/admin/signals?days=7');
        if (!res.ok) { box.textContent = 'Owner access required.'; return; }
        const d = await res.json();
        const topics = (d.top_topics || []).slice(0, 6);
        const rows = topics.length
          ? `<ul style="margin:0.4rem 0 0; padding-left:1.1rem; font-size:0.8rem;">` +
            topics.map(t => `<li><strong>${escapeHtml(t.topic)}</strong>: ${t.count} (${t.share_pct}%)</li>`).join('') +
            `</ul>`
          : `<div style="font-size:0.79rem; color:var(--muted);">No signals recorded in the last ${d.window_days || 7} days.</div>`;
        box.innerHTML = `
          <div class="telemetry-kpis">
            <div class="telemetry-kpi"><div class="num">${d.active_testers ?? 0}</div><div class="lbl">Active (7d)</div></div>
            <div class="telemetry-kpi"><div class="num">${d.workout_pushes ?? 0}</div><div class="lbl">Pushes (7d)</div></div>
            <div class="telemetry-kpi"><div class="num">${d.total_signals ?? 0}</div><div class="lbl">Signals (7d)</div></div>
          </div>
          <div style="font-size:0.78rem; color:var(--muted); margin-bottom:0.2rem;">Registered testers: ${d.total_registered_testers ?? 0}</div>
          ${rows}
        `;
      } catch (_) {
        box.textContent = 'Unable to load telemetry.';
      }
    }

    let cachedProfile = null;
    const defaultPrefs = { weekly: true, vo2: true, ef: true, longest: true, climb: true, efforts: true, deathclock: false, age: 35 };

    function getCardPrefs() {
      try { return { ...defaultPrefs, ...JSON.parse(localStorage.getItem('runnerCardPrefs') || '{}') }; }
      catch (_) { return { ...defaultPrefs }; }
    }

    function syncPrefCheckboxes() {
      const p = getCardPrefs();
      for (const k of ['weekly', 'vo2', 'ef', 'longest', 'climb', 'efforts', 'deathclock']) {
        const el = document.getElementById('vis-' + k);
        if (el) el.checked = !!p[k];
      }
      const ageEl = document.getElementById('vis-age');
      if (ageEl) ageEl.value = p.age || 35;
    }

    function saveCardPrefs() {
      const prefs = {};
      for (const k of ['weekly', 'vo2', 'ef', 'longest', 'climb', 'efforts', 'deathclock']) {
        const el = document.getElementById('vis-' + k);
        prefs[k] = el ? el.checked : false;
      }
      const ageEl = document.getElementById('vis-age');
      prefs.age = Math.max(15, Math.min(100, parseInt(ageEl ? ageEl.value : '35', 10) || 35));
      localStorage.setItem('runnerCardPrefs', JSON.stringify(prefs));
      if (cachedProfile) renderRunnerProfile(cachedProfile);
    }

    function renderDeathClock(p, prefs) {
      const box = document.getElementById('death-clock');
      if (!prefs.deathclock) {
        box.classList.remove('visible');
        box.replaceChildren();
        return;
      }
      const age = prefs.age || 35;
      const vo2 = p.peak_vo2_max || 42;
      const vo2Baseline = Math.max(30, 52 - (age - 20) * 0.4);
      const vo2Diff = vo2 - vo2Baseline;
      const volBonus = Math.min(4, (p.weekly_avg_mi || 0) / 15);
      const fitnessAge = Math.max(18, Math.min(95, Math.round(age - vo2Diff * 0.7 - volBonus)));
      const avgLifespan = 78;
      const deltaYears = Math.round((age - fitnessAge) * 0.65);
      const estLifespan = Math.max(age + 5, Math.min(105, avgLifespan + deltaYears));

      const ageDeg = (Math.min(100, age) / 100) * 360;
      const fitDeg = (Math.min(100, fitnessAge) / 100) * 360;
      const estDeg = (Math.min(100, estLifespan) / 100) * 360;
      const avgDeg = (avgLifespan / 100) * 360;
      const sign = deltaYears >= 0 ? '+' : '';

      box.classList.add('visible');
      box.innerHTML = `
        <svg width="106" height="106" viewBox="0 0 110 110" aria-hidden="true">
          <circle cx="55" cy="55" r="48" fill="#ffffff" stroke="#cbd5e1" stroke-width="2.5" />
          <text x="55" y="18" text-anchor="middle" font-size="8" fill="#64748b">0</text>
          <text x="95" y="58" text-anchor="middle" font-size="8" fill="#64748b">25</text>
          <text x="55" y="99" text-anchor="middle" font-size="8" fill="#64748b">50</text>
          <text x="15" y="58" text-anchor="middle" font-size="8" fill="#64748b">75</text>
          <line x1="55" y1="11" x2="55" y2="17" stroke="#94a3b8" stroke-width="2" transform="rotate(${avgDeg} 55 55)" />
          <circle cx="55" cy="11" r="3.5" fill="#047857" transform="rotate(${estDeg} 55 55)" />
          <line x1="55" y1="55" x2="55" y2="22" stroke="#0f172a" stroke-width="3" stroke-linecap="round" transform="rotate(${ageDeg} 55 55)" />
          <line x1="55" y1="55" x2="55" y2="17" stroke="#2563eb" stroke-width="2.2" stroke-linecap="round" transform="rotate(${fitDeg} 55 55)" />
          <circle cx="55" cy="55" r="3.5" fill="#0f172a" />
        </svg>
        <div class="clock-meta">
          <div><strong>Death Clock</strong> &mdash; Est. Lifespan: <strong class="mono">${estLifespan} yrs</strong> (${sign}${deltaYears} yrs vs. ${avgLifespan} avg)</div>
          <div class="clock-legend mono">
            <span class="dot-age">&#9644; Age: ${age}</span>
            <span class="dot-fit">&#9644; Fitness: ${fitnessAge}</span>
            <span class="dot-est">&#9679; Est: ${estLifespan}</span>
          </div>
          <div style="font-size:0.74rem; margin-top:0.3rem;">Easter-egg estimate from VO2 max &amp; weekly volume &mdash; for fun, not medical advice.</div>
        </div>
      `;
    }

    function renderRunnerProfile(p) {
      const prefs = getCardPrefs();
      document.getElementById('runner-profile').classList.add('visible');
      document.getElementById('profile-meta').textContent = `Last ${p.total_runs} synced runs`;

      const series = p.weekly_series || [];
      const maxMi = Math.max(...series.map(w => w.distance_mi), 1);
      const sparkHtml = series.length
        ? `<div class="spark-wrap" title="Recent weekly mileage trend">${series.map(w => `<div class="spark-bar" style="height:${Math.max(12, Math.round((w.distance_mi / maxMi) * 100))}%" title="${w.week}: ${w.distance_mi} mi"></div>`).join('')}</div>`
        : '';

      const focusTiles = [];
      if (prefs.weekly) focusTiles.push(`<div class="focus-tile"><div class="stat-label">Weekly Avg</div><div class="stat-val">${p.weekly_avg_mi} <span style="font-size:0.82rem; font-weight:500; color:var(--muted);">mi</span></div>${sparkHtml}</div>`);
      if (prefs.vo2) focusTiles.push(`<div class="focus-tile vo2"><div class="stat-label">Peak VO2 Max</div><div class="stat-val">${p.peak_vo2_max ?? '—'}</div></div>`);
      if (prefs.ef) focusTiles.push(`<div class="focus-tile ef"><div class="stat-label">Aerobic Eff.</div><div class="stat-val">${p.avg_efficiency ?? '—'}</div></div>`);
      document.getElementById('focus-grid').innerHTML = focusTiles.join('');

      const glanceTiles = [];
      if (prefs.longest) glanceTiles.push(`<div class="stat"><div class="stat-label">Longest Run</div><div class="stat-val">${p.longest_run_mi} mi</div></div>`);
      if (prefs.climb) glanceTiles.push(`<div class="stat"><div class="stat-label">Total Climb</div><div class="stat-val">${p.total_elevation_m} m</div></div>`);
      glanceTiles.push(`<div class="stat"><div class="stat-label">Weekly Avg (km)</div><div class="stat-val">${p.weekly_avg_km} km</div></div>`);
      document.getElementById('profile-grid').innerHTML = glanceTiles.join('');

      const efforts = prefs.efforts
        ? Object.entries(p.best_efforts || {}).map(([k, v]) => `<span class="effort-tag">${k.toUpperCase()} &bull; ${v.pace}</span>`).join('')
        : '';
      document.getElementById('profile-efforts').innerHTML = efforts;
      renderDeathClock(p, prefs);
    }

    async function loadRunnerProfile() {
      try {
        const res = await fetchWithTimeout('/api/runner-profile?limit=100', {}, 20000);
        if (!res.ok) return;
        const p = await res.json();
        if (p.error || !p.total_runs) return;
        cachedProfile = p;
        renderRunnerProfile(p);
      } catch (_) {}
    }

    function calcFuel() {
      const wt = parseFloat(document.getElementById('calc-wt').value) || 160;
      const unit = document.getElementById('calc-unit').value;
      const kg = unit === 'lb' ? wt * 0.453592 : wt;
      const mode = document.getElementById('calc-int').value;
      let carbsLow = 30, carbsHigh = 45, fluidMl = Math.round(kg * 7), sodium = 500;
      if (mode === 'long') { carbsLow = 60; carbsHigh = 75; fluidMl = Math.round(kg * 8.5); sodium = 700; }
      if (mode === 'race') { carbsLow = 75; carbsHigh = 95; fluidMl = Math.round(kg * 10); sodium = 900; }
      const fluidOz = Math.round(fluidMl / 29.5735);
      document.getElementById('calc-out').textContent =
        `${Math.round(kg)} kg target/hr: ${carbsLow}–${carbsHigh}g carbs • ${fluidMl} ml (${fluidOz} oz) fluids • ~${sodium} mg sodium`;
    }

    function getTonePrefs() {
      try {
        const p = JSON.parse(localStorage.getItem('coachTonePrefs') || '{}');
        return { mode: p.mode === 'legends' ? 'legends' : 'apps', level: Number.isInteger(p.level) ? p.level : 5 };
      } catch (_) { return { mode: 'apps', level: 5 }; }
    }

    function renderToneUI() {
      const t = getTonePrefs();
      const appsBtn = document.getElementById('tone-mode-apps');
      const legBtn = document.getElementById('tone-mode-legends');
      if (appsBtn && legBtn) {
        appsBtn.style.borderColor = t.mode === 'apps' ? 'var(--primary)' : 'var(--border-strong)';
        appsBtn.style.color = t.mode === 'apps' ? 'var(--primary)' : 'var(--text)';
        legBtn.style.borderColor = t.mode === 'legends' ? 'var(--primary)' : 'var(--border-strong)';
        legBtn.style.color = t.mode === 'legends' ? 'var(--primary)' : 'var(--text)';
      }
      document.getElementById('tone-left-lbl').textContent = t.mode === 'legends' ? '0: David Goggins' : '0: Naughty (Garmin)';
      document.getElementById('tone-right-lbl').textContent = t.mode === 'legends' ? '11: Andy Glaze' : '11: Nice (Strava)';
      document.getElementById('tone-val-lbl').textContent = `${t.level} / 11`;
      document.getElementById('tone-slider').value = String(t.level);
      const badge = document.getElementById('active-tone-badge');
      if (badge) badge.textContent = (t.mode === 'legends' ? 'Goggins/Glaze' : 'Garmin/Strava') + ` ${t.level}/11`;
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

    let cyclesCache = [];

    function daysUntilDate(isoDate) {
      if (!isoDate) return '';
      const target = new Date(isoDate + 'T00:00:00');
      if (Number.isNaN(target.getTime())) return '';
      const now = new Date();
      now.setHours(0, 0, 0, 0);
      const diff = Math.round((target - now) / 86400000);
      if (diff === 0) return ' • Race day!';
      if (diff > 0) return ` • ${diff}d out`;
      return ` • ${Math.abs(diff)}d ago`;
    }

    function selectCycleByIdx(idx) {
      const sel = document.getElementById('cycle-select');
      if (sel) sel.value = String(idx);
      renderSelectedCycle();
    }

    let workoutLibraryCache = [];

    function localTodayIso() {
      const now = new Date();
      const y = now.getFullYear();
      const m = String(now.getMonth() + 1).padStart(2, '0');
      const d = String(now.getDate()).padStart(2, '0');
      return `${y}-${m}-${d}`;
    }

    function buildGoogleCalendarUrl(title, dateIso, durationMin, notes) {
      const baseDate = (dateIso || localTodayIso()).replaceAll('-', '');
      const start = `${baseDate}T070000`;
      const dur = Math.max(15, Number(durationMin) || 45);
      const endHours = 7 + Math.floor(dur / 60);
      const endMins = dur % 60;
      const end = `${baseDate}T${String(endHours).padStart(2, '0')}${String(endMins).padStart(2, '0')}00`;
      const params = new URLSearchParams({
        action: 'TEMPLATE',
        text: `Coach Orren: ${title}`,
        dates: `${start}/${end}`,
        details: notes || 'Scheduled running workout from Coach Orren.',
      });
      return `https://calendar.google.com/calendar/render?${params.toString()}`;
    }

    function estimateTypicalRunMinutes() {
      if (!cachedProfile || !cachedProfile.weekly_avg_mi) return null;
      const approxRunMi = cachedProfile.weekly_avg_mi / 4;
      const approxMin = Math.round(Math.max(25, Math.min(90, approxRunMi * 9)));
      return approxMin;
    }

    async function loadWorkoutLibrary() {
      try {
        const res = await fetchWithTimeout('/api/workout-library', {}, 12000);
        if (!res.ok) return;
        const d = await res.json();
        workoutLibraryCache = d.workouts || [];
        renderWorkoutLibrary();
      } catch (_) {}
    }

    function renderWorkoutLibrary() {
      const listEl = document.getElementById('wl-list');
      if (!listEl) return;
      const srcFilter = (document.getElementById('wl-filter-source') || {}).value || 'all';
      const typeFilter = (document.getElementById('wl-filter-type') || {}).value || 'all';
      const durFilter = (document.getElementById('wl-filter-duration') || {}).value || 'all';
      const sortMode = (document.getElementById('wl-sort') || {}).value || 'duration_asc';
      const hintEl = document.getElementById('wl-scale-hint');
      const typicalMin = estimateTypicalRunMinutes();
      if (hintEl && typicalMin) {
        hintEl.textContent = `Pre-loaded with 15 standard templates (3 per type). Based on your Garmin average, your typical run is ~${typicalMin} min.`;
      }

      let items = workoutLibraryCache.filter(w => {
        if (srcFilter !== 'all' && w.source !== srcFilter) return false;
        if (typeFilter !== 'all' && w.type !== typeFilter) return false;
        const dm = Number(w.duration_min) || 0;
        if (durFilter === 'short' && dm > 35) return false;
        if (durFilter === 'medium' && (dm < 36 || dm > 50)) return false;
        if (durFilter === 'long' && dm < 51) return false;
        return true;
      });

      items = items.toSorted((a, b) => {
        if (sortMode === 'duration_desc') return (b.duration_min || 0) - (a.duration_min || 0);
        if (sortMode === 'type') return String(a.type_label || '').localeCompare(String(b.type_label || '')) || (a.duration_min || 0) - (b.duration_min || 0);
        if (sortMode === 'title') return String(a.title || '').localeCompare(String(b.title || ''));
        if (sortMode === 'personal_first') return (a.source === 'personal' ? 0 : 1) - (b.source === 'personal' ? 0 : 1) || (a.duration_min || 0) - (b.duration_min || 0);
        return (a.duration_min || 0) - (b.duration_min || 0);
      });

      if (!items.length) {
        listEl.innerHTML = '<div style="font-size:0.84rem; color:var(--muted);">No workouts match the current filters.</div>';
        return;
      }

      const today = localTodayIso();
      listEl.replaceChildren();
      for (const w of items) {
        const cid = 'wk-' + (++workoutCardSeq);
        workoutRegistry[cid] = { workout: w.workout, schedule_date: today };
        const stepsText = (w.workout && Array.isArray(w.workout.steps))
          ? w.workout.steps.map(formatStepSummary).join(' • ')
          : '';
        const gcalId = `${cid}-gcal`;
        const card = document.createElement('article');
        card.className = 'wl-card';
        card.innerHTML = `
          <div class="wl-card-head">
            <span class="wl-title">${escapeHtml(w.title)}</span>
            <span class="wl-badge duration">${escapeHtml(String(w.duration_min || 0))} min</span>
          </div>
          <div class="wl-badges">
            <span class="wl-badge ${w.source === 'personal' ? 'personal' : ''}">${w.source === 'personal' ? 'My Workout' : 'Standard'}</span>
            <span class="wl-badge">${escapeHtml(w.type_label || w.type)}</span>
          </div>
          ${w.notes ? `<p class="wl-notes">${escapeHtml(w.notes)}</p>` : ''}
          ${stepsText ? `<div class="wl-steps mono">${escapeHtml(stepsText)}</div>` : ''}
          <div class="wl-actions">
            <input type="date" id="${cid}-date" value="${today}" aria-label="Schedule date for ${escapeHtml(w.title)}" onchange="updateGcalLink('${gcalId}', ${JSON.stringify(w.title)}, this.value, ${Number(w.duration_min) || 45}, ${JSON.stringify(w.notes || stepsText)})" />
            <button type="button" class="secondary" onclick='openWorkoutEditor(${JSON.stringify(w.id)})'>Quick Edit</button>
            <button type="button" class="secondary" onclick="previewOrPushWorkout('${cid}', true)">Preview</button>
            <button type="button" id="${cid}-push-btn" onclick="previewOrPushWorkout('${cid}', false)">Push to Garmin</button>
            <a id="${gcalId}" class="wl-gcal-link" href="${escapeHtml(buildGoogleCalendarUrl(w.title, today, w.duration_min, w.notes || stepsText))}" target="_blank" rel="noopener noreferrer">+ Google Cal</a>
            ${w.source === 'personal' ? `<button type="button" class="secondary" onclick='deletePersonalWorkout(${JSON.stringify(w.id)})'>Delete</button>` : ''}
          </div>
          <div id="${cid}-preview" class="workout-preview-box"></div>
          <div id="${cid}-status" class="msg" style="margin-top:0;"></div>
        `;
        listEl.appendChild(card);
      }
    }

    function updateGcalLink(elId, title, dateIso, durationMin, notes) {
      const a = document.getElementById(elId);
      if (a) a.href = buildGoogleCalendarUrl(title, dateIso, durationMin, notes);
    }

    function bumpEditorField(id, delta, minVal, maxVal) {
      const el = document.getElementById(id);
      if (!el) return;
      const next = Math.max(minVal, Math.min(maxVal, (Number(el.value) || 0) + delta));
      el.value = String(next);
      updateEditorTotal();
    }

    function syncEditorModeUI() {
      const mode = document.getElementById('wl-ed-mode').value;
      document.getElementById('wl-ed-repeat-row').style.display = mode === 'repeat' ? 'grid' : 'none';
      document.getElementById('wl-ed-steady-row').style.display = mode === 'steady' ? 'block' : 'none';
      updateEditorTotal();
    }

    function updateEditorTotal() {
      const warmup = Math.max(0, Number(document.getElementById('wl-ed-warmup').value) || 0);
      const cooldown = Math.max(0, Number(document.getElementById('wl-ed-cooldown').value) || 0);
      const mode = document.getElementById('wl-ed-mode').value;
      let main = 0;
      if (mode === 'steady') {
        main = Math.max(1, Number(document.getElementById('wl-ed-steady-min').value) || 0);
      } else {
        const reps = Math.max(1, Number(document.getElementById('wl-ed-reps').value) || 1);
        const repMin = Math.max(0.5, Number(document.getElementById('wl-ed-rep-min').value) || 1);
        const recMin = Math.max(0, Number(document.getElementById('wl-ed-rec-min').value) || 0);
        main = Math.round(reps * (repMin + recMin));
      }
      document.getElementById('wl-ed-total').textContent = `Total: ${warmup + main + cooldown} min`;
    }

    function openWorkoutEditor(workoutId) {
      const w = workoutLibraryCache.find(item => item.id === workoutId);
      if (!w) return;
      const ed = w.editor || {};
      document.getElementById('wl-ed-title').value = w.source === 'standard' ? `${w.title} (Custom)` : w.title;
      document.getElementById('wl-ed-type').value = w.type || 'threshold';
      document.getElementById('wl-ed-zone').value = ed.target_zone != null ? String(ed.target_zone) : '';
      document.getElementById('wl-ed-mode').value = ed.main_mode === 'steady' ? 'steady' : 'repeat';
      document.getElementById('wl-ed-warmup').value = String(ed.warmup_min ?? 10);
      document.getElementById('wl-ed-cooldown').value = String(ed.cooldown_min ?? 10);
      document.getElementById('wl-ed-reps').value = String(ed.reps ?? 4);
      document.getElementById('wl-ed-rep-min').value = String(ed.rep_min ?? 4);
      document.getElementById('wl-ed-rec-min').value = String(ed.recovery_min ?? 1);
      document.getElementById('wl-ed-steady-min').value = String(ed.steady_min ?? 30);
      document.getElementById('wl-ed-notes').value = w.notes || '';
      document.getElementById('wl-ed-status').textContent = '';
      syncEditorModeUI();
      const dlg = document.getElementById('workout-editor-dialog');
      if (dlg && !dlg.open) dlg.showModal();
    }

    function closeWorkoutEditor() {
      const dlg = document.getElementById('workout-editor-dialog');
      if (dlg && dlg.open) dlg.close();
    }

    async function saveWorkoutFromEditor() {
      const statusEl = document.getElementById('wl-ed-status');
      const title = document.getElementById('wl-ed-title').value.trim();
      if (!title) {
        statusEl.className = 'msg err';
        statusEl.textContent = 'Enter a workout title.';
        return;
      }
      const mode = document.getElementById('wl-ed-mode').value;
      const zoneVal = document.getElementById('wl-ed-zone').value;
      const editor = {
        warmup_min: Number(document.getElementById('wl-ed-warmup').value) || 0,
        cooldown_min: Number(document.getElementById('wl-ed-cooldown').value) || 0,
        main_mode: mode,
        reps: Number(document.getElementById('wl-ed-reps').value) || 1,
        rep_min: Number(document.getElementById('wl-ed-rep-min').value) || 1,
        recovery_min: Number(document.getElementById('wl-ed-rec-min').value) || 0,
        steady_min: Number(document.getElementById('wl-ed-steady-min').value) || 30,
        target_zone: zoneVal ? Number(zoneVal) : null,
      };
      const res = await fetchWithTimeout('/api/workout-library', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          title,
          type: document.getElementById('wl-ed-type').value,
          notes: document.getElementById('wl-ed-notes').value.trim(),
          editor,
        }),
      }, 12000);
      const data = await res.json();
      if (!res.ok || data.error) {
        statusEl.className = 'msg err';
        statusEl.textContent = data.error || 'Could not save workout.';
        return;
      }
      workoutLibraryCache = data.workouts || workoutLibraryCache;
      renderWorkoutLibrary();
      closeWorkoutEditor();
    }

    async function deletePersonalWorkout(workoutId) {
      const res = await fetchWithTimeout(`/api/workout-library/${encodeURIComponent(workoutId)}`, { method: 'DELETE' }, 12000);
      if (!res.ok) return;
      const data = await res.json();
      workoutLibraryCache = data.workouts || workoutLibraryCache;
      renderWorkoutLibrary();
    }

    async function loadCycles() {
      try {
        const res = await fetchWithTimeout('/api/cycles', {}, 12000);
        if (!res.ok) return;
        const d = await res.json();
        cyclesCache = d.cycles || [];
        const sel = document.getElementById('cycle-select');
        sel.innerHTML = cyclesCache.map((c, idx) => `<option value="${idx}">${escapeHtml(c.name)} (${escapeHtml(c.priority)})</option>`).join('');
        renderSelectedCycle();
      } catch (_) {}
    }

    let raceLookupTimers = {};

    async function lookupRaces(query, prefix) {
      const box = document.getElementById(`${prefix}-race-suggestions`);
      const inp = document.getElementById(`${prefix}-cycle-name`);
      if (!box) return;
      clearTimeout(raceLookupTimers[prefix]);
      const q = (query || '').trim();
      if (q.length < 2) {
        box.style.display = 'none';
        box.replaceChildren();
        if (inp) inp.setAttribute('aria-expanded', 'false');
        return;
      }
      raceLookupTimers[prefix] = setTimeout(async () => {
        try {
          const res = await fetchWithTimeout(`/api/race-lookup?q=${encodeURIComponent(q)}`, {}, 8000);
          if (!res.ok) return;
          const d = await res.json();
          const items = d.results || [];
          if (!items.length) {
            box.style.display = 'none';
            box.replaceChildren();
            if (inp) inp.setAttribute('aria-expanded', 'false');
            return;
          }
          box.innerHTML = items.map((r, i) => `
            <div class="race-suggestion-item" role="option" tabindex="-1" data-idx="${i}">
              <div><strong>${escapeHtml(r.name)}</strong>${r.distance ? ` &middot; ${escapeHtml(r.distance)}` : ''}</div>
              <div class="race-suggestion-meta">${escapeHtml(r.race_date || '')}${r.location ? ' &bull; ' + escapeHtml(r.location) : ''}</div>
            </div>
          `).join('');
          box.querySelectorAll('.race-suggestion-item').forEach(el => {
            el.addEventListener('click', () => {
              const r = items[Number(el.dataset.idx)];
              if (!r) return;
              if (inp) {
                inp.value = r.name || '';
                inp.setAttribute('aria-expanded', 'false');
              }
              if (r.distance) document.getElementById(`${prefix}-cycle-distance`).value = r.distance;
              if (r.website_url) document.getElementById(`${prefix}-cycle-url`).value = r.website_url;
              if (r.race_date) document.getElementById(`${prefix}-cycle-date`).value = r.race_date;
              box.style.display = 'none';
            });
          });
          box.style.display = 'block';
          if (inp) inp.setAttribute('aria-expanded', 'true');
        } catch (_) {}
      }, 150);
    }

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        ['setup', 'new'].forEach(prefix => {
          const box = document.getElementById(`${prefix}-race-suggestions`);
          const inp = document.getElementById(`${prefix}-cycle-name`);
          if (box) box.style.display = 'none';
          if (inp) inp.setAttribute('aria-expanded', 'false');
        });
      }
    });

    document.addEventListener('click', (e) => {
      ['setup', 'new'].forEach(prefix => {
        const box = document.getElementById(`${prefix}-race-suggestions`);
        const inp = document.getElementById(`${prefix}-cycle-name`);
        if (box && inp && !box.contains(e.target) && e.target !== inp) {
          box.style.display = 'none';
          inp.setAttribute('aria-expanded', 'false');
        }
      });
    });

    function renderSelectedCycle() {
      const emptyEl = document.getElementById('cycle-empty-setup');
      const activeEl = document.getElementById('cycle-active-view');
      if (!cyclesCache.length) {
        if (emptyEl) emptyEl.style.display = 'block';
        if (activeEl) activeEl.style.display = 'none';
        document.getElementById('block-list').replaceChildren();
        return;
      }
      if (emptyEl) emptyEl.style.display = 'none';
      if (activeEl) activeEl.style.display = 'block';

      const idx = parseInt(document.getElementById('cycle-select').value, 10) || 0;
      const c = cyclesCache[idx];
      const pillsEl = document.getElementById('cycle-pills');
      if (pillsEl) {
        pillsEl.innerHTML = cyclesCache.map((cy, i) =>
          `<button type="button" class="cycle-pill ${i === idx ? 'active' : ''}" onclick="selectCycleByIdx(${i})">${escapeHtml(cy.priority || 'A')} &middot; ${escapeHtml(cy.name)}</button>`
        ).join('');
      }
      if (!c) {
        document.getElementById('block-list').replaceChildren();
        return;
      }
      const badge = document.getElementById('cycle-prio');
      badge.className = 'prio-badge prio-' + (c.priority || 'A');
      badge.textContent = c.priority === 'A' ? 'A Race — Full Build' : (c.priority === 'B' ? 'B Race — Tune-Up' : 'C Race — Standalone');
      const metaParts = [];
      if (c.distance) metaParts.push(escapeHtml(c.distance));
      if (c.race_date) metaParts.push(`Target: ${escapeHtml(c.race_date)}${escapeHtml(daysUntilDate(c.race_date))}`);
      if (c.website_url && new RegExp('^https?://', 'i').test(c.website_url)) {
        metaParts.push(`<a href="${escapeHtml(c.website_url)}" target="_blank" rel="noopener noreferrer" style="color:var(--primary); text-decoration:underline;">Website</a>`);
      }
      document.getElementById('cycle-race-meta').innerHTML = metaParts.join(' &bull; ');

      const progWrap = document.getElementById('cycle-progress-wrap');
      const progBar = document.getElementById('cycle-countdown-bar');
      const progDays = document.getElementById('cycle-progress-days');
      if (progWrap && progBar && progDays) {
        if (c.race_date) {
          const target = new Date(c.race_date + 'T00:00:00');
          const now = new Date();
          now.setHours(0, 0, 0, 0);
          const diff = Math.round((target - now) / 86400000);
          const blockDays = 112;
          if (!Number.isNaN(diff) && diff >= 0) {
            progWrap.classList.add('visible');
            progBar.max = blockDays;
            progBar.value = Math.max(0, Math.min(blockDays, blockDays - diff));
            progDays.textContent = diff === 0 ? 'Race day!' : `${diff}d left`;
          } else {
            progWrap.classList.remove('visible');
          }
        } else {
          progWrap.classList.remove('visible');
        }
      }

      const blockList = document.getElementById('block-list');
      blockList.replaceChildren();
      for (const b of (c.blocks || [])) {
        const li = document.createElement('li');
        li.className = 'block-item';
        let sessionsHtml = '';
        if (Array.isArray(b.sessions) && b.sessions.length) {
          const items = b.sessions.map(s => {
            const cid = 'wk-' + (++workoutCardSeq);
            workoutRegistry[cid] = { workout: s.workout, schedule_date: s.schedule_date || '' };
            return `
              <li class="session-item">
                <div class="session-head">
                  <span class="session-title">${escapeHtml(s.day ? s.day + ': ' : '')}${escapeHtml(s.title || (s.workout && s.workout.name) || 'Workout')}</span>
                  <div class="session-actions">
                    <input type="date" id="${cid}-date" value="${escapeHtml(s.schedule_date || '')}" title="Garmin Calendar date" />
                    <button type="button" class="secondary" onclick="previewOrPushWorkout('${cid}', true)">Preview</button>
                    <button type="button" id="${cid}-push-btn" onclick="previewOrPushWorkout('${cid}', false)">Push to Garmin</button>
                  </div>
                </div>
                ${s.summary ? `<div class="session-summary">${escapeHtml(s.summary)}</div>` : ''}
                <div id="${cid}-preview" class="workout-preview-box"></div>
                <div id="${cid}-status" class="msg" style="margin-top:0;"></div>
              </li>
            `;
          }).join('');
          sessionsHtml = `<ul class="session-list">${items}</ul>`;
        }
        li.innerHTML = `
          <div class="block-top">
            <span class="block-name">${escapeHtml(b.name)}</span>
            <span class="block-dates">${escapeHtml(b.weeks || '')}</span>
          </div>
          <div class="block-focus">${escapeHtml(b.focus || '')}${b.target ? ' &bull; <strong>' + escapeHtml(b.target) + '</strong>' : ''}</div>
          ${sessionsHtml}
        `;
        blockList.appendChild(li);
      }
    }

    async function deleteSelectedCycle() {
      const idx = parseInt(document.getElementById('cycle-select').value, 10) || 0;
      const c = cyclesCache[idx];
      if (!c || !c.id) return;
      const res = await fetch(`/api/cycles/${encodeURIComponent(c.id)}`, { method: 'DELETE' });
      if (!res.ok) return;
      await loadCycles();
    }

    async function addCycle(prefix = 'new') {
      const nameEl = document.getElementById(`${prefix}-cycle-name`);
      const prioEl = document.getElementById(`${prefix}-cycle-prio`);
      const distEl = document.getElementById(`${prefix}-cycle-distance`);
      const urlEl = document.getElementById(`${prefix}-cycle-url`);
      const dateEl = document.getElementById(`${prefix}-cycle-date`);
      const name = (nameEl && nameEl.value || '').trim();
      const priority = (prioEl && prioEl.value) || 'A';
      const distance = (distEl && distEl.value || '').trim() || null;
      const website_url = (urlEl && urlEl.value || '').trim() || null;
      const race_date = (dateEl && dateEl.value) || null;
      if (!name) return;
      const starterSession = {
        id: 'starter-session-1',
        day: 'Tue',
        title: `${name} — Aerobic Strides`,
        summary: '30m easy + 4x20s relaxed strides',
        workout: {
          name: `${name} Easy + Strides`,
          sport: 'running',
          steps: [
            { kind: 'step', step_type: 'warmup', end_condition: 'time', duration_seconds: 1800, target_type: 'heart_rate_zone', target_zone: 2 },
            { kind: 'repeat', iterations: 4, steps: [
              { kind: 'step', step_type: 'interval', end_condition: 'time', duration_seconds: 20, target_type: 'no_target' },
              { kind: 'step', step_type: 'recovery', end_condition: 'time', duration_seconds: 60, target_type: 'no_target' }
            ]}
          ]
        }
      };
      const blocks = priority === 'A'
        ? [
            { name: 'Block 1: Aerobic Base & Ramp', weeks: 'Weeks 1–4', focus: 'Easy volume + strides + 2x/wk light sub-threshold', target: 'Progressive volume', sessions: [starterSession] },
            { name: 'Block 2: Sub-Threshold & Durability', weeks: 'Weeks 5–10', focus: '2x/wk sub-threshold + HR-guided long runs', target: 'Peak aerobic load', sessions: [] },
            { name: 'Block 3: Race-Specific Sharpening', weeks: 'Weeks 11–14', focus: 'Goal-pace blocks inside long runs', target: 'Race specificity', sessions: [] },
            { name: 'Block 4: Taper & Race Week', weeks: 'Weeks 15–16', focus: 'Volume drop 25–40%, maintain light rhythm', target: 'Fresh legs', sessions: [] }
          ]
        : [
            { name: priority === 'B' ? 'Tune-Up Integration' : 'Standalone Focus Block', weeks: '2–4 Weeks', focus: 'Slots into main season without disrupting A-race durability', target: 'Controlled effort', sessions: [starterSession] }
          ];
      await fetch('/api/cycles', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ name, priority, distance, website_url, race_date, blocks })
      });
      if (nameEl) nameEl.value = '';
      if (distEl) distEl.value = '';
      if (urlEl) urlEl.value = '';
      if (dateEl) dateEl.value = '';
      await loadCycles();
      document.getElementById('cycle-select').value = String(cyclesCache.length - 1);
      renderSelectedCycle();
    }

    async function saveApiKey() {
      const el = document.getElementById('api-key-status');
      el.className = 'msg';
      el.textContent = 'Verifying key with Garmin...';
      const res = await fetch('/api/credentials', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          garmin_personal_api_key: document.getElementById('api-key').value,
          garmin_personal_api_key_expires_at: document.getElementById('api-exp').value || null
        })
      });
      const data = await res.json();
      if (data.error) {
        el.className = 'msg err';
        el.textContent = data.error;
      } else {
        const name = data.garmin_display_name ? ` (${escapeHtml(data.garmin_display_name)})` : '';
        el.className = 'msg';
        el.innerHTML = `<span class="sync-badge-ok">✓ Garmin Key Synced${name}</span>`;
        document.getElementById('api-key').value = '';
      }
      refreshHealth();
    }

    async function saveByokKey() {
      const el = document.getElementById('byok-status');
      const keyVal = document.getElementById('byok-gemini').value.trim();
      if (!keyVal) {
        el.className = 'msg err';
        el.textContent = 'Enter a Gemini API key first.';
        return;
      }
      const res = await fetch('/api/credentials', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ gemini_api_key: keyVal })
      });
      const data = await res.json();
      el.className = data.error ? 'msg err' : 'msg';
      el.textContent = data.error || 'Saved! Unlimited web chat using your personal Gemini key.';
      document.getElementById('byok-gemini').value = '';
      refreshHealth();
    }

    async function clearByokKey() {
      const el = document.getElementById('byok-status');
      const res = await fetch('/api/credentials', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ clear_gemini_api_key: true })
      });
      const data = await res.json();
      el.className = data.error ? 'msg err' : 'msg';
      el.textContent = data.error || 'Cleared personal Gemini key (using server key).';
      refreshHealth();
    }

    async function login() {
      const el = document.getElementById('auth-status');
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          email: document.getElementById('email').value,
          password: document.getElementById('password').value
        })
      });
      const data = await res.json();
      if (data.status === 'mfa_required') {
        document.getElementById('mfa-box').style.display = 'block';
        el.className = 'msg';
        el.textContent = 'Enter the MFA code sent by Garmin.';
      } else if (data.status === 'authenticated') {
        el.className = 'msg';
        el.innerHTML = `<span class="sync-badge-ok">✓ Garmin Login Synced</span>`;
        document.getElementById('password').value = '';
      } else {
        el.className = 'msg err';
        el.textContent = data.error || JSON.stringify(data);
      }
      refreshHealth();
    }

    async function submitMfa() {
      const el = document.getElementById('auth-status');
      const res = await fetch('/api/auth/mfa', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ code: document.getElementById('mfa').value })
      });
      const data = await res.json();
      if (data.error) {
        el.className = 'msg err';
        el.textContent = data.error;
      } else if (data.status === 'authenticated') {
        el.className = 'msg';
        el.innerHTML = `<span class="sync-badge-ok">✓ Garmin Login Synced</span>`;
      } else {
        el.className = 'msg';
        el.textContent = JSON.stringify(data);
      }
      refreshHealth();
    }

    const chatHistory = [];
    const workoutRegistry = {};
    let workoutCardSeq = 0;

    function formatStepSummary(item) {
      if (item.kind === 'repeat') {
        const inner = (item.steps || []).map(formatStepSummary).join(' + ');
        return `${item.iterations}x (${inner})`;
      }
      const cond = item.end_condition === 'time'
        ? `${Math.round((item.duration_seconds || 0) / 60 * 10) / 10} min`
        : (item.end_condition === 'distance' ? `${Math.round((item.distance_meters || 0) / 100) / 10} km` : 'Lap');
      let tgt = '';
      if (item.target_type === 'heart_rate_range') tgt = ` @ ${item.target_min}-${item.target_max} bpm`;
      else if (item.target_type === 'heart_rate_zone') tgt = ` @ Z${item.target_zone}`;
      else if (item.target_type === 'pace_range') tgt = ` @ ${item.pace_max}-${item.pace_min}/${item.pace_unit || 'km'}`;
      return `${item.step_type}: ${cond}${tgt}`;
    }

    function renderWorkoutCards(parentEl, workouts) {
      if (!Array.isArray(workouts) || !workouts.length) return;
      for (const item of workouts) {
        const cid = 'wk-' + (++workoutCardSeq);
        workoutRegistry[cid] = item;
        const wk = item.workout || {};
        const sched = item.schedule_date || '';
        const card = document.createElement('div');
        card.className = 'workout-push-card';
        card.innerHTML = `
          <div class="workout-push-head">
            <span class="workout-push-title">${escapeHtml(wk.name || 'Structured Workout')}</span>
            <div class="workout-push-actions">
              <input type="date" id="${cid}-date" value="${escapeHtml(sched)}" title="Optional Garmin Calendar date" />
              <button type="button" class="secondary" onclick="previewOrPushWorkout('${cid}', true)">Preview</button>
              <button type="button" id="${cid}-push-btn" onclick="previewOrPushWorkout('${cid}', false)">Push to Garmin</button>
            </div>
          </div>
          <div id="${cid}-preview" class="workout-preview-box"></div>
          <div id="${cid}-status" class="msg" style="margin-top:0;"></div>
        `;
        parentEl.appendChild(card);
      }
    }

    async function previewOrPushWorkout(cid, dryRun) {
      const entry = workoutRegistry[cid];
      if (!entry) return;
      const dateEl = document.getElementById(`${cid}-date`);
      const prevEl = document.getElementById(`${cid}-preview`);
      const statusEl = document.getElementById(`${cid}-status`);
      const pushBtn = document.getElementById(`${cid}-push-btn`);
      const scheduleDate = dateEl && dateEl.value ? dateEl.value : null;

      if (!dryRun && pushBtn) { pushBtn.disabled = true; pushBtn.textContent = 'Pushing...'; }
      try {
        const res = await fetch('/api/workouts/push', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ workout: entry.workout, schedule_date: scheduleDate, dry_run: dryRun })
        });
        const data = await res.json();
        if (!res.ok || data.error) {
          statusEl.className = 'msg err';
          statusEl.textContent = data.error || 'Could not push workout.';
          if (!dryRun && pushBtn) { pushBtn.disabled = false; pushBtn.textContent = 'Push to Garmin'; }
          return;
        }
        if (dryRun) {
          const stepsHtml = (entry.workout.steps || []).map(s => `<li>${escapeHtml(formatStepSummary(s))}</li>`).join('');
          prevEl.className = 'workout-preview-box open';
          prevEl.innerHTML = `<strong>Garmin Preview (${data.step_count} blocks${scheduleDate ? ' • ' + escapeHtml(scheduleDate) : ''}):</strong><ul>${stepsHtml}</ul>`;
          statusEl.className = 'msg';
          statusEl.textContent = 'Compiled cleanly — ready to push to Garmin Connect.';
        } else {
          statusEl.className = 'msg';
          statusEl.innerHTML = `<span class="sync-badge-ok">✓ Pushed to Garmin${scheduleDate ? ' (' + escapeHtml(scheduleDate) + ')' : ''}</span>`;
          if (pushBtn) { pushBtn.disabled = true; pushBtn.textContent = 'Pushed ✓'; }
        }
      } catch (err) {
        statusEl.className = 'msg err';
        statusEl.textContent = String(err);
        if (!dryRun && pushBtn) { pushBtn.disabled = false; pushBtn.textContent = 'Push to Garmin'; }
      }
    }

    function appendChatMsg(role, htmlOrText, isHtml = false) {
      const box = document.getElementById('coach-reply');
      const div = document.createElement('div');
      div.className = 'chat-msg ' + role;
      const lbl = document.createElement('div');
      lbl.className = 'chat-role';
      lbl.textContent = role === 'user' ? 'You' : 'Orren';
      const body = document.createElement('div');
      body.className = 'chat-body';
      if (isHtml) body.innerHTML = htmlOrText;
      else body.textContent = htmlOrText;
      div.appendChild(lbl);
      div.appendChild(body);
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
      return body;
    }

    async function askCoach(evt) {
      evt.preventDefault();
      const input = document.getElementById('prompt');
      const promptText = input.value.trim();
      if (!promptText) return;
      const btn = document.getElementById('ask-btn');
      btn.disabled = true;
      btn.textContent = '...';
      input.value = '';

      appendChatMsg('user', promptText, false);
      const replyEl = appendChatMsg('coach', '<div class="typing-dots"><span></span><span></span><span></span></div>', true);
      const box = document.getElementById('coach-reply');
      try {
        const tone = getTonePrefs();
        const res = await fetchWithTimeout('/api/coach', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({
            prompt: promptText,
            skill_id: activeSkillId,
            history: chatHistory.slice(-6),
            tone_mode: tone.mode,
            tone_level: tone.level
          })
        });
        const text = await res.text();
        let data = {};
        try { data = JSON.parse(text); } catch (_) { data = { error: text || `HTTP ${res.status}` }; }
        const answer = data.reply || data.error || JSON.stringify(data, null, 2);
        replyEl.innerHTML = renderSafeMarkdown(answer);
        if (Array.isArray(data.workouts) && data.workouts.length) {
          renderWorkoutCards(replyEl, data.workouts);
        }
        if (typeof data.daily_chat_limit === 'number') {
          updateQuotaBadge(data.daily_chat_limit, data.daily_chat_used, data.used_byok);
        }
        if (data.reply) {
          chatHistory.push({ role: 'user', text: promptText }, { role: 'coach', text: data.reply });
        }
        box.scrollTop = box.scrollHeight;
      } finally {
        btn.disabled = false;
        btn.textContent = 'Send';
      }
    }

    function parseTimeSec(raw) {
      const parts = String(raw || '').trim().split(':').map(Number);
      if (parts.some(n => isNaN(n) || n < 0)) return 0;
      if (parts.length === 2) return parts[0] * 60 + parts[1];
      if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
      return 0;
    }

    function fmtTime(sec) {
      const s = Math.max(0, Math.round(sec));
      const h = Math.floor(s / 3600);
      const m = Math.floor((s % 3600) / 60);
      const rem = s % 60;
      if (h > 0) return `${h}:${String(m).padStart(2, '0')}:${String(rem).padStart(2, '0')}`;
      return `${m}:${String(rem).padStart(2, '0')}`;
    }

    function vo2FromVelocity(v) {
      return -4.60 + 0.182258 * v + 0.000104 * v * v;
    }

    function pctVo2Max(tMin) {
      return 0.8 + 0.1894393 * Math.exp(-0.012778 * tMin) + 0.2989558 * Math.exp(-0.1932605 * tMin);
    }

    function velocityFromVo2(vo2) {
      const a = 0.000104, b = 0.182258, c = -4.60 - vo2;
      return (-b + Math.sqrt(b * b - 4 * a * c)) / (2 * a);
    }

    function solveRaceTimeMin(vdot, distM) {
      let lo = 1.0, hi = 600.0;
      for (let i = 0; i < 40; i++) {
        const mid = (lo + hi) / 2;
        const est = vo2FromVelocity(distM / mid) / pctVo2Max(mid);
        if (est > vdot) lo = mid; else hi = mid;
      }
      return (lo + hi) / 2;
    }

    function calcVdot() {
      const out = document.getElementById('vdot-out');
      if (!out) return;
      const distM = parseFloat(document.getElementById('vdot-dist').value) || 5000;
      const sec = parseTimeSec(document.getElementById('vdot-time').value);
      if (sec < 60) {
        out.innerHTML = '<div class="calc-out">Enter a valid race time (e.g. 18:30 or 3:05:00).</div>';
        return;
      }
      const tMin = sec / 60.0;
      const vdot = vo2FromVelocity(distM / tMin) / pctVo2Max(tMin);
      const vdotRound = Math.round(vdot * 10) / 10;

      const races = [
        ['Mile', 1609.344],
        ['5K', 5000],
        ['10K', 10000],
        ['Half Marathon', 21097.5],
        ['Marathon', 42195]
      ];
      const raceRows = races.map(([name, d]) => {
        const rm = solveRaceTimeMin(vdot, d);
        const pMi = (rm * 60) / (d / 1609.344);
        const pKm = (rm * 60) / (d / 1000);
        return `<tr><td><strong>${name}</strong></td><td class="mono">${fmtTime(rm * 60)}</td><td class="mono">${fmtTime(pMi)}/mi</td><td class="mono">${fmtTime(pKm)}/km</td></tr>`;
      }).join('');

      const paces = [
        ['Easy (E)', 0.65, 0.78],
        ['Marathon (M)', 0.80, 0.84],
        ['Threshold (T)', 0.88, 0.88],
        ['Interval (I)', 0.98, 1.00],
        ['Repetition (R)', 1.05, 1.10]
      ];
      const paceRows = paces.map(([label, loF, hiF]) => {
        const vLo = velocityFromVo2(vdot * loF);
        const vHi = velocityFromVo2(vdot * hiF);
        const miHi = 1609.344 / vLo * 60;
        const miLo = 1609.344 / vHi * 60;
        const kmHi = 1000 / vLo * 60;
        const kmLo = 1000 / vHi * 60;
        const miStr = loF === hiF ? `${fmtTime(miLo)}/mi` : `${fmtTime(miLo)}–${fmtTime(miHi)}/mi`;
        const kmStr = loF === hiF ? `${fmtTime(kmLo)}/km` : `${fmtTime(kmLo)}–${fmtTime(kmHi)}/km`;
        return `<tr><td><strong>${label}</strong></td><td class="mono">${miStr}</td><td class="mono">${kmStr}</td></tr>`;
      }).join('');

      out.innerHTML = `
        <div><span class="vdot-score mono">Estimated VDOT: ${vdotRound}</span></div>
        <table class="vdot-table">
          <thead><tr><th>Equivalent Race</th><th>Time</th><th>Pace / mi</th><th>Pace / km</th></tr></thead>
          <tbody>${raceRows}</tbody>
        </table>
        <table class="vdot-table">
          <thead><tr><th>Training Zone</th><th>Pace / mi</th><th>Pace / km</th></tr></thead>
          <tbody>${paceRows}</tbody>
        </table>
      `;
    }

    syncPrefCheckboxes();
    renderToneUI();
    calcFuel();
    calcVdot();
    refreshHealth();
  </script>
</body>
</html>
"""


_WORKOUT_BLOCK_RE = re.compile(r"```garmin-workout\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)


def _extract_workout_specs(reply_text: str) -> tuple[str, list[dict[str, Any]]]:
    """Extract and validate any ```garmin-workout JSON blocks from a coach reply."""
    workouts: list[dict[str, Any]] = []

    def _replace(match: re.Match[str]) -> str:
        raw_json = match.group(1)
        try:
            parsed = json.loads(raw_json)
            if not isinstance(parsed, dict):
                return match.group(0)
            schedule_date = parsed.pop("schedule_date", None)
            spec = WorkoutSpec.model_validate(parsed)
            workouts.append(
                {
                    "workout": spec.model_dump(mode="json"),
                    "schedule_date": str(schedule_date) if schedule_date else None,
                }
            )
            return ""
        except Exception:
            return match.group(0)

    cleaned = _WORKOUT_BLOCK_RE.sub(_replace, reply_text).strip()
    return cleaned or reply_text, workouts


def create_web_app(
    settings: Settings,
    connector: GarminConnector | None = None,
    *,
    user_store: EncryptedUserStore | None = None,
    genai_client_factory: Callable[[str], Any] | None = None,
    auth0_web: Auth0WebAuth | None = None,
) -> Starlette:
    """Create the Starlette browser UI application ('Cryptid Running's Coach: Orren')."""
    default_conn = connector or GarminConnector(settings)
    store = user_store or EncryptedUserStore(
        database_url=settings.database_url,
        encryption_key=settings.encryption_key,
    )
    client_factory = genai_client_factory or (lambda api_key: genai.Client(api_key=api_key))
    auth0_verifier: Auth0TokenVerifier | None = None
    if settings.mcp_auth_mode == "auth0" and settings.auth0_domain and settings.auth0_audience:
        auth0_verifier = Auth0TokenVerifier(settings.auth0_domain, settings.auth0_audience)
    auth0_web_client: Auth0WebAuth | None = auth0_web
    if auth0_web_client is None and settings.auth0_web_login_enabled:
        assert settings.auth0_domain and settings.auth0_client_id and settings.auth0_client_secret and settings.auth0_secret
        auth0_web_client = Auth0WebAuth(
            domain=settings.auth0_domain,
            client_id=settings.auth0_client_id,
            client_secret=settings.auth0_client_secret,
            secret=settings.auth0_secret,
            redirect_uri=settings.auth0_redirect_uri,
            public_url=settings.mcp_public_url,
        )
    daily_chat_counts: dict[tuple[str, str], int] = {}
    pending_mfa_clients: dict[str, GarminWebClient] = {}

    async def _get_auth0_user(request: Request) -> dict[str, Any] | None:
        if auth0_web_client is None:
            return None
        return await auth0_web_client.get_user(request)

    async def _resolve_user_id(request: Request) -> str:
        auth_header = request.headers.get("authorization", "")
        if auth0_verifier is not None and auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()
            verified = await auth0_verifier.verify_token(token)
            if verified is not None:
                return verified.subject or verified.client_id
        auth0_user = await _get_auth0_user(request)
        if auth0_user and auth0_user.get("sub"):
            return str(auth0_user["sub"])
        if auth0_web_client is not None and settings.alpha_mode:
            return "anonymous"
        explicit = request.headers.get("x-user-id")
        if explicit:
            return explicit
        cookie_uid = request.cookies.get("orren_uid")
        if cookie_uid:
            return cookie_uid
        if hasattr(request.state, "orren_uid") and request.state.orren_uid:
            return str(request.state.orren_uid)
        return "default"

    _load_persisted_jwt, _save_persisted_jwt = store.garmin_jwt_callbacks()

    def _is_sample_mode(user_id: str) -> bool:
        item = store.get_oauth_item("sample_mode", user_id)
        return bool(item and item.get("enabled"))

    def _set_sample_mode(user_id: str, enabled: bool) -> None:
        store.put_oauth_item("sample_mode", user_id, {"enabled": bool(enabled)})

    def _extract_plan_patch(raw_text: str) -> tuple[str, dict[str, Any] | None]:
        match = re.search(r"```plan_patch\s*\n(.*?)\n```", raw_text, flags=re.DOTALL | re.IGNORECASE)
        if not match:
            return raw_text, None
        try:
            parsed = json.loads(match.group(1).strip())
        except Exception:
            return raw_text, None
        if not isinstance(parsed, dict):
            return raw_text, None
        cleaned = (raw_text[: match.start()] + raw_text[match.end() :]).strip()
        return cleaned, parsed

    def _load_or_seed_planner_state(user_id: str) -> dict[str, Any]:
        saved = store.get_oauth_item("planning_dashboard", user_id)
        if isinstance(saved, dict) and saved.get("daily_log"):
            return saved
        stored = store.get(user_id)
        race_name = "Goal Race"
        race_date: str | None = None
        distance = "Marathon"
        if stored and getattr(stored, "training_cycles_json", None):
            try:
                cycles = json.loads(stored.training_cycles_json)
                if isinstance(cycles, list) and cycles:
                    a_race = next((c for c in cycles if str(c.get("priority", "")).upper() == "A"), cycles[0])
                    race_name = str(a_race.get("name") or race_name)
                    race_date = a_race.get("race_date") or a_race.get("date") or None
                    distance = str(a_race.get("distance") or distance)
            except Exception:
                pass
        state = build_default_planner_state(race_name=race_name, race_date=race_date, distance=distance)
        store.put_oauth_item("planning_dashboard", user_id, state)
        return state

    def _planner_response_payload(user_id: str, state: dict[str, Any]) -> dict[str, Any]:
        conn = _connector_for_user(user_id)
        garmin_ok = conn.personal_client is not None or conn.web_client.is_authenticated
        garmin_web_connected = bool(conn.web_client.is_authenticated)
        use_sample = _is_sample_mode(user_id) and not garmin_ok
        activities: list[dict[str, Any]] = []
        debrief: dict[str, Any] | None = None
        if use_sample:
            from datetime import datetime, timezone

            today_str = datetime.now(timezone.utc).date().isoformat()
            activities = get_sample_activities()
            debrief = build_post_run_debrief(
                activities,
                sleep=get_sample_sleep(today_str),
                hrv=get_sample_hrv(today_str),
                training_readiness=get_sample_training_readiness(today_str),
                last_rpe=None,
            )
        elif garmin_ok:
            try:
                resp = conn.get_activities(start=0, limit=30)
                if isinstance(resp, dict) and isinstance(resp.get("data"), list):
                    activities = resp["data"]
            except Exception:
                pass
        display_state = merge_activities_into_daily_log(state, activities)
        meta = display_state.get("meta") or {}
        distance = str(meta.get("distance") or "Marathon")
        hr_zones = compute_karvonen_zones(int(meta.get("rhr") or 48), int(meta.get("max_hr") or 182))
        pace_hints = derive_pace_hints(activities)
        for row in display_state.get("daily_log") or []:
            row.update(
                classify_workout_day(
                    str(row.get("planned") or ""),
                    hr_zones=hr_zones,
                    distance=distance,
                    pace_hints=pace_hints,
                )
            )
        schedule_weeks = derive_schedule_weeks(display_state)
        stored = store.get(user_id)
        cycles: list[dict[str, Any]] = []
        if stored and getattr(stored, "training_cycles_json", None):
            try:
                parsed_cycles = json.loads(stored.training_cycles_json)
                if isinstance(parsed_cycles, list):
                    cycles = parsed_cycles
            except Exception:
                cycles = []
        attach_cycle_races_to_weeks(schedule_weeks, cycles)
        red_flag = compute_rhr_red_flag(display_state)
        command_strip = build_command_strip_summary(
            display_state,
            schedule_weeks,
            hr_zones,
            red_flag,
            debrief=debrief,
        )
        dial_back_suggestion = build_dial_back_patch(display_state, command_strip, red_flag)
        recent_weekly_miles = estimate_recent_weekly_miles(activities)
        return {
            "state": display_state,
            "schedule_weeks": schedule_weeks,
            "hr_zones": hr_zones,
            "red_flag": red_flag,
            "command_strip": command_strip,
            "dial_back_suggestion": dial_back_suggestion,
            "wizard_defaults": {
                "recent_weekly_miles": recent_weekly_miles,
                "rhr": int(meta.get("rhr") or 48),
                "max_hr": int(meta.get("max_hr") or 182),
                "race_name": meta.get("race_name") or "Goal Race",
                "race_date": meta.get("race_date"),
                "distance": distance,
                "plan_config": meta.get("plan_config") or {},
            },
            "garmin_web_connected": garmin_web_connected,
            "sample_mode": use_sample,
        }

    async def planner_page(_request: Request) -> HTMLResponse:
        return HTMLResponse(PLANNER_HTML)

    async def get_planner_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        state = _load_or_seed_planner_state(user_id)
        return JSONResponse(_planner_response_payload(user_id, state))

    async def save_planner_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        body = await request.json()
        state = _load_or_seed_planner_state(user_id)
        updated, applied = apply_plan_patch(state, body if isinstance(body, dict) else {})
        store.put_oauth_item("planning_dashboard", user_id, updated)
        payload = _planner_response_payload(user_id, updated)
        payload["applied"] = applied
        return JSONResponse(payload)

    async def generate_planner_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        body = await request.json()
        if not isinstance(body, dict):
            return JSONResponse({"error": "JSON object body is required"}, status_code=400)
        existing_state = store.get_oauth_item("planning_dashboard", user_id)
        if not isinstance(existing_state, dict):
            existing_state = None
        existing_meta = (existing_state or {}).get("meta") or {}

        weeks_raw = body.get("weeks")
        weeks_val: int | None = None
        if weeks_raw not in (None, ""):
            try:
                weeks_val = int(weeks_raw)
            except (TypeError, ValueError):
                return JSONResponse({"error": "weeks must be an integer between 4 and 24"}, status_code=400)

        try:
            starting_miles = float(body.get("starting_weekly_miles", 20.0))
        except (TypeError, ValueError):
            starting_miles = 20.0
        try:
            run_days = int(body.get("run_days_per_week", 4))
        except (TypeError, ValueError):
            run_days = 4
        try:
            long_day = int(body.get("long_run_day", 5))
        except (TypeError, ValueError):
            long_day = 5
        try:
            qual_day = int(body.get("quality_day", 3))
        except (TypeError, ValueError):
            qual_day = 3
        try:
            rhr_val = int(body.get("rhr", existing_meta.get("rhr") or 48))
        except (TypeError, ValueError):
            rhr_val = 48
        try:
            max_hr_val = int(body.get("max_hr", existing_meta.get("max_hr") or 182))
        except (TypeError, ValueError):
            max_hr_val = 182

        generated = generate_personalized_plan(
            race_name=str(body.get("race_name") or "").strip() or "Goal Race",
            race_date=str(body.get("race_date") or "").strip() or None,
            distance=str(body.get("distance") or "Marathon"),
            weeks=weeks_val,
            starting_weekly_miles=starting_miles,
            goal_focus=str(body.get("goal_focus") or "pr"),
            run_days_per_week=run_days,
            long_run_day=long_day,
            quality_day=qual_day,
            include_strength=bool(body.get("include_strength", True)),
            include_cross_training=bool(body.get("include_cross_training", True)),
            rhr=rhr_val,
            max_hr=max_hr_val,
            existing_state=existing_state,
            preserve_logged_actuals=bool(body.get("preserve_logged_actuals", True)),
        )

        if bool(body.get("preview_only", False)):
            g_meta = generated.get("meta") or {}
            g_dist = str(g_meta.get("distance") or "Marathon")
            hr_zones = compute_karvonen_zones(int(g_meta.get("rhr") or 48), int(g_meta.get("max_hr") or 182))
            sched = derive_schedule_weeks(generated)
            phase_counts: list[dict[str, Any]] = []
            for w in sched:
                if phase_counts and phase_counts[-1]["phase_key"] == w["phase_key"]:
                    phase_counts[-1]["weeks"] += 1
                else:
                    phase_counts.append({"phase": w["phase"], "phase_key": w["phase_key"], "weeks": 1})
            targets = [int(w.get("target_miles") or 0) for w in sched]
            week1_rows = []
            for r in (generated.get("daily_log") or [])[:7]:
                info = classify_workout_day(str(r.get("planned") or ""), hr_zones=hr_zones, distance=g_dist)
                week1_rows.append(
                    {
                        "day": r.get("day"),
                        "date": r.get("date"),
                        "planned": r.get("planned"),
                        "category": info["category"],
                        "category_label": info["category_label"],
                        "hr_target": info["hr_target"],
                    }
                )
            return JSONResponse(
                {
                    "preview": True,
                    "meta": g_meta,
                    "total_weeks": len(sched),
                    "start_miles": targets[0] if targets else 0,
                    "peak_miles": max(targets) if targets else 0,
                    "phase_summary": phase_counts,
                    "week1_days": week1_rows,
                }
            )

        store.put_oauth_item("planning_dashboard", user_id, generated)

        # Sync A-race back to training_cycles_json while preserving existing B/C races.
        g_meta = generated.get("meta") or {}
        if bool(body.get("sync_a_race", True)) and g_meta.get("distance") != "General Base" and g_meta.get("race_name"):
            existing_creds = store.get(user_id) or UserCredentials(user_id=user_id)
            cycles: list[dict[str, Any]] = []
            if existing_creds.training_cycles_json:
                try:
                    loaded = json.loads(existing_creds.training_cycles_json)
                    if isinstance(loaded, list):
                        cycles = loaded
                except Exception:
                    cycles = []
            a_idx = next((i for i, c in enumerate(cycles) if str(c.get("priority", "")).upper() == "A"), None)
            new_name = str(g_meta["race_name"]).strip()
            slug = re.sub(r"[^a-z0-9]+", "-", new_name.lower()).strip("-")[:32] or "goal-race"
            if a_idx is not None:
                cycles[a_idx] = {
                    **cycles[a_idx],
                    "name": new_name,
                    "priority": "A",
                    "distance": g_meta.get("distance"),
                    "race_date": g_meta.get("race_date"),
                }
            else:
                cycles.insert(
                    0,
                    {
                        "id": f"{slug}-a",
                        "name": new_name,
                        "priority": "A",
                        "distance": g_meta.get("distance"),
                        "race_date": g_meta.get("race_date"),
                        "website_url": None,
                        "blocks": [],
                    },
                )
            existing_creds.training_cycles_json = json.dumps(cycles)
            store.save(existing_creds)

        payload = _planner_response_payload(user_id, generated)
        payload["generated"] = True
        return JSONResponse(payload)

    async def reset_planner_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        stored = store.get(user_id)
        race_name, race_date, distance = "Goal Race", None, "Marathon"
        if stored and getattr(stored, "training_cycles_json", None):
            try:
                cycles = json.loads(stored.training_cycles_json)
                if isinstance(cycles, list) and cycles:
                    a_race = next((c for c in cycles if str(c.get("priority", "")).upper() == "A"), cycles[0])
                    race_name = str(a_race.get("name") or race_name)
                    race_date = a_race.get("race_date") or a_race.get("date") or None
                    distance = str(a_race.get("distance") or distance)
            except Exception:
                pass
        fresh = build_default_planner_state(race_name=race_name, race_date=race_date, distance=distance)
        store.put_oauth_item("planning_dashboard", user_id, fresh)
        return JSONResponse(_planner_response_payload(user_id, fresh))

    def _garmin_error_response(exc: Exception) -> JSONResponse:
        status_code = getattr(exc, "status_code", None)
        if status_code == 429 or "HTTP 429" in str(exc) or "429 Too Many Requests" in str(exc):
            retry_after = getattr(exc, "retry_after", None)
            payload: dict[str, Any] = {
                "error": "Garmin Connect rate-limited this request. Cooling down — please retry shortly.",
                "rate_limited": True,
            }
            if retry_after is not None:
                payload["retry_after"] = int(retry_after)
            return JSONResponse(payload, status_code=429)
        return JSONResponse({"error": str(exc)}, status_code=500)

    def _connector_for_user(user_id: str) -> GarminConnector:
        stored = store.get(user_id)
        if settings.alpha_mode:
            # Strict multi-user isolation: never fall back to the server owner's .env Garmin credentials
            user_settings = settings.model_copy(
                update={
                    "garmin_personal_api_key": stored.garmin_personal_api_key if stored else None,
                    "garmin_personal_api_key_expires_at": (
                        stored.garmin_personal_api_key_expires_at if stored else None
                    ),
                    "garmin_email": stored.garmin_email if stored else None,
                }
            )
            personal = (
                GarminPersonalAPIClient(
                    user_settings.garmin_personal_api_key,
                    jwt_loader=_load_persisted_jwt,
                    jwt_saver=_save_persisted_jwt,
                )
                if user_settings.garmin_personal_api_key
                else None
            )
            web = GarminWebClient(email=user_settings.garmin_email, persist_to_disk=False)
            if stored and stored.garmin_sso_tokens_json:
                web.load_session_tokens(stored.garmin_sso_tokens_json)
            return GarminConnector(
                user_settings,
                personal_client=personal,
                web_client=web,
                cache_scope=user_id,
            )

        if stored is None or (
            user_id == "default"
            and connector is not None
            and not stored.garmin_personal_api_key
            and not stored.garmin_sso_tokens_json
        ):
            return default_conn

        user_settings = settings.model_copy(
            update={
                "garmin_personal_api_key": stored.garmin_personal_api_key or settings.garmin_personal_api_key,
                "garmin_personal_api_key_expires_at": (
                    stored.garmin_personal_api_key_expires_at or settings.garmin_personal_api_key_expires_at
                ),
                "garmin_email": stored.garmin_email or settings.garmin_email,
            }
        )
        personal = (
            GarminPersonalAPIClient(
                user_settings.garmin_personal_api_key,
                jwt_loader=_load_persisted_jwt,
                jwt_saver=_save_persisted_jwt,
            )
            if user_settings.garmin_personal_api_key
            else None
        )
        if user_id == "default" and not stored.garmin_sso_tokens_json:
            web = default_conn.web_client
        else:
            web = GarminWebClient(email=user_settings.garmin_email, persist_to_disk=False)
            if stored.garmin_sso_tokens_json:
                web.load_session_tokens(stored.garmin_sso_tokens_json)
        return GarminConnector(user_settings, personal_client=personal, web_client=web, cache_scope=user_id)

    async def index(_request: Request) -> HTMLResponse:
        return HTMLResponse(INDEX_HTML)

    async def login_route(request: Request) -> Response:
        if auth0_web_client is None:
            return HTMLResponse(
                "<!DOCTYPE html><html lang='en'><body style='font-family:Inter,sans-serif;max-width:520px;margin:4rem auto;padding:1.5rem;'>"
                "<h2>Auth0 Login Not Configured</h2>"
                "<p>Set <code>AUTH0_DOMAIN</code>, <code>AUTH0_CLIENT_ID</code>, <code>AUTH0_CLIENT_SECRET</code>, and <code>AUTH0_SECRET</code> to enable Auth0 Universal Login.</p>"
                "<p><a href='/'>&larr; Back to Coach Orren</a></p></body></html>",
                status_code=503,
            )
        return await auth0_web_client.start_login(
            request,
            screen_hint=request.query_params.get("screen_hint"),
            return_to=request.query_params.get("return_to"),
            connection=request.query_params.get("connection"),
        )

    async def callback_route(request: Request) -> Response:
        if auth0_web_client is None:
            return HTMLResponse(
                "<!DOCTYPE html><html lang='en'><body style='font-family:Inter,sans-serif;max-width:520px;margin:4rem auto;padding:1.5rem;'>"
                "<h2>Auth0 Login Not Configured</h2><p><a href='/'>&larr; Back to Coach Orren</a></p></body></html>",
                status_code=503,
            )
        try:
            response, auth0_user = await auth0_web_client.complete_login_with_user(request)
            legacy_uid = request.cookies.get("orren_uid")
            if auth0_user and auth0_user.get("sub"):
                new_uid = str(auth0_user["sub"])
                if legacy_uid and legacy_uid != new_uid and store.get(new_uid) is None:
                    legacy_creds = store.get(legacy_uid)
                    if legacy_creds is not None:
                        store.save(legacy_creds.model_copy(update={"user_id": new_uid}))
                if legacy_uid:
                    response.delete_cookie("orren_uid", path="/")
            return response
        except Exception:
            return HTMLResponse(
                "<!DOCTYPE html><html lang='en'><body style='font-family:Inter,sans-serif;max-width:520px;margin:4rem auto;padding:1.5rem;'>"
                "<h2>Sign-In Error</h2>"
                "<p>We could not complete your sign-in session. It may have expired or been cancelled.</p>"
                "<p><a href='/login'>Try signing in again</a> &middot; <a href='/'>Back to Coach Orren</a></p>"
                "</body></html>",
                status_code=400,
            )

    async def logout_route(request: Request) -> Response:
        if auth0_web_client is None:
            return RedirectResponse(url="/", status_code=302)
        return await auth0_web_client.logout(request)

    async def profile_route(request: Request) -> Response:
        if auth0_web_client is None:
            return RedirectResponse(url="/", status_code=302)
        user = await _get_auth0_user(request)
        if user is None:
            return RedirectResponse(url="/login?return_to=/profile", status_code=302)
        if "application/json" in request.headers.get("accept", ""):
            return JSONResponse({"user": user})
        name = html.escape(str(user.get("name") or user.get("nickname") or "Runner"))
        email = html.escape(str(user.get("email") or ""))
        sub = html.escape(str(user.get("sub") or ""))
        picture = user.get("picture")
        img_html = ""
        if isinstance(picture, str) and picture.startswith(("https://", "http://")):
            img_html = f"<img src='{html.escape(picture, quote=True)}' alt='{name}' style='width:72px;height:72px;border-radius:50%;object-fit:cover;border:1px solid #e2e8f0;' />"
        return HTMLResponse(
            f"<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8' /><meta name='viewport' content='width=device-width,initial-scale=1.0' />"
            f"<title>Profile &mdash; Coach Orren</title></head>"
            f"<body style='font-family:Inter,-apple-system,sans-serif;background:#f3f5f9;color:#0f172a;margin:0;padding:2rem 1rem;'>"
            f"<main style='max-width:460px;margin:2rem auto;background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:1.75rem;box-shadow:0 8px 28px rgba(15,23,42,0.06);'>"
            f"<div style='display:flex;align-items:center;gap:1rem;margin-bottom:1.25rem;'>{img_html}<div>"
            f"<h1 style='margin:0;font-size:1.25rem;'>{name}</h1>"
            f"<p style='margin:0.2rem 0 0;color:#64748b;font-size:0.9rem;'>{email}</p></div></div>"
            f"<div style='display:flex;align-items:center;justify-content:space-between;gap:0.5rem;font-size:0.78rem;color:#64748b;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:0.5rem 0.7rem;'>"
            f"<span style='word-break:break-all;'>ID: <code id='profile-sub'>{sub}</code></span>"
            f"<button type='button' id='copy-id-btn' onclick=\"navigator.clipboard.writeText(document.getElementById('profile-sub').textContent).then(function(){{var b=document.getElementById('copy-id-btn');b.textContent='Copied!';setTimeout(function(){{b.textContent='Copy ID';}},1500);}});\" style='flex-shrink:0;background:#fff;color:#0f172a;border:1px solid #cbd5e1;border-radius:6px;padding:0.25rem 0.55rem;font-size:0.74rem;font-weight:600;cursor:pointer;'>Copy ID</button>"
            f"</div>"
            f"<div style='display:flex;gap:0.6rem;margin-top:1.25rem;'>"
            f"<a href='/' style='text-decoration:none;background:#2563eb;color:#fff;padding:0.5rem 1rem;border-radius:9px;font-weight:600;font-size:0.88rem;'>Back to Orren</a>"
            f"<a href='/logout' style='text-decoration:none;background:#fff;color:#0f172a;border:1px solid #cbd5e1;padding:0.5rem 1rem;border-radius:9px;font-weight:600;font-size:0.88rem;'>Log Out</a>"
            f"</div></main></body></html>"
        )

    async def me_endpoint(request: Request) -> JSONResponse:
        user = await _get_auth0_user(request)
        return JSONResponse(
            {
                "auth0_web_enabled": bool(auth0_web_client is not None),
                "authenticated": bool(user is not None),
                "user": user,
            }
        )

    async def health(request: Request) -> JSONResponse:
        from datetime import datetime, timezone

        auth0_user = await _get_auth0_user(request)
        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        stored = store.get(user_id)
        garmin_ok = conn.personal_client is not None or conn.web_client.is_authenticated
        has_byok = bool(stored and stored.gemini_api_key)
        gemini_ok = has_byok or bool(settings.gemini_api_key)
        today_key = (user_id, datetime.now(timezone.utc).date().isoformat())
        used = daily_chat_counts.get(today_key, 0)
        remaining = max(0, settings.daily_chat_limit - used) if (settings.daily_chat_limit > 0 and not has_byok) else None
        raw_email = (stored.garmin_email if stored and stored.garmin_email else conn.settings.garmin_email) or ""
        display_name = raw_email.split("@")[0] if "@" in raw_email else (raw_email or None)
        if not display_name and stored and stored.garmin_display_name:
            display_name = stored.garmin_display_name
        user_name = display_name or ("Garmin User" if garmin_ok else None)
        last_synced = (stored.updated_at if stored and stored.updated_at else datetime.now(timezone.utc).isoformat()) if garmin_ok else None
        return JSONResponse(
            {
                "status": "ok",
                "service": "Cryptid Running's Coach: Orren",
                "user_id": user_id,
                "is_owner": _is_owner_request(request, user_id),
                "garmin_email": raw_email or None,
                "garmin_user_name": user_name,
                "last_synced_at": last_synced,
                "garmin_api_ok": garmin_ok,
                "gemini_api_ok": gemini_ok,
                "has_byok_gemini_key": has_byok,
                "daily_chat_limit": settings.daily_chat_limit,
                "daily_chat_used": used,
                "daily_chat_remaining": remaining,
                "alpha_mode": settings.alpha_mode,
                "mcp_code_mode": settings.mcp_code_mode,
                "auth0_configured": bool(settings.auth0_domain and settings.auth0_audience),
                "auth0_web_login_enabled": bool(auth0_web_client is not None),
                "auth0_authenticated": bool(auth0_user is not None),
                "auth0_user": auth0_user,
                "auth0_google_connection": settings.auth0_google_connection or None,
                "personal_api_configured": conn.personal_client is not None,
                "web_sso_authenticated": conn.web_client.is_authenticated,
                "sample_mode": _is_sample_mode(user_id) and not garmin_ok,
                "gemini_model": settings.gemini_model,
                "api_key_warning": conn.settings.api_key_expiration_warning(),
            }
        )

    async def sample_mode_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        body = await request.json()
        enabled = bool(body.get("enabled"))
        _set_sample_mode(user_id, enabled)
        return JSONResponse({"sample_mode": enabled})

    async def get_credentials(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        creds = store.get(user_id)
        if creds is None:
            return JSONResponse({"user_id": user_id, "configured": False})
        return JSONResponse({"configured": True, **creds.public_summary()})

    async def save_credentials(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        body = await request.json()
        existing = store.get(user_id) or UserCredentials(user_id=user_id)
        api_key = body.get("garmin_personal_api_key")
        verified_display_name: str | None = None
        if api_key is not None and str(api_key).strip():
            clean_key = str(api_key).strip()
            existing.garmin_personal_api_key = clean_key
            try:
                probe = GarminPersonalAPIClient(
                    clean_key,
                    jwt_loader=_load_persisted_jwt,
                    jwt_saver=_save_persisted_jwt,
                )
                prof = probe.get_user_settings()
                if isinstance(prof, dict):
                    dn = prof.get("displayName") or prof.get("userName")
                    if dn:
                        verified_display_name = str(dn)
                        existing.garmin_display_name = verified_display_name
            except Exception:
                pass
        if "garmin_personal_api_key_expires_at" in body:
            existing.garmin_personal_api_key_expires_at = body["garmin_personal_api_key_expires_at"] or None
        if "garmin_email" in body and body["garmin_email"]:
            existing.garmin_email = str(body["garmin_email"]).strip()
        if body.get("clear_gemini_api_key"):
            existing.gemini_api_key = None
        elif body.get("gemini_api_key") is not None and str(body["gemini_api_key"]).strip():
            existing.gemini_api_key = str(body["gemini_api_key"]).strip()
        if (api_key is not None and str(api_key).strip()) or existing.garmin_personal_api_key:
            _set_sample_mode(user_id, False)
        store.save(existing)
        return JSONResponse(
            {
                "status": "saved",
                "garmin_display_name": verified_display_name or existing.garmin_display_name,
                **existing.public_summary(),
            }
        )

    async def auth_login(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        body = await request.json()
        email = str(body.get("email") or "").strip()
        password = str(body.get("password") or "")
        if not email or not password:
            return JSONResponse({"error": "email and password are required"}, status_code=400)
        web_client = conn.web_client
        try:
            result = web_client.start_browser_login(email, password)
            if result.get("status") == "mfa_required":
                pending_mfa_clients[user_id] = web_client
            elif result.get("status") == "authenticated":
                pending_mfa_clients.pop(user_id, None)
                existing = store.get(user_id) or UserCredentials(user_id=user_id)
                existing.garmin_email = email
                if hasattr(web_client, "dump_session_tokens"):
                    tokens_json = web_client.dump_session_tokens()
                    if isinstance(tokens_json, str) and tokens_json:
                        existing.garmin_sso_tokens_json = tokens_json
                _set_sample_mode(user_id, False)
                store.save(existing)
            return JSONResponse(result)
        except Exception as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def auth_mfa(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        web_client = pending_mfa_clients.get(user_id) or _connector_for_user(user_id).web_client
        body = await request.json()
        code = str(body.get("code") or "").strip()
        if not code:
            return JSONResponse({"error": "code is required"}, status_code=400)
        try:
            result = web_client.complete_mfa(code)
            if result.get("status") == "authenticated":
                pending_mfa_clients.pop(user_id, None)
                existing = store.get(user_id) or UserCredentials(user_id=user_id)
                pending_email = getattr(web_client, "_pending_mfa_email", None)
                client_email = getattr(web_client, "email", None)
                if isinstance(pending_email, str) and pending_email:
                    existing.garmin_email = pending_email
                elif isinstance(client_email, str) and client_email:
                    existing.garmin_email = client_email
                if hasattr(web_client, "dump_session_tokens"):
                    tokens_json = web_client.dump_session_tokens()
                    if isinstance(tokens_json, str) and tokens_json:
                        existing.garmin_sso_tokens_json = tokens_json
                _set_sample_mode(user_id, False)
                store.save(existing)
            return JSONResponse(result)
        except Exception as exc:
            return JSONResponse({"error": str(exc)}, status_code=400)

    async def analytics_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        limit = int(request.query_params.get("limit", "100"))
        try:
            resp = conn.get_activities(start=0, limit=limit)
            summary = analyze_running_history(resp.get("data") or [])
            return JSONResponse(summary)
        except Exception as exc:
            return _garmin_error_response(exc)

    async def year_in_sport_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        limit = int(request.query_params.get("limit", "300"))
        year_param = request.query_params.get("year")
        year = int(year_param) if year_param else None
        try:
            resp = conn.get_activities(start=0, limit=limit)
            report = build_year_in_sport(resp.get("data") or [], year=year)
            return JSONResponse(report)
        except Exception as exc:
            return _garmin_error_response(exc)

    async def rpg_stats_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        limit = int(request.query_params.get("limit", "300"))
        try:
            resp = conn.get_activities(start=0, limit=limit)
            stats = build_rpg_stats(resp.get("data") or [])
            return JSONResponse(stats)
        except Exception as exc:
            return _garmin_error_response(exc)

    async def runner_profile_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        limit = int(request.query_params.get("limit", "100"))
        garmin_ok = conn.personal_client is not None or conn.web_client.is_authenticated
        use_sample = _is_sample_mode(user_id) and not garmin_ok
        try:
            if use_sample:
                activities = get_sample_activities()
            else:
                resp = conn.get_activities(start=0, limit=limit)
                activities = resp.get("data") or []
            summary = analyze_running_history(activities)
            total_elev = round(sum(v["elevation_gain_m"] for v in summary["yearly_rollups"].values()), 1)
            longest_km = (summary["longest_run"] or {}).get("distance_km", 0.0)
            weekly_items = list(summary["weekly_rollups"].items())[-8:]
            weekly_series = [
                {"week": wk, "distance_mi": vals["distance_mi"], "distance_km": vals["distance_km"]}
                for wk, vals in weekly_items
            ]
            return JSONResponse(
                {
                    "total_runs": summary["total_runs"],
                    "weekly_avg_km": summary["weekly_averages"]["avg_distance_km"],
                    "weekly_avg_mi": summary["weekly_averages"]["avg_distance_mi"],
                    "weekly_series": weekly_series,
                    "longest_run_km": longest_km,
                    "longest_run_mi": round(longest_km * 0.621371, 2),
                    "total_elevation_m": total_elev,
                    "peak_vo2_max": summary["vo2_max"]["peak"],
                    "avg_efficiency": summary["aerobic_efficiency"]["average_ef"],
                    "best_efforts": summary["best_efforts"],
                    "sample_mode": use_sample,
                }
            )
        except Exception as exc:
            return _garmin_error_response(exc)

    def _is_owner_request(request: Request, user_id: str) -> bool:
        if settings.admin_token:
            supplied = request.headers.get("x-admin-token", "")
            if supplied and hmac.compare_digest(supplied, settings.admin_token):
                return True
        if settings.admin_user_ids_list and user_id in settings.admin_user_ids_list:
            return True
        if (
            not settings.alpha_mode
            and not settings.admin_token
            and not settings.admin_user_ids_list
            and user_id == "default"
        ):
            return True
        return False

    DEFAULT_CYCLES: list[dict[str, Any]] = []

    POPULAR_RACES: list[dict[str, str]] = [
        {"name": "Boston Marathon", "distance": "Marathon", "website_url": "https://www.baa.org/races/boston-marathon", "location": "Boston, MA", "race_date": "2027-04-19"},
        {"name": "Chicago Marathon", "distance": "Marathon", "website_url": "https://www.chicagomarathon.com", "location": "Chicago, IL", "race_date": "2027-10-10"},
        {"name": "New York City Marathon", "distance": "Marathon", "website_url": "https://www.nyrr.org/tcsnycmarathon", "location": "New York, NY", "race_date": "2027-11-07"},
        {"name": "Berlin Marathon", "distance": "Marathon", "website_url": "https://www.bmw-berlin-marathon.com", "location": "Berlin, DE", "race_date": "2027-09-26"},
        {"name": "London Marathon", "distance": "Marathon", "website_url": "https://www.londonmarathonevents.co.uk/london-marathon", "location": "London, UK", "race_date": "2027-04-25"},
        {"name": "Tokyo Marathon", "distance": "Marathon", "website_url": "https://www.marathon.tokyo", "location": "Tokyo, JP", "race_date": "2027-03-07"},
        {"name": "Marine Corps Marathon", "distance": "Marathon", "website_url": "https://www.marinemarathon.com", "location": "Arlington, VA", "race_date": "2027-10-31"},
        {"name": "Philadelphia Marathon", "distance": "Marathon", "website_url": "https://www.philadelphiamarathon.com", "location": "Philadelphia, PA", "race_date": "2027-11-21"},
        {"name": "Richmond Marathon", "distance": "Marathon", "website_url": "https://www.richmondmarathon.org", "location": "Richmond, VA", "race_date": "2027-11-13"},
        {"name": "Houston Marathon", "distance": "Marathon", "website_url": "https://www.chevronhoustonmarathon.com", "location": "Houston, TX", "race_date": "2027-01-17"},
        {"name": "Grandma's Marathon", "distance": "Marathon", "website_url": "https://grandmasmarathon.com", "location": "Duluth, MN", "race_date": "2027-06-19"},
        {"name": "Twin Cities Marathon", "distance": "Marathon", "website_url": "https://www.tcmevents.org", "location": "Minneapolis, MN", "race_date": "2027-10-03"},
        {"name": "California International Marathon (CIM)", "distance": "Marathon", "website_url": "https://runsra.org/california-international-marathon", "location": "Sacramento, CA", "race_date": "2027-12-05"},
        {"name": "Eugene Marathon", "distance": "Marathon", "website_url": "https://www.eugenemarathon.com", "location": "Eugene, OR", "race_date": "2027-04-25"},
        {"name": "NYC Half Marathon", "distance": "Half Marathon", "website_url": "https://www.nyrr.org/races/unitedairlinesnychalf", "location": "New York, NY", "race_date": "2027-03-21"},
        {"name": "Brooklyn Half Marathon", "distance": "Half Marathon", "website_url": "https://www.nyrr.org/races/rbcbrooklynhalf", "location": "Brooklyn, NY", "race_date": "2027-05-15"},
        {"name": "City of Oaks Marathon", "distance": "Marathon", "website_url": "https://www.cityofoaksmarathon.com", "location": "Raleigh, NC", "race_date": "2027-11-07"},
        {"name": "Charlotte Marathon", "distance": "Marathon", "website_url": "https://runcharlotte.com", "location": "Charlotte, NC", "race_date": "2027-11-13"},
        {"name": "Western States 100", "distance": "100 Mile", "website_url": "https://www.wser.org", "location": "Olympic Valley, CA", "race_date": "2027-06-26"},
        {"name": "UTMB Mont-Blanc", "distance": "100 Mile", "website_url": "https://montblanc.utmb.world", "location": "Chamonix, FR", "race_date": "2027-08-27"},
        {"name": "Leadville Trail 100 Run", "distance": "100 Mile", "website_url": "https://www.leadvilleraceseries.com", "location": "Leadville, CO", "race_date": "2027-08-21"},
        {"name": "Black Canyon 100K", "distance": "100K", "website_url": "https://www.aravaiparunning.com/black-canyon-ultras", "location": "Mayer, AZ", "race_date": "2027-02-13"},
        {"name": "Javelina Jundred", "distance": "100 Mile", "website_url": "https://www.aravaiparunning.com/javelina-jundred", "location": "Fountain Hills, AZ", "race_date": "2027-10-30"},
        {"name": "Peachtree Road Race 10K", "distance": "10K", "website_url": "https://www.atlantatrackclub.org/peachtree", "location": "Atlanta, GA", "race_date": "2027-07-04"},
        {"name": "Cooper River Bridge Run 10K", "distance": "10K", "website_url": "https://bridgerun.com", "location": "Charleston, SC", "race_date": "2027-04-03"},
        {"name": "BolderBOULDER 10K", "distance": "10K", "website_url": "https://www.bolderboulder.com", "location": "Boulder, CO", "race_date": "2027-05-31"},
    ]

    async def race_lookup_endpoint(request: Request) -> JSONResponse:
        q = str(request.query_params.get("q") or "").strip().lower()
        if len(q) < 2:
            return JSONResponse({"results": []})
        terms = q.split()
        scored: list[tuple[int, dict[str, str]]] = []
        for race in POPULAR_RACES:
            haystack = f"{race['name']} {race['distance']} {race.get('location', '')}".lower()
            if all(t in haystack for t in terms):
                score = 2 if race["name"].lower().startswith(q) else 1
                scored.append((score, race))
        scored.sort(key=lambda item: (-item[0], item[1]["name"]))
        return JSONResponse({"results": [r for _, r in scored[:8]]})

    async def get_workout_library(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        creds = store.get(user_id)
        personal: list[dict[str, Any]] = []
        if creds and creds.workout_library_json:
            try:
                parsed = json.loads(creds.workout_library_json)
                if isinstance(parsed, list):
                    personal = parsed
            except Exception:
                pass
        return JSONResponse({"workouts": get_merged_workout_library(personal)})

    async def save_workout_library_item(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        body = await request.json()
        title = str(body.get("title") or "").strip()
        if not title:
            return JSONResponse({"error": "title is required"}, status_code=400)
        wtype = str(body.get("type") or "threshold").strip().lower()
        if wtype not in WORKOUT_TYPE_LABELS:
            wtype = "threshold"
        notes = str(body.get("notes") or "").strip()
        sport = str(body.get("sport") or "running").strip() or "running"
        editor = body.get("editor") if isinstance(body.get("editor"), dict) else {}
        try:
            spec_dict = build_workout_spec_from_editor(title, notes, editor, sport=sport)
            WorkoutSpec.model_validate(spec_dict)
        except Exception as exc:
            return JSONResponse({"error": f"Invalid workout spec: {exc}"}, status_code=400)

        existing = store.get(user_id) or UserCredentials(user_id=user_id)
        personal: list[dict[str, Any]] = []
        if existing.workout_library_json:
            try:
                parsed = json.loads(existing.workout_library_json)
                if isinstance(parsed, list):
                    personal = parsed
            except Exception:
                pass
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:28] or "workout"
        item_id = f"user-{slug}-{len(personal) + 1}"
        new_item = {
            "id": item_id,
            "title": title,
            "type": wtype,
            "type_label": WORKOUT_TYPE_LABELS[wtype],
            "source": "personal",
            "duration_min": compute_duration_minutes(editor),
            "notes": notes,
            "sport": sport,
            "editor": editor,
            "workout": spec_dict,
        }
        personal.append(new_item)
        existing.workout_library_json = json.dumps(personal)
        store.save(existing)
        return JSONResponse(
            {
                "status": "saved",
                "workout": new_item,
                "workouts": get_merged_workout_library(personal),
            }
        )

    async def delete_workout_library_item(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        workout_id = request.path_params.get("workout_id", "")
        existing = store.get(user_id) or UserCredentials(user_id=user_id)
        personal: list[dict[str, Any]] = []
        if existing.workout_library_json:
            try:
                parsed = json.loads(existing.workout_library_json)
                if isinstance(parsed, list):
                    personal = parsed
            except Exception:
                pass
        remaining = [w for w in personal if w.get("id") != workout_id]
        if len(remaining) == len(personal):
            return JSONResponse({"error": "personal workout not found"}, status_code=404)
        existing.workout_library_json = json.dumps(remaining)
        store.save(existing)
        return JSONResponse(
            {
                "status": "deleted",
                "workout_id": workout_id,
                "workouts": get_merged_workout_library(remaining),
            }
        )

    async def get_cycles(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        creds = store.get(user_id)
        if creds and creds.training_cycles_json:
            try:
                return JSONResponse({"cycles": json.loads(creds.training_cycles_json)})
            except Exception:
                pass
        return JSONResponse({"cycles": DEFAULT_CYCLES})

    async def save_cycle(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        body = await request.json()
        name = str(body.get("name") or "").strip()
        if not name:
            return JSONResponse({"error": "name is required"}, status_code=400)
        existing = store.get(user_id) or UserCredentials(user_id=user_id)
        cycles: list[dict[str, Any]] = json.loads(json.dumps(DEFAULT_CYCLES))
        if existing.training_cycles_json:
            try:
                cycles = json.loads(existing.training_cycles_json)
            except Exception:
                pass
        raw_id = str(body.get("id") or "").strip()
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:32] or "race"
        cycle_id = raw_id or f"{slug}-{len(cycles) + 1}"
        new_cycle = {
            "id": cycle_id,
            "name": name,
            "priority": str(body.get("priority") or "A").upper()[:1],
            "distance": str(body.get("distance") or "").strip() or None,
            "website_url": str(body.get("website_url") or "").strip() or None,
            "race_date": body.get("race_date") or None,
            "blocks": body.get("blocks") or [],
        }
        replaced = False
        for i, c in enumerate(cycles):
            if c.get("id") == cycle_id:
                cycles[i] = new_cycle
                replaced = True
                break
        if not replaced:
            cycles.append(new_cycle)
        existing.training_cycles_json = json.dumps(cycles)
        store.save(existing)
        return JSONResponse({"status": "saved", "cycle": new_cycle, "cycles": cycles})

    async def delete_cycle(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        cycle_id = request.path_params.get("cycle_id", "")
        existing = store.get(user_id) or UserCredentials(user_id=user_id)
        cycles: list[dict[str, Any]] = json.loads(json.dumps(DEFAULT_CYCLES))
        if existing.training_cycles_json:
            try:
                cycles = json.loads(existing.training_cycles_json)
            except Exception:
                pass
        remaining = [c for c in cycles if c.get("id") != cycle_id]
        if len(remaining) == len(cycles):
            return JSONResponse({"error": "cycle not found"}, status_code=404)
        existing.training_cycles_json = json.dumps(remaining)
        store.save(existing)
        return JSONResponse({"status": "deleted", "cycle_id": cycle_id, "cycles": remaining})

    async def add_cycle_session(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        cycle_id = request.path_params.get("cycle_id", "")
        body = await request.json()
        block_index = int(body.get("block_index", 0))
        raw_workout = body.get("workout")
        if not isinstance(raw_workout, dict):
            return JSONResponse({"error": "workout object is required"}, status_code=400)
        try:
            spec = WorkoutSpec.model_validate(raw_workout)
        except Exception as exc:
            return JSONResponse({"error": f"Invalid workout spec: {exc}"}, status_code=400)
        existing = store.get(user_id) or UserCredentials(user_id=user_id)
        cycles: list[dict[str, Any]] = json.loads(json.dumps(DEFAULT_CYCLES))
        if existing.training_cycles_json:
            try:
                cycles = json.loads(existing.training_cycles_json)
            except Exception:
                pass
        target_cycle = next((c for c in cycles if c.get("id") == cycle_id), None)
        if target_cycle is None:
            return JSONResponse({"error": "cycle not found"}, status_code=404)
        blocks = target_cycle.setdefault("blocks", [])
        if not blocks:
            blocks.append({"name": "Training Block", "weeks": "", "focus": "", "target": "", "sessions": []})
        if block_index < 0 or block_index >= len(blocks):
            return JSONResponse({"error": "invalid block_index"}, status_code=400)
        sessions = blocks[block_index].setdefault("sessions", [])
        session_obj = {
            "id": body.get("id") or f"sess-{len(sessions) + 1}",
            "day": str(body.get("day") or "").strip(),
            "title": str(body.get("title") or spec.name).strip(),
            "summary": str(body.get("summary") or "").strip(),
            "schedule_date": body.get("schedule_date") or None,
            "workout": spec.model_dump(exclude_none=True),
        }
        sessions.append(session_obj)
        existing.training_cycles_json = json.dumps(cycles)
        store.save(existing)
        return JSONResponse({"status": "saved", "session": session_obj, "cycle": target_cycle})

    async def debrief_latest_endpoint(request: Request) -> JSONResponse:
        from datetime import datetime, timezone

        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        stored = store.get(user_id)
        today_str = datetime.now(timezone.utc).date().isoformat()
        garmin_ok = conn.personal_client is not None or conn.web_client.is_authenticated
        if _is_sample_mode(user_id) and not garmin_ok:
            debrief = build_post_run_debrief(
                get_sample_activities(),
                sleep=get_sample_sleep(today_str),
                hrv=get_sample_hrv(today_str),
                training_readiness=get_sample_training_readiness(today_str),
                last_rpe=None,
            )
            debrief["sample_mode"] = True
            return JSONResponse(debrief)
        activities: list[dict[str, Any]] = []
        try:
            acts_resp = conn.get_activities(start=0, limit=10)
            if isinstance(acts_resp, dict) and isinstance(acts_resp.get("data"), list):
                activities = acts_resp["data"]
        except Exception:
            return JSONResponse({"available": False})
        sleep_data = None
        try:
            resp = conn.get_sleep(today_str)
            sleep_data = resp.get("data") if isinstance(resp, dict) else None
        except Exception:
            pass
        hrv_data = None
        try:
            resp = conn.get_hrv(today_str)
            hrv_data = resp.get("data") if isinstance(resp, dict) else None
        except Exception:
            pass
        readiness_data = None
        try:
            resp = conn.get_training_readiness(today_str)
            readiness_data = resp.get("data") if isinstance(resp, dict) else None
        except Exception:
            pass
        last_rpe = None
        if stored and stored.last_rpe_json:
            try:
                last_rpe = json.loads(stored.last_rpe_json)
            except Exception:
                last_rpe = None
        debrief = build_post_run_debrief(
            activities,
            sleep=sleep_data,
            hrv=hrv_data,
            training_readiness=readiness_data,
            last_rpe=last_rpe,
        )
        return JSONResponse(debrief)

    async def skills_endpoint(_request: Request) -> JSONResponse:
        return JSONResponse({"skills": list_skills()})

    async def get_profile(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        creds = store.get(user_id)
        return JSONResponse({"user_id": user_id, "athlete_profile": creds.athlete_profile if creds else ""})

    async def save_profile(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        body = await request.json()
        existing = store.get(user_id) or UserCredentials(user_id=user_id)
        existing.athlete_profile = str(body.get("athlete_profile") or "").strip() or None
        store.save(existing)
        return JSONResponse({"status": "saved", "has_athlete_profile": bool(existing.athlete_profile)})

    async def watch_briefing_endpoint(request: Request) -> JSONResponse:
        """Compact JSON briefing for Garmin Connect IQ Glance / Widget (<=160 char note)."""
        from datetime import datetime, timezone

        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        stored = store.get(user_id)
        today = datetime.now(timezone.utc).date().isoformat()

        last_run_str = "No recent runs"
        readiness = "GREEN"
        hrv_avg: int | None = None
        last_rpe: dict[str, Any] | None = None

        if stored and stored.last_rpe_json:
            try:
                last_rpe = json.loads(stored.last_rpe_json)
            except Exception:
                last_rpe = None

        try:
            acts = conn.get_activities(start=0, limit=1).get("data") or []
            if acts:
                a = acts[0]
                dist_mi = round(float(a.get("distance") or 0.0) / 1609.344, 1)
                hr = int(a.get("averageHR") or 0)
                last_run_str = f"{dist_mi}mi" + (f" @ {hr}bpm" if hr else "")
        except Exception:
            readiness = "SYNC"

        try:
            hrv_resp = conn.get_hrv(today).get("data") or {}
            summary = hrv_resp.get("hrvSummary") if isinstance(hrv_resp, dict) else {}
            if isinstance(summary, dict) and summary.get("lastNightAvg"):
                hrv_avg = int(summary["lastNightAvg"])
                status = str(summary.get("status") or "").upper()
                if status in ("LOW", "POOR"):
                    readiness = "YELLOW"
        except Exception:
            pass

        if last_rpe and (last_rpe.get("feel") == "cooked" or int(last_rpe.get("rpe") or 0) >= 5):
            readiness = "YELLOW"

        if readiness == "SYNC":
            note = "Sync Garmin Personal API key in Orren Account & Setup."
        elif readiness == "YELLOW":
            note = f"Last: {last_run_str}. Recovery flagged—keep today easy Z1-Z2."
        else:
            note = f"Last: {last_run_str}. Readiness steady—good to go as planned."

        return JSONResponse(
            {
                "title": "Orren",
                "readiness": readiness,
                "last_run": last_run_str,
                "hrv_avg": hrv_avg,
                "last_rpe": last_rpe,
                "note": note[:160],
            }
        )

    async def watch_rpe_endpoint(request: Request) -> JSONResponse:
        """Accept 1-tap post-run RPE / feel feedback from a Garmin Connect IQ watch widget."""
        from datetime import datetime, timezone

        user_id = await _resolve_user_id(request)
        body = await request.json()
        rpe_raw = body.get("rpe")
        feel = str(body.get("feel") or "normal").strip().lower()
        note = str(body.get("note") or "").strip()[:160]

        if feel not in ("fresh", "normal", "cooked"):
            return JSONResponse({"error": "feel must be 'fresh', 'normal', or 'cooked'"}, status_code=400)
        rpe: int | None = None
        if rpe_raw is not None:
            try:
                rpe = int(rpe_raw)
            except (TypeError, ValueError):
                return JSONResponse({"error": "rpe must be an integer 1-5"}, status_code=400)
            if not 1 <= rpe <= 5:
                return JSONResponse({"error": "rpe must be between 1 and 5"}, status_code=400)

        payload = {
            "rpe": rpe,
            "feel": feel,
            "note": note or None,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }
        existing = store.get(user_id) or UserCredentials(user_id=user_id)
        existing.last_rpe_json = json.dumps(payload)
        store.save(existing)
        return JSONResponse({"status": "saved", "rpe": payload})

    async def watch_checkin_endpoint(request: Request) -> JSONResponse:
        """Ultra-short live workout/race/reroute check-in for Garmin Connect IQ watch button press."""
        user_id = await _resolve_user_id(request)
        body = await request.json()
        mode = str(body.get("mode") or "workout").strip().lower()
        if mode not in ("workout", "race", "reroute"):
            return JSONResponse({"error": "mode must be 'workout', 'race', or 'reroute'"}, status_code=400)

        hr = body.get("hr")
        target_hr_max = body.get("target_hr_max")
        pace_str = str(body.get("pace") or "").strip()
        lap_num = body.get("lap")
        distance_mi = body.get("distance_mi")
        elapsed_min = body.get("elapsed_min")
        lat = body.get("lat")
        lon = body.get("lon")
        note_in = str(body.get("note") or "").strip()

        stored = store.get(user_id)
        byok_key = stored.gemini_api_key if (stored and stored.gemini_api_key) else None
        effective_gemini_key = byok_key or settings.gemini_api_key

        # Instant deterministic fallback cue (guarantees <50ms response if AI unavailable or skipped)
        if mode == "workout":
            if hr is not None and target_hr_max is not None and float(hr) > float(target_hr_max):
                diff = int(round(float(hr) - float(target_hr_max)))
                cue = f"Set {lap_num or ''}: HR +{diff}bpm high ({hr}). Ease 10-15s/mi next rep.".strip()
            else:
                cue = f"Set {lap_num or ''}: On target ({hr or '--'}bpm, {pace_str or '--'}). Stay relaxed.".strip()
        elif mode == "race":
            fuel_due = bool(elapsed_min is not None and float(elapsed_min) >= 35)
            cue = (
                f"Mi {distance_mi or '--'} @ {hr or '--'}bpm. "
                + ("Take 25-30g carbs + sip now." if fuel_due else "Hold steady rhythm, bank energy.")
            )
        else:
            cue = (
                f"Reroute ({note_in or 'short return'}) from {lat},{lon}: head toward nearest main road/trailhead."
                if (lat is not None and lon is not None)
                else f"Reroute ({note_in or 'adjust'}): keep easy Z1-Z2 effort and head straight back."
            )

        # Optional AI-generated ultra-short watch cue when requested or in reroute mode
        use_ai = bool(body.get("use_ai", mode == "reroute"))
        if use_ai and effective_gemini_key:
            watch_prompt = (
                "You are Coach Orren replying directly to a tiny Garmin watch screen during a live run.\n"
                "HARD LIMIT: Reply in ONE short, ultra-concise sentence under 135 characters. No markdown, no intro.\n"
                f"Mode: {mode}\n"
                f"Live telemetry: HR={hr}, target_hr_max={target_hr_max}, pace={pace_str}, "
                f"lap={lap_num}, distance_mi={distance_mi}, elapsed_min={elapsed_min}, "
                f"gps=({lat},{lon}), runner_request={note_in}\n"
            )
            if stored and stored.athlete_profile:
                watch_prompt += f"Athlete context: {stored.athlete_profile[:300]}\n"
            try:
                client = client_factory(effective_gemini_key)
                resp = client.models.generate_content(model=settings.gemini_model, contents=watch_prompt)
                ai_text = " ".join(str(getattr(resp, "text", "")).split()).strip()
                if ai_text:
                    cue = ai_text
            except Exception:
                pass

        phone_url = (
            f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
            if (mode == "reroute" and lat is not None and lon is not None)
            else "https://gemini.google.com/app"
        )
        return JSONResponse(
            {
                "mode": mode,
                "cue": cue[:140],
                "phone_handoff_url": phone_url,
            }
        )

    async def coach_endpoint(request: Request) -> JSONResponse:
        from datetime import datetime, timezone

        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        body = await request.json()
        prompt = str(body.get("prompt") or "").strip()
        skill_id = body.get("skill_id")
        tone_mode = body.get("tone_mode")
        tone_level = body.get("tone_level")
        if not prompt:
            return JSONResponse({"error": "prompt is required"}, status_code=400)

        stored = store.get(user_id)
        byok_key = stored.gemini_api_key if (stored and stored.gemini_api_key) else None
        effective_gemini_key = byok_key or settings.gemini_api_key
        if not effective_gemini_key:
            return JSONResponse({"error": "GEMINI_API_KEY is not configured"}, status_code=400)

        today_key = (user_id, datetime.now(timezone.utc).date().isoformat())
        used = daily_chat_counts.get(today_key, 0)
        if not byok_key and settings.daily_chat_limit > 0 and used >= settings.daily_chat_limit:
            return JSONResponse(
                {
                    "error": (
                        f"Daily shared chat limit reached ({settings.daily_chat_limit}/day). "
                        "Add your own free Gemini API key in Account & Setup for unlimited web chat, "
                        "or connect /mcp to gemini.google.com."
                    ),
                    "daily_chat_limit": settings.daily_chat_limit,
                    "daily_chat_used": used,
                    "daily_chat_remaining": 0,
                    "used_byok": False,
                },
                status_code=429,
            )

        context_payload: dict[str, Any] = {"activities": []}
        today_str = datetime.now(timezone.utc).date().isoformat()
        garmin_ok = conn.personal_client is not None or conn.web_client.is_authenticated
        if _is_sample_mode(user_id) and not garmin_ok:
            context_payload["sample_mode"] = True
            context_payload["activities"] = get_sample_activities()
            context_payload["today_hrv"] = get_sample_hrv(today_str)
            context_payload["today_sleep"] = get_sample_sleep(today_str)
        else:
            try:
                acts = conn.get_activities(start=0, limit=10)
                acts_data = acts.get("data") if isinstance(acts, dict) else None
                if isinstance(acts_data, list):
                    context_payload["activities"] = acts_data
            except Exception as exc:
                context_payload["garmin_fetch_error"] = str(exc)

            try:
                hrv_resp = conn.get_hrv(today_str)
                hrv = hrv_resp.get("data") if isinstance(hrv_resp, dict) else None
                if isinstance(hrv, (dict, list)) and hrv:
                    context_payload["today_hrv"] = hrv
            except Exception:
                pass
            try:
                sleep_resp = conn.get_sleep(today_str)
                sleep = sleep_resp.get("data") if isinstance(sleep_resp, dict) else None
                if isinstance(sleep, (dict, list)) and sleep:
                    context_payload["today_sleep"] = sleep
            except Exception:
                pass
        if stored and stored.last_rpe_json:
            try:
                context_payload["latest_watch_rpe"] = json.loads(stored.last_rpe_json)
            except Exception:
                pass
        context_str = json.dumps(context_payload, indent=2)

        history = body.get("history") or []
        history_text = ""
        if isinstance(history, list) and history:
            lines = [f"{m.get('role', 'user').upper()}: {m.get('text', '')}" for m in history[-6:]]
            history_text = "\n\n=== CONVERSATION SO FAR ===\n" + "\n".join(lines)
        context_ref = body.get("context_ref")
        ref_text = ""
        if isinstance(context_ref, dict) and context_ref.get("text"):
            ref_text = (
                f"\n\n=== SELECTED PLAN ITEM ===\n"
                f"[{context_ref.get('section', 'Planner')} · {context_ref.get('label', '')}] "
                f"{context_ref.get('text', '')}"
            )
        planner_hint = ""
        if body.get("planner_mode"):
            planner_hint = (
                "\n\nIf the user asks to MODIFY the plan, include a fenced ```plan_patch JSON block "
                "using only keys: meta, daily_updates ([{date, planned, notes, coach_comments}]), "
                "or checklist_updates ([{id, done}]). Write all workout descriptions in plain English "
                "with zero shorthand (spell out miles, recovery, Zone 2, Bulgarian Split Squats, "
                "Single-Leg Romanian Deadlifts, etc.). Otherwise answer concisely without a patch."
            )
        full_prompt = build_coach_prompt(
            prompt + ref_text + history_text + planner_hint,
            skill_id=skill_id,
            athlete_profile=stored.athlete_profile if stored else None,
            garmin_context=context_str,
            tone_mode=tone_mode,
            tone_level=tone_level,
        )
        client = client_factory(effective_gemini_key)
        candidate_models: list[str] = [settings.gemini_model]
        for fallback in ("gemini-3.5-flash-lite", "gemini-3.5-flash", settings.gemini_model):
            if fallback and fallback not in candidate_models:
                candidate_models.append(fallback)
        # Add one retry on primary model at the end if transient 503 occurs
        candidate_models.append(settings.gemini_model)

        response = None
        used_model = settings.gemini_model
        last_exc: Exception | None = None
        for model_name in candidate_models:
            try:
                used_model = model_name
                response = client.models.generate_content(
                    model=model_name,
                    contents=full_prompt,
                )
                break
            except Exception as exc:
                last_exc = exc
        if response is None:
            return JSONResponse({"error": f"Gemini API error: {last_exc}"}, status_code=502)

        if not byok_key:
            used += 1
            daily_chat_counts[today_key] = used
        if body.get("allow_signal_logging", True):
            try:
                topic, category = classify_question_signal(prompt, skill_id)
                store.record_feature_signal(topic, category, skill_id=skill_id)
            except Exception:
                pass
        remaining = max(0, settings.daily_chat_limit - used) if (settings.daily_chat_limit > 0 and not byok_key) else None
        raw_reply = getattr(response, "text", str(response))
        reply, extracted_workouts = _extract_workout_specs(raw_reply)
        reply, plan_patch = _extract_plan_patch(reply)
        return JSONResponse(
            {
                "model": used_model,
                "skill_id": skill_id,
                "used_byok": bool(byok_key),
                "daily_chat_limit": settings.daily_chat_limit,
                "daily_chat_used": used,
                "daily_chat_remaining": remaining,
                "reply": reply,
                "workouts": extracted_workouts,
                "plan_patch": plan_patch,
            }
        )

    async def push_workout_endpoint(request: Request) -> JSONResponse:
        """Preview (dry_run=True) or push & schedule a structured WorkoutSpec to Garmin Connect."""
        user_id = await _resolve_user_id(request)
        conn = _connector_for_user(user_id)
        body = await request.json()
        raw_workout = body.get("workout")
        schedule_date = body.get("schedule_date") or None
        dry_run = bool(body.get("dry_run", True))
        if not isinstance(raw_workout, dict):
            return JSONResponse({"error": "workout object is required"}, status_code=400)
        try:
            spec = WorkoutSpec.model_validate(raw_workout)
        except Exception as exc:
            return JSONResponse({"error": f"Invalid workout spec: {exc}"}, status_code=400)

        try:
            result = conn.create_workout(spec, schedule_date=schedule_date, dry_run=dry_run)
        except Exception as exc:
            if not dry_run and not conn.web_client.is_authenticated:
                return JSONResponse(
                    {
                        "error": (
                            "Sign in to Garmin Web/SSO in Account & Setup (Section 6) "
                            "to push workouts directly to your Garmin Connect Calendar."
                        )
                    },
                    status_code=400,
                )
            return JSONResponse({"error": str(exc)}, status_code=400)

        if dry_run:
            return JSONResponse(
                {
                    "status": "preview",
                    "workout_name": spec.name,
                    "schedule_date": schedule_date,
                    "step_count": len(spec.steps),
                    "compiled": result.get("payload"),
                }
            )
        try:
            store.record_feature_signal("workout_pushed_live", "workouts", skill_id="push_workout")
        except Exception:
            pass
        return JSONResponse(
            {
                "status": "pushed",
                "workout_name": spec.name,
                "workout_id": result.get("workout_id"),
                "schedule_date": schedule_date,
                "scheduled": result.get("scheduled"),
            }
        )

    async def feature_signals_endpoint(request: Request) -> JSONResponse:
        try:
            days = int(request.query_params.get("days", "7"))
        except ValueError:
            days = 7
        return JSONResponse(store.summarize_feature_signals(days=days))

    async def admin_signals_endpoint(request: Request) -> JSONResponse:
        user_id = await _resolve_user_id(request)
        if not _is_owner_request(request, user_id):
            return JSONResponse({"error": "Owner access required"}, status_code=403)
        try:
            days = int(request.query_params.get("days", "7"))
        except ValueError:
            days = 7
        return JSONResponse(store.summarize_admin_telemetry(days=days))

    _LOGO_PATH = Path(__file__).with_name("static") / "orren-logo.png"
    _LOGO_BYTES = _LOGO_PATH.read_bytes() if _LOGO_PATH.exists() else b""

    async def logo_asset(_request: Request) -> Response:
        if not _LOGO_BYTES:
            return Response(status_code=404)
        return Response(
            _LOGO_BYTES,
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    routes = [
        Route("/", index, methods=["GET"]),
        Route("/static/orren-logo.png", logo_asset, methods=["GET"]),
        Route("/favicon.ico", logo_asset, methods=["GET"]),
        Route("/login", login_route, methods=["GET"]),
        Route("/callback", callback_route, methods=["GET"]),
        Route("/logout", logout_route, methods=["GET"]),
        Route("/profile", profile_route, methods=["GET"]),
        Route("/planner", planner_page, methods=["GET"]),
        Route("/api/planner", get_planner_endpoint, methods=["GET"]),
        Route("/api/planner", save_planner_endpoint, methods=["POST"]),
        Route("/api/planner/generate", generate_planner_endpoint, methods=["POST"]),
        Route("/api/planner/reset", reset_planner_endpoint, methods=["POST"]),
        Route("/api/me", me_endpoint, methods=["GET"]),
        Route("/api/health", health, methods=["GET"]),
        Route("/api/sample-mode", sample_mode_endpoint, methods=["POST"]),
        Route("/api/feature-signals", feature_signals_endpoint, methods=["GET"]),
        Route("/api/admin/signals", admin_signals_endpoint, methods=["GET"]),
        Route("/api/debrief/latest", debrief_latest_endpoint, methods=["GET"]),
        Route("/api/runner-profile", runner_profile_endpoint, methods=["GET"]),
        Route("/api/workout-library", get_workout_library, methods=["GET"]),
        Route("/api/workout-library", save_workout_library_item, methods=["POST"]),
        Route("/api/workout-library/{workout_id}", delete_workout_library_item, methods=["DELETE"]),
        Route("/api/cycles", get_cycles, methods=["GET"]),
        Route("/api/cycles", save_cycle, methods=["POST"]),
        Route("/api/race-lookup", race_lookup_endpoint, methods=["GET"]),
        Route("/api/cycles/{cycle_id}", delete_cycle, methods=["DELETE"]),
        Route("/api/cycles/{cycle_id}/sessions", add_cycle_session, methods=["POST"]),
        Route("/api/skills", skills_endpoint, methods=["GET"]),
        Route("/api/profile", get_profile, methods=["GET"]),
        Route("/api/profile", save_profile, methods=["POST"]),
        Route("/api/credentials", get_credentials, methods=["GET"]),
        Route("/api/credentials", save_credentials, methods=["POST"]),
        Route("/api/auth/login", auth_login, methods=["POST"]),
        Route("/api/auth/mfa", auth_mfa, methods=["POST"]),
        Route("/api/analytics", analytics_endpoint, methods=["GET"]),
        Route("/api/year-in-sport", year_in_sport_endpoint, methods=["GET"]),
        Route("/api/rpg-stats", rpg_stats_endpoint, methods=["GET"]),
        Route("/api/watch/briefing", watch_briefing_endpoint, methods=["GET"]),
        Route("/api/watch/rpe", watch_rpe_endpoint, methods=["POST"]),
        Route("/api/watch/checkin", watch_checkin_endpoint, methods=["POST"]),
        Route("/api/workouts/push", push_workout_endpoint, methods=["POST"]),
        Route("/api/coach", coach_endpoint, methods=["POST"]),
    ]
    from starlette.middleware.base import BaseHTTPMiddleware
    import secrets

    _PUBLIC_OR_SELF_GATED_API_PATHS = (
        "/api/health",
        "/api/me",
        "/api/skills",
        "/api/feature-signals",
        "/api/admin/signals",
    )

    class Auth0BetaGateMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next: Any) -> Any:
            path = request.url.path
            if not path.startswith("/api/") or path in _PUBLIC_OR_SELF_GATED_API_PATHS:
                return await call_next(request)
            auth_header = request.headers.get("authorization", "")
            if auth0_verifier is not None and auth_header.lower().startswith("bearer "):
                token = auth_header.split(" ", 1)[1].strip()
                verified = await auth0_verifier.verify_token(token)
                if verified is not None:
                    return await call_next(request)
            auth0_user = await _get_auth0_user(request)
            if auth0_user and auth0_user.get("sub"):
                return await call_next(request)
            login_url = (
                f"/login?connection={settings.auth0_google_connection}"
                if settings.auth0_google_connection
                else "/login"
            )
            return JSONResponse(
                {"error": "Sign in required", "login_url": login_url},
                status_code=401,
            )

    class VisitorCookieMiddleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next: Any) -> Any:
            if not settings.alpha_mode or auth0_web_client is not None:
                return await call_next(request)
            if request.headers.get("authorization") or request.headers.get("x-user-id"):
                return await call_next(request)
            if request.url.path.startswith(("/mcp", "/.well-known", "/login", "/callback", "/logout")):
                return await call_next(request)
            existing_uid = request.cookies.get("orren_uid")
            new_uid = None
            if not existing_uid:
                new_uid = f"usr-{secrets.token_urlsafe(16)}"
                request.state.orren_uid = new_uid
            response = await call_next(request)
            if new_uid:
                is_https = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
                response.set_cookie(
                    "orren_uid",
                    new_uid,
                    max_age=365 * 86400,
                    httponly=True,
                    samesite="lax",
                    secure=is_https,
                )
            return response

    app = Starlette(routes=routes)
    if auth0_web_client is not None and settings.alpha_mode:
        app.add_middleware(Auth0BetaGateMiddleware)
    app.add_middleware(VisitorCookieMiddleware)
    return app
