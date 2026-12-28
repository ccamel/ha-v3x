#!/usr/bin/env python3
"""Seed a local Home Assistant instance without changing existing settings."""

import asyncio
from pathlib import Path

from homeassistant.components.http.config import (
    async_get_and_load_store,
    default_server_port,
)
from homeassistant.core import HomeAssistant
from homeassistant.runner import create_event_loop

CONFIG = Path.cwd() / "config"


async def configure_http() -> None:
    """Keep the development server on loopback, including during onboarding."""
    hass = HomeAssistant(str(CONFIG))
    try:
        store = await async_get_and_load_store(hass)
        # HTTP settings in YAML are a one-time migration. Without promotion
        # Home Assistant would revert to listening on all interfaces after 5 min.
        if not store.yaml_migration_done:
            await store.async_migrate_yaml(
                {
                    "server_host": ["127.0.0.1", "::1"],
                    "server_port": default_server_port(),
                }
            )
            await store.async_promote_pending()
    finally:
        await hass.async_stop(force=True)


if __name__ == "__main__":
    CONFIG.mkdir(mode=0o700, exist_ok=True)
    asyncio.run(configure_http(), loop_factory=create_event_loop)
    with (CONFIG / "configuration.yaml").open("x", encoding="utf-8") as config:
        config.write("history:\n\nlogger:\n  default: !env_var HA_LOG_LEVEL info\n")
