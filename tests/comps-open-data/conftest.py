"""Shared setup for the comps-open-data tests."""

import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
SKILL = "comps-open-data"
sys.path.insert(0, str(ROOT / "plugins" / SKILL / "skills" / SKILL / "scripts"))


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests use saved data. Any real request is a mistake."""

    def blocked(*args, **kwargs):
        raise RuntimeError("Tests must not use the network")

    monkeypatch.setattr(socket.socket, "connect", blocked)
