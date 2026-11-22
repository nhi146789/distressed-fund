"""Every string a player could read on DES, VAL and COV, frozen before the redesign.

The density work moves content into tabs and folds; it must not drop any. This module
renders the three screens in the states a player reaches them in and returns every leaf
string. `python -m tests.density_snapshot` writes `fixtures/density_before.json` from the
code as it stands; tests/test_density.py asserts the rebuilt screens still carry it all.

Regenerate only when a screen's content is deliberately changed, and say so in the commit.
"""
from __future__ import annotations

import json
from pathlib import Path

CASES = ("CALD", "PINE", "MERI", "NRTH", "HALC", "TAMA")
EVERYTHING = ("screened", "filings", "capstruct", "industry", "model", "comps", "docs")
FIXTURE = Path(__file__).parent / "fixtures" / "density_before.json"


def leaves(o) -> set[str]:
    """Every string in a rendered screen, wherever the block that holds it now lives."""
    out: set[str] = set()
    if isinstance(o, dict):
        for k, v in o.items():
            if k in ("type", "align", "c", "id", "key", "solid", "w", "fn"):
                continue
            out |= leaves(v)
    elif isinstance(o, list):
        for v in o:
            out |= leaves(v)
    elif isinstance(o, str) and o.strip() and len(o) > 1:
        out.add(o)
    return out


def states(g):
    """(label, case, screen) in the states a player sees them, rendered with game `g`."""
    from situations.library import get_case
    from web.terminal import render
    c = g.career
    for cid in CASES:
        # Clean for this name: another test may have saved calls or exclusions into the
        # shared sandbox save, and the fixture was taken with none.
        c.calls.pop(cid, None)
        c.excluded.pop(cid, None)
        c.knowledge.unlocked = {cid: ["screened"]}
        yield f"{cid}:DES:screened", render(g, "DES", cid)
        c.knowledge.unlocked = {cid: list(EVERYTHING)}
        for fn in ("DES", "VAL", "COV"):
            yield f"{cid}:{fn}:all", render(g, fn, cid)
        # VAL with an EBITDA called and the first comp thrown out: the other half of it.
        c.calls[cid] = {"ebitda": round(get_case(cid).ltm.adjusted_ebitda * 0.85, 1)}
        c.excluded[cid] = [get_case(cid).comps[0].name]
        yield f"{cid}:VAL:called", render(g, "VAL", cid)
        c.calls.pop(cid, None)
        c.excluded.pop(cid, None)


def snapshot(g) -> dict[str, list[str]]:
    return {label: sorted(leaves(out)) for label, out in states(g)}


if __name__ == "__main__":
    import tempfile
    from career import model
    import drills.core as dc
    tmp = Path(tempfile.mkdtemp())
    model.SAVE_PATH = tmp / "career.json"
    for n, rest in (("save", ()), ("load", ()), ("archive", ("",)), ("archives", ())):
        f = getattr(model.Career, n); f = getattr(f, "__func__", f)
        f.__defaults__ = (model.SAVE_PATH,) + rest
    dc.MODELS_DIR = tmp / "models"
    from web import server
    FIXTURE.parent.mkdir(exist_ok=True)
    FIXTURE.write_text(json.dumps(snapshot(server.Game()), indent=1, ensure_ascii=False))
    print(f"wrote {FIXTURE}")
