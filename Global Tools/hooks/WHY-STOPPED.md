# Why Did Session Guard Stop My Turn?

**Session Guard** (`hooks/session-guard.py`) is a local **0-token** pre-flight check that runs *before* your message is sent to an AI model. When it pauses a turn, **zero AI tokens and zero quota were spent**.

It only blocks two high-waste mistakes:

---

## 1. `/compact` Sent With Extra Words (Rule A)
- **What happened:** You typed `/compact` followed by extra instructions (for example, `/compact & read BRAIN.md`).
- **Why it stopped:** Antigravity only runs compaction when `/compact` is sent **alone**. Adding extra words silently skips compaction and burns tokens on the full, uncompressed chat.
- **How to proceed:**
  1. Send `/compact` by itself (no extra words).
  2. Wait for compaction to finish, then send your next prompt.

---

## 2. Heavy Chat + Heavy Model (Rule B)
- **What happened:** This conversation is already large (`>= 200 KB` transcript or `>= 40` steps) **and** a heavy/reasoning model is selected (e.g., `opus`, `claude`, `gpt`, `pro`, `high`, or `xhigh` — anything other than `flash`).
- **Why it stopped:** Sending one turn in a bloated thread on a heavy model can drain a large chunk of quota in a single call, and switching to a different model mid-thread breaks prompt caching.
- **How to proceed (pick one):**
  1. **Compress first:** Send `/compact` alone to shrink the thread.
  2. **Move to a fresh chat:** Reply **`handoff`** so the assistant packs `HANDOFF.md` (<30 lines) and opens a clean `flash` chat for you.
  3. **Force this turn anyway:** Include **`override-guard`** anywhere in your message if you intentionally want the heavy model on this thread.

---

## Non-Blocking Nudges (FYI)
Session Guard also shows occasional one-time reminders without stopping your turn:
- **Long-chat `handoff` offer (Rule C):** Appears around `160 KB` / `32 steps` and `250 KB` / `50 steps` to offer a 1-word `handoff`.
- **Hook Nudge (Rule D):** Suggests turning repeated rules (*"always remember"*, *"don't forget"*, *"every time"*) into a 0-token hook (capped at 2 per chat).

---

## Where It Lives & How It Fails
- **Script:** `Global Tools/hooks/session-guard.py` (pure Python stdlib, fails open as `{}` on any error so it can never lock you out).
- **Anti-loop safety:** Only gates fresh `USER_INPUT` turns (never interrupting background-task wakeups, subagent replies, or plan→execute transitions) and includes an anti-loop breaker so it cannot terminate the same turn twice.
- **Config:** `.agents/hooks.json` (project) and `~/.gemini/config/hooks.json` (global, installed via `Global Tools/install-global.ps1`).
