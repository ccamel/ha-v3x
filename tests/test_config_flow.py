"""Exercise V3X account configuration and credential recovery in Home Assistant."""

import logging
from datetime import timedelta
from typing import TYPE_CHECKING

import aiohttp
import probatio as vol
import pytest
from homeassistant.config_entries import SOURCE_REAUTH, SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_API_KEY, CONF_URL, STATE_UNAVAILABLE
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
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
NEW_URL = "https://mirror.example/v3x"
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
    if step == "reauth_confirm":
        assert set(by_name) == {CONF_API_KEY}  # noqa: S101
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


async def test_reconfigure_destination(
    hass: HomeAssistant, account: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """Require explicit authorization for host, port or path changes."""
    result = await account.start_reconfigure_flow(hass)
    _check_form(result, "reconfigure")
    assert result["data_schema"]({}) == {CONF_URL: BASE_URL}  # noqa: S101
    flow = hass.config_entries.flow
    for url in (
        BASE_URL.replace("v3x", "other"),
        BASE_URL.replace(":8443", ""),
        BASE_URL.replace("service", "other"),
    ):
        for data in ({CONF_URL: url}, {CONF_URL: url, CONF_API_KEY: ""}):
            result = await flow.async_configure(result["flow_id"], data)
            assert result["errors"] == {CONF_API_KEY: "key_required_for_url"}  # noqa: S101
    result = await flow.async_configure(
        result["flow_id"], {CONF_URL: "http://unsafe.example", CONF_API_KEY: NEW_KEY}
    )
    assert result["errors"] == {CONF_URL: "invalid_url"}  # noqa: S101
    assert not aioclient_mock.mock_calls  # noqa: S101
    assert account.data == {CONF_URL: BASE_URL, CONF_API_KEY: OLD_KEY}  # noqa: S101

    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await flow.async_configure(
        result["flow_id"], {CONF_URL: BASE_URL.rstrip("/"), CONF_API_KEY: ""}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"  # noqa: S101
    assert account.data[CONF_API_KEY] == OLD_KEY  # noqa: S101
    assert all(  # noqa: S101
        headers["Authorization"] == f"Bearer {OLD_KEY}"
        for _, _, _, headers in aioclient_mock.mock_calls
    )


@pytest.mark.parametrize(
    ("action", "data"),
    [
        ("reconfigure", {CONF_API_KEY: NEW_KEY}),
        ("reconfigure", {CONF_URL: NEW_URL, CONF_API_KEY: OLD_KEY}),
        ("reconfigure", {CONF_URL: NEW_URL, CONF_API_KEY: NEW_KEY}),
        ("reauth", {CONF_API_KEY: NEW_KEY}),
    ],
)
async def test_account_continuity(
    hass: HomeAssistant,
    account: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    action: str,
    data: dict[str, str],
) -> None:
    """A reload keeps registry identities and preferences and uses the new key."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    await hass.config_entries.async_setup(account.entry_id)
    await hass.async_block_till_done()
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(
        "sensor", DOMAIN, "account-1_sharing_ratio"
    )
    assert entity_id is not None  # noqa: S101
    original = registry.async_update_entity(
        entity_id, name="My ratio", hidden_by=er.RegistryEntryHider.USER
    )
    flow = hass.config_entries.flow
    url = data.get(CONF_URL, BASE_URL)
    key = data[CONF_API_KEY]
    if action == "reauth":
        aioclient_mock.clear_requests()
        aioclient_mock.get(PROFILE_URL, status=403)
        await account.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert hass.states.is_state(entity_id, STATE_UNAVAILABLE)  # noqa: S101
        (result,) = account.async_get_active_flows(hass, {SOURCE_REAUTH})
        assert result["step_id"] == "reauth_confirm"  # noqa: S101
    else:
        result = await account.start_reconfigure_flow(hass)

    aioclient_mock.clear_requests()
    profile_url = f"{url.rstrip('/')}/api/me"
    aioclient_mock.get(profile_url, json={**PROFILE, "username": "renamed", "ratio": 2})
    result = await flow.async_configure(result["flow_id"], data)
    await hass.async_block_till_done()
    assert result["reason"] == f"{action}_successful"  # noqa: S101
    assert hass.config_entries.async_entries(DOMAIN) == [account]  # noqa: S101
    assert account.unique_id == PROFILE["id"]  # noqa: S101
    assert account.title == "renamed"  # noqa: S101
    assert account.data == {CONF_URL: url, CONF_API_KEY: key}  # noqa: S101
    assert account.options == {"scan_interval": 37}  # noqa: S101
    assert account.runtime_data.update_interval == timedelta(minutes=37)  # noqa: S101
    assert hass.states.is_state(entity_id, "2.0")  # noqa: S101
    entity = registry.async_get(entity_id)
    assert entity is not None  # noqa: S101
    assert entity.id == original.id  # noqa: S101
    assert entity.device_id == original.device_id  # noqa: S101
    assert entity.name == "My ratio"  # noqa: S101
    assert entity.hidden_by is er.RegistryEntryHider.USER  # noqa: S101
    assert not flow.async_progress_by_handler(DOMAIN)  # noqa: S101
    assert all(  # noqa: S101
        headers["Authorization"] == f"Bearer {key}"
        for _, _, _, headers in aioclient_mock.mock_calls
    )

    aioclient_mock.clear_requests()
    aioclient_mock.get(profile_url, json={**PROFILE, "ratio": 3})
    await account.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.is_state(entity_id, "3.0")  # noqa: S101
    assert aioclient_mock.mock_calls[0][3]["Authorization"] == f"Bearer {key}"  # noqa: S101


@pytest.mark.parametrize("action", ["reconfigure", "reauth"])
async def test_unsuccessful_updates(
    hass: HomeAssistant,
    account: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    caplog: pytest.LogCaptureFixture,
    action: str,
) -> None:
    """Errors, cancellation and another configured account never replace settings."""
    other = MockConfigEntry(
        domain=DOMAIN,
        unique_id="account-2",
        title="bob",
        data={CONF_URL: NEW_URL, CONF_API_KEY: "other-key"},
    )
    other.add_to_hass(hass)
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    await hass.config_entries.async_setup(account.entry_id)
    await hass.async_block_till_done()
    coordinator = account.runtime_data
    flow = hass.config_entries.flow
    start = (
        account.start_reauth_flow
        if action == "reauth"
        else account.start_reconfigure_flow
    )
    step = "reauth_confirm" if action == "reauth" else "reconfigure"
    url = PROFILE_URL if action == "reauth" else f"{NEW_URL}/api/me"
    data = {CONF_API_KEY: NEW_KEY}
    if action == "reconfigure":
        data[CONF_URL] = NEW_URL
    result = await start(hass)
    _check_form(result, step)
    for response, expected in (
        ({"status": 401}, "invalid_auth"),
        ({"exc": aiohttp.ClientConnectionError(NEW_KEY)}, "cannot_connect"),
        ({"status": 429}, "rate_limited"),
        ({"json": {"invalid": NEW_KEY}}, "invalid_response"),
    ):
        aioclient_mock.clear_requests()
        aioclient_mock.get(url, **response)
        result = await flow.async_configure(result["flow_id"], data)
        assert result["errors"] == {"base": expected}  # noqa: S101
        _check_form(result, step)
    flow.async_abort(result["flow_id"])
    assert account.data == {CONF_URL: BASE_URL, CONF_API_KEY: OLD_KEY}  # noqa: S101

    result = await start(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.get(url, json={**PROFILE, "id": "account-2", "username": "bob"})
    result = await flow.async_configure(result["flow_id"], data)
    await hass.async_block_till_done()
    assert result["reason"] == "unique_id_mismatch"  # noqa: S101
    assert account.runtime_data is coordinator  # noqa: S101
    assert account.title == PROFILE["username"]  # noqa: S101
    assert account.data == {CONF_URL: BASE_URL, CONF_API_KEY: OLD_KEY}  # noqa: S101
    assert account.options == {"scan_interval": 37}  # noqa: S101
    assert other.data == {CONF_URL: NEW_URL, CONF_API_KEY: "other-key"}  # noqa: S101
    assert OLD_KEY not in caplog.text  # noqa: S101
    assert NEW_KEY not in caplog.text  # noqa: S101


async def test_setup_reauth(
    hass: HomeAssistant, account: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """A rejected startup key opens native recovery and can be retried safely."""
    aioclient_mock.get(PROFILE_URL, status=401)
    await hass.config_entries.async_setup(account.entry_id)
    await hass.async_block_till_done()
    (pending,) = account.async_get_active_flows(hass, {SOURCE_REAUTH})
    flow = hass.config_entries.flow
    aioclient_mock.clear_requests()
    for key in ("", "   "):
        result = await flow.async_configure(pending["flow_id"], {CONF_API_KEY: key})
        _check_form(result, "reauth_confirm")
        assert result["errors"] == {CONF_API_KEY: "invalid_api_key"}  # noqa: S101
    assert not aioclient_mock.mock_calls  # noqa: S101
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await flow.async_configure(pending["flow_id"], {CONF_API_KEY: NEW_KEY})
    await hass.async_block_till_done()
    assert result["reason"] == "reauth_successful"  # noqa: S101
    assert account.state is ConfigEntryState.LOADED  # noqa: S101
    assert account.data == {CONF_URL: BASE_URL, CONF_API_KEY: NEW_KEY}  # noqa: S101
    assert not flow.async_progress_by_handler(DOMAIN)  # noqa: S101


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
    """Legacy entries must be corrected before startup or credential recovery."""
    hass.config_entries.async_update_entry(
        account,
        data={CONF_URL: f"https://{OLD_KEY}@example.org", CONF_API_KEY: OLD_KEY},
    )
    await hass.config_entries.async_setup(account.entry_id)
    await hass.async_block_till_done()
    assert account.state is ConfigEntryState.SETUP_ERROR  # noqa: S101
    result = await account.start_reauth_flow(hass)
    assert result["reason"] == "invalid_url"  # noqa: S101
    result = await account.start_reconfigure_flow(hass)
    _check_form(result, "reconfigure")
    assert not aioclient_mock.mock_calls  # noqa: S101


async def test_blank_saved_key(
    hass: HomeAssistant, account: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """A blank saved credential needs replacement without sending a request."""
    hass.config_entries.async_update_entry(
        account, data={CONF_URL: BASE_URL, CONF_API_KEY: " "}
    )
    await hass.config_entries.async_setup(account.entry_id)
    await hass.async_block_till_done()
    (pending,) = account.async_get_active_flows(hass, {SOURCE_REAUTH})
    assert pending["step_id"] == "reauth_confirm"  # noqa: S101
    assert not aioclient_mock.mock_calls  # noqa: S101
