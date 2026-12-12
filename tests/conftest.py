import hashlib
import json
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# --------------------------------------------------------------------- the player's files
#
# The suite must never touch the campaign being played. For a long time it did: about a
# dozen tests build `web.server.Game()` with no redirection, so they loaded the real
# `data/career.json`, overwrote `knowledge.unlocked` to set up a case, and one of them then
# called `exclude_comp`, which saves. Every full run replaced the player's research with
# exactly {"CALD": ["screened", "comps"]} and left four of Calderon's comps excluded. The
# reset test redirected the save but not the models folder, so `Game.reset` moved the
# player's graded workbooks into an archive. Vinh found it as "where is my progress".
#
# So both paths are redirected here, at import, before any test module can import
# `web.server` (which builds a Game, and saves it, at import time). `Career.save` and
# friends bind their default path when the class is defined, so the defaults are
# rewritten too. Tests that monkeypatch these paths themselves restore to these values.
_SANDBOX = Path(tempfile.mkdtemp(prefix="distressed-tests-"))

from career import model as _model  # noqa: E402
import drills.core as _drills_core  # noqa: E402

_REAL_SAVE = _model.SAVE_PATH
_REAL_MODELS = _drills_core.MODELS_DIR
_model.SAVE_PATH = _SANDBOX / "data" / "career.json"
_model.SAVE_PATH.parent.mkdir(parents=True)
for _name, _rest in (("save", ()), ("load", ()), ("archive", ("",)), ("archives", ()),
                     ("prune", (None,))):
    _fn = getattr(_model.Career, _name)
    _fn = getattr(_fn, "__func__", _fn)
    _fn.__defaults__ = (_model.SAVE_PATH,) + _rest
_drills_core.MODELS_DIR = _SANDBOX / "models"


def _fingerprint() -> dict[str, str]:
    """Every file the player owns: the save, its archives, and every workbook."""
    out = {}
    for base in (_REAL_SAVE.parent, _REAL_MODELS):
        if base.exists():
            for p in sorted(base.rglob("*")):
                # The running game's lock and its in-flight write are its own business.
                if p.is_file() and not p.name.endswith((".lock", ".tmp")):
                    out[str(p.relative_to(ROOT))] = hashlib.md5(p.read_bytes()).hexdigest()
    return out


@pytest.fixture(scope="session", autouse=True)
def the_players_files_are_never_touched():
    """Fails the run if anything in data/ or models/ changed, appeared or vanished."""
    before = _fingerprint()
    yield
    after = _fingerprint()
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    assert not changed, ("the test suite touched the player's own files:\n  "
                         + "\n  ".join(changed))


@pytest.fixture(autouse=True)
def no_guided_case_left_open():
    """A test that enters the guided case and stops there leaves the sandbox's practice
    save marked open, and every later `Game()` would start inside it (the game reopens an
    unfinished guided case at start-up). Close it after each test, the way SKIP does."""
    yield
    from career import model
    p = model.SAVE_PATH.with_name("practice.json")
    try:
        d = json.loads(p.read_text())
    except (OSError, ValueError):
        return
    if (d.get("guide") or {}).get("active"):
        d["guide"]["active"] = False
        p.write_text(json.dumps(d))


from core.simulation import Simulation, load_config  # noqa: E402


@pytest.fixture(scope="session")
def cfg():
    return load_config(ROOT / "config" / "simulation.yaml")


@pytest.fixture(scope="session")
def sim(cfg):
    return Simulation(dict(cfg)).run()
