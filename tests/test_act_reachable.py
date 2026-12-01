"""Every row on ACT can be reached from the keyboard.

ACT lists 13 or 14 actions on every authored case, but the terminal used to act only on the
single keys 1-9. Build the model (row 10) and Write the memo (row 11) could not be done from
the browser at all, and without the memo there is no committee and no trade.

There is no JavaScript engine in the test environment, so the front-end half is a check on
`web/index.html`'s source: the ACT handler must take the digit 0 (the second digit of 10),
combine two digits into one row, and accept a typed row number on the command line.
"""
from __future__ import annotations

import re
from pathlib import Path

from situations import library
from web import server, terminal as T

INDEX = Path(__file__).resolve().parents[1] / "web" / "index.html"


def test_act_has_rows_past_nine_on_every_authored_case():
    """The reason the two-digit path matters: the model and the memo sit past row nine."""
    g = server.Game()
    for cid in library.case_ids():
        keys = T.scr_act(g, library.get_case(cid))["act_keys"]
        order = [a for st in g.stations_in_order() for a in st["actions"]]
        assert len(keys) >= 10, cid
        assert len(keys) <= 99, cid           # two digits is enough
        assert "model" in order and "memo" in order


def test_index_acts_on_two_digit_rows():
    src = INDEX.read_text()
    # The keydown handler on ACT must let 0 through, or "10" can never be typed.
    hit = re.search(r"TE\.fn === 'ACT' && /\^\[([0-9-]+)\]\$/\.test\(k\)", src)
    assert hit, "ACT keydown handler not found"
    assert hit.group(1).startswith("0"), "ACT ignores the digit 0, so rows 10+ are unreachable"
    # Two digits make one row.
    body = src[src.index("function actDigit("):src.index("async function actDo(")]
    assert "* 10 + d" in body
    # A row number typed and entered on the command line does that row.
    assert re.search(r"TE\.fn === 'ACT' && parts\.length === 1 && /\^\[0-9\]\{1,2\}\$/", src)
