"""Validate V3X connection settings before using credentials."""

from urllib.parse import urlsplit

from homeassistant.util.network import is_host_valid, normalize_url


def normalize_base_url(value: str) -> str | None:
    """Validate the original URL before normalizing it for destination checks."""
    # Parsers can discard control characters and empty query/fragment delimiters.
    if not value.isprintable() or any(char in value for char in " ?#\\"):
        return None
    try:
        parts = urlsplit(value)
        if (
            parts.scheme != "https"
            or parts.username is not None
            or not parts.hostname
            or not is_host_valid(parts.hostname)
            or parts.netloc.endswith(":")
            or parts.port == 0
        ):
            return None
        return normalize_url(value)
    except ValueError:
        # Malformed IP literals and out-of-range ports raise during parsing.
        return None


def valid_api_key(value: str) -> bool:
    """Reject blank keys and control characters in the authorization header."""
    return bool(value.strip()) and value.isprintable()
