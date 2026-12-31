"""Habix Insights: piattaforma generica di analisi.

Moduli attivi: Clima (entità HA esistenti) ed Energia/Prezzi
(migrato da Indici Energia 0.6.6: PUN/PSV, confronto
fisso/indicizzato, proposte ARERA, scadenze, costo avvio).
"""

from __future__ import annotations

import logging
import os

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import config_validation as cv

from .const import (
    CARD_URLS,
    DOMAIN,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL,
    PANEL_URL_PATH,
    TARIFFA_FISSA,
    TARIFFA_INDICIZZATA,
    VERSION,
)
from .energy_coordinator import EnergyCoordinator
from .manager import InsightsManager
from .websocket import async_register_websocket

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR]

# Servizio costo avvio del modulo Energia (parità con
# indici_energia.costo_avvio, dominio distinto per la convivenza).
SERVICE_COSTO_AVVIO = "costo_avvio"
SERVICE_RECUPERA_STORICO = "recupera_storico"
SERVICE_COSTO_AVVIO_SCHEMA = vol.Schema({
    vol.Optional("potenza_w"): vol.All(vol.Coerce(float), vol.Range(min=1)),
    vol.Optional("durata_minuti"): vol.All(
        vol.Coerce(float), vol.Range(min=1, max=1440)
    ),
    vol.Optional("ore_confronto"): vol.All(
        vol.Coerce(int), vol.Range(min=1, max=48)
    ),
    vol.Optional("tipo_tariffa"): vol.In(
        [TARIFFA_FISSA, TARIFFA_INDICIZZATA]
    ),
    vol.Optional("prezzo_luce"): vol.All(
        vol.Coerce(float), vol.Range(min=0)
    ),
    vol.Optional("spread_luce"): vol.All(
        vol.Coerce(float), vol.Range(min=0)
    ),
})


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    async_register_websocket(hass)
    if "frontend" in hass.config.components and "http" in hass.config.components:
        try:
            from homeassistant.components.http import StaticPathConfig

            frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
            await hass.http.async_register_static_paths(
                [StaticPathConfig("/habix_insights", frontend_dir, False)])
            # Niente registrazione globale JS: le card le carica il pannello.
            # Caricarle globalmente a ogni sessione frontend, in
            # convivenza con Indici Energia, ha reso nera l'intera
            # interfaccia (30/12/2026).
            from homeassistant.components.frontend import (
                async_register_built_in_panel,
                async_remove_panel,
            )
            try:
                async_remove_panel(hass, PANEL_URL_PATH)
            except (KeyError, ValueError):
                pass
            async_register_built_in_panel(
                hass, component_name="custom", sidebar_title=PANEL_TITLE,
                sidebar_icon=PANEL_ICON, frontend_url_path=PANEL_URL_PATH,
                config={"_panel_custom": {
                    "name": PANEL_ELEMENT,
                    "module_url": f"{PANEL_URL}?v={VERSION}",
                    "embed_iframe": False, "trust_external": False}},
                require_admin=False)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Registrazione card Habix Insights fallita")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    manager = InsightsManager(hass, entry)
    # Modulo Energia/Prezzi: coordinator proprio, cache propria.
    # Il primo scarico PUN/PSV (storico, qualche MB) parte in
    # background: non deve bloccare setup e modulo Clima, e un guasto
    # delle fonti lascia i sensori Energia unavailable con motivo,
    # senza far fallire l'intera entry.
    manager.energy = EnergyCoordinator(hass, entry)
    manager.energy.daily_consumption_provider = \
        manager.daily_consumption_summary
    manager.energy.daily_gas_consumption_provider = \
        manager.daily_gas_consumption_summary
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = manager
    await manager.async_start()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    if not hass.services.has_service(DOMAIN, SERVICE_COSTO_AVVIO):
        async def _costo_avvio(call: ServiceCall) -> dict:
            managers = list(hass.data.get(DOMAIN, {}).values())
            for item in managers:
                if getattr(item, "energy", None) is not None:
                    return item.energy.costo_avvio(**dict(call.data))
            return {"disponibile": False,
                    "motivo": "integrazione_non_configurata"}

        hass.services.async_register(
            DOMAIN, SERVICE_COSTO_AVVIO, _costo_avvio,
            schema=SERVICE_COSTO_AVVIO_SCHEMA,
            supports_response=SupportsResponse.ONLY,
        )
    if not hass.services.has_service(DOMAIN, SERVICE_RECUPERA_STORICO):
        async def _recupera_storico(call: ServiceCall) -> dict:
            managers = list(hass.data.get(DOMAIN, {}).values())
            if not managers:
                return {"recuperato": False,
                        "motivo": "integrazione_non_configurata"}
            return await managers[0].async_backfill()

        hass.services.async_register(
            DOMAIN, SERVICE_RECUPERA_STORICO, _recupera_storico,
            schema=vol.Schema({}),
            supports_response=SupportsResponse.OPTIONAL,
        )
    entry.async_create_background_task(
        hass, _async_energy_first_refresh(manager.energy),
        "habix_insights_energia_primo_aggiornamento",
    )
    return True


async def _async_energy_first_refresh(coordinator: EnergyCoordinator) -> None:
    """Primo refresh Energia + proposte ARERA differite, in background."""
    await coordinator.async_refresh()
    if not coordinator.last_update_success:
        _LOGGER.warning(
            "Primo aggiornamento Energia/Prezzi fallito: i sensori "
            "restano unavailable e il coordinator riproverà da solo")
        return
    # Le proposte ARERA (cataloghi grandi) sono differite al secondo
    # giro per non tenere occupato il primo scarico PUN/PSV.
    await coordinator.async_request_refresh()


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    manager = (hass.data.get(DOMAIN) or {}).pop(entry.entry_id, None)
    if manager is not None:
        manager.async_stop()
    unloaded = await hass.config_entries.async_unload_platforms(
        entry, PLATFORMS)
    if unloaded and not hass.data.get(DOMAIN):
        hass.services.async_remove(DOMAIN, SERVICE_COSTO_AVVIO)
    return unloaded
