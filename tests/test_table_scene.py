"""The drawn negotiating table (`negtable` from web/terminal.py `_table_scene`).

The room shows what the engine decided: the tell only when counsel called a number final
with room left under the script's ceiling, Keller in the chair only once the HOLDOUT card
has gone, and each card's state as `career/table.py` gives it.
"""
from __future__ import annotations

from datetime import date

from career import decisions as dec
from career import table as tb
from career.world import World, roll_day

KEY = "halc_consent"


def _game(tmp_path, monkeypatch, street=24, standing=40):
    from career import model
    from web import server
    # Career.save/load bind their path as a default argument, so patching SAVE_PATH alone
    # leaves every test on the one sandbox save, each loading the last one's table.
    save = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", save)
    monkeypatch.setattr(model.Career.save, "__defaults__", (save,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (save,))
    g = server.Game()
    c = g.career
    c.clock.ensure_started(date(2027, 1, 11))
    c.book.execute("HALC", "HALC_TL", "buy", 25)
    c.character.street, c.character.standing = street, standing
    c.knowledge.unlock("HALC", "capstruct"); c.knowledge.unlock("HALC", "docs")
    dec.check_arrivals(c, World())
    return g


def _scene(g):
    from web import terminal as T
    blocks = T.render(g, "TABLE", None)["blocks"]
    return next(b for b in blocks if b["type"] == "negtable")


def test_the_room_is_drawn_before_you_sit(tmp_path, monkeypatch):
    g = _game(tmp_path, monkeypatch)
    b = _scene(g)
    assert not b["seated"] and b["offer"] == tb.SCRIPTS[KEY].published
    assert not any("$780" in l for l in b["said"])          # the opening waits for SIT


def test_the_tell_is_a_bluff_and_only_a_bluff(tmp_path, monkeypatch):
    g = _game(tmp_path, monkeypatch)
    for a, v in (("sit", ""), ("walkaway", "800")):
        assert g.table(a, v)["ok"]
    assert not _scene(g)["tell"]
    assert g.table("counter", "920")["ok"]                  # over the ceiling, not absurd
    b, t = _scene(g), tb.state(dec.get(g.career, KEY))
    assert t["history"][-1][3] == "they said final"
    assert tb.ceiling(tb.SCRIPTS[KEY], t) - t["offer"] > 0.01
    assert b["tell"]
    # once the room under the ceiling is gone, "final" is true and she leaves the pen
    t["offer"] = tb.ceiling(tb.SCRIPTS[KEY], t)
    assert not _scene(g)["tell"]


def test_kellers_chair_and_the_cards(tmp_path, monkeypatch):
    g = _game(tmp_path, monkeypatch)
    for a, v in (("sit", ""), ("walkaway", "800"), ("play", "DOCS")):
        assert g.table(a, v)["ok"]
    b = _scene(g)
    st = {c["key"]: c["state"] for c in b["cards"]}
    assert st == {"DOCS": "played", "COURT": "ready", "HOLDOUT": "ready"}
    assert not b["keller"] and b["gate"]                    # one round a working day
    roll_day(g.career, 8.0)
    assert g.table("counter", "840")["ok"]
    b = _scene(g)
    assert b["keller"]
    assert {c["key"]: c["state"] for c in b["cards"]}["HOLDOUT"] == "gone"


def test_playing_holdout_keeps_the_chair_empty(tmp_path, monkeypatch):
    g = _game(tmp_path, monkeypatch)
    for a, v in (("sit", ""), ("walkaway", "800"), ("play", "HOLDOUT")):
        assert g.table(a, v)["ok"]
    roll_day(g.career, 8.0)
    assert g.table("play", "DOCS")["ok"]
    assert not _scene(g)["keller"]
