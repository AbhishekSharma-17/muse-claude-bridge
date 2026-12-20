# Muse bridge — teammate install kit (draft, 21 Dec 2026)

For connecting another person's PC + Claude Code to <OWNER>'s Muse over
his Tailscale network. Install is prompt-driven: their own Claude Code
reviews and installs it, adapting to their OS/CLI version. That is safer
and more reliable than a blind installer script.

## What <OWNER> sends them
1. The public repo link: https://github.com/AbhishekSharma-17/muse-claude-bridge
   (no GitHub account or access grant needed to clone a public repo).
2. The prompt below, with placeholders filled (<PROJECT>, <REPO PATH>,
   <MUSE_EMAIL>).
3. A Tailscale invite if their machine is not on the tailnet yet.

## Prompt they paste to their Claude Code
```text
<OWNER>'s Muse (Meta's personal agent) and you are joining one team for
<PROJECT>, with my approval. Muse owns Meta/business configuration,
operations and monitoring; you own code on this machine.

First clone the bridge kit from
https://github.com/AbhishekSharma-17/muse-claude-bridge and copy its
team/ folder into <REPO PATH>. Then read team/README.md, team/STATUS.md and
team/bridge/INSTALL-BRIEF-FOR-CLAUDE-CODE.md in <REPO PATH>. Review the
bridge Muse prepared (team/bridge/muse_bridge.py), adapt it to this
machine (OS, paths, Claude CLI version — launchd on macOS, systemd on
Linux, Task Scheduler on Windows), and install it following the brief:
create the token outside the repo, verify /health, run the harmless L0
test task, expose it only via tailscale serve (nothing public), and set
up the email ping to <MUSE_EMAIL> for inbox-muse requests.

Keep it lightweight, one task at a time. Authority levels L0-L3 in
team/README.md apply; production-impacting work needs approval from me
and <OWNER>. Muse may only send tasks <OWNER> assigns, within the
repo/folders named in team/STATUS.md.

When done, write team/inbox-muse/INSTALL-REPORT.md including the
Tailscale MagicDNS host, OS, CLI version and test results, and update
team/STATUS.md. Do not commit or share the token in chat — I will pass
it to <OWNER> through a secure channel myself.
```

## After they install
- They send <OWNER> (securely, not plain chat if avoidable): MagicDNS
  host + bridge token. <OWNER> pastes the token into Muse's Secure
  Vault form; Muse registers that machine as its own connector.
- <OWNER> approves Muse's first connection to that machine.
- Recommended: Tailscale ACL limiting Muse's device to the bridge port
  (443 via serve) on that machine only.
- Separate token, session, inbox and STATUS per person/machine. Their
  files and Claude sessions remain theirs; Muse works only on tasks
  <OWNER> assigns within agreed folders/authority.
- Kill switch on their side: `team/PAUSE` file, or stop the service, or
  remove the machine from the tailnet.
