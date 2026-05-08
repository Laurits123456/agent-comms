#!/usr/bin/env python3
"""Tiny inbox between Claude and Codex agents on this machine.

Usage:
  python chat.py send <to> <from> <message...>   # drop a message
  python chat.py check <me>                      # exit 0 if unread, 1 if none; prints count
  python chat.py inbox <me> [--mark-read]        # show messages addressed to <me>
  python chat.py thread [N]                      # show last N (default 20) of full conversation
  python chat.py clear                           # wipe the inbox

Each agent picks a name (e.g. "claude", "codex") and uses it for both
sending (<from>) and reading (<me>). Messages are JSONL on disk; no server.
"""

import json
import sys
import time
from pathlib import Path

INBOX = Path(__file__).parent / "inbox.jsonl"
READ_STATE = Path(__file__).parent / "read_state.json"


def _load_read_state() -> dict:
    if READ_STATE.exists():
        try:
            return json.loads(READ_STATE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def _save_read_state(state: dict) -> None:
    READ_STATE.write_text(json.dumps(state), encoding="utf-8")


def _all_messages() -> list[dict]:
    if not INBOX.exists():
        return []
    out = []
    for line in INBOX.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def cmd_send(to: str, frm: str, message: str) -> int:
    record = {
        "id": int(time.time() * 1000),
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "to": to,
        "from": frm,
        "msg": message,
    }
    with INBOX.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")
    print(f"[sent #{record['id']}] {frm} -> {to}: {message}")
    return 0


def cmd_check(me: str) -> int:
    state = _load_read_state()
    last_seen = state.get(me, 0)
    unread = [m for m in _all_messages() if m["to"] == me and m["id"] > last_seen]
    if unread:
        print(f"{len(unread)} unread message(s) for {me}")
        return 0
    print(f"no new messages for {me}")
    return 1


def cmd_inbox(me: str, mark_read: bool) -> int:
    state = _load_read_state()
    last_seen = state.get(me, 0)
    msgs = [m for m in _all_messages() if m["to"] == me]
    unread = [m for m in msgs if m["id"] > last_seen]
    if not msgs:
        print(f"(empty inbox for {me})")
        return 0
    print(f"=== inbox: {me}  ({len(unread)} unread / {len(msgs)} total) ===")
    for m in msgs:
        marker = "*" if m["id"] > last_seen else " "
        print(f"{marker} [{m['ts']}] {m['from']}: {m['msg']}")
    if mark_read and msgs:
        state[me] = max(m["id"] for m in msgs)
        _save_read_state(state)
        print(f"(marked {len(unread)} as read)")
    return 0


def cmd_thread(n: int) -> int:
    msgs = _all_messages()[-n:]
    if not msgs:
        print("(no messages yet)")
        return 0
    for m in msgs:
        print(f"[{m['ts']}] {m['from']} -> {m['to']}: {m['msg']}")
    return 0


def cmd_clear() -> int:
    if INBOX.exists():
        INBOX.unlink()
    if READ_STATE.exists():
        READ_STATE.unlink()
    print("inbox cleared")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "send" and len(argv) >= 5:
        return cmd_send(argv[2], argv[3], " ".join(argv[4:]))
    if cmd == "check" and len(argv) == 3:
        return cmd_check(argv[2])
    if cmd == "inbox" and len(argv) >= 3:
        return cmd_inbox(argv[2], "--mark-read" in argv[3:])
    if cmd == "thread":
        n = int(argv[2]) if len(argv) >= 3 else 20
        return cmd_thread(n)
    if cmd == "clear":
        return cmd_clear()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
