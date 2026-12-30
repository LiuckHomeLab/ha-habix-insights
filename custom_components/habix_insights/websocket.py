"""Websocket Habix Insights per card e pagina Suite.

Dati non sensibili e nessuna credenziale: le card devono funzionare
anche per utenti non-admin della casa, quindi niente require_admin.
Ogni handler async è avvolto in websocket_api.async_response,
altrimenti HA non lo esegue.
"""

from __future__ import annotations

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant

from .const import DOMAIN


def _manager(hass: HomeAssistant):
    managers = hass.data.get(DOMAIN) or {}
    for value in managers.values():
        if hasattr(value, "report"):
            return value
    return None


@websocket_api.websocket_command({
    vol.Required("type"): "habix_insights/climate_report",
    vol.Optional("range", default="today"): vol.In(
        ["today", "7d", "30d", "custom"]),
    vol.Optional("start"): str,
    vol.Optional("end"): str,
})
@websocket_api.async_response
async def _climate_report(hass, connection, msg) -> None:
    manager = _manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_configured",
                              "Habix Insights non configurata")
        return
    connection.send_result(msg["id"], manager.report(
        msg.get("range") or "today", msg.get("start"), msg.get("end")))


@websocket_api.websocket_command({
    vol.Required("type"): "habix_insights/energy_report",
})
@websocket_api.async_response
async def _energy_report(hass, connection, msg) -> None:
    """Report modulo Energia/Prezzi: stesse strutture degli attributi
    dei sensori indici_energia_* (confronto, proposte, scadenze,
    PUN orario, costo avvio), utile a card e pagina Suite anche in
    convivenza, quando gli entity_id Insights possono avere _2."""
    manager = _manager(hass)
    if manager is None:
        connection.send_error(msg["id"], "not_configured",
                              "Habix Insights non configurata")
        return
    connection.send_result(msg["id"], manager.energy_report())


def async_register_websocket(hass: HomeAssistant) -> None:
    if hass.data.get(f"{DOMAIN}_websocket_registered"):
        return
    hass.data[f"{DOMAIN}_websocket_registered"] = True
    websocket_api.async_register_command(hass, _climate_report)
    websocket_api.async_register_command(hass, _energy_report)
