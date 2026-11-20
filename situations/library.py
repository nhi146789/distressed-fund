"""The case library.

    from situations.library import CASES, get_case
    CASES                     # all situations, easiest first
    get_case("HALC")          # one situation

Every company is fictional. The mechanics, document language and outcome
statistics are drawn from real market practice.
"""
from __future__ import annotations

from functools import lru_cache

from situations.cases_a import calderon, northwind, pinewell
from situations.cases_b import halcyon, meridian, tamarind
from situations.model import Situation

_BUILDERS = [calderon, pinewell, northwind, meridian, halcyon, tamarind]


@lru_cache(maxsize=1)
def _all() -> tuple[Situation, ...]:
    return tuple(sorted((b() for b in _BUILDERS), key=lambda s: (s.difficulty, s.name)))


class _Cases:
    """Lazy, cached, list-like access to the library."""

    def __iter__(self):
        return iter(_all())

    def __len__(self) -> int:
        return len(_all())

    def __getitem__(self, i):
        return _all()[i]


CASES = _Cases()


# Generated situations are registered here at startup by the career layer, so that every
# page can resolve any name by id without knowing where it came from. Authored cases always
# win a collision: the hand-checked version of an id is the real one.
_REGISTERED: dict[str, Situation] = {}


def register(sits) -> None:
    """Make these situations resolvable by `get_case`."""
    for s in sits:
        _REGISTERED.setdefault(s.id, s)


def get_case(case_id: str) -> Situation:
    for s in _all():
        if s.id == case_id:
            return s
    if case_id in _REGISTERED:
        return _REGISTERED[case_id]
    raise KeyError(f"No case {case_id!r}. Available: {[s.id for s in _all()]}")


def case_ids() -> list[str]:
    return [s.id for s in _all()]


