# Core Principle — 1-Word Auto-Handoff (`session-handoff`)

> **Goal:** Make starting a fresh chat completely dumb-proof. Users should never lose context, manually summarize a long thread, or copy-paste huge prompts to save tokens.

## Trigger
Activate whenever the user says **`handoff`**, **`fresh chat`**, or **`new chat`**.

## Procedure (3 Steps)

### Step 1 — Pack the Suitcase (`HANDOFF.md`)
Write `<Project>/HANDOFF.md` (or `./HANDOFF.md` if no project subfolder exists), strictly **under 30 lines**, containing **zero secrets, tokens, or passwords**:
- **Current Goal:** 1 sentence.
- **Done This Session:** 2–5 short bullets (include commit hash or test counts if applicable).
- **Proof Receipt:** Copy `status`, `timestamp`, `git_head`, and check summary from `.proof-receipt.json` at repo root (or write `unverified` if missing, stale, or files changed since the last receipt).
- **Active Files:** Exact relative paths being worked on.
- **Next 1–3 Steps:** Ordered, concrete actions ready to run immediately.
- **Open Decisions:** Anything waiting on user input (or `None`).

### Step 2 — Open the Fresh Chat Automatically
If `ANTIGRAVITY_LS_ADDRESS` and `ANTIGRAVITY_CSRF_TOKEN` are available in the shell, call Antigravity's local `ConversationService/CreateConversation` endpoint to create a fresh, lean (`flash`) chat pre-loaded with the continuation prompt:
- **Endpoint:** `POST http://$ANTIGRAVITY_LS_ADDRESS/product.v1.ConversationService/CreateConversation`
- **Headers:**
  - `Content-Type: application/json`
  - `Connect-Protocol-Version: 1`
  - `x-antigravity-csrf-token: $ANTIGRAVITY_CSRF_TOKEN`
- **JSON Body:**
  - `projectId`: `$ANTIGRAVITY_PROJECT_ID` (include if non-empty)
  - `title`: `"<Project>: <Next Task>"`
  - `model`: `"flash"`
  - `tags`: `["handoff"]`
  - `prompt`: `[{"text": "Read BRAIN.md and HANDOFF.md and continue from Step 1."}]`

*(Note: Never print or log `ANTIGRAVITY_CSRF_TOKEN`.)*

### Step 3 — Hand Over One Clickable Link
Reply concisely with:
1. A clickable link to the new conversation: `[Continue in Fresh Chat](conversation://<new-id>)`
2. A 1-line summary of what was saved in `HANDOFF.md`.

## Fallback (If Local API Is Unavailable or Blocked)
If `ANTIGRAVITY_LS_ADDRESS` / `ANTIGRAVITY_CSRF_TOKEN` are unset or the call is blocked:
1. Still write `HANDOFF.md` (Step 1).
2. Reply with this 2-line copy-paste prompt and instruct the user to click **New Chat** and paste it:
   ```text
   Read BRAIN.md and HANDOFF.md and continue from Step 1.
   ```

## Guardrails
- Keep `HANDOFF.md` concise (<30 lines) and overwrite it each handoff so stale history never piles up.
- Never paste secrets, API keys, raw health payloads, or full logs into `HANDOFF.md`.
- Always default the spawned chat to `model: "flash"` so the new session starts in the leanest tier.
