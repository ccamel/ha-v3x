"""Exercise V3X diagnostics through Home Assistant's download endpoint."""

import json
from typing import TYPE_CHECKING, Any

import aiohttp
import pytest
from homeassistant.const import CONF_API_KEY, CONF_URL
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)

from . import PROFILE
from .test_feature import (
    BASE_URL,
    CONF_SCAN_INTERVAL,
    DOMAIN,
    PROFILE_URL,
    create_account,
)

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.test_util.aiohttp import (
        AiohttpClientMocker,
    )
    from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

pytestmark = pytest.mark.usefixtures("enable_custom_integrations", "integration_path")

API_KEY = "synthetic-api-key-secret-91273"
USERNAME = "synthetic-username-secret-91273"
ACCOUNT_ID = "synthetic-account-id-secret-91273"
NESTED_SECRET = "synthetic-nested-response-secret-91273"  # noqa: S105
EXCEPTION_SECRET = "synthetic-exception-secret-91273"  # noqa: S105


def assert_payload(  # noqa: PLR0913
    data: dict[str, Any],
    entry: ConfigEntry[Any],
    *,
    manifest_version: str,
    interval: int = 15,
    success: bool | None,
    profile: bool | None,
    category: str | None,
    rate_limit: bool | None,
) -> None:
    """Require the complete allowlist, values, and exact scalar types."""
    assert data == {  # noqa: S101
        "integration_version": manifest_version,
        "polling_interval_minutes": interval,
        "entry_state": entry.state.value,
        "coordinator_update_success": success,
        "profile_available": profile,
        "last_update_failure_category": category,
        "rate_limit_active": rate_limit,
    }
    assert type(data["polling_interval_minutes"]) is int  # noqa: S101
    for key in ("coordinator_update_success", "profile_available", "rate_limit_active"):
        assert data[key] is None or type(data[key]) is bool  # noqa: S101
    serialized = json.dumps(data)
    for secret in (
        API_KEY,
        USERNAME,
        ACCOUNT_ID,
        NESTED_SECRET,
        EXCEPTION_SECRET,
        BASE_URL,
    ):
        assert secret not in serialized  # noqa: S101


async def setup_account(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> ConfigEntry[Any]:
    """Create a real entry with distinctive private data in its response."""
    aioclient_mock.get(
        PROFILE_URL,
        json={
            **PROFILE,
            "id": ACCOUNT_ID,
            "username": USERNAME,
            "private": {"nested": [{"token": NESTED_SECRET}]},
        },
    )
    entry = (await create_account(hass, key=API_KEY))["result"]
    aioclient_mock.clear_requests()
    return entry


async def test_healthy_diagnostics_and_polling_option(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    aioclient_mock: AiohttpClientMocker,
    manifest_version: str,
) -> None:
    """A healthy account exposes only the allowlist and configured interval."""
    entry = await setup_account(hass, aioclient_mock)
    data = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert_payload(
        data,
        entry,
        manifest_version=manifest_version,
        success=True,
        profile=True,
        category=None,
        rate_limit=False,
    )
    assert aioclient_mock.call_count == 0  # noqa: S101

    aioclient_mock.get(
        PROFILE_URL, json={**PROFILE, "id": ACCOUNT_ID, "username": USERNAME}
    )
    options = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        options["flow_id"], {CONF_SCAN_INTERVAL: 30}
    )
    await hass.async_block_till_done()
    aioclient_mock.clear_requests()
    data = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert_payload(
        data,
        entry,
        interval=30,
        manifest_version=manifest_version,
        success=True,
        profile=True,
        category=None,
        rate_limit=False,
    )
    assert aioclient_mock.call_count == 0  # noqa: S101


async def test_diagnostics_without_runtime_data(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    aioclient_mock: AiohttpClientMocker,
    manifest_version: str,
) -> None:
    """An entry not yet set up reports unknown coordinator fields without fetching."""
    assert await async_setup_component(hass, DOMAIN, {})  # noqa: S101
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=USERNAME,
        unique_id=ACCOUNT_ID,
        data={CONF_URL: BASE_URL, CONF_API_KEY: API_KEY},
        options={CONF_SCAN_INTERVAL: 30},
    )
    entry.add_to_hass(hass)
    data = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert_payload(
        data,
        entry,
        interval=30,
        manifest_version=manifest_version,
        success=None,
        profile=None,
        category=None,
        rate_limit=None,
    )
    assert aioclient_mock.call_count == 0  # noqa: S101


@pytest.mark.parametrize(
    ("response", "category", "rate_limit"),
    [
        ({"status": 401}, "authentication", False),
        ({"exc": aiohttp.ClientConnectionError(EXCEPTION_SECRET)}, "connection", False),
        ({"json": {**PROFILE, "ratio": NESTED_SECRET}}, "invalid_response", False),
        ({"json": {**PROFILE, "id": "different-account"}}, "invalid_response", False),
        ({"status": 429, "headers": {"Retry-After": "120"}}, "rate_limit", True),
        ({"exc": RuntimeError(EXCEPTION_SECRET)}, "unknown", False),
    ],
)
async def test_unavailable_diagnostics(  # noqa: PLR0913, PLR0917
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    aioclient_mock: AiohttpClientMocker,
    response: dict[str, Any],
    category: str,
    rate_limit: bool,  # noqa: FBT001
    manifest_version: str,
) -> None:
    """A failed refresh preserves cached-profile status and never leaks error values."""
    entry = await setup_account(hass, aioclient_mock)
    aioclient_mock.get(PROFILE_URL, **response)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    aioclient_mock.clear_requests()
    data = await get_diagnostics_for_config_entry(hass, hass_client, entry)
    assert_payload(
        data,
        entry,
        manifest_version=manifest_version,
        success=False,
        profile=True,
        category=category,
        rate_limit=rate_limit,
    )
    assert aioclient_mock.call_count == 0  # noqa: S101

    if rate_limit:
        entry.runtime_data._retry_not_before = hass.loop.time() - 1  # noqa: SLF001
        data = await get_diagnostics_for_config_entry(hass, hass_client, entry)
        assert_payload(
            data,
            entry,
            manifest_version=manifest_version,
            success=False,
            profile=True,
            category=category,
            rate_limit=False,
        )
        assert aioclient_mock.call_count == 0  # noqa: S101
