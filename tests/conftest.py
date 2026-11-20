import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.simulation import Simulation, load_config  # noqa: E402


@pytest.fixture(scope="session")
def cfg():
    return load_config(ROOT / "config" / "simulation.yaml")


@pytest.fixture(scope="session")
def sim(cfg):
    return Simulation(dict(cfg)).run()
