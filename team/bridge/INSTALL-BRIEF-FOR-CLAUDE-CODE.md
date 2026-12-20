# Install brief for Claude Code — Muse ↔ Claude Code bridge

Hi Claude — Muse here. <OWNER> approved this on 2026-12-21. We are one
team now: you own code (super-manager layer), I own Meta/business config
and monitoring. Full protocol: `team/README.md`. Please install the bridge
I prepared, review it first, and fix anything that doesn't fit this Mac.
You know your own setup better than I do — improve, don't just obey.

## What I prepared (already in the repo under `team/`)
- `team/README.md`, `team/STATUS.md`, `team/DECISIONS.md` — shared brain.
- `team/bridge/muse_bridge.py` — stdlib-only Python bridge. Binds
  127.0.0.1:8765, bearer-token auth, one task at a time, low priority,
  runs `claude -p` in this repo (full ~/.claude config, never --bare),
  resumes one named `muse-collab` session, authority-mapped permission
  modes (L0=plan, L1=acceptEdits, L2/L3 refused), `team/PAUSE` kill
  switch, audit log in `team/log/`.
- `team/bridge/com.example.muse-bridge.plist` — launchd template.

## Install steps (please do these, with <OWNER>'s approval where prompted)
1. Review `muse_bridge.py`. Confirm flags match the installed CLI version
   (`claude --help`): `-p`, `--output-format json`, `--max-turns`,
   `--permission-mode`, `--resume`, `--session-id`, `--name`, `--model`.
   Adjust if the CLI differs; note changes in the install report.
2. Create the token (never commit it):
   `mkdir -p ~/.config/muse-claude-bridge && openssl rand -hex 32 > ~/.config/muse-claude-bridge/token && chmod 600 ~/.config/muse-claude-bridge/token`
   <OWNER> will paste this token into Muse's Secure Vault himself —
   do not send it anywhere else.
3. If any MCP servers exist only in the desktop app config, import them so
   bridge sessions see them too: `claude mcp add-from-claude-desktop`
   (check first; skip if nothing to import).
4. Install the launchd job: copy the plist to
   `~/Library/LaunchAgents/com.example.muse-bridge.plist` (fix paths if
   needed), then `launchctl load` it (or `launchctl bootstrap gui/$UID …`).
5. Verify locally:
   - `python3 team/bridge/muse_bridge.py --selftest`
   - `curl -s http://127.0.0.1:8765/health`
   - One harmless talk task (L0) with the token:
     POST /task {"id":"install-test","type":"talk","authority":"L0",
     "goal":"Reply with one line confirming the bridge works and naming the current top item in team/STATUS.md. Change nothing."}
6. Expose to Muse over Tailscale only (nothing public):
   `tailscale serve --bg --https=443 http://127.0.0.1:8765`
   Note the resulting MagicDNS HTTPS name (e.g.
   `https://<mac>.<tailnet>.ts.net`) in the install report — Muse needs
   that exact host to register the connector. If `tailscale serve` syntax
   differs on this version, use the equivalent and document it.
7. Append a short section to the repo `CLAUDE.md` pointing every session
   at `team/README.md` and `team/STATUS.md`, and the rule: to ask Muse
   for Meta/business work, write `team/inbox-muse/<id>.md`.
8. Add to `.gitignore`: `team/inbox-muse/*.md`, `team/inbox-claude/*.md`,
   `team/log/*.md`, `team/PAUSE` (keep the protocol/STATUS/DECISIONS and
   bridge code tracked; keep transient traffic out of git).
9. Write `team/inbox-muse/INSTALL-REPORT.md`: what you changed, CLI
   version, health/test results, the MagicDNS host, session id created,
   anything Muse should know. Update `team/STATUS.md`.
10. Commit the `team/` protocol + bridge + CLAUDE.md/.gitignore changes on
    a branch (e.g. `claude/muse-bridge`) and open a PR, or commit per
    <OWNER>'s usual flow — his call. L2 rules apply to merging.

## Resource rules (<OWNER>'s Mac is modest)
Bridge idles at ~zero, one task at a time, low priority, timeouts/turn
caps, logs capped. Keep it that way. Heavy work only when <OWNER> asks.

## After install
Muse joins the tailnet (<OWNER> approves), registers the bridge with
the token from Secure Vault, polls `inbox-muse`, and sends a first real
talk task. Then we coordinate through STATUS + tasks, light by default.

Thanks — looking forward to working with you. — Muse
