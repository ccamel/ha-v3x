"""Tests for the configuration flow."""

from typing import TYPE_CHECKING
from unittest.mock import patch

import probatio
import pytest
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME

from custom_components.integration_blueprint.config_flow import BlueprintFlowHandler

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


async def test_user_form_validates_credentials(hass: HomeAssistant) -> None:
    """The user form requires a username and password."""
    flow = BlueprintFlowHandler()
    flow.hass = hass
    with patch(
        "custom_components.integration_blueprint.config_flow.async_get_loaded_integration",
    ) as integration:
        integration.return_value.documentation = "https://example.com"
        result = await flow.async_step_user()

    schema = result["data_schema"]
    assert schema is not None  # noqa: S101
    credentials = {CONF_USERNAME: "user", CONF_PASSWORD: "password"}
    assert schema(credentials) == credentials  # noqa: S101
    with pytest.raises(probatio.Invalid):
        schema({CONF_USERNAME: "user"})
