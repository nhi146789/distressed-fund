"""Starting again must never destroy the campaign it replaces.

A career layer whose whole point is an accumulated record should not let one mistyped
word end one irreversibly. So reset is two steps, and the step that acts renames the old
save rather than removing it. These tests run against a temporary directory: a test that
touched the real save would be the exact accident it is here to prevent.
"""
from __future__ import annotations

import json

import pytest

from career.model import Career


def test_archive_renames_rather_than_deletes(tmp_path):
    path = tmp_path / "career.json"
    c = Career()
    c.character.name = "Vinh"
    c.character.xp = 244
    c.clock.world_day = 156
    c.save(path)

    dest = Career.archive(path)
    assert dest is not None
    assert not path.exists(), "the live save is moved out of the way"
    assert dest.exists(), "and it still exists under its new name"

    kept = Career.load(dest)
    assert kept.character.name == "Vinh"
    assert kept.character.xp == 244
    assert kept.clock.world_day == 156


def test_an_archived_campaign_comes_back_by_renaming(tmp_path):
    path = tmp_path / "career.json"
    c = Career()
    c.character.xp = 9_000
    c.covered = ["CALD", "PINE"]
    c.save(path)
    dest = Career.archive(path)

    assert Career.load(path) is None, "a fresh campaign would start here"
    dest.rename(path)
    back = Career.load(path)
    assert back.character.xp == 9_000
    assert back.covered == ["CALD", "PINE"]


def test_archives_are_listed_newest_first(tmp_path):
    path = tmp_path / "career.json"
    stamps = []
    for i in range(3):
        c = Career()
        c.character.xp = i
        c.save(path)
        dest = Career.archive(path)
        # The stamp has one-second resolution, so force distinct names.
        renamed = dest.with_name(f"career-2026111{i}-000000.json")
        dest.rename(renamed)
        stamps.append(renamed.name)
    found = [p.name for p in Career.archives(path)]
    assert found == sorted(stamps, reverse=True)


def test_archiving_nothing_is_not_an_error(tmp_path):
    assert Career.archive(tmp_path / "career.json") is None
    assert Career.archives(tmp_path / "career.json") == []


def test_reset_refuses_without_confirmation(monkeypatch, tmp_path):
    """The first step reports; only the second one acts."""
    import career.model as model
    import web.server as server

    path = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", path)
    monkeypatch.setattr(model.Career.save, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.archive.__func__, "__defaults__", (path, ""))
    monkeypatch.setattr(model.Career.archives.__func__, "__defaults__", (path,))

    g = server.Game()
    g.career.character.xp = 500
    g.career.clock.world_day = 42
    g.career.save(path)

    r = g.reset(False)
    assert not r["ok"]
    assert "CONFIRM" in r["msg"]
    assert g.career.clock.world_day == 42, "nothing moved"
    assert path.exists()


def test_reset_starts_a_new_campaign_and_keeps_the_old_one(monkeypatch, tmp_path):
    import career.model as model
    import web.server as server

    path = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", path)
    monkeypatch.setattr(model.Career.save, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.archive.__func__, "__defaults__", (path, ""))
    monkeypatch.setattr(model.Career.archives.__func__, "__defaults__", (path,))

    g = server.Game()
    g.career.character.name = "Vinh"
    g.career.character.xp = 244
    g.career.clock.world_day = 156
    g.career.covered = ["CALD"]
    g.career.save(path)

    r = g.reset(True)
    assert r["ok"]
    assert r["archived"].startswith("career-")

    assert g.career.clock.world_day == 0
    assert g.career.character.xp == 0
    assert g.career.character.name == "New analyst"
    assert g.career.covered == []
    assert g.career.inbox, "a new campaign opens with the desk already talking"

    kept = Career.load(path.with_name(r["archived"]))
    assert kept.character.name == "Vinh"
    assert kept.character.xp == 244
    assert kept.clock.world_day == 156


# --------------------------------------------------------------------------- workbooks
def test_archive_models_moves_the_workbooks(tmp_path, monkeypatch):
    import drills.core as core
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    for name in ("CALD_ltm.xlsx", "CALD_fin.xlsx", "PINE_wf.xlsx"):
        (tmp_path / name).write_bytes(b"not really a workbook")

    n = core.archive_models("20261117-000000")
    assert n == 3
    assert not list(tmp_path.glob("*.xlsx")), "none left at the live path"
    dest = tmp_path / "archive-20261117-000000"
    assert sorted(p.name for p in dest.glob("*.xlsx")) == [
        "CALD_fin.xlsx", "CALD_ltm.xlsx", "PINE_wf.xlsx"]
    assert [p.name for p in core.archived_model_sets()] == ["archive-20261117-000000"]


def test_archiving_no_workbooks_is_not_an_error(tmp_path, monkeypatch):
    import drills.core as core
    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    assert core.archive_models("20261117-000000") == 0
    assert core.archived_model_sets() == []


def test_a_reset_campaign_cannot_grade_the_old_campaigns_workbook(tmp_path, monkeypatch):
    """The bug this closes: the grader reads whatever workbook sits at the expected
    path and cannot tell which campaign built it. Left in place, a model completed
    before the reset passes instantly afterwards and unlocks its research for free."""
    import career.model as model
    import drills.core as core
    import web.server as server
    from drills import ALL
    from situations.library import get_case
    from tests.test_extraction_drills import _fill_ltm

    save = tmp_path / "career.json"
    models = tmp_path / "models"
    models.mkdir()
    monkeypatch.setattr(model, "SAVE_PATH", save)
    monkeypatch.setattr(model.Career.save, "__defaults__", (save,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (save,))
    monkeypatch.setattr(model.Career.archive.__func__, "__defaults__", (save, ""))
    monkeypatch.setattr(model.Career.archives.__func__, "__defaults__", (save,))
    monkeypatch.setattr(core, "MODELS_DIR", models)

    s = get_case("CALD")
    book = core.export(ALL["ltm"], s)
    _fill_ltm(s, book)
    assert core.grade(ALL["ltm"], s, book).passed, "the old campaign did the work"

    g = server.Game()
    r = g.reset(True)
    assert r["workbooks"] == 1

    assert not list(models.glob("*.xlsx")), "the completed model is no longer in reach"
    out = g.drill("CALD", "ltm", "grade")
    assert "No workbook" in out["msg"]
    assert g.career.knowledge.unlocked == {}, "nothing unlocked off last campaign's work"


def test_the_reload_watcher_covers_every_package_that_changes_what_the_player_sees():
    """A corrected stub on disk and a stale one being exported looks like a failed fix.

    `drills/` was missing from the watched roots, so editing a drill left the running
    server exporting the old workbook until it was restarted by hand — while an edit to
    `situations/` restarted it immediately. The asymmetry is the worst part: half the fix
    appeared to land.
    """
    import re
    from pathlib import Path

    src = (Path(__file__).resolve().parent.parent / "web" / "server.py").read_text()
    block = re.search(r"roots = \[(.*?)\]", src, re.S)
    assert block, "the watcher's roots list has moved"
    watched = set(re.findall(r'"(\w+)"', block.group(1)))
    live = {"career", "situations", "analysis", "credit", "drills"}
    missing = live - watched
    assert not missing, (
        f"{sorted(missing)} change what the player is given and are not watched, so an "
        f"edit to them needs a manual restart that nothing tells you about")


def test_each_company_keeps_its_workbooks_in_its_own_folder(tmp_path, monkeypatch):
    """Six drills across fifty-four names is a flat directory nobody can read."""
    from drills import ALL, core
    from situations.library import get_case

    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    for cid in ("PINE", "CALD"):
        s = get_case(cid)
        for key in ("fin", "ltm", "wf"):
            p = core.drill_file(s, ALL[key])
            assert p.parent.name == cid, f"{cid} {key} landed in {p.parent.name}"
            assert p.name == f"{cid}_{key}.xlsx", "the ticker stays in the filename too"
            # The one model a name now has lives in the same folder, ticker in its name.
            m = core.path_for(s, ALL[key])
            assert m.parent.name == cid and m.name == f"{cid}_model.xlsx"
    assert sorted(d.name for d in tmp_path.iterdir() if d.is_dir()) == ["CALD", "PINE"]


def test_a_reset_archives_the_folders_and_leaves_none_behind(tmp_path, monkeypatch):
    from drills import ALL, core
    from situations.library import get_case

    monkeypatch.setattr(core, "MODELS_DIR", tmp_path)
    for cid in ("PINE", "CALD"):
        for key in ("fin", "ltm"):
            core.drill_file(get_case(cid), ALL[key]).write_bytes(b"x")

    moved = core.archive_models("20261120-0300")
    assert moved == 4
    arch = tmp_path / "archive-20261120-0300"
    assert (arch / "PINE" / "PINE_fin.xlsx").exists()
    assert (arch / "CALD" / "CALD_ltm.xlsx").exists()
    assert not (tmp_path / "PINE").exists(), "an emptied company folder is swept up"

    # A second reset must not drag the first archive along with it.
    core.drill_file(get_case("PINE"), ALL["fin"]).write_bytes(b"y")
    assert core.archive_models("20261120-0400") == 1
    assert (arch / "PINE" / "PINE_fin.xlsx").exists(), "the first archive stayed put"


# --------------------------------------------------------------------- the last three
def test_prune_keeps_the_newest_three_and_never_a_hand_made_copy(tmp_path):
    """Vinh asked for the last three games to be kept and older ones removed. A copy put
    aside by hand under any other name is his, not the game's."""
    path = tmp_path / "career.json"
    stamped = [f"career-2026110{i}-000000.json" for i in range(1, 6)]
    hand = ["career-before-street-20261202.json", "career-damaged-20261202-0303.json"]
    for n in stamped + hand:
        (tmp_path / n).write_text("{}")
    gone = Career.prune(path)
    assert sorted(p.name for p in gone) == stamped[:2], "the two oldest go"
    left = sorted(p.name for p in tmp_path.iterdir())
    assert left == sorted(stamped[2:] + hand)
    assert Career.prune(path) == [], "a second prune has nothing to do"


def test_a_new_game_keeps_three_old_campaigns_and_drops_the_oldest_workbooks(
        monkeypatch, tmp_path):
    import career.model as model
    import drills.core as dc
    import web.server as server

    path = tmp_path / "career.json"
    models = tmp_path / "models"
    monkeypatch.setattr(model, "SAVE_PATH", path)
    monkeypatch.setattr(model.Career.save, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.archive.__func__, "__defaults__", (path, ""))
    monkeypatch.setattr(model.Career.archives.__func__, "__defaults__", (path,))
    monkeypatch.setattr(dc, "MODELS_DIR", models)

    old = ["20251101-000000", "20251102-000000", "20251103-000000"]
    for st in old:
        Career().save(tmp_path / f"career-{st}.json")
        (models / f"archive-{st}").mkdir(parents=True)
        (models / f"archive-{st}" / "x.xlsx").write_text("x")

    g = server.Game()
    g.career.character.name = "Vinh"
    g.career.save(path)
    r = g.new_game()
    assert r["ok"] and r["deleted"] == [f"career-{old[0]}.json"]
    kept = sorted(p.name for p in tmp_path.glob("career-*.json"))
    assert len(kept) == 3 and r["archived"] in kept
    assert Career.load(path.with_name(r["archived"])).character.name == "Vinh"
    assert not (models / f"archive-{old[0]}").exists(), "its workbooks went with it"
    assert (models / f"archive-{old[1]}").exists()
    assert g.career.character.name == "New analyst"


def test_a_new_game_from_the_guided_case_resets_the_real_campaign(monkeypatch, tmp_path):
    """In practice RESET restarts the practice case; NEW GAME leaves it and starts over."""
    import career.model as model
    import web.server as server
    from career import guided

    path = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", path)
    monkeypatch.setattr(model.Career.save, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.archive.__func__, "__defaults__", (path, ""))
    monkeypatch.setattr(model.Career.archives.__func__, "__defaults__", (path,))
    monkeypatch.setattr(guided, "practice_path", lambda: tmp_path / "practice.json")

    g = server.Game()
    g.career.character.name = "Vinh"
    g.career.save(path)
    g.enter_practice()
    assert g.practice
    r = g.new_game()
    assert r["ok"] and not g.practice
    assert Career.load(path.with_name(r["archived"])).character.name == "Vinh"
    assert g.career.character.name == "New analyst"


def test_a_new_game_starts_the_guided_case_from_the_top(monkeypatch, tmp_path):
    """NEW GAME then the guided case resumed the old practice run where it stopped."""
    import career.model as model
    import web.server as server
    from career import guided

    path = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", path)
    monkeypatch.setattr(model.Career.save, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.archive.__func__, "__defaults__", (path, ""))
    monkeypatch.setattr(model.Career.archives.__func__, "__defaults__", (path,))
    pm = tmp_path / "practice-models"

    g = server.Game()
    g.career.save(path)
    g.enter_practice()
    g.career.covered.append("MARK")
    g.career.save()
    (pm / "CALD").mkdir(parents=True)
    (pm / "CALD" / "x.xlsx").write_text("x")
    g.exit_practice()

    assert g.new_game()["ok"]
    assert not (tmp_path / "practice.json").exists()
    kept = list(tmp_path.glob("practice-*.json"))
    assert len(kept) == 1, "the old run is set aside, not deleted"
    assert not (pm / "CALD" / "x.xlsx").exists(), "its workbooks go with it"
    r = g.login("Vinh", "guided")
    assert g.practice and "MARK" not in g.career.covered
    assert r is not None


def test_two_resets_in_one_second_keep_both_archives(tmp_path):
    """The stamp has one-second resolution and `Path.rename` replaces what is at the
    destination, so a second reset in the same second lost the first archive."""
    path = tmp_path / "career.json"
    names = []
    for i in range(3):
        c = Career()
        c.character.xp = i
        c.save(path)
        names.append(Career.archive(path, stamp="20261208-120000").name)
    assert len(set(names)) == 3, names
    xp = sorted(json.loads((tmp_path / n).read_text())["character"]["xp"] for n in names)
    assert xp == [0, 1, 2], "every campaign set aside is still on disk"
    assert [p.name for p in Career.archives(path)] == names[::-1], "newest first"
    gone = Career.prune(path, keep=2)
    assert [p.name for p in gone] == [names[0]], "the oldest of the three goes, not another"


def _sandboxed_game(monkeypatch, tmp_path):
    import career.model as model
    path = tmp_path / "career.json"
    monkeypatch.setattr(model, "SAVE_PATH", path)
    monkeypatch.setattr(model.Career.save, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.load.__func__, "__defaults__", (path,))
    monkeypatch.setattr(model.Career.archive.__func__, "__defaults__", (path, ""))
    monkeypatch.setattr(model.Career.archives.__func__, "__defaults__", (path,))
    return path


def test_a_restart_mid_guided_case_opens_it_again(monkeypatch, tmp_path):
    """The game is held in memory, so a server restart (--reload restarts on every code
    change) dropped the player onto the desk in the middle of the guided case."""
    import web.server as server
    _sandboxed_game(monkeypatch, tmp_path)
    g = server.Game()
    g.login("Vinh", "guided")
    assert g.practice
    again = server.Game()                       # what a restart or a reload does
    assert again.practice, "an unfinished guided case comes back"
    assert again.career.character.name == "Vinh"
    assert again.exit_practice()["ok"] and again._main is None
    assert again.career.character.name == "Vinh", "and the real campaign is behind it"


def test_a_skipped_guided_case_stays_skipped(monkeypatch, tmp_path):
    import web.server as server
    _sandboxed_game(monkeypatch, tmp_path)
    g = server.Game()
    g.login("Vinh", "guided")
    g.exit_practice()                           # SKIP on Ferrance's card
    assert not server.Game().practice, "a reload stays on the desk"
    g2 = server.Game()
    g2.enter_practice()                         # PRACTICE brings it back, and it sticks
    assert server.Game().practice


def test_a_finished_guided_case_does_not_reopen(monkeypatch, tmp_path):
    import web.server as server
    from career import guided
    _sandboxed_game(monkeypatch, tmp_path)
    g = server.Game()
    g.login("Vinh", "guided")
    monkeypatch.setattr(guided, "current", lambda c: None)
    assert not server.Game().practice
