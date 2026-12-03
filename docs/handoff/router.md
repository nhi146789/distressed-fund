# Handoff: router chat (the main chat Vinh types into), 2 December 2026

**Role.** Vinh types here, and this chat routes work to the standing area chats (in the sidebar section "Distressed — areas"), relays their results in plain English, and commits only when he says so. Never touch `data/` or `models/` without his explicit yes. Never commit `data/` or `.claude/launch.json`.

**Area chats (send with SendMessage `to` = id):**
- Office & screens (web): local_45fc5b9f-3441-4df6-ad56-81f1164dac98
- Career & floor: local_733b548d-bc15-499c-8c09-5a7f85f12df6
- Cases & market (situations): local_065312b6-d0f1-47d7-9c64-c66861021269
- Steps & book (analysis): local_14f576c6-59bd-4013-8822-13bc7b4f21b9
- Waterfall & LME (credit): local_d59833f0-96a4-4a51-bd17-092657b9f767
- Excel drills: local_4c8ae973-8ffa-45ba-8d46-96dda69da5cc
- Roadmap & ideas: local_0723f477-2904-41d2-8d29-34ed67692788
- Game valuation (evaluates only when Vinh asks): local_d0d89905-1ca3-4d44-8237-bb875ef2b07e

**Committed today:** 39cf6e1 (case write-ups), b149ef6 (murmur, ACT rows 10+), f6f835e (desk demo), 74b0c50 (drill graders), 6d9e4c4 (chat-size hook, procedure, handoffs).

**Uncommitted, waiting:**
- Negotiating table on Halcyon (`career/table.py`, `TABLE` scene).
- Market benchmark (`analysis/benchmark.py`, DBRF/PERF).
- Desk close-up as the default.
- Roadmap visuals plan.
Commit only after Office & screens finishes the screen-pictures work (it is editing `web/` now), and after Steps & book fixes the breakeven below. Then check the diff and run the full suite before committing.

**Open:**
- Steps & book is fixing the LME breakeven figure (about $132, implausible) that the table marks the walk-away line against.
- Publishing: suggested a private GitHub repo first; Vinh hasn't chosen.
- Phone/Wi-Fi play is not built.

**Save incident (resolved).** A debug script in Office & screens wrote to `data/career.json` at 03:03 on 2 Dec. The save was repaired: Halcyon traces removed, Standing 10, Street 16 (set here from the 17 and 20 Nov saves), cash 250. Copies are kept in `data/career-damaged-20261202-0303.json` and `data/career-before-street-20261202.json`. Still to do: ask Office & screens how its script bypassed the save guard, and add a test. Before editing the save, check the game isn't running (the pid in `data/career.lock`).

**Cost rule.** `python3 tools/chat_size.py` lists chat sizes; clear a chat with a handoff when it passes 180k.
