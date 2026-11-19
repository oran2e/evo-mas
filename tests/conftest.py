"""All project tests are offline, including injected SDK response tests."""
import socket
from pathlib import Path
from uuid import uuid4

import pytest


@pytest.fixture
def tmp_path():
    # Test data stays in this repository; never clean personal/system temp trees.
    root = Path(__file__).resolve().parents[1] / "runs" / "pytest-workspaces"
    root.mkdir(parents=True, exist_ok=True)
    workspace = root / uuid4().hex
    workspace.mkdir()
    return workspace


@pytest.fixture(autouse=True)
def deny_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Network is forbidden in unit tests")
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
