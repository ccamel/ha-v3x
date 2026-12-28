"""Exercise V3X account configuration and credential recovery in Home Assistant."""

import logging
from typing import TYPE_CHECKING

import aiohttp
import probatio as vol
import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import config_validation as cv
from pytest_homeassistant_custom_component.common import MockConfigEntry

from . import PROFILE

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigFlowResult
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.test_util.aiohttp import (
        AiohttpClientMocker,
    )

pytestmark = pytest.mark.usefixtures("enable_custom_integrations", "integration_path")

DOMAIN = "v3x"
BASE_URL = "https://v3x.example:8443/service/"
PROFILE_URL = f"{BASE_URL}api/me"
OLD_KEY = "previous-key"
NEW_KEY = "replacement-key"


@pytest.fixture
def account(hass: HomeAssistant) -> MockConfigEntry:
    """Register a saved account with non-default polling preferences."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=PROFILE["id"],
        title=PROFILE["username"],
        data={CONF_URL: BASE_URL, CONF_API_KEY: OLD_KEY},
        options={"scan_interval": 37},
    )
    entry.add_to_hass(hass)
    return entry


def _check_form(result: ConfigFlowResult, step: str) -> None:
    """Check the fields serialized for the frontend, including failed attempts."""
    assert result["type"] is FlowResultType.FORM  # noqa: S101
    assert result["step_id"] == step  # noqa: S101
    fields = vol.to_field_list(
        result["data_schema"], custom_serializer=cv.custom_serializer
    )
    by_name = {field["name"]: field for field in fields}
    key = by_name[CONF_API_KEY]
    assert key["selector"]["text"]["type"] == "password"  # noqa: S101
    assert "default" not in key  # noqa: S101
    for value in (OLD_KEY, NEW_KEY):
        assert value not in repr(fields)  # noqa: S101
        assert value not in repr(result["description_placeholders"])  # noqa: S101
        assert value not in repr(result["errors"])  # noqa: S101


async def test_connection_validation(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Reject unsafe input locally and allow a port, base path and final slash."""
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    _check_form(result, "user")
    for url in (
        "",
        "v3x.example",
        "//v3x.example",
        "http://v3x.example",
        "https:///service",
        "https://:443",
        "https://v3x.example:",
        "https://v3x.example:0",
        "https://v3x.example:65536",
        "https://v3x.example:abc",
        "https://[::1",
        "https://bad host",
        "https://bad..host",
        "https://-bad.host",
        "https://999.9.9.9",
        "https://v3x.\nexample",
        "https://@v3x.example",
        f"https://user:{OLD_KEY}@v3x.example",
        f"{BASE_URL}?key={OLD_KEY}",
        f"{BASE_URL}#fragment",
        f"{BASE_URL}?",
        f"{BASE_URL}#",
    ):
        result = await flow.async_configure(
            result["flow_id"], {CONF_URL: url, CONF_API_KEY: NEW_KEY}
        )
        assert result["errors"] == {CONF_URL: "invalid_url"}  # noqa: S101
        _check_form(result, "user")
    for key in ("", "   ", "bad\r\nheader"):
        result = await flow.async_configure(
            result["flow_id"], {CONF_URL: BASE_URL, CONF_API_KEY: key}
        )
        assert result["errors"] == {CONF_API_KEY: "invalid_api_key"}  # noqa: S101
    assert not aioclient_mock.mock_calls  # noqa: S101
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await flow.async_configure(
        result["flow_id"], {CONF_URL: BASE_URL, CONF_API_KEY: NEW_KEY}
    )
    await hass.async_block_till_done()
    assert result["result"].state is ConfigEntryState.LOADED  # noqa: S101


async def test_temporary_setup_failure(
    hass: HomeAssistant,
    account: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Transport failures are retried and do not leak credentials in tracebacks."""
    caplog.set_level(logging.DEBUG)
    aioclient_mock.get(PROFILE_URL, exc=aiohttp.ClientConnectionError(OLD_KEY))
    await hass.config_entries.async_setup(account.entry_id)
    await hass.async_block_till_done()
    assert account.state is ConfigEntryState.SETUP_RETRY  # noqa: S101
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)  # noqa: S101
    assert OLD_KEY not in caplog.text  # noqa: S101


async def test_unsafe_saved_url(
    hass: HomeAssistant, account: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """Legacy entries must have a valid HTTPS destination before startup."""
    hass.config_entries.async_update_entry(
        account,
        data={CONF_URL: f"https://{OLD_KEY}@example.org", CONF_API_KEY: OLD_KEY},
    )
    await hass.config_entries.async_setup(account.entry_id)
    await hass.async_block_till_done()
    assert account.state is ConfigEntryState.SETUP_ERROR  # noqa: S101
    assert not aioclient_mock.mock_calls  # noqa: S101
