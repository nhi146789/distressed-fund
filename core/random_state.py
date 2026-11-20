"""One seed controls everything, so every run is reproducible.

Each company gets its own random stream derived from the master seed, so adding
or removing one company never changes what the others do.
"""
from __future__ import annotations

import numpy as np


def master_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(np.random.SeedSequence(seed))


def child_rng(seed: int, *keys: int) -> np.random.Generator:
    """Independent stream for (seed, key1, key2, ...)."""
    return np.random.default_rng(np.random.SeedSequence([seed, *keys]))
