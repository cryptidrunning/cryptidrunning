# Global Tools — Master Reusable Project Framework

A standalone, machine-wide library of modular AI skills, project templates, and token-saving workflows built from real project experience.

## 1. Install Outside This Project (One-Time Setup)
Run this once in PowerShell from `c:\Users\Chris\Documents\Garmin Data Project`:

```powershell
powershell -ExecutionPolicy Bypass -File ".\Global Tools\install-global.ps1"
```

That script does **two** things automatically:
1. Copies this entire folder to **`C:\Users\Chris\Documents\Global Tools\`** so it lives permanently outside any single project.
2. Registers the **`global-tools`** Antigravity global skill at **`C:\Users\Chris\.gemini\config\skills\global-tools\SKILL.md`** so **every future Antigravity chat in any workspace automatically discovers it**!

## 2. How to Start a New Chat With This Structure
- **In Antigravity (Automatic after running `install-global.ps1`):**
  Open any new project folder and start your first message with:
  > *"Use the `global-tools` skill to bootstrap a new project called `[ProjectName]`. Start with Skill 01 (Playbook Interview)."*
- **In Claude.ai or Gemini Web (No local filesystem):**
  Copy Stage 1 (or Stage 5) from [AI-DELEGATION-LOOP-PROMPT.md](./AI-DELEGATION-LOOP-PROMPT.md), or attach `MASTER-INDEX.md` + the 1–2 relevant `skills/*.md` files.
- **In an Existing Project (Fresh Chat, Zero Token Bloat):**
  > *"Read `[Project]/BRAIN.md`, `[Project]/PLAYBOOK.md`, and `[Project]/toolbox/INDEX.md` first. Run the job for: [today's task], then report `[Project]/PROOF.md`."*

## 3. Folder Layout
```text
Global Tools/
├── MASTER-INDEX.md           # Single front door (read first)
├── install-global.ps1        # Installs to Documents\Global Tools + ~/.gemini/config/skills/global-tools
├── AI-DELEGATION-LOOP-PROMPT.md
├── skills/
│   ├── 0-strategy/           # Ambition Rewriter & Proactive Advisor (Pre-Flight & Trajectory)
│   ├── 1-loop/               # Playbook, Toolbox, Proof Gate, Brain Memory
│   ├── 2-standards/          # Token Efficiency, OSS-First, KISS UI, Free Alpha Deploy
│   └── 3-maintain/           # Prompt & Framework Audit (/doctor)
└── templates/                # Drop-in starters for AMBITION-BRIEF, SUGGESTIONS, BRAIN, PLAYBOOK, PROOF, etc.
```
