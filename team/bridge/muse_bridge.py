#!/usr/bin/env python3
"""Muse <-> Claude Code bridge (lightweight, stdlib only).

Runs on <OWNER>'s Mac, bound to 127.0.0.1 only. Exposed to Muse solely
through `tailscale serve` HTTPS on his tailnet. Each POST /task runs the
local `claude` CLI non-interactively inside the the project repo, inheriting his
full ~/.claude configuration (skills, agents, plugins, hooks, MCP) --
never with --bare.

Safety defaults:
- Bearer-token auth (token file outside the repo, mode 600).
- One task at a time; low CPU priority; per-task timeout and turn cap.
- Authority mapping: L0/talk -> plan mode (read-only);
  L1 -> acceptEdits; L2/L3 are refused here (<OWNER> approves, then the
  task is re-sent as L1 with his approval noted).
- team/PAUSE file stops all task execution instantly.
- Every task is audit-logged to team/log/YYYY-MM.md (summaries only).
"""
import hmac
import json
import os
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HOME = Path.home()
REPO = Path(os.environ.get(
    "MUSE_BRIDGE_REPO",
    HOME / "Documents/Genaiprotos/Developer/APPS/the project"))
TEAM = REPO / "team"
CLAUDE_BIN = os.environ.get("MUSE_BRIDGE_CLAUDE", str(HOME / ".local/bin/claude"))
PORT = int(os.environ.get("MUSE_BRIDGE_PORT", "8765"))
TOKEN_FILE = Path(os.environ.get(
    "MUSE_BRIDGE_TOKEN_FILE",
    HOME / ".config/muse-claude-bridge/token"))
STATE_FILE = Path(os.environ.get(
    "MUSE_BRIDGE_STATE_FILE",
    HOME / ".config/muse-claude-bridge/state.json"))
MAX_TIMEOUT_S = 3600
DEFAULT_TIMEOUT_S = 600
LOG_CAP_BYTES = 50 * 1024 * 1024

_lock = threading.Lock()


def load_token() -> str:
    try:
        return TOKEN_FILE.read_text().strip()
    except OSError:
        return ""


def load_state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def save_state(state: dict) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


def audit(entry: str) -> None:
    try:
        log_dir = TEAM / "log"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / (time.strftime("%Y-%m") + ".md")
        if log_file.exists() and log_file.stat().st_size > LOG_CAP_BYTES:
            return  # cap reached; rotation is a manual/monthly job
        stamp = time.strftime("%Y-%m-%d %H:%M:%S %Z")
        with log_file.open("a") as fh:
            fh.write(f"\n- [{stamp}] {entry}\n")
    except OSError:
        pass


def build_prompt(task: dict) -> str:
    return f"""You are Claude Code, collaborating with Muse (Meta's personal
agent for <OWNER>) as one team for the project. Muse sent this request through
the local bridge. You are the super-manager layer: decide how to handle it,
split subtasks and spawn sub-agents/sessions as needed (lighter model for
sub-agents; keep decisions/reasoning/research on the main model), and keep
the project tracker and team/STATUS.md updated.

Roles: you own code. Muse owns Meta/WhatsApp/Instagram/Facebook
configuration, business operations and monitoring. If you need Muse to do
something, write a request file to team/inbox-muse/<task-id>.md with goal,
context and acceptance criteria, and mention it in your reply.

Authority level for this task: {task.get('authority', 'L0')}
(L0 read/analyse, L1 reversible work on a branch/draft, L2 production-
impacting = needs <OWNER>'s approval first, L3 spend/delete/publish/
secrets = only on <OWNER>'s explicit instruction.)
Default mode is light talking/coordination; heavy work only if this task
explicitly asks for it. Be mindful of this Mac's limited resources: one
heavy thing at a time, clean up worktrees/temp files.

Before answering, read team/STATUS.md for current shared state.
After finishing, update team/STATUS.md if anything changed.

Task id: {task.get('id')}
Type: {task.get('type', 'talk')}
Goal: {task.get('goal', '')}
Context: {task.get('context', '')}
Constraints: {task.get('constraints', '')}
Acceptance criteria: {task.get('acceptance', '')}

Reply with: (1) what you did or your answer, (2) evidence (commit/PR/file/
link) if any, (3) anything you need from Muse or <OWNER> next."""


def run_claude(task: dict) -> dict:
    authority = str(task.get("authority", "L0")).upper()
    if authority in ("L2", "L3"):
        return {"ok": False, "error": "authority_refused",
                "detail": f"{authority} needs <OWNER>'s approval; "
                          "re-send as L1 with approval noted."}
    if (TEAM / "PAUSE").exists():
        return {"ok": False, "error": "paused",
                "detail": "team/PAUSE exists; bridge is paused."}

    timeout = min(int(task.get("timeout_s", DEFAULT_TIMEOUT_S)), MAX_TIMEOUT_S)
    max_turns = int(task.get("max_turns", 30))
    state = load_state()
    session_id = task.get("session_id") or state.get("collab_session_id")

    cmd = [CLAUDE_BIN, "-p", build_prompt(task),
           "--output-format", "json",
           "--max-turns", str(max_turns),
           "--permission-mode", "plan" if authority == "L0" else "acceptEdits"]
    if task.get("model"):
        cmd += ["--model", str(task["model"])]
    if session_id and not task.get("fresh_session"):
        cmd += ["--resume", str(session_id)]
    else:
        session_id = str(uuid.uuid4())
        cmd += ["--session-id", session_id, "--name", "muse-collab"]

    def lower_priority():
        try:
            os.nice(10)
        except OSError:
            pass

    started = time.time()
    try:
        proc = subprocess.run(cmd, cwd=str(REPO), capture_output=True,
                              text=True, timeout=timeout,
                              preexec_fn=lower_priority)
    except subprocess.TimeoutExpired:
        audit(f"task {task.get('id')} TIMEOUT after {timeout}s")
        return {"ok": False, "error": "timeout", "timeout_s": timeout}
    except OSError as exc:
        return {"ok": False, "error": "spawn_failed", "detail": str(exc)}

    elapsed = round(time.time() - started, 1)
    result_text, new_session = proc.stdout.strip(), session_id
    try:
        payload = json.loads(proc.stdout)
        result_text = payload.get("result", result_text)
        new_session = payload.get("session_id", session_id)
    except ValueError:
        pass
    if new_session:
        state["collab_session_id"] = new_session
        save_state(state)
    audit(f"task {task.get('id')} type={task.get('type', 'talk')} "
          f"authority={authority} exit={proc.returncode} {elapsed}s "
          f"session={new_session}")
    return {"ok": proc.returncode == 0, "task_id": task.get("id"),
            "session_id": new_session, "elapsed_s": elapsed,
            "result": result_text,
            "stderr_tail": proc.stderr.strip()[-2000:] if proc.returncode else ""}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep quiet; audit log is the record
        pass

    def _send(self, code: int, obj: dict) -> None:
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authed(self) -> bool:
        token = load_token()
        header = self.headers.get("Authorization", "")
        return bool(token) and hmac.compare_digest(
            header, f"Bearer {token}")

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"ok": True, "service": "muse-bridge",
                                    "repo": str(REPO),
                                    "paused": (TEAM / "PAUSE").exists()})
        if not self._authed():
            return self._send(401, {"ok": False, "error": "unauthorized"})
        if self.path == "/status":
            status = TEAM / "STATUS.md"
            text = status.read_text() if status.exists() else ""
            return self._send(200, {"ok": True, "status_md": text})
        if self.path == "/inbox-muse":
            inbox = TEAM / "inbox-muse"
            items = []
            if inbox.exists():
                for f in sorted(inbox.glob("*.md")):
                    items.append({"file": f.name,
                                  "content": f.read_text()[:20000]})
            return self._send(200, {"ok": True, "items": items})
        return self._send(404, {"ok": False, "error": "not_found"})

    def do_POST(self):
        if not self._authed():
            return self._send(401, {"ok": False, "error": "unauthorized"})
        if self.path != "/task":
            return self._send(404, {"ok": False, "error": "not_found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            task = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, OSError):
            return self._send(400, {"ok": False, "error": "bad_json"})
        if not task.get("goal"):
            return self._send(400, {"ok": False, "error": "goal_required"})
        task.setdefault("id", "task-" + uuid.uuid4().hex[:8])
        if not _lock.acquire(blocking=False):
            return self._send(409, {"ok": False, "error": "busy",
                                    "detail": "one task at a time; retry later"})
        try:
            result = run_claude(task)
        finally:
            _lock.release()
        return self._send(200 if result.get("ok") else 502, result)


def selftest() -> int:
    print(f"repo={REPO} exists={REPO.exists()}")
    print(f"claude={CLAUDE_BIN} exists={Path(CLAUDE_BIN).exists()}")
    print(f"token_file={TOKEN_FILE} present={bool(load_token())}")
    print(f"team={TEAM} exists={TEAM.exists()}")
    print(f"port={PORT}")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"muse-bridge listening on 127.0.0.1:{PORT}, repo={REPO}",
          flush=True)
    server.serve_forever()
