"""One game per save.

Two servers ran against one save for a day — `play.command` on 8777 and a second started
from a shell on 8778 — each restarting on every source change and saving on boot. With
the non-atomic write that was how a campaign was lost; with the write made atomic it was
still a lost update waiting to happen, because whichever server acted last wrote its own
memory over the other's progress. The save now carries a lock: the first game to boot
holds it, a second refuses to start and says where the first one is, and nothing can
write the save while another live process holds it. A lock left by a process that has
gone is taken over, so a crash never locks the player out.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import pytest

from career import model
from career.model import Career, SaveLocked, acquire_lock, lock_path, record_port, release_lock


@pytest.fixture
def other():
    """A live process that is not this one, standing in for the other server."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    yield p.pid
    p.kill()
    p.wait()


def _held_by(save, pid, port=8778):
    lock_path(save).write_text(json.dumps({"pid": pid, "port": port, "started": "earlier"}))


def test_the_first_game_takes_the_lock_and_can_take_it_again(tmp_path):
    save = tmp_path / "career.json"
    acquire_lock(save)
    held = json.loads(lock_path(save).read_text())
    assert held["pid"] == os.getpid()
    acquire_lock(save)               # the auto-reload restarts in the same process


def test_a_second_game_refuses_to_start_and_says_where_the_first_is(tmp_path, other):
    save = tmp_path / "career.json"
    _held_by(save, other)
    with pytest.raises(SaveLocked) as e:
        acquire_lock(save)
    assert "8778" in str(e.value) and str(other) in str(e.value)


def test_nothing_can_write_the_save_while_another_game_holds_it(tmp_path, other):
    save = tmp_path / "career.json"
    c = Career()
    c.character.name = "Vinh"
    c.save(save)
    before = save.read_bytes()
    _held_by(save, other)
    c.character.xp = 999
    with pytest.raises(SaveLocked):
        c.save(save)
    assert save.read_bytes() == before, "a second game wrote over the first one's save"


def test_a_lock_left_by_a_game_that_has_gone_is_taken_over(tmp_path):
    save = tmp_path / "career.json"
    gone = subprocess.Popen([sys.executable, "-c", "pass"])
    gone.wait()
    _held_by(save, gone.pid)
    acquire_lock(save)
    assert json.loads(lock_path(save).read_text())["pid"] == os.getpid()


def test_the_port_is_recorded_once_the_server_binds_it(tmp_path):
    save = tmp_path / "career.json"
    acquire_lock(save)
    record_port(8777, save)
    assert json.loads(lock_path(save).read_text())["port"] == 8777


def test_releasing_removes_only_our_own_lock(tmp_path, other):
    save = tmp_path / "career.json"
    acquire_lock(save)
    release_lock(save)
    assert not lock_path(save).exists()
    _held_by(save, other)
    release_lock(save)
    assert lock_path(save).exists(), "released someone else's lock"


def test_the_server_refuses_to_boot_over_a_live_game(tmp_path, monkeypatch, other):
    from web import server                 # imported first: building the module boots a game
    save = tmp_path / "career.json"
    c = Career()
    c.character.name = "Vinh"
    c.save(save)
    before = save.read_bytes()
    _held_by(save, other)
    monkeypatch.setattr(model, "SAVE_PATH", save)
    monkeypatch.setattr(Career.save, "__defaults__", (save,))
    monkeypatch.setattr(Career.load.__func__, "__defaults__", (save,))
    with pytest.raises(SaveLocked):
        server.Game()
    assert save.read_bytes() == before


def test_booting_the_game_takes_the_lock(tmp_path, monkeypatch):
    """The first game must hold the save, or the second has nothing to stop at."""
    from web import server
    save = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", save)
    monkeypatch.setattr(Career.save, "__defaults__", (save,))
    monkeypatch.setattr(Career.load.__func__, "__defaults__", (save,))
    server.Game()
    assert json.loads(lock_path(save).read_text())["pid"] == os.getpid()
