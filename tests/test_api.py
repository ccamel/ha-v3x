"""Exercise the V3X client and profile validation independently of the flow."""

import json
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import AsyncMock, patch

import aiohttp
import pytest
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pydantic import ValidationError
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMockResponse,
)

from custom_components.v3x.api import (
    Profile,
    V3xAuthError,
    V3xClient,
    V3xConnectionError,
    V3xError,
    V3xRateLimitError,
    V3xResponseError,
)

from . import PROFILE

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from pytest_homeassistant_custom_component.test_util.aiohttp import (
        AiohttpClientMocker,
    )

BASE_URL = "https://v3x.example"
PROFILE_URL = f"{BASE_URL}/api/me"


def client(hass: HomeAssistant) -> V3xClient:
    """Create a client sharing Home Assistant's session."""
    return V3xClient(async_get_clientsession(hass), BASE_URL, "secret")


@pytest.mark.parametrize("ratio", [3, 2.5, None])
async def test_profile_numeric_values_and_unknown_fields(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, ratio: float | None
) -> None:
    """Numeric ratios become floats, null remains null, and extra fields are ignored."""
    aioclient_mock.get(
        PROFILE_URL,
        json={**PROFILE, "ratio": ratio, "extra": {"nested": [True, None]}},
    )
    profile = await client(hass).async_get_profile()
    assert profile.ratio == ratio  # noqa: S101
    assert profile.ratio is None or type(profile.ratio) is float  # noqa: S101


async def test_profile_byte_counts(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Byte counts retain integer precision and use the server's signed buffer."""
    payload = {**PROFILE, "uploaded": 2**53 + 1, "downloaded": 0, "buffer": -1}
    aioclient_mock.get(PROFILE_URL, json=payload)
    profile = await client(hass).async_get_profile()
    assert profile.uploaded == payload["uploaded"]  # noqa: S101
    assert profile.downloaded == 0  # noqa: S101
    assert profile.downloaded_real == payload["downloadedReal"]  # noqa: S101
    assert profile.buffer == -1  # noqa: S101


@pytest.mark.parametrize("rate", [0, 2**53 + 1, 3.75625])
async def test_profile_rewards(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, rate: float
) -> None:
    """Keep integer balances and hourly rates independent of display precision."""
    payload = {**PROFILE, "bonusPoints": 2**53 + 1, "pointsPerHour": rate}
    aioclient_mock.get(PROFILE_URL, json=payload)
    profile = await client(hass).async_get_profile()
    assert profile.bonus_points == payload["bonusPoints"]  # noqa: S101
    assert profile.points_per_hour == rate  # noqa: S101
    assert profile.freeleech_tokens == payload["freeleechTokens"]  # noqa: S101
    assert profile.invites_left == payload["invitesLeft"]  # noqa: S101


@pytest.mark.parametrize("field", PROFILE)
async def test_missing_profile_field(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, field: str
) -> None:
    """Every required field is identified by its API name when absent."""
    payload = PROFILE.copy()
    del payload[field]
    aioclient_mock.get(PROFILE_URL, json=payload)
    with pytest.raises(V3xResponseError, match=field):
        await client(hass).async_get_profile()


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({**PROFILE, "id": ""}, "id"),
        ({**PROFILE, "id": True}, "id"),
        ({**PROFILE, "username": ""}, "username"),
        ({**PROFILE, "username": False}, "username"),
        ({**PROFILE, "role": ""}, "role"),
        ({**PROFILE, "role": 1}, "role"),
        ({**PROFILE, "createdAt": None}, "createdAt"),
        ({**PROFILE, "createdAt": "2024-01-15T10:30:00"}, "createdAt"),
        ({**PROFILE, "lastLoginAt": "2026-02-20T18:45:00"}, "lastLoginAt"),
        ({**PROFILE, "lastLoginAt": 1_771_613_100}, "lastLoginAt"),
        ({**PROFILE, "lastVisitDay": "2026-02-29"}, "lastVisitDay"),
        ({**PROFILE, "lastVisitDay": "2026-02-21T00:00:00Z"}, "lastVisitDay"),
        ({**PROFILE, "ratio": True}, "ratio"),
        ({**PROFILE, "ratio": "2"}, "ratio"),
        ({**PROFILE, "uploaded": -1}, "uploaded"),
        ({**PROFILE, "downloaded": -1}, "downloaded"),
        ({**PROFILE, "downloadedReal": -1}, "downloadedReal"),
        ({**PROFILE, "uploaded": 1.0}, "uploaded"),
        ({**PROFILE, "downloaded": True}, "downloaded"),
        ({**PROFILE, "downloadedReal": "2"}, "downloadedReal"),
        ({**PROFILE, "buffer": None}, "buffer"),
        ({**PROFILE, "buffer": -1.5}, "buffer"),
        ({**PROFILE, "seeding": -1}, "seeding"),
        ({**PROFILE, "leeching": -1}, "leeching"),
        ({**PROFILE, "seedTimeSeconds": -1}, "seedTimeSeconds"),
        ({**PROFILE, "seeding": True}, "seeding"),
        ({**PROFILE, "leeching": "2"}, "leeching"),
        ({**PROFILE, "seedTimeSeconds": 1.0}, "seedTimeSeconds"),
        ({**PROFILE, "seedTimeSeconds": None}, "seedTimeSeconds"),
        ({**PROFILE, "level": -1}, "level"),
        ({**PROFILE, "xp": -1}, "xp"),
        ({**PROFILE, "nextLevelXp": -1}, "nextLevelXp"),
        ({**PROFILE, "prestige": -1}, "prestige"),
        ({**PROFILE, "level": True}, "level"),
        ({**PROFILE, "xp": "2"}, "xp"),
        ({**PROFILE, "nextLevelXp": 1.0}, "nextLevelXp"),
        ({**PROFILE, "prestige": None}, "prestige"),
        ({**PROFILE, "bonusPoints": -1}, "bonusPoints"),
        ({**PROFILE, "bonusPoints": 1.5}, "bonusPoints"),
        ({**PROFILE, "pointsPerHour": -0.01}, "pointsPerHour"),
        ({**PROFILE, "pointsPerHour": -1}, "pointsPerHour"),
        ({**PROFILE, "pointsPerHour": True}, "pointsPerHour"),
        ({**PROFILE, "pointsPerHour": "3.75"}, "pointsPerHour"),
        ({**PROFILE, "pointsPerHour": None}, "pointsPerHour"),
        ({**PROFILE, "freeleechTokens": -1}, "freeleechTokens"),
        ({**PROFILE, "freeleechTokens": True}, "freeleechTokens"),
        ({**PROFILE, "invitesLeft": -1}, "invitesLeft"),
        ({**PROFILE, "invitesLeft": "2"}, "invitesLeft"),
        ({**PROFILE, "freeleech": 1}, "freeleech"),
        ({**PROFILE, "freeleech": None}, "freeleech"),
        ({**PROFILE, "globalFreeleech": "false"}, "globalFreeleech"),
        ({**PROFILE, "globalFreeleech": None}, "globalFreeleech"),
        ({**PROFILE, "freeleechUntil": "2030-06-15T18:00:00"}, "freeleechUntil"),
        ({**PROFILE, "freeleechUntil": 1_907_776_800}, "freeleechUntil"),
        ({**PROFILE, "freeleechUntil": "1907776800"}, "freeleechUntil"),
        ({**PROFILE, "globalFreeleechUntil": "invalid"}, "globalFreeleechUntil"),
        ({**PROFILE, "globalFreeleechUntil": False}, "globalFreeleechUntil"),
        ({**PROFILE, "ratioFloor": None}, "ratioFloor"),
        ({**PROFILE, "warnings": -1}, "warnings"),
        ({**PROFILE, "warnings": True}, "warnings"),
        ({**PROFILE, "hitAndRun": -1}, "hitAndRun"),
        ({**PROFILE, "hitAndRun": 1.5}, "hitAndRun"),
        ({**PROFILE, "hitAndRunMax": -1}, "hitAndRunMax"),
        ({**PROFILE, "hitAndRunMax": "3"}, "hitAndRunMax"),
        ({**PROFILE, "hitAndRunExempt": 0}, "hitAndRunExempt"),
        ({**PROFILE, "hitAndRunExempt": "false"}, "hitAndRunExempt"),
        (
            {**PROFILE, "globalFreeleechUntil": "2030-06-15T18:00:00"},
            "globalFreeleechUntil",
        ),
    ],
)
async def test_invalid_profiles_identify_field(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    payload: dict[str, Any],
    field: str,
) -> None:
    """Malformed profile fields are rejected with actionable field information."""
    aioclient_mock.get(PROFILE_URL, json=payload)
    with pytest.raises(V3xResponseError, match=field):
        await client(hass).async_get_profile()


@pytest.mark.parametrize("field", ["floor", "warnAt"])
@pytest.mark.parametrize(
    "value", [-1, -0.1, True, "0.5", None, float("inf"), float("nan")]
)
def test_invalid_ratio_threshold(field: str, value: object) -> None:
    """Reject invalid thresholds even when the server reports a healthy account."""
    thresholds = {**PROFILE["ratioFloor"], field: value}
    with pytest.raises(ValidationError, match=rf"ratioFloor\.{field}"):
        Profile.model_validate({**PROFILE, "ratioFloor": thresholds})


@pytest.mark.parametrize("field", ["ratio", "pointsPerHour"])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
async def test_nonfinite_profile_number(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, field: str, value: float
) -> None:
    """Non-finite decoded JSON numbers are rejected rather than converted to null."""
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    with (
        patch.object(
            AiohttpClientMockResponse,
            "json",
            new=AsyncMock(return_value={**PROFILE, field: value}),
        ),
        pytest.raises(V3xResponseError, match=field),
    ):
        await client(hass).async_get_profile()


@pytest.mark.parametrize(
    "payload",
    [
        {**PROFILE, "ratio": True},
        {**PROFILE, "ratio": float("nan")},
        {**PROFILE, "id": ""},
        {**PROFILE, "buffer": False},
    ],
)
def test_profile_constructor_validates(payload: dict[str, Any]) -> None:
    """Consumers cannot bypass validation by constructing a profile directly."""
    with pytest.raises(ValidationError):
        Profile(**payload)


def test_error_hierarchy() -> None:
    """All client failures share a catchable base exception."""
    for error in (
        V3xAuthError,
        V3xConnectionError,
        V3xResponseError,
        V3xRateLimitError,
    ):
        assert issubclass(error, V3xError)  # noqa: S101


async def test_invalid_mime_type(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Valid JSON served as text is not accepted as a JSON response."""
    aioclient_mock.get(
        PROFILE_URL,
        text=json.dumps(PROFILE),
        headers={"Content-Type": "text/plain"},
    )

    async def enforce_content_type(
        response: AiohttpClientMockResponse,
        *,
        content_type: str | None = "application/json",
    ) -> Any:
        if content_type is not None:
            raise aiohttp.ContentTypeError(
                request_info=SimpleNamespace(real_url=PROFILE_URL),  # type: ignore[arg-type]
                history=(),
                message="Unexpected text/plain content type",
            )
        return await original_json(response)

    original_json = AiohttpClientMockResponse.json
    with (
        patch.object(AiohttpClientMockResponse, "json", new=enforce_content_type),
        pytest.raises(V3xResponseError),
    ):
        await client(hass).async_get_profile()


async def test_redirect_is_not_followed(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Credentials are not forwarded to a redirect target."""
    target = "https://other.example/api/me"
    aioclient_mock.get(PROFILE_URL, status=302, headers={"Location": target})
    aioclient_mock.get(target, json=PROFILE)
    session = async_get_clientsession(hass)
    with (
        patch.object(session, "_request", wraps=session._request) as request,  # noqa: SLF001
        pytest.raises(V3xResponseError, match="302"),
    ):
        await client(hass).async_get_profile()
    assert request.await_args.kwargs["allow_redirects"] is False  # noqa: S101
    assert aioclient_mock.call_count == 1  # noqa: S101


@pytest.mark.parametrize(
    ("headers", "delay"),
    [
        ({"Retry-After": "120"}, 120.0),
        ({"X-RateLimit-Reset": "180"}, 181.0),
        ({"Retry-After": "30", "X-RateLimit-Reset": "180"}, 30.0),
        ({"Retry-After": "invalid"}, 60.0),
        ({"Retry-After": "invalid", "X-RateLimit-Reset": "20"}, 21.0),
        ({"Retry-After": "-1", "X-RateLimit-Reset": "20"}, 21.0),
        ({"Retry-After": "nan", "X-RateLimit-Reset": "20"}, 21.0),
        ({"Retry-After": "inf", "X-RateLimit-Reset": "20"}, 21.0),
        ({"Retry-After": "0", "X-RateLimit-Reset": "20"}, 5.0),
        ({"Retry-After": "3.5"}, 5.0),
        ({"Retry-After": "5.5"}, 5.5),
        ({"X-RateLimit-Reset": "0"}, 5.0),
        ({"X-RateLimit-Reset": "3"}, 5.0),
        ({"X-RateLimit-Reset": "5"}, 6.0),
        ({"X-RateLimit-Reset": "-1"}, 60.0),
        ({"X-RateLimit-Reset": "nan"}, 60.0),
        ({"X-RateLimit-Reset": "inf"}, 60.0),
        ({"X-RateLimit-Reset": "invalid"}, 60.0),
        ({"Retry-After": "", "X-RateLimit-Reset": ""}, 60.0),
        ({}, 60.0),
    ],
)
async def test_rate_limit_delay(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    headers: dict[str, str],
    delay: float,
) -> None:
    """The rate-limit exception reports the server's delay in seconds."""
    aioclient_mock.get(PROFILE_URL, status=429, headers=headers)
    with pytest.raises(V3xRateLimitError) as caught:
        await client(hass).async_get_profile()
    assert caught.value.retry_after == delay  # noqa: S101


@pytest.mark.parametrize("header", ["Retry-After", "X-RateLimit-Reset"])
@pytest.mark.parametrize("offset", [-180, 0, 2, 180])
async def test_rate_limit_absolute_time(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    header: str,
    offset: int,
) -> None:
    """HTTP dates and epoch resets use controlled time and enforce the minimum."""
    now = datetime(2025, 1, 1, tzinfo=UTC)
    deadline = now + timedelta(seconds=offset)
    value = (
        format_datetime(deadline, usegmt=True)
        if header == "Retry-After"
        else str(int(deadline.timestamp()))
    )
    aioclient_mock.get(PROFILE_URL, status=429, headers={header: value})
    with patch("custom_components.v3x.api.datetime", wraps=datetime) as clock:
        clock.now.return_value = now
        with pytest.raises(V3xRateLimitError) as caught:
            await client(hass).async_get_profile()
    expected = max(5.0, offset + (1 if header == "X-RateLimit-Reset" else 0))
    assert caught.value.retry_after == expected  # noqa: S101


async def test_clients_do_not_share_rate_limit_state(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A 429 does not block later requests, including from another client."""
    first = client(hass)
    second = client(hass)
    aioclient_mock.get(PROFILE_URL, status=429, headers={"Retry-After": "120"})
    with pytest.raises(V3xRateLimitError):
        await first.async_get_profile()
    aioclient_mock.clear_requests()
    aioclient_mock.get(PROFILE_URL, json=PROFILE)
    assert (await first.async_get_profile()).id == "account-1"  # noqa: S101
    assert (await second.async_get_profile()).id == "account-1"  # noqa: S101
    expected_requests = 2
    assert aioclient_mock.call_count == expected_requests  # noqa: S101


async def test_connection_error_preserves_cause(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Transport failures keep their original exception for diagnostics."""
    error = aiohttp.ClientConnectionError("offline")
    aioclient_mock.get(PROFILE_URL, exc=error)
    with pytest.raises(V3xConnectionError) as caught:
        await client(hass).async_get_profile()
    assert caught.value.__cause__ is error  # noqa: S101
