"""Exercise the V3X integration through Home Assistant and its HTTP client."""

from datetime import UTC, date, datetime, timedelta
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

import aiohttp
import probatio as vol
import pytest
from homeassistant import config_entries, data_entry_flow
from homeassistant.components.sensor import DATA_COMPONENT
from homeassistant.const import (
    CONF_API_KEY,
    CONF_URL,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.icon import async_get_icons
from homeassistant.helpers.translation import async_translate_state
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    async_capture_events,
    async_fire_time_changed,
)

from . import PROFILE

DOMAIN = "v3x"
CONF_SCAN_INTERVAL = "scan_interval"

if TYPE_CHECKING:
    from freezegun.api import FrozenDateTimeFactory
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.test_util.aiohttp import (
        AiohttpClientMocker,
    )

BASE_URL = "https://v3x.example"
PROFILE_URL = f"{BASE_URL}/api/me"
ACCOUNT_KEYS = ("role", "created_at", "last_login_at", "last_visit_day")
TRANSFER_FIELDS = {
    "uploaded": "uploaded",
    "downloaded": "downloaded",
    "downloaded_real": "downloadedReal",
    "buffer": "buffer",
}
ACTIVITY_FIELDS = {
    "seeding": "seeding",
    "leeching": "leeching",
    "seed_time": "seedTimeSeconds",
}
MEASUREMENT_FIELDS = {
    "level": "level",
    "xp": "xp",
    "next_level_xp": "nextLevelXp",
    "prestige": "prestige",
    "bonus_points": "bonusPoints",
    "points_per_hour": "pointsPerHour",
    "freeleech_tokens": "freeleechTokens",
    "invites_left": "invitesLeft",
}
FREELEECH_KEYS = ("freeleech", "global_freeleech")
BINARY_KEYS = (*FREELEECH_KEYS, "hit_and_run_exempt")
HEALTH_KEYS = (
    "ratio_floor",
    "ratio_warning",
    "ratio_status",
    "warnings",
    "hit_and_run",
    "hit_and_run_max",
    "hit_and_run_exempt",
)
EXPIRATION_KEYS = ("freeleech_until", "global_freeleech_until")

pytestmark = pytest.mark.usefixtures("enable_custom_integrations", "integration_path")


async def create_account(
    hass: HomeAssistant, url: str = BASE_URL, key: str = "secret"
) -> dict[str, Any]:
    """Submit the actual user flow and wait for entry setup."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: url, CONF_API_KEY: key}
    )
    await hass.async_block_till_done()
    return result


def sensor_id(hass: HomeAssistant, account_id: str, key: str = "sharing_ratio") -> str:
    """Find an account sensor by its stable registry identity."""
    platform = "binary_sensor" if key in BINARY_KEYS else "sensor"
    entity_id = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{account_id}_{key}"
    )
    assert entity_id is not None  # noqa: S101
    return entity_id


async def test_success_identity_and_unload(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A configured account has an identified sensor and unloads cleanly."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await create_account(hass)
    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY  # noqa: S101
    entry: ConfigEntry[Any] = result["result"]
    assert entry.unique_id == PROFILE["id"]  # noqa: S101
    assert entry.title == PROFILE["username"]  # noqa: S101
    assert entry.data == {CONF_URL: BASE_URL, CONF_API_KEY: "secret"}  # noqa: S101
    assert all(  # noqa: S101
        call[3]["Authorization"] == "Bearer secret"
        for call in aioclient_mock.mock_calls
    )

    entity_id = sensor_id(hass, "account-1")
    assert hass.states.get(entity_id).state == "1.25"  # type: ignore[union-attr]  # noqa: S101
    entity = er.async_get(hass).async_get(entity_id)
    assert entity is not None  # noqa: S101
    assert entity.device_id is not None  # noqa: S101
    device = dr.async_get(hass).async_get(entity.device_id)
    assert device is not None  # noqa: S101
    assert (DOMAIN, "account-1") in device.identifiers  # noqa: S101

    icons = await async_get_icons(hass, "entity", {DOMAIN})
    sensor_icons = icons[DOMAIN]["sensor"]
    entries = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    keys = {item.translation_key for item in entries if item.domain == "sensor"}
    assert sensor_icons.keys() == keys  # noqa: S101
    defaults = {icon["default"] for icon in sensor_icons.values()}
    assert all(icon.startswith("mdi:") for icon in defaults)  # noqa: S101
    for key in EXPIRATION_KEYS:
        assert sensor_icons[key]["default"] == "mdi:clock-end"  # noqa: S101
    assert {key: sensor_icons[key]["default"] for key in ACCOUNT_KEYS} == {  # noqa: S101
        "role": "mdi:account-badge-outline",
        "created_at": "mdi:calendar-plus",
        "last_login_at": "mdi:login",
        "last_visit_day": "mdi:calendar-account-outline",
    }
    binary_icons = icons[DOMAIN]["binary_sensor"]
    assert binary_icons["freeleech"]["state"] == {  # noqa: S101
        STATE_ON: "mdi:gift-open",
        STATE_OFF: "mdi:gift-outline",
    }
    assert binary_icons["global_freeleech"]["state"] == {  # noqa: S101
        STATE_ON: "mdi:earth",
        STATE_OFF: "mdi:earth-off",
    }
    assert {key: sensor_icons[key]["default"] for key in MEASUREMENT_FIELDS} == {  # noqa: S101
        "level": "mdi:stairs-up",
        "xp": "mdi:star-outline",
        "next_level_xp": "mdi:star-plus-outline",
        "prestige": "mdi:trophy-outline",
        "bonus_points": "mdi:star-circle-outline",
        "points_per_hour": "mdi:clock-star-four-points-outline",
        "freeleech_tokens": "mdi:ticket-confirmation-outline",
        "invites_left": "mdi:account-plus-outline",
    }

    assert sensor_icons["ratio_status"]["state"] == {  # noqa: S101
        "ok": "mdi:check-circle-outline",
        "warn": "mdi:alert-outline",
        "limited": "mdi:cancel",
    }
    health_icons = {
        "ratio_floor": "mdi:arrow-collapse-down",
        "ratio_warning": "mdi:alert-outline",
        "warnings": "mdi:alert-circle-outline",
        "hit_and_run": "mdi:run-fast",
        "hit_and_run_max": "mdi:counter",
    }
    for key, icon in health_icons.items():
        assert sensor_icons[key]["default"] == icon  # noqa: S101
    assert binary_icons["hit_and_run_exempt"]["default"] == "mdi:shield-check-outline"  # noqa: S101

    assert await hass.config_entries.async_unload(entry.entry_id)  # noqa: S101
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == STATE_UNAVAILABLE  # type: ignore[union-attr]  # noqa: S101
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id) is None  # noqa: S101


@pytest.mark.parametrize(
    ("language", "names"),
    [
        ("en", ("Role", "Account creation", "Last login", "Last visit")),
        (
            "fr",
            ("Rôle", "Création du compte", "Dernière connexion", "Dernière visite"),
        ),
    ],
)
async def test_account_diagnostics(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    language: str,
    names: tuple[str, ...],
) -> None:
    """Account diagnostics share the device and keep the server's role verbatim."""
    hass.config.language = language
    role = "Community Mod+"
    aioclient_mock.get(PROFILE_URL, json={**PROFILE, "role": role})
    await create_account(hass)
    registry = er.async_get(hass)
    ratio = registry.async_get(sensor_id(hass, "account-1"))
    assert ratio is not None  # noqa: S101
    assert ratio.device_id is not None  # noqa: S101
    classes = (None, "timestamp", "timestamp", "date")
    for key, name, device_class in zip(ACCOUNT_KEYS, names, classes, strict=True):
        entity_id = sensor_id(hass, "account-1", key)
        entity = registry.async_get(entity_id)
        assert entity is not None  # noqa: S101
        assert entity.device_id == ratio.device_id  # noqa: S101
        assert entity.original_name == name  # noqa: S101
        assert entity.entity_category == "diagnostic"  # noqa: S101
        state = hass.states.get(entity_id)
        assert state is not None  # noqa: S101
        assert state.attributes.get("device_class") == device_class  # noqa: S101
    assert hass.states.is_state(sensor_id(hass, "account-1", "role"), role)  # noqa: S101


@pytest.mark.parametrize("zone", ["America/Los_Angeles", "Pacific/Kiritimati"])
async def test_account_time_boundaries(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, zone: str
) -> None:
    """Offset timestamps cross UTC midnight without shifting the Paris visit day."""
    await hass.config.async_set_time_zone(zone)
    aioclient_mock.get(
        PROFILE_URL,
        json={
            **PROFILE,
            "createdAt": "2024-01-14T23:30:00.123-08:00",
            "lastLoginAt": "2026-02-21T00:15:00+01:00",
        },
    )
    await create_account(hass)
    expected = {
        "created_at": datetime(2024, 1, 15, 7, 30, microsecond=123_000, tzinfo=UTC),
        "last_login_at": datetime(2026, 2, 20, 23, 15, tzinfo=UTC),
        "last_visit_day": date(2026, 2, 21),
    }
    for key, value in expected.items():
        entity_id = sensor_id(hass, "account-1", key)
        sensor = hass.data[DATA_COMPONENT].get_entity(entity_id)
        assert sensor is not None  # noqa: S101
        assert sensor.native_value == value  # noqa: S101
        state = (
            value.isoformat(timespec="seconds")
            if isinstance(value, datetime)
            else value.isoformat()
        )
        assert hass.states.is_state(entity_id, state)  # noqa: S101


async def test_account_activity_updates(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A single profile refresh updates activity without coupling missing values."""
    aioclient_mock.get(
        PROFILE_URL, json={**PROFILE, "lastLoginAt": None, "lastVisitDay": None}
    )
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    ids = [sensor_id(hass, "account-1", key) for key in ACCOUNT_KEYS]

    def check_states(login: str, visit: str) -> None:
        expected = ("user", "2024-01-15T10:30:00+00:00", login, visit)
        for entity_id, value in zip(ids, expected, strict=True):
            assert hass.states.is_state(entity_id, value)  # noqa: S101

    async def refresh(**changes: object) -> None:
        aioclient_mock.clear_requests()
        aioclient_mock.get(PROFILE_URL, json={**PROFILE, **changes})
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert aioclient_mock.call_count == 1  # noqa: S101

    check_states(STATE_UNKNOWN, STATE_UNKNOWN)
    await refresh()
    check_states("2026-02-20T18:45:00+00:00", "2026-02-21")
    await refresh(lastLoginAt=None, lastVisitDay="2026-02-22")
    check_states(STATE_UNKNOWN, "2026-02-22")
    await refresh(lastLoginAt="2026-02-23T09:00:00Z", lastVisitDay=None)
    check_states("2026-02-23T09:00:00+00:00", STATE_UNKNOWN)


@pytest.mark.parametrize(
    ("language", "names"),
    [
        (
            "en",
            (
                "Uploads counted toward ratio",
                "Downloads counted toward ratio",
                "Actual downloads (including freeleech)",
                "Buffer",
            ),
        ),
        (
            "fr",
            (
                "Volume envoyé retenu pour le ratio",
                "Volume téléchargé retenu pour le ratio",
                "Volume réellement téléchargé (freeleech inclus)",
                "Solde de partage",
            ),
        ),
    ],
)
async def test_transfer_sensors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    language: str,
    names: tuple[str, ...],
) -> None:
    """Account sensors keep exact bytes while Home Assistant displays GiB."""
    hass.config.language = language
    payload = {
        **PROFILE,
        "uploaded": 2**55 + 1,
        "downloaded": 2**53 + 3,
        "downloadedReal": 2**54 + 5,
        "buffer": -(2**30),
    }
    aioclient_mock.get(PROFILE_URL, json=payload)
    await create_account(hass)
    # One validation request and one initial coordinator refresh.
    expected_requests = 2
    assert aioclient_mock.call_count == expected_requests  # noqa: S101
    registry = er.async_get(hass)
    ratio = registry.async_get(sensor_id(hass, "account-1"))
    assert ratio is not None  # noqa: S101
    assert ratio.device_id is not None  # noqa: S101
    precision = 2
    for (key, field), name in zip(TRANSFER_FIELDS.items(), names, strict=True):
        entity_id = sensor_id(hass, "account-1", key)
        entity = registry.async_get(entity_id)
        assert entity is not None  # noqa: S101
        assert entity.device_id == ratio.device_id  # noqa: S101
        assert entity.original_name == name  # noqa: S101
        sensor = hass.data[DATA_COMPONENT].get_entity(entity_id)
        assert sensor is not None  # noqa: S101
        assert type(sensor.native_value) is int  # noqa: S101
        assert sensor.native_value == payload[field]  # noqa: S101
        assert sensor.native_unit_of_measurement == "B"  # noqa: S101
        assert sensor.suggested_display_precision == precision  # noqa: S101
        state = hass.states.get(entity_id)
        assert state is not None  # noqa: S101
        assert state.attributes["device_class"] == "data_size"  # noqa: S101
        assert state.attributes["unit_of_measurement"] == "GiB"  # noqa: S101
        expected_class = "measurement" if key == "buffer" else "total"
        assert state.attributes["state_class"] == expected_class  # noqa: S101
        # Home Assistant serializes the converted GiB state with limited precision.
        expected_gib = payload[field] / 2**30
        assert float(state.state) == pytest.approx(expected_gib, abs=1e-8)  # noqa: S101


@pytest.mark.parametrize(
    ("language", "names"),
    [
        ("en", ("Seeding", "Leeching", "Seed time")),
        ("fr", ("Partages actifs", "Téléchargements actifs", "Temps de partage")),
    ],
)
async def test_sharing_activity_sensors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    language: str,
    names: tuple[str, ...],
) -> None:
    """Activity sensors share the account device and retain exact native values."""
    hass.config.language = language
    payload = {**PROFILE, "leeching": 0, "seedTimeSeconds": 2**53 + 1}
    aioclient_mock.get(PROFILE_URL, json=payload)
    await create_account(hass)
    registry = er.async_get(hass)
    ratio = registry.async_get(sensor_id(hass, "account-1"))
    assert ratio is not None  # noqa: S101
    assert ratio.device_id is not None  # noqa: S101
    for (key, field), name in zip(ACTIVITY_FIELDS.items(), names, strict=True):
        entity_id = sensor_id(hass, "account-1", key)
        entity = registry.async_get(entity_id)
        assert entity is not None  # noqa: S101
        assert entity.device_id == ratio.device_id  # noqa: S101
        assert entity.original_name == name  # noqa: S101
        sensor = hass.data[DATA_COMPONENT].get_entity(entity_id)
        assert sensor is not None  # noqa: S101
        assert type(sensor.native_value) is int  # noqa: S101
        assert sensor.native_value == payload[field]  # noqa: S101
        state = hass.states.get(entity_id)
        assert state is not None  # noqa: S101
        if key == "seed_time":
            precision = 2
            assert sensor.native_unit_of_measurement == "s"  # noqa: S101
            assert sensor.suggested_display_precision == precision  # noqa: S101
            assert state.attributes["device_class"] == "duration"  # noqa: S101
            assert state.attributes["unit_of_measurement"] == "d"  # noqa: S101
            assert state.attributes["state_class"] == "total"  # noqa: S101
        else:
            assert state.state == str(payload[field])  # noqa: S101
            assert sensor.suggested_display_precision == 0  # noqa: S101
            assert state.attributes["state_class"] == "measurement"  # noqa: S101


@pytest.mark.parametrize(
    ("language", "names"),
    [
        (
            "en",
            (
                "Level",
                "Experience",
                "Next level experience",
                "Prestige",
                "Bonus points",
                "Bonus points per hour",
                "Freeleech tokens",
                "Remaining invites",
            ),
        ),
        (
            "fr",
            (
                "Niveau",
                "Expérience",
                "Expérience du niveau suivant",
                "Prestige",
                "Points bonus",
                "Points bonus par heure",
                "Jetons de freeleech",
                "Invitations restantes",
            ),
        ),
    ],
)
async def test_progression_and_reward_sensors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    language: str,
    names: tuple[str, ...],
) -> None:
    """Progression and rewards retain full precision on the same account device."""
    hass.config.language = language
    payload = {**PROFILE, "xp": 2**53 + 1, "nextLevelXp": 0, "pointsPerHour": 3.75625}
    units = {
        "xp": "XP",
        "next_level_xp": "XP",
        "bonus_points": "pts",
        "points_per_hour": "pts/h",
    }
    aioclient_mock.get(PROFILE_URL, json=payload)
    await create_account(hass)
    registry = er.async_get(hass)
    ratio = registry.async_get(sensor_id(hass, "account-1"))
    assert ratio is not None  # noqa: S101
    assert ratio.device_id is not None  # noqa: S101
    for (key, field), name in zip(MEASUREMENT_FIELDS.items(), names, strict=True):
        entity_id = sensor_id(hass, "account-1", key)
        entity = registry.async_get(entity_id)
        assert entity is not None  # noqa: S101
        assert entity.device_id == ratio.device_id  # noqa: S101
        assert entity.original_name == name  # noqa: S101
        sensor = hass.data[DATA_COMPONENT].get_entity(entity_id)
        assert sensor is not None  # noqa: S101
        assert type(sensor.native_value) is type(payload[field])  # noqa: S101
        assert sensor.native_value == payload[field]  # noqa: S101
        precision = 2 if key == "points_per_hour" else 0
        assert sensor.suggested_display_precision == precision  # noqa: S101
        state = hass.states.get(entity_id)
        assert state is not None  # noqa: S101
        assert state.state == str(payload[field])  # noqa: S101
        assert state.attributes["state_class"] == "measurement"  # noqa: S101
        assert state.attributes.get("unit_of_measurement") == units.get(key)  # noqa: S101


@pytest.mark.parametrize(
    ("language", "names"),
    [
        (
            "en",
            (
                "Freeleech",
                "Global freeleech",
                "Freeleech expiration",
                "Global freeleech expiration",
            ),
        ),
        (
            "fr",
            (
                "Freeleech",
                "Freeleech général",
                "Fin du freeleech",
                "Fin du freeleech général",
            ),
        ),
    ],
)
async def test_freeleech_entities(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    language: str,
    names: tuple[str, ...],
) -> None:
    """Localized account entities preserve both expiration instants."""
    hass.config.language = language
    aioclient_mock.get(
        PROFILE_URL,
        json={
            **PROFILE,
            "freeleech": True,
            "freeleechUntil": "2030-06-16T01:30:00.123+05:30",
            "globalFreeleech": True,
            "globalFreeleechUntil": "2030-06-15T14:00:00-04:00",
        },
    )
    await create_account(hass)
    registry = er.async_get(hass)
    ratio = registry.async_get(sensor_id(hass, "account-1"))
    assert ratio is not None  # noqa: S101
    assert ratio.device_id is not None  # noqa: S101
    keys = (*FREELEECH_KEYS, *EXPIRATION_KEYS)
    for key, name in zip(keys, names, strict=True):
        entity = registry.async_get(sensor_id(hass, "account-1", key))
        assert entity is not None  # noqa: S101
        assert entity.device_id == ratio.device_id  # noqa: S101
        assert entity.original_name == name  # noqa: S101
    instants = (
        datetime(2030, 6, 15, 20, microsecond=123_000, tzinfo=UTC),
        datetime(2030, 6, 15, 18, tzinfo=UTC),
    )
    for key, instant in zip(EXPIRATION_KEYS, instants, strict=True):
        entity_id = sensor_id(hass, "account-1", key)
        sensor = hass.data[DATA_COMPONENT].get_entity(entity_id)
        assert sensor is not None  # noqa: S101
        assert sensor.native_value == instant  # noqa: S101
        state = hass.states.get(entity_id)
        assert state is not None  # noqa: S101
        assert state.attributes["device_class"] == "timestamp"  # noqa: S101
        assert state.state == instant.isoformat(timespec="seconds")  # noqa: S101


async def test_freeleech_transitions(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """One refresh updates independent statuses and nullable expirations."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    keys = (*FREELEECH_KEYS, *EXPIRATION_KEYS)
    ids = [sensor_id(hass, "account-1", key) for key in keys]

    def check_states(*expected: str) -> None:
        for entity_id, value in zip(ids, expected, strict=True):
            assert hass.states.is_state(entity_id, value)  # noqa: S101

    async def refresh(**changes: object) -> None:
        aioclient_mock.clear_requests()
        aioclient_mock.get(PROFILE_URL, json={**PROFILE, **changes})
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert aioclient_mock.call_count == 1  # noqa: S101

    check_states(STATE_OFF, STATE_OFF, STATE_UNKNOWN, STATE_UNKNOWN)
    personal_end = "2030-06-15T20:00:00+00:00"
    global_end = "2030-06-15T18:00:00+00:00"
    await refresh(freeleech=True, freeleechUntil=personal_end)
    check_states(STATE_ON, STATE_OFF, personal_end, STATE_UNKNOWN)
    await refresh(
        freeleech=True,
        freeleechUntil=personal_end,
        globalFreeleech=True,
        globalFreeleechUntil=global_end,
    )
    check_states(STATE_ON, STATE_ON, personal_end, global_end)
    await refresh(
        freeleech=True,
        globalFreeleech=True,
        globalFreeleechUntil="2030-06-15T18:00:00.000Z",
    )
    check_states(STATE_ON, STATE_ON, STATE_UNKNOWN, global_end)
    await refresh(freeleech=True, freeleechUntil=global_end, globalFreeleech=True)
    check_states(STATE_ON, STATE_ON, global_end, STATE_UNKNOWN)
    await refresh(globalFreeleech=True, freeleechUntil=personal_end)
    check_states(STATE_OFF, STATE_ON, personal_end, STATE_UNKNOWN)
    await refresh()
    check_states(STATE_OFF, STATE_OFF, STATE_UNKNOWN, STATE_UNKNOWN)

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, exc=aiohttp.ClientConnectionError("offline"))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    check_states(*(STATE_UNAVAILABLE for _ in ids))
    await refresh(freeleech=True, globalFreeleech=True, globalFreeleechUntil=global_end)
    check_states(STATE_ON, STATE_ON, STATE_UNKNOWN, global_end)


async def test_freeleech_state_automation(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """An off-to-on automation fires separately for each freeleech period."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    ids = [sensor_id(hass, "account-1", key) for key in FREELEECH_KEYS]
    events = async_capture_events(hass, "freeleech_started")
    automation = {
        "triggers": [
            {"trigger": "state", "entity_id": ids, "from": STATE_OFF, "to": STATE_ON}
        ],
        "actions": [
            {
                "event": "freeleech_started",
                "event_data": {"source": "{{ trigger.entity_id }}"},
            }
        ],
    }
    assert await async_setup_component(  # noqa: S101
        hass, "automation", {"automation": [automation]}
    )
    await hass.async_block_till_done()
    for global_active in (False, True):
        aioclient_mock.clear_requests()
        aioclient_mock.get(
            PROFILE_URL,
            json={**PROFILE, "freeleech": True, "globalFreeleech": global_active},
        )
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
    assert [event.data["source"] for event in events] == ids  # noqa: S101


@pytest.mark.parametrize(
    ("language", "names", "labels"),
    [
        (
            "en",
            (
                "Minimum ratio",
                "Ratio warning threshold",
                "Ratio status",
                "Active warnings",
                "Unresolved hit and runs",
                "Hit and run limit",
                "Hit and run exemption",
            ),
            {"ok": "Healthy", "warn": "Warning", "limited": "Limited"},
        ),
        (
            "fr",
            (
                "Ratio minimum",
                "Seuil d'alerte du ratio",
                "État du ratio",
                "Avertissements en cours",
                "Hit and run non régularisés",
                "Limite de hit and run",
                "Exemption de hit and run",
            ),
            {"ok": "Normal", "warn": "Alerte", "limited": "Restreint"},
        ),
    ],
)
async def test_health_entities(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    language: str,
    names: tuple[str, ...],
    labels: dict[str, str],
) -> None:
    """Localize account health without translating native automation states."""
    hass.config.language = language
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    await create_account(hass)
    registry = er.async_get(hass)
    ratio = registry.async_get(sensor_id(hass, "account-1"))
    assert ratio is not None  # noqa: S101
    for key, name in zip(HEALTH_KEYS, names, strict=True):
        entity_id = sensor_id(hass, "account-1", key)
        entity = registry.async_get(entity_id)
        assert entity is not None  # noqa: S101
        assert entity.device_id == ratio.device_id  # noqa: S101
        assert entity.original_name == name  # noqa: S101
        state = hass.states.get(entity_id)
        assert state is not None  # noqa: S101
        if key == "hit_and_run_exempt":
            assert state.state == STATE_OFF  # noqa: S101
        elif key == "ratio_status":
            assert state.state == "ok"  # noqa: S101
            assert state.attributes["device_class"] == "enum"  # noqa: S101
            assert state.attributes["options"] == list(labels)  # noqa: S101
            for option, label in labels.items():
                translated = async_translate_state(
                    hass,
                    option,
                    entity.domain,
                    entity.platform,
                    entity.translation_key,
                    "enum",
                )
                assert translated == label  # noqa: S101
        else:
            sensor = hass.data[DATA_COMPONENT].get_entity(entity_id)
            assert sensor is not None  # noqa: S101
            precision = 3 if key in ("ratio_floor", "ratio_warning") else 0
            assert sensor.suggested_display_precision == precision  # noqa: S101
            measured = key in ("warnings", "hit_and_run")
            expected_class = "measurement" if measured else None
            assert state.attributes.get("state_class") == expected_class  # noqa: S101


async def test_health_transitions(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """One refresh updates all values, even if V3X adds a new ratio status."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    ids = {key: sensor_id(hass, "account-1", key) for key in HEALTH_KEYS}

    def check_states(**expected: str) -> None:
        for key, value in expected.items():
            assert hass.states.is_state(ids[key], value)  # noqa: S101

    async def refresh(
        level: str | None,
        *,
        floor: float = 0.5,
        warn_at: float = 0.7,
        **changes: object,
    ) -> None:
        aioclient_mock.clear_requests()
        payload = {
            **PROFILE,
            "ratioFloor": {"floor": floor, "warnAt": warn_at, "level": level},
            **changes,
        }
        aioclient_mock.get(PROFILE_URL, json=payload)
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert aioclient_mock.call_count == 1  # noqa: S101

    check_states(
        ratio_floor="0.5",
        ratio_warning="0.7",
        ratio_status="ok",
        warnings="0",
        hit_and_run="1",
        hit_and_run_max="3",
        hit_and_run_exempt=STATE_OFF,
    )
    # The ratio remains above both thresholds while the server changes status.
    await refresh("warn", warnings=1, hitAndRun=2, hitAndRunExempt=True)
    check_states(
        ratio_status="warn", warnings="1", hit_and_run="2", hit_and_run_exempt=STATE_ON
    )
    await refresh("limited", warnings=2)
    check_states(
        ratio_floor="0.5",
        ratio_warning="0.7",
        ratio_status="limited",
        warnings="2",
        hit_and_run_exempt=STATE_OFF,
    )
    await refresh(
        "new_status",
        ratio=2,
        floor=0,
        warn_at=0.81234,
        hitAndRun=0,
        hitAndRunMax=0,
        hitAndRunExempt=True,
    )
    check_states(
        ratio_floor="0",
        ratio_warning="0.81234",
        ratio_status=STATE_UNKNOWN,
        warnings="0",
        hit_and_run="0",
        hit_and_run_max="0",
        hit_and_run_exempt=STATE_ON,
    )
    assert hass.states.is_state(sensor_id(hass, "account-1"), "2.0")  # noqa: S101
    await refresh(None, warnings=1)
    check_states(ratio_status=STATE_UNKNOWN, warnings="1")
    await refresh("ok", ratio=None)
    check_states(ratio_status="ok", hit_and_run_exempt=STATE_OFF)


async def test_maximum_level_at_setup(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A maximum-level account loads and can later report a numeric XP target."""
    aioclient_mock.get(PROFILE_URL, json={**PROFILE, "nextLevelXp": None})
    result = await create_account(hass)
    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY  # noqa: S101
    entry: ConfigEntry[Any] = result["result"]
    entity_id = sensor_id(hass, "account-1", "next_level_xp")
    assert hass.states.is_state(entity_id, STATE_UNKNOWN)  # noqa: S101
    keys = ("sharing_ratio", *TRANSFER_FIELDS, *ACTIVITY_FIELDS, *MEASUREMENT_FIELDS)
    for key in keys:
        if key == "next_level_xp":
            continue
        state = hass.states.get(sensor_id(hass, "account-1", key))
        assert state is not None  # noqa: S101
        assert state.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE)  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.is_state(entity_id, str(PROFILE["nextLevelXp"]))  # noqa: S101


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        ({"status": 401}, "invalid_auth"),
        ({"status": 403}, "invalid_auth"),
        ({"status": 429, "headers": {"Retry-After": "120"}}, "rate_limited"),
        ({"exc": aiohttp.ClientConnectionError("offline")}, "cannot_connect"),
        ({"json": {**PROFILE, "ratio": "bad"}}, "invalid_response"),
        ({"text": "not json"}, "invalid_response"),
    ],
)
async def test_flow_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    response: dict[str, Any],
    expected: str,
) -> None:
    """Authentication, transport and malformed responses remain in the form."""
    aioclient_mock.get(PROFILE_URL, **response)
    result = await create_account(hass)
    assert result["type"] is data_entry_flow.FlowResultType.FORM  # noqa: S101
    assert result["errors"] == {"base": expected}  # noqa: S101
    assert not hass.config_entries.async_entries(DOMAIN)  # noqa: S101


async def test_duplicate_across_urls_and_multiple_accounts(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Account identity, not server URL, controls deduplication."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    first = await create_account(hass)
    assert first["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY  # noqa: S101
    other_url = "https://mirror.example"
    aioclient_mock.get(f"{other_url}/api/me", json=PROFILE)
    duplicate = await create_account(hass, other_url, "another-secret")
    assert duplicate["type"] is data_entry_flow.FlowResultType.ABORT  # noqa: S101
    assert duplicate["reason"] == "already_configured"  # noqa: S101

    third_url = "https://second.example"
    aioclient_mock.get(
        f"{third_url}/api/me",
        json={
            **PROFILE,
            "id": "account-2",
            "username": "bob",
            "ratio": 3,
            "ratioFloor": {"floor": 0, "warnAt": 0, "level": "unexpected"},
            "warnings": 1,
            "hitAndRun": 0,
            "hitAndRunMax": 0,
            "hitAndRunExempt": True,
            **dict.fromkeys(TRANSFER_FIELDS.values(), 0),
            **dict.fromkeys(ACTIVITY_FIELDS.values(), 0),
            **dict.fromkeys(MEASUREMENT_FIELDS.values(), 0),
        },
    )
    second = await create_account(hass, third_url, "bob-secret")
    assert second["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY  # noqa: S101
    expected_accounts = 2
    assert len(hass.config_entries.async_entries(DOMAIN)) == expected_accounts  # noqa: S101
    assert hass.states.get(sensor_id(hass, "account-1")).state == "1.25"  # type: ignore[union-attr]  # noqa: S101
    assert hass.states.get(sensor_id(hass, "account-2")).state == "3.0"  # type: ignore[union-attr]  # noqa: S101
    for key in HEALTH_KEYS:
        alice = hass.states.get(sensor_id(hass, "account-1", key))
        bob = hass.states.get(sensor_id(hass, "account-2", key))
        assert alice is not None  # noqa: S101
        assert bob is not None  # noqa: S101
        assert alice.state != bob.state  # noqa: S101
        if key == "ratio_status":
            assert bob.state == STATE_UNKNOWN  # noqa: S101
        else:
            assert bob.state not in (STATE_UNKNOWN, STATE_UNAVAILABLE)  # noqa: S101
    for key in (*TRANSFER_FIELDS, *ACTIVITY_FIELDS, *MEASUREMENT_FIELDS):
        alice = hass.states.get(sensor_id(hass, "account-1", key))
        bob = hass.states.get(sensor_id(hass, "account-2", key))
        assert alice is not None  # noqa: S101
        assert float(alice.state) > 0  # noqa: S101
        assert bob is not None  # noqa: S101
        assert float(bob.state) == 0  # noqa: S101


async def test_nullable_ratio_and_refresh_recovery(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Null is unknown, failed updates are unavailable, and recovery restores data."""
    aioclient_mock.get(PROFILE_URL, json={**PROFILE, "ratio": None})
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    entity_id = sensor_id(hass, "account-1")
    assert hass.states.get(entity_id).state == STATE_UNKNOWN  # type: ignore[union-attr]  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, exc=aiohttp.ClientConnectionError("offline"))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == STATE_UNAVAILABLE  # type: ignore[union-attr]  # noqa: S101
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json={**PROFILE, "ratio": 2.5})
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "2.5"  # type: ignore[union-attr]  # noqa: S101


async def test_identity_change_does_not_replace_account(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A changed account ID makes the sensor unavailable until the account returns."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    entity_id = sensor_id(hass, "account-1")

    aioclient_mock.clear_requests()
    aioclient_mock.get(
        PROFILE_URL, json={**PROFILE, "id": "account-2", "username": "bob", "ratio": 9}
    )
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == STATE_UNAVAILABLE  # type: ignore[union-attr]  # noqa: S101
    assert (  # noqa: S101
        er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, "account-2_sharing_ratio"
        )
        is None
    )

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json={**PROFILE, "username": "renamed", "ratio": 4})
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert sensor_id(hass, "account-1") == entity_id  # noqa: S101
    assert hass.states.get(entity_id).state == "4.0"  # type: ignore[union-attr]  # noqa: S101


async def test_scan_interval_options(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """The options form enforces bounds and reloads with the chosen interval."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    options = await hass.config_entries.options.async_init(entry.entry_id)
    default_interval = 15
    assert options["data_schema"]({})[CONF_SCAN_INTERVAL] == default_interval  # noqa: S101
    for invalid in (4, 1441):
        with pytest.raises(vol.Invalid):
            options["data_schema"]({CONF_SCAN_INTERVAL: invalid})
    for valid in (5, 1440):
        assert options["data_schema"]({CONF_SCAN_INTERVAL: valid}) == {  # noqa: S101
            CONF_SCAN_INTERVAL: valid
        }
    saved = await hass.config_entries.options.async_configure(
        options["flow_id"], {CONF_SCAN_INTERVAL: 30}
    )
    await hass.async_block_till_done()
    assert saved["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY  # noqa: S101
    selected_interval = 30
    assert entry.options[CONF_SCAN_INTERVAL] == selected_interval  # noqa: S101
    assert entry.runtime_data.update_interval == timedelta(  # noqa: S101
        minutes=selected_interval
    )


@pytest.mark.parametrize(
    "changes",
    [
        {
            "level": 4,
            "xp": 20_000,
            "nextLevelXp": 210_000,
            "prestige": 2,
            "bonusPoints": 1_500,
            "pointsPerHour": 4.125,
            "freeleechTokens": 5,
            "invitesLeft": 3,
        },
        {
            "level": 4,
            "xp": 200_000,
            "nextLevelXp": None,
            "prestige": 1,
            "bonusPoints": 0,
            "pointsPerHour": 0,
            "freeleechTokens": 0,
            "invitesLeft": 0,
        },
        {
            "level": 2,
            "xp": 500,
            "nextLevelXp": 100,
            "prestige": 0,
            "bonusPoints": 250,
            "pointsPerHour": 0.001,
            "freeleechTokens": 1,
            "invitesLeft": 1,
        },
    ],
)
async def test_periodic_refresh(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    changes: dict[str, int | float | None],
) -> None:
    """The coordinator polls after its configured interval, not before."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    await create_account(hass)
    entity_id = sensor_id(hass, "account-1")
    aioclient_mock.clear_requests()
    updated = {
        **PROFILE,
        "ratio": 2,
        "uploaded": 28 * 2**30,
        "downloaded": 30 * 2**30,
        "downloadedReal": 40 * 2**30,
        "buffer": -2 * 2**30,
        "seeding": 0,
        "leeching": 5,
        "seedTimeSeconds": 12_345_679,
        **changes,
    }
    aioclient_mock.get(PROFILE_URL, json=updated)
    now = datetime.now(UTC)

    async_fire_time_changed(hass, now + timedelta(minutes=14))
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 0  # noqa: S101
    async_fire_time_changed(hass, now + timedelta(minutes=16))
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.states.get(entity_id).state == "2.0"  # type: ignore[union-attr]  # noqa: S101
    for key, field in TRANSFER_FIELDS.items():
        state = hass.states.get(sensor_id(hass, "account-1", key))
        assert state is not None  # noqa: S101
        assert float(state.state) == updated[field] / 2**30  # noqa: S101
    for key, field in (ACTIVITY_FIELDS | MEASUREMENT_FIELDS).items():
        state = hass.states.get(sensor_id(hass, "account-1", key))
        assert state is not None  # noqa: S101
        if key == "seed_time":
            days = updated[field] / 86_400
            assert float(state.state) == pytest.approx(days, rel=0, abs=1e-8)  # noqa: S101
        elif updated[field] is None:
            assert state.state == STATE_UNKNOWN  # noqa: S101
        else:
            assert state.state == str(updated[field])  # noqa: S101


async def _advance_to(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, when: datetime
) -> None:
    """Advance both the profile clock and Home Assistant's scheduled callbacks."""
    freezer.move_to(when)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


@pytest.mark.parametrize(
    ("expirations", "polls"),
    [
        ((5, None), (5, 15)),
        ((20, None), (15, 20, 30)),
        ((9, 3), (3, 9, 15)),
        ((3, 9), (3, 9, 15)),
        ((5, 5), (5, 15)),
        ((15, 15), (15, 30)),
        ((None, None), (15,)),
        ((-1, 0), (15,)),
    ],
)
async def test_freeleech_refresh_deadlines(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    expirations: tuple[int | None, int | None],
    polls: tuple[int, ...],
) -> None:
    """Each deadline gets one request even if V3X keeps reporting active periods."""
    start = datetime.now(UTC)

    def expiration(minutes: int | None) -> str | None:
        if minutes is None:
            return None
        return (start + timedelta(minutes=minutes)).isoformat()

    effective, site = expirations
    profile = {
        **PROFILE,
        "freeleech": True,
        "freeleechUntil": expiration(effective),
        "globalFreeleech": True,
        "globalFreeleechUntil": expiration(site),
    }
    aioclient_mock.get(PROFILE_URL, json=profile)
    await create_account(hass)
    for minute in polls:
        aioclient_mock.clear_requests()
        aioclient_mock.get(PROFILE_URL, json=profile)
        deadline = start + timedelta(minutes=minute)
        await _advance_to(hass, freezer, deadline - timedelta(seconds=2))
        assert aioclient_mock.call_count == 0  # noqa: S101
        await _advance_to(hass, freezer, deadline)
        assert aioclient_mock.call_count == 1  # noqa: S101
        for key in FREELEECH_KEYS:
            entity_id = sensor_id(hass, "account-1", key)
            assert hass.states.is_state(entity_id, STATE_ON)  # noqa: S101


@pytest.mark.parametrize(
    "replacement", [3, 10, None], ids=["shorten", "extend", "remove"]
)
async def test_freeleech_rescheduled_from_response(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    replacement: int | None,
) -> None:
    """A refreshed profile supersedes the old end time, even for an active period."""
    start = datetime.now(UTC)
    original = start + timedelta(minutes=6)
    aioclient_mock.get(
        PROFILE_URL,
        json={**PROFILE, "freeleech": True, "freeleechUntil": original.isoformat()},
    )
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    entity_id = sensor_id(hass, "account-1", "freeleech")

    updated = start + timedelta(minutes=replacement) if replacement else None
    aioclient_mock.clear_requests()
    aioclient_mock.get(
        PROFILE_URL,
        json={
            **PROFILE,
            "freeleech": True,
            "freeleechUntil": updated.isoformat() if updated else None,
            "globalFreeleechUntil": original.isoformat(),  # Inactive.
        },
    )
    await entry.runtime_data.async_refresh()
    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    deadline = updated or start + timedelta(minutes=15)
    await _advance_to(hass, freezer, deadline - timedelta(seconds=2))
    assert aioclient_mock.call_count == 0  # noqa: S101
    assert hass.states.is_state(entity_id, STATE_ON)  # noqa: S101
    await _advance_to(hass, freezer, deadline)
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.states.is_state(entity_id, STATE_OFF)  # noqa: S101
    if deadline < original:
        await _advance_to(hass, freezer, original)
        assert aioclient_mock.call_count == 1  # noqa: S101


async def test_freeleech_rate_limit(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A 429 at expiration delays both the other expiration and regular poll."""
    start = datetime.now(UTC)
    first = start + timedelta(minutes=2)
    second = start + timedelta(minutes=4)
    aioclient_mock.get(
        PROFILE_URL,
        json={
            **PROFILE,
            "freeleech": True,
            "freeleechUntil": first.isoformat(),
            "globalFreeleech": True,
            "globalFreeleechUntil": second.isoformat(),
        },
    )
    await create_account(hass)
    entity_id = sensor_id(hass, "account-1", "freeleech")
    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, status=429, headers={"Retry-After": "1200"})
    await _advance_to(hass, freezer, first)
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.states.is_state(entity_id, STATE_UNAVAILABLE)  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    retry = first + timedelta(minutes=20)
    await _advance_to(hass, freezer, second)
    await _advance_to(hass, freezer, retry - timedelta(seconds=2))
    assert aioclient_mock.call_count == 0  # noqa: S101
    await _advance_to(hass, freezer, retry)
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.states.is_state(entity_id, STATE_OFF)  # noqa: S101


async def test_rate_limit_repeated_retry_and_account_isolation(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Manual refreshes cannot bypass retries or affect another account."""
    start = datetime.now(UTC)
    other_url = "https://second.example"
    other_profile = {**PROFILE, "id": "account-2", "username": "bob"}
    aioclient_mock.get(
        PROFILE_URL,
        json={
            **PROFILE,
            "freeleech": True,
            "freeleechUntil": (start + timedelta(minutes=3)).isoformat(),
        },
    )
    alice = (await create_account(hass))["result"]
    aioclient_mock.get(f"{other_url}/api/me", json=other_profile)
    bob = (await create_account(hass, other_url))["result"]
    alice_sensor, bob_sensor = (
        sensor_id(hass, "account-1"),
        sensor_id(hass, "account-2"),
    )

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, status=429, headers={"Retry-After": "1200"})
    await alice.runtime_data.async_refresh()
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.states.is_state(alice_sensor, STATE_UNAVAILABLE)  # noqa: S101
    assert hass.states.is_state(bob_sensor, "1.25")  # noqa: S101
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{other_url}/api/me", json={**other_profile, "ratio": 3})
    await _advance_to(hass, freezer, start + timedelta(minutes=3))
    await alice.runtime_data.async_refresh()
    await alice.runtime_data.async_refresh()
    await bob.runtime_data.async_refresh()
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.states.is_state(bob_sensor, "3.0")  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, status=429, headers={"Retry-After": "600"})
    aioclient_mock.get(f"{other_url}/api/me", json=other_profile)
    await _advance_to(hass, freezer, start + timedelta(minutes=19, seconds=59))
    # Bob's regular poll may occur, but Alice must not be requested early.
    assert all(str(request[1]) != PROFILE_URL for request in aioclient_mock.mock_calls)  # noqa: S101
    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, status=429, headers={"Retry-After": "600"})
    aioclient_mock.get(f"{other_url}/api/me", json=other_profile)
    await _advance_to(hass, freezer, start + timedelta(minutes=20))
    assert aioclient_mock.call_count == 1  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json={**PROFILE, "ratio": 7})
    aioclient_mock.get(f"{other_url}/api/me", json=other_profile)
    await alice.runtime_data.async_refresh()
    await _advance_to(hass, freezer, start + timedelta(minutes=29, seconds=59))
    assert aioclient_mock.call_count == 0  # noqa: S101
    await _advance_to(hass, freezer, start + timedelta(minutes=30))
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.states.is_state(alice_sensor, "7.0")  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json={**PROFILE, "ratio": 7})
    aioclient_mock.get(f"{other_url}/api/me", json=other_profile)
    await _advance_to(hass, freezer, start + timedelta(minutes=44, seconds=58))
    assert all(str(request[1]) != PROFILE_URL for request in aioclient_mock.mock_calls)  # noqa: S101
    await _advance_to(hass, freezer, start + timedelta(minutes=45, seconds=1))
    assert (  # noqa: S101
        sum(str(request[1]) == PROFILE_URL for request in aioclient_mock.mock_calls)
        == 1
    )


async def test_rate_limit_then_auth_failure(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A 429 is transient; a later authentication failure starts reauthentication."""
    start = datetime.now(UTC)
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    entry = (await create_account(hass))["result"]
    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, status=429, headers={"Retry-After": "60"})
    await entry.runtime_data.async_refresh()
    assert hass.states.is_state(sensor_id(hass, "account-1"), STATE_UNAVAILABLE)  # noqa: S101
    assert not hass.config_entries.flow.async_progress_by_handler(DOMAIN)  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, status=401)
    await _advance_to(hass, freezer, start + timedelta(seconds=60))
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.config_entries.flow.async_progress_by_handler(DOMAIN)  # noqa: S101


async def test_freeleech_unload_and_options_reload(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Unloading one account and reloading another cancel only their old timers."""
    start = datetime.now(UTC)
    first = start + timedelta(minutes=2)
    second = start + timedelta(minutes=4)
    other_url = "https://second.example"
    other_profile = {**PROFILE, "id": "account-2", "username": "bob"}
    aioclient_mock.get(
        PROFILE_URL,
        json={**PROFILE, "freeleech": True, "freeleechUntil": first.isoformat()},
    )
    alice = (await create_account(hass))["result"]
    aioclient_mock.get(
        f"{other_url}/api/me",
        json={**other_profile, "freeleech": True, "freeleechUntil": second.isoformat()},
    )
    bob = (await create_account(hass, other_url))["result"]
    assert await hass.config_entries.async_unload(alice.entry_id)  # noqa: S101
    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    aioclient_mock.get(f"{other_url}/api/me", json=other_profile)
    await _advance_to(hass, freezer, first)
    assert aioclient_mock.call_count == 0  # noqa: S101
    entity_id = sensor_id(hass, "account-2", "freeleech")
    assert hass.states.is_state(entity_id, STATE_ON)  # noqa: S101

    options = await hass.config_entries.options.async_init(bob.entry_id)
    await hass.config_entries.options.async_configure(
        options["flow_id"], {CONF_SCAN_INTERVAL: 5}
    )
    await hass.async_block_till_done()
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{other_url}/api/me", json=other_profile)
    await _advance_to(hass, freezer, second)
    assert aioclient_mock.call_count == 0  # noqa: S101
    await _advance_to(hass, freezer, first + timedelta(minutes=5))
    assert aioclient_mock.call_count == 1  # noqa: S101


async def test_rate_limit_schedules_retry_and_preserves_poll_interval(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A server retry reschedules polling without changing its interval."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    result = await create_account(hass)
    entry: ConfigEntry[Any] = result["result"]
    options = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        options["flow_id"], {CONF_SCAN_INTERVAL: 30}
    )
    await hass.async_block_till_done()
    entity_id = sensor_id(hass, "account-1")
    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, status=429, headers={"Retry-After": "120"})
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert aioclient_mock.call_count == 1  # noqa: S101
    assert hass.states.get(entity_id).state == STATE_UNAVAILABLE  # type: ignore[union-attr]  # noqa: S101
    assert entry.runtime_data.update_interval == timedelta(minutes=30)  # noqa: S101
    await entry.runtime_data.async_refresh()
    assert aioclient_mock.call_count == 1  # noqa: S101

    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json={**PROFILE, "ratio": 7})
    now = datetime.now(UTC)
    original_time = hass.loop.time
    with patch.object(hass.loop, "time", side_effect=lambda: original_time() + 119):
        async_fire_time_changed(hass, now + timedelta(seconds=119))
        await hass.async_block_till_done()
        assert aioclient_mock.call_count == 0  # noqa: S101
    with patch.object(hass.loop, "time", side_effect=lambda: original_time() + 121):
        async_fire_time_changed(hass, now + timedelta(seconds=121))
        await hass.async_block_till_done()
        assert aioclient_mock.call_count == 1  # noqa: S101
        assert hass.states.get(entity_id).state == "7.0"  # type: ignore[union-attr]  # noqa: S101
    assert entry.runtime_data.update_interval == timedelta(minutes=30)  # noqa: S101
