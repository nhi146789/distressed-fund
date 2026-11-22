"""A save that cannot be read is never replaced.

`Career.load` caught every exception and returned None, which is also what it returns
when there is no save at all, and `Game._boot` answers None by starting a new campaign
and saving it — over the file it had just failed to read. `Career.save` wrote with
`write_text`, which empties the file before filling it, and the server restarts itself
whenever a source file changes, so a boot could read a save mid-write. Together: one bad
read during a restart and a real campaign was silently replaced by day zero. It happened
to Vinh's campaign on 21 Nov 2026 during a day of edits that restarted his server many
times, and nothing recorded why, because the exception was thrown away.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from career import model
from career.model import Career, UnreadableSave


def _real_save(path: Path) -> Career:
    c = Career()
    c.character.name = "Vinh"
    c.character.xp = 188
    c.save(path)
    return c


def test_a_missing_save_is_a_new_campaign(tmp_path):
    assert Career.load(tmp_path / "career.json") is None


def test_an_unreadable_save_is_an_error_not_an_empty_campaign(tmp_path):
    p = tmp_path / "career.json"
    p.write_text('{"version": 1, "character": {"name": "Vinh"')       # cut off mid-write
    before = p.read_bytes()
    with pytest.raises(UnreadableSave) as e:
        Career.load(p)
    assert p.read_bytes() == before, "the unreadable save was touched"
    kept = list(tmp_path.glob("career-unreadable-*.json"))
    assert len(kept) == 1 and kept[0].read_bytes() == before, "a copy is set aside"
    assert "career.json" in str(e.value)


def test_the_game_refuses_to_start_rather_than_overwrite(tmp_path, monkeypatch):
    from web import server                 # imported first: building the module boots a game
    p = tmp_path / "career.json"
    p.write_text("{not json")
    monkeypatch.setattr(model, "SAVE_PATH", p)
    monkeypatch.setattr(Career.save, "__defaults__", (p,))
    monkeypatch.setattr(Career.load.__func__, "__defaults__", (p,))
    with pytest.raises(UnreadableSave):
        server.Game()
    assert p.read_text() == "{not json", "boot wrote a fresh campaign over the real one"


def test_a_read_that_lands_mid_write_is_retried(tmp_path, monkeypatch):
    p = tmp_path / "career.json"
    _real_save(p)
    real = Path.read_text
    calls = {"n": 0}

    def flaky(self, *a, **kw):
        if self == p and calls["n"] == 0:
            calls["n"] += 1
            return ""                                   # what a reader sees mid-write
        return real(self, *a, **kw)

    monkeypatch.setattr(Path, "read_text", flaky)
    monkeypatch.setattr(model, "LOAD_RETRY_SECONDS", 0.0)
    c = Career.load(p)
    assert c is not None and c.character.name == "Vinh"


def test_saving_never_leaves_a_half_written_file(tmp_path, monkeypatch):
    """Written beside the save and moved into place, so a reader sees old or new, never half."""
    p = tmp_path / "career.json"
    _real_save(p)
    seen = []
    real_replace = os.replace

    def spy(src, dst):
        seen.append((Path(src), Path(dst)))
        # at the moment of the swap the real save is still the old, complete one
        json.loads(Path(dst).read_text())
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", spy)
    c = Career.load(p)
    c.character.xp = 500
    c.save(p)
    assert seen and seen[-1][1] == p and seen[-1][0].parent == p.parent
    assert Career.load(p).character.xp == 500
    assert not [f for f in tmp_path.iterdir() if f.name.endswith(".tmp")], "temp file left"
