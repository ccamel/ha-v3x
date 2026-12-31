"""Shared fixtures for Home Assistant integration tests."""

import json
from pathlib import Path

import pytest

import custom_components


@pytest.fixture
def manifest_version() -> str:
    """Read the version declared by the integration manifest."""
    manifest = (
        Path(__file__).resolve().parents[1] / "custom_components/v3x/manifest.json"
    )
    return str(json.loads(manifest.read_text(encoding="utf-8"))["version"])


@pytest.fixture
def integration_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """Point Home Assistant's custom component loader at this repository."""
    monkeypatch.setattr(
        custom_components,
        "__path__",
        [str(Path(__file__).resolve().parents[1] / "custom_components")],
    )
