"""Shared fixtures for Home Assistant integration tests."""

from pathlib import Path

import pytest

import custom_components


@pytest.fixture
def integration_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """Point Home Assistant's custom component loader at this repository."""
    monkeypatch.setattr(
        custom_components,
        "__path__",
        [str(Path(__file__).resolve().parents[1] / "custom_components")],
    )
