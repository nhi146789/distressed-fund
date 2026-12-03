"""The intro: the first morning plays once per campaign, and the save remembers it.

The intro itself is drawn in the browser (`web/index.html`, INTRO). What the engine holds
is one flag on the character, set through `career.actions.watch_intro`, and the rules
around it: it costs nothing, it gates nothing, it survives a save, a save written before
the flag existed reads as not seen, a reset campaign sees it again, and practice never
writes it to the real save.
"""
from __future__ import annotations

import json

from career.actions import watch_intro
from career.model import Career, Character


def _game():
    import web.server as S
    g = S.Game()
    assert g.reset(True)["ok"]
    return g


def test_a_new_campaign_has_not_seen_the_intro_and_watching_it_is_free():
    c = Career()
    assert c.character.intro_seen is False
    hours, xp = c.clock.hours_left, c.character.xp
    stats = (c.character.standing, c.character.street, c.character.credibility)
    r = watch_intro(c)
    assert r.ok and c.character.intro_seen is True
    assert c.clock.hours_left == hours and c.character.xp == xp
    assert (c.character.standing, c.character.street, c.character.credibility) == stats
    assert not r.notes, "the intro changed a statistic"
    again = watch_intro(c)                       # INTRO replays it: nothing more happens
    assert again.ok and c.character.intro_seen is True


def test_the_flag_survives_a_save_and_an_old_save_reads_as_not_seen():
    c = Career()
    watch_intro(c)
    d = json.loads(json.dumps(c.to_dict()))
    assert Career.from_dict(d).character.intro_seen is True
    d["character"].pop("intro_seen")             # a save from before the intro existed
    assert Career.from_dict(d).character.intro_seen is False
    assert Character().intro_seen is False


def test_the_server_records_it_on_the_save_and_a_reset_shows_it_again():
    from career import model
    g = _game()
    assert g.state()["intro_seen"] is False
    st = g.intro()
    assert st["intro_seen"] is True
    assert Career.load(model.SAVE_PATH).character.intro_seen is True, "not written to the save"
    assert g.reset(True)["ok"]
    assert g.state()["intro_seen"] is False, "a new campaign did not get its first morning"


def test_practice_never_writes_the_flag_to_the_real_save():
    from career import model
    g = _game()
    g.login("Ana Test", "guided")
    assert g.practice
    before = model.SAVE_PATH.read_bytes()
    st = g.intro()
    assert st["intro_seen"] is True               # practice is reached through the logon
    assert model.SAVE_PATH.read_bytes() == before, "practice wrote the real save"
    g.exit_practice()


def test_the_walk_and_the_terminal_tour_are_recorded_apart_and_only_once():
    c = Career()
    assert not c.character.tour_seen and not c.character.terminal_seen
    assert watch_intro(c, "tour").ok
    assert c.character.tour_seen and not c.character.terminal_seen and not c.character.intro_seen
    assert watch_intro(c, "terminal").ok and c.character.terminal_seen
    assert not watch_intro(c, "tutorial").ok, "an unknown part was accepted"
    d = json.loads(json.dumps(c.to_dict()))
    back = Career.from_dict(d).character
    assert back.tour_seen and back.terminal_seen


def test_the_terminal_tour_marked_before_a_guided_logon_survives_into_practice():
    """The browser marks the terminal tour, then logs on into practice: the real save keeps
    it, practice reports it, and coming back out still has it."""
    from career import model
    g = _game()
    assert g.state()["terminal_seen"] is False
    g.intro("tour")
    g.intro("terminal")
    g.login("Ana Test", "guided")
    assert g.practice and g.state()["terminal_seen"] is True
    assert Career.load(model.SAVE_PATH).character.terminal_seen is True
    g.exit_practice()
    st = g.state()
    assert st["terminal_seen"] is True and st["tour_seen"] is True


def test_the_opening_cutscene_is_its_own_part_saved_and_reported_once():
    """The interview, the lift and the reveal play once per campaign: their own flag,
    kept on the save, read back from an old save as unseen, and reported by the server."""
    from career import model
    c = Career()
    assert c.character.scene_seen is False
    r = watch_intro(c, "scene")
    assert r.ok and r.headline == "First time" and not r.notes
    assert c.character.scene_seen and not c.character.intro_seen and not c.character.tour_seen
    assert watch_intro(c, "scene").headline == "Seen before"
    d = json.loads(json.dumps(c.to_dict()))
    assert Career.from_dict(d).character.scene_seen is True
    d["character"].pop("scene_seen")             # a save from before the cutscene existed
    assert Career.from_dict(d).character.scene_seen is False
    g = _game()
    assert g.state()["scene_seen"] is False
    st = g.intro("scene")
    assert st["scene_seen"] is True and st["tour_seen"] is False
    assert Career.load(model.SAVE_PATH).character.scene_seen is True, "not written to the save"
