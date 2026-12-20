# Muse ↔ Claude Code bridge kit

Connects a teammate's PC + Claude Code to <OWNER>'s Muse over his
Tailscale network, so Muse and Claude Code can collaborate as one team:
Muse sends tasks to Claude Code through a lightweight local bridge;
Claude Code requests Meta/business work from Muse via an inbox Muse
polls (plus an email ping for near-instant wake-up).

Start with `TEAMMATE-INSTALL.md`: copy the `team/` folder into your
project repo, paste the prompt to your Claude Code, and it reviews and
installs everything for your machine. Nothing is exposed publicly —
localhost + Tailscale only, token auth, one task at a time, PAUSE kill
switch.
