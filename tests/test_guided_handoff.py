"""The guided case ends each step as Gatto's chapters do: on the figure the tab just built.

Design note `docs/design/model-by-step.md` part 4. Ferrance's closing line on a step names
the figure on the player's own graded tab and the step it carries into. With no graded tab
he says so and prints nothing in its place, so the line can never stand in for the answer.
"""
from __future__ import annotations

import re
import shutil

import pytest
from openpyxl import load_workbook

from career import guided
from drills import ALL
from drills import core as dc
from situations.library import get_case

CID = guided.CASE_ID


@pytest.fixture
def c():
    shutil.rmtree(guided.practice_models_dir(), ignore_errors=True)
    shutil.rmtree(dc.MODELS_DIR, ignore_errors=True)
    yield guided.new_practice("Test")
    shutil.rmtree(guided.practice_models_dir(), ignore_errors=True)
    shutil.rmtree(dc.MODELS_DIR, ignore_errors=True)


def _write(key, label, value, col=3, base=None):
    """Export the stub and type one figure beside its label, as the player would."""
    s = get_case(CID)
    # As the game does it: the first XL writes the name's whole model, later ones open it.
    p, _ = dc.workbook_for(ALL[key], s, base or guided.practice_models_dir())
    wb = load_workbook(p)
    ws = wb[ALL[key].sheet]
    row = next(r[0].row for r in ws.iter_rows(min_col=1, max_col=1)
               if isinstance(r[0].value, str) and r[0].value.strip().startswith(label))
    ws.cell(row=row, column=col, value=value)
    wb.save(p)


def _grade(c, *keys):
    for k in keys:
        c.drills.setdefault(CID, {})[k] = {"score": 1, "total": 2, "pct": 50,
                                          "passed": False, "day": 0, "attempts": 1}


def _engine_figures():
    """What the right answers would print as: none may appear without a graded tab."""
    s = get_case(CID)
    y = s.ltm
    return {f"{y.adjusted_ebitda:,.0f}", f"{y.ebitda:,.0f}", f"{y.honest_ebitda:,.0f}"}


def test_no_graded_tab_says_so_and_prints_no_figure(c):
    for key in guided.HANDOFF:
        line = guided.done_line(c, guided.BY_KEY[key])
        assert "no graded tab" in line, key
        assert not re.search(r"\$\d", line), (key, line)
        assert not any(f in line for f in _engine_figures()), key


def test_a_workbook_that_was_never_submitted_is_not_read(c):
    """A figure sitting in an ungraded workbook is not the player's handed-on number yet."""
    _write("fin", "Your defensible EBITDA", 412.0)
    line = guided.done_line(c, guided.BY_KEY["s3a"])
    assert "$412" not in line and "no graded tab" in line


def test_the_graded_adjusted_tab_hands_its_ebitda_into_3c(c):
    _write("fin", "Your defensible EBITDA", 412.0)
    _grade(c, "fin")
    line = guided.done_line(c, guided.BY_KEY["s3a"])
    assert line.startswith(guided.BY_KEY["s3a"].done)
    assert "Your Three statement tab says $412M" in line and "3(c)" in line
    assert "no graded tab" not in line


def test_it_is_the_players_figure_even_when_wrong(c):
    """Correctness waits for resolution: he repeats what you built, not what is right."""
    _write("fin", "Your defensible EBITDA", 1.5)
    _grade(c, "fin")
    assert "$1.5M" in guided.done_line(c, guided.BY_KEY["s3a"])


def test_a_graded_tab_with_an_empty_cell_says_it_cannot_read_it(c):
    _write("fin", "Revenue", 10.0)
    _grade(c, "fin")
    line = guided.done_line(c, guided.BY_KEY["s3a"])
    assert "cannot read" in line and not re.search(r"\$\d", line)


def test_it_reads_the_practice_workbook_never_models(c):
    _write("fin", "Your defensible EBITDA", 412.0, base=dc.MODELS_DIR)
    _grade(c, "fin")
    line = guided.done_line(c, guided.BY_KEY["s3a"])
    assert "$412" not in line and "cannot read" in line


def test_each_step_reads_its_own_tab(c):
    _write("cov", "Actual", 5.25, col=7)
    _write("cov", "EBITDA cushion before breach $M", 38.0, col=7)
    _write("debt", "Net leverage", 4.4, col=5)
    _write("val", "Low", 900.0)
    _write("val", "High", 1300.0)
    _write("wf", "Which claim is the fulcrum?", "Senior notes")
    _grade(c, "cov", "debt", "val", "wf")
    assert "tests at 5.25x, with $38.0M" in guided.done_line(c, guided.BY_KEY["s3c"])
    assert "ends at 4.40x" in guided.done_line(c, guided.BY_KEY["s4"])
    s5 = guided.done_line(c, guided.BY_KEY["s5"])
    assert "$900M to $1,300M" in s5 and "names Senior notes as the fulcrum" in s5


def test_ferrance_says_it_when_the_step_moves_on_and_on_his_card(c):
    _write("fin", "Your defensible EBITDA", 412.0)
    _grade(c, "fin")
    said = guided.advanced(guided.BY_KEY["s3a"], c)
    assert "Your Three statement tab says $412M" in said


def test_his_card_on_the_next_step_carries_the_figure(c, monkeypatch):
    _write("fin", "Your defensible EBITDA", 412.0)
    _grade(c, "fin")
    monkeypatch.setattr(guided, "current", lambda _c: guided.BY_KEY["s3b"])
    assert "Your Three statement tab says $412M" in guided.strip(c)["prev"]


def test_steps_without_a_tab_keep_the_scripts_line():
    c = guided.new_practice("Test")
    for st in guided.SCRIPT:
        if st.key not in guided.HANDOFF:
            assert guided.done_line(c, st) == st.done


def test_every_handoff_names_a_drill_and_a_cell_that_exist():
    from drills import handoff
    for rows in guided.HANDOFF.values():
        for key, _tab, names, line in rows:
            assert key in ALL
            assert all(handoff.CELLS[n][0] == key for n in names)
            assert line.count("{") == len(names)
    s = get_case(CID)
    for name, (key, label, _cols, _k) in handoff.CELLS.items():
        ws = ALL[key].build(s).active
        assert any(isinstance(r[0].value, str) and r[0].value.strip().startswith(label)
                   for r in ws.iter_rows(min_col=1, max_col=1)), name


def test_the_handoff_reader_never_reads_the_engine():
    """It reads the workbook and nothing else, so it cannot print the right answer."""
    import inspect
    from drills import handoff
    src = inspect.getsource(handoff)
    for word in ("hidden", "resolution", "adjusted_ebitda", "credit", "checks("):
        assert word not in src.split('"""', 2)[-1], word


def test_reading_cites_the_jcpenney_example_on_each_modelling_step():
    from analysis.steps import READING
    for key, page in (("s3a", "217-218"), ("s3b", "233"), ("s3c", "277"),
                      ("s4", "312"), ("s5", "333")):
        assert f"JCPenney" in READING[key] and page in READING[key], key
