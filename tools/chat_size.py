"""How much context a Claude Code chat is carrying, read from its transcript.

Every turn resends the whole conversation, so a long chat costs more per message.
Used by the UserPromptSubmit hook in .claude/settings.json, and by hand:

    python3 tools/chat_size.py            # every chat in this project
"""
import json, sys
from pathlib import Path

WARN, STOP = 180_000, 250_000   # tokens of context


def context_tokens(path):
    """Context size at the latest reply: input + cache read + cache write."""
    last = 0
    try:
        with open(path, "rb") as f:
            for line in f:
                if b'"usage"' not in line:
                    continue
                try:
                    u = json.loads(line).get("message", {}).get("usage") or {}
                except ValueError:
                    continue
                n = (u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0)
                     + u.get("cache_creation_input_tokens", 0))
                if n:
                    last = n
    except OSError:
        pass
    return last


def hook():
    data = json.load(sys.stdin)
    n = context_tokens(data.get("transcript_path", ""))
    if n < WARN:
        return
    level = "very long" if n >= STOP else "getting long"
    msg = (f"[chat-size] This chat is {level}: about {n // 1000}k tokens of context, "
           f"resent on every message. Before answering, tell the user in one line, and "
           f"follow the 'Keeping chats cheap' procedure in the root CLAUDE.md: offer to "
           f"write a short handoff to docs/handoff/<chat>.md and clear this chat.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                             "additionalContext": msg}}))


def report():
    d = Path.home() / ".claude/projects" / ("-" + str(Path.cwd()).strip("/").replace("/", "-"))
    rows = sorted(((context_tokens(p), p) for p in d.glob("*.jsonl")), reverse=True)
    for n, p in rows[:20]:
        flag = "CLEAR" if n >= STOP else "long" if n >= WARN else ""
        print(f"{n // 1000:>5}k  {flag:<5}  {p.stem}")


if __name__ == "__main__":
    hook() if "--hook" in sys.argv else report()
