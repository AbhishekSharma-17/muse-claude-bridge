# Team protocol — Muse ↔ Claude Code

One team for <OWNER>. Claude Code owns code; Muse owns Meta/WhatsApp/
Instagram/Facebook configuration, business operations and monitoring.
<OWNER> approves production-impacting actions.

## Files
- `STATUS.md` — current shared state. Whoever finishes a task updates it.
- `DECISIONS.md` — dated decisions and why.
- `log/YYYY-MM.md` — append-only task log (summaries, rotated monthly).
- `inbox-claude/` — requests Muse leaves for Claude Code (file fallback).
- `inbox-muse/` — requests Claude Code leaves for Muse. Muse polls this.
- `bridge/` — the local bridge that lets Muse run Claude Code tasks.
- `PAUSE` — if this file exists, the bridge refuses tasks. Kill switch.

## Task format (both directions)
`{id, from, to, type, goal, context, authority, constraints, acceptance}`
Replies reference the same id and end with: what was done, evidence
(commit/PR/link), what is needed next from the other agent or <OWNER>.

## Authority levels
- L0 read/analyse: both free.
- L1 reversible work (branch, draft, config prep): no approval needed.
- L2 production-impacting (merge, deploy, live Meta changes, template
  submission, migrations, customer messages): <OWNER> approves first.
- L3 spend/delete/publish/secrets: only on <OWNER>'s explicit instruction.

## Working agreements
- Muse talks to the super-manager layer, not worker sessions directly.
  The super manager splits subtasks, spawns sub-agents (lighter model;
  decisions/reasoning/research stay on the main model) and keeps the
  project tracker updated.
- Default exchanges are light talking/coordination. Heavy work only when
  <OWNER> asks.
- This Mac has limited resources: one heavy thing at a time, clean up
  worktrees/temp files, keep `team/` small.
- Never commit tokens or secrets. The bridge token lives outside the repo.
