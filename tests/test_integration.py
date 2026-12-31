"""Tests for the V3X integration foundation."""

from typing import TYPE_CHECKING

import pytest
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component
from homeassistant.util.package import is_installed

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


@pytest.mark.usefixtures("enable_custom_integrations", "integration_path")
async def test_discovery_and_setup(hass: HomeAssistant, manifest_version: str) -> None:
    """Home Assistant discovers and loads V3X without network access."""
    integration = await async_get_integration(hass, "v3x")

    assert integration.domain == "v3x"  # noqa: S101
    assert str(integration.version) == manifest_version  # noqa: S101
    assert integration.requirements  # noqa: S101
    for requirement in integration.requirements:
        assert is_installed(requirement)  # noqa: S101
    assert await async_setup_component(hass, "v3x", {})  # noqa: S101
    assert "v3x" in hass.config.components  # noqa: S101
