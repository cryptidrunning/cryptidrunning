# Skill 07 — KISS & Minimalist UI Design

**Goal:** Build polished, intuitive, mobile-first web interfaces following **KISS** and *"a place for everything and everything in its place."*

## Placement Rules
1. **Primary action owns the landing page:** Keep the #1 daily user action (e.g., messenger chat) front and center.
2. **Infrequent controls go in Account & Setup:** API keys, logins, display toggles, and profile forms live in a slide-over drawer, never on the landing page.
3. **Secondary tools collapse cleanly:** Use native HTML5 `<details>`/`<summary>` accordions or compact horizontal chips—avoid sprawling multi-tab dashboards unless strictly needed.
4. **Paid-app visual polish without clutter:**
   - Clean sans-serif + monospace tabular numerals (`font-variant-numeric: tabular-nums`) for data/metrics
   - High contrast, clear borders, subtle elevation, and generous mobile touch targets
   - Plain-language help text on every form input (what it is, where to get it, why it's needed)
5. **Live visual verification:** Confirm mobile width has zero horizontal overflow and no stuck loading states.
