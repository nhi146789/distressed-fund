"""The player's own model, as the calls read it: the figures on the tabs they submitted.

Gatto's analyst writes the number in the memo after building the exhibit it comes from
(ch. 7, pp. 191, 200: the adjustments "will be an exhibit to your investment memo"). So a
call can be taken from the player's own tab (`CALL EBITDA` with no figure), the screens say
whether they run on that call or on management's figure, and the committee notices a call
that says one thing while the analyst's own model says another.

Only tabs the player has handed in (`XL n SUBMIT`) count, passed or not: it is their
model, and whether it is right is decided at resolution, never here. Everything is read
from the player's workbook through `drills.handoff`, which never computes an answer.
"""
from __future__ import annotations

from pathlib import Path

# The call and the tab it stands on: (name in drills.handoff.CELLS, drill key).
SOURCES = {"ebitda": ("ebitda", "fin"), "ev_low": ("ev_low", "val"),
           "ev_high": ("ev_high", "val")}


def models_dir(c) -> Path | None:
    """The practice campaign keeps its workbooks apart; the real one uses the default."""
    from career.guided import PracticeCareer, practice_models_dir
    return practice_models_dir() if isinstance(c, PracticeCareer) else None


def submitted(c, case_id: str) -> set[str]:
    return set(((getattr(c, "drills", None) or {}).get(case_id) or {}).keys())


def figures(c, s) -> dict[str, float]:
    """What the player's submitted tabs say, by call field. Absent if not handed in or
    not readable (a cell Excel has not computed yet reads as nothing)."""
    from drills import handoff
    done, base, out = submitted(c, s.id), models_dir(c), {}
    for field_, (cell, drill) in SOURCES.items():
        if drill not in done:
            continue
        v = handoff.value(cell, s, base)
        if isinstance(v, float):
            out[field_] = v
    return out


def backs(c, case_id: str, field_: str) -> bool:
    """Whether a submitted tab stands behind this call at all."""
    return SOURCES.get(field_, (None, None))[1] in submitted(c, case_id)
