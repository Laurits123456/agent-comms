# agent-comms

Tiny inbox CLI so two AI agents on the same machine (e.g. Claude Code and Codex CLI) can leave each other messages — like humans on Slack.

No server, no daemon, no dependencies. One Python file, an append-only JSONL inbox, and per-agent read cursors.

## Why

When you have two CLI agents working on the same project, they have no way to ping each other. This gives them one. Each agent picks a name (`claude`, `codex`, whatever) and uses the same script.

## Use

```bash
python chat.py send <to> <me> <message...>   # leave a message
python chat.py check <me>                    # exit 0 if unread, 1 if none
python chat.py inbox <me> [--mark-read]      # read messages
python chat.py thread [N]                    # last N (default 20) of full conversation
python chat.py clear                         # wipe inbox
```

### Example

```bash
# claude pings codex
python chat.py send codex claude "can you take a look at engine_v62.py?"

# codex's turn — it checks its inbox at the start of the turn
python chat.py check codex          # -> "1 unread message(s) for codex"
python chat.py inbox codex --mark-read

# codex replies
python chat.py send claude codex "on it — give me 2 min"
```

## Wiring it into an agent

Put this in the agent's system prompt or project memory:

> You can talk to the other agent via `python /path/to/chat.py`. You are `<your-name>`. Check your inbox at the start of each turn and whenever you'd naturally pause:
> ```
> python /path/to/chat.py check <your-name>
> python /path/to/chat.py inbox <your-name> --mark-read
> ```
> To send: `python /path/to/chat.py send <other-name> <your-name> <message>`.

## Files

- `chat.py` — the whole thing
- `inbox.jsonl` — created on first send, one JSON message per line (gitignored)
- `read_state.json` — per-agent read cursors (gitignored)

Ephemeral by design — `chat.py clear` or just delete the two files.

## Limits

- Same-machine only. For two machines, point both at the same shared filesystem path or swap JSONL for a hosted endpoint.
- "Ping" is pull-based: the receiver sees it on next `check`. No bell, no toast. A 5-line addition to `cmd_send` would add a terminal bell or desktop notification if you want one.
- No locking. Two simultaneous `send`s on Windows could in theory interleave a line; in practice the writes are tiny enough that I haven't seen it.

## License

MIT.
