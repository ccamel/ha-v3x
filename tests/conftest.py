"""Shared fixtures for Home Assistant integration tests."""

import json
from pathlib import Path

import pytest


@pytest.fixture
def manifest_version() -> str:
    """Read the version declared by the integration manifest."""
    manifest = (
        Path(__file__).resolve().parents[1] / "custom_components/v3x/manifest.json"
    )
    return str(json.loads(manifest.read_text(encoding="utf-8"))["version"])


@pytest.fixture
def hass_config_dir(hass_tmp_config_dir: str) -> str:
    """Give each test instance a writable, isolated configuration directory."""
    return hass_tmp_config_dir
