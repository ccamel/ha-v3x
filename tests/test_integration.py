"""Tests for the V3X integration foundation."""

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component
from homeassistant.util.package import is_installed

import custom_components

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


@pytest.fixture
def integration_path(monkeypatch: pytest.MonkeyPatch) -> None:
    """Point the test plugin's custom_components package at this project."""
    monkeypatch.setattr(
        custom_components,
        "__path__",
        [str(Path(__file__).resolve().parents[1] / "custom_components")],
    )


@pytest.mark.usefixtures("enable_custom_integrations", "integration_path")
async def test_discovery_and_setup(hass: HomeAssistant) -> None:
    """Home Assistant discovers and loads V3X without network access."""
    integration = await async_get_integration(hass, "v3x")

    assert integration.domain == "v3x"  # noqa: S101
    assert str(integration.version) == "0.1.0"  # noqa: S101
    assert integration.requirements  # noqa: S101
    for requirement in integration.requirements:
        assert is_installed(requirement)  # noqa: S101
    assert await async_setup_component(hass, "v3x", {})  # noqa: S101
    assert "v3x" in hass.config.components  # noqa: S101
