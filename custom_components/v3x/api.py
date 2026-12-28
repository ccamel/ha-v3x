"""Asynchronous client for the V3X account API."""

import math
from datetime import UTC, date, datetime
from email.utils import parsedate_to_datetime
from enum import StrEnum
from http import HTTPStatus
from typing import Annotated

import aiohttp
from pydantic import (
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    FiniteFloat,
    NonNegativeInt,
    ValidationError,
)

_EPOCH_RESET_THRESHOLD = 1_000_000_000
_REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=10)
_PROFILE_CONFIG = ConfigDict(frozen=True, strict=True, extra="ignore")


def _parse_timestamp(value: object) -> object:
    """Parse ISO 8601 strings before strict timezone-aware datetime validation."""
    return datetime.fromisoformat(value) if isinstance(value, str) else value


def _parse_date(value: object) -> object:
    """Keep the Paris calendar day reported by V3X without converting timezones."""
    return date.fromisoformat(value) if isinstance(value, str) else value


type _Timestamp = Annotated[AwareDatetime, BeforeValidator(_parse_timestamp)]


class RatioStatus(StrEnum):
    """Ratio statuses reported by V3X."""

    OK = "ok"
    WARN = "warn"
    LIMITED = "limited"


def _parse_ratio_status(value: object) -> RatioStatus | None:
    """Keep an unfamiliar status from invalidating the entire profile."""
    if not isinstance(value, str):
        return None
    try:
        return RatioStatus(value)
    except ValueError:
        return None


class RatioFloor(BaseModel):
    """Server-provided ratio thresholds and independent account status."""

    model_config = _PROFILE_CONFIG

    floor: int | FiniteFloat = Field(ge=0)
    warn_at: int | FiniteFloat = Field(alias="warnAt", ge=0)
    level: Annotated[RatioStatus | None, BeforeValidator(_parse_ratio_status)]


class Profile(BaseModel):
    """The validated account fields used by the integration."""

    model_config = _PROFILE_CONFIG

    id: Annotated[str, Field(min_length=1)]
    username: Annotated[str, Field(min_length=1)]
    role: Annotated[str, Field(min_length=1)]
    created_at: _Timestamp = Field(alias="createdAt")
    last_login_at: _Timestamp | None = Field(alias="lastLoginAt")
    last_visit_day: Annotated[date, BeforeValidator(_parse_date)] | None = Field(
        alias="lastVisitDay"
    )
    ratio: Annotated[float, Field(allow_inf_nan=False)] | None
    uploaded: NonNegativeInt
    downloaded: NonNegativeInt
    downloaded_real: NonNegativeInt = Field(alias="downloadedReal")
    buffer: int
    seeding: NonNegativeInt
    leeching: NonNegativeInt
    seed_time_seconds: NonNegativeInt = Field(alias="seedTimeSeconds")
    level: NonNegativeInt
    xp: NonNegativeInt
    next_level_xp: NonNegativeInt | None = Field(alias="nextLevelXp")
    prestige: NonNegativeInt
    bonus_points: NonNegativeInt = Field(alias="bonusPoints")
    points_per_hour: int | FiniteFloat = Field(alias="pointsPerHour", ge=0)
    freeleech_tokens: NonNegativeInt = Field(alias="freeleechTokens")
    invites_left: NonNegativeInt = Field(alias="invitesLeft")
    freeleech: bool
    freeleech_until: _Timestamp | None = Field(alias="freeleechUntil")
    global_freeleech: bool = Field(alias="globalFreeleech")
    global_freeleech_until: _Timestamp | None = Field(alias="globalFreeleechUntil")
    ratio_floor: RatioFloor = Field(alias="ratioFloor")
    warnings: NonNegativeInt
    hit_and_run: NonNegativeInt = Field(alias="hitAndRun")
    hit_and_run_max: NonNegativeInt = Field(alias="hitAndRunMax")
    hit_and_run_exempt: bool = Field(alias="hitAndRunExempt")


class V3xError(Exception):
    """Base class for API errors."""


class V3xAuthError(V3xError):
    """The API rejected the credentials."""


class V3xConnectionError(V3xError):
    """The API could not be reached."""


class V3xResponseError(V3xError):
    """The API returned an invalid or unexpected response."""


class V3xRateLimitError(V3xError):
    """The server has requested that requests be deferred."""

    def __init__(self, retry_after: float) -> None:
        """Store the remaining delay in seconds."""
        message = "V3X API rate limit reached"
        super().__init__(message)
        self.retry_after = retry_after


def _parse_retry_after(value: str | None) -> float | None:
    """Parse Retry-After, distinguishing invalid values from elapsed dates."""
    if value is None:
        return None
    try:
        seconds = float(value)
    except ValueError:
        try:
            deadline = parsedate_to_datetime(value)
            if deadline.tzinfo is None:
                deadline = deadline.replace(tzinfo=UTC)
            return max(5.0, (deadline - datetime.now(UTC)).total_seconds())
        except TypeError, ValueError, OverflowError:
            return None
    if not math.isfinite(seconds) or seconds < 0:
        return None
    return max(5.0, seconds)


def _retry_after_seconds(value: str | None) -> float:
    """Parse a Retry-After header, falling back to one minute."""
    seconds = _parse_retry_after(value)
    return 60.0 if seconds is None else seconds


def _rate_limit_delay(retry_after: str | None, reset: str | None) -> float:
    """
    Parse rate-limit headers, preferring Retry-After.

    Following the upstream D3X client, reset values above one billion are
    Unix timestamps; smaller values are delays in seconds.
    """
    seconds = _parse_retry_after(retry_after)
    if seconds is not None:
        return seconds
    if reset is None:
        return 60.0
    try:
        seconds = float(reset)
    except ValueError:
        return 60.0
    if not math.isfinite(seconds) or seconds < 0:
        return 60.0
    if seconds > _EPOCH_RESET_THRESHOLD:
        seconds -= datetime.now(UTC).timestamp()
    return max(5.0, seconds + 1.0)


def _parse_profile(data: object) -> Profile:
    """Validate the profile without exposing response values in errors."""
    try:
        return Profile.model_validate(data)
    except ValidationError as err:
        details = "; ".join(
            f"{'.'.join(str(part) for part in error['loc']) or 'profile'}: "
            f"{error['type']}"
            for error in err.errors(include_url=False, include_input=False)
        )
        message = f"Invalid profile: {details}"
        raise V3xResponseError(message) from None


class V3xClient:
    """Fetch account information using Home Assistant's shared session."""

    def __init__(
        self, session: aiohttp.ClientSession, base_url: str, api_key: str
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._url = f"{base_url.rstrip('/')}/api/me"
        self._headers = {"Authorization": f"Bearer {api_key}"}

    async def async_get_profile(self) -> Profile:
        """Fetch and validate the authenticated account's profile."""
        try:
            async with self._session.get(
                self._url,
                headers=self._headers,
                timeout=_REQUEST_TIMEOUT,
                allow_redirects=False,
            ) as response:
                if response.status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
                    message = "V3X API rejected credentials"
                    raise V3xAuthError(message)
                if response.status == HTTPStatus.TOO_MANY_REQUESTS:
                    delay = _rate_limit_delay(
                        response.headers.get("Retry-After"),
                        response.headers.get("X-RateLimit-Reset"),
                    )
                    raise V3xRateLimitError(delay)
                if response.status != HTTPStatus.OK:
                    message = f"Unexpected V3X API status: {response.status}"
                    raise V3xResponseError(message)
                try:
                    data: object = await response.json()
                except (aiohttp.ContentTypeError, ValueError) as err:
                    message = "Invalid profile JSON or content type"
                    raise V3xResponseError(message) from err
        except (aiohttp.ClientError, TimeoutError) as err:
            message = "Could not connect to V3X API"
            raise V3xConnectionError(message) from err
        return _parse_profile(data)
