"""Habix Insights: piattaforma generica di analisi, modulo Clima."""

from __future__ import annotations

import logging
import os

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import CARD_URL, DOMAIN, VERSION
from .manager import InsightsManager
from .websocket import async_register_websocket

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = ["sensor"]


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    async_register_websocket(hass)
    if "frontend" in hass.config.components and "http" in hass.config.components:
        try:
            from homeassistant.components.frontend import add_extra_js_url
            from homeassistant.components.http import StaticPathConfig

            frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
            await hass.http.async_register_static_paths(
                [StaticPathConfig("/habix_insights", frontend_dir, False)])
            add_extra_js_url(hass, f"{CARD_URL}?v={VERSION}")
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Registrazione card Habix Insights fallita")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    manager = InsightsManager(hass, entry)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = manager
    await manager.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    manager = (hass.data.get(DOMAIN) or {}).pop(entry.entry_id, None)
    if manager is not None:
        manager.async_stop()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
