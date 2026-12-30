"""Config flow Habix Insights: sorgenti sempre scelte dall'utente.

Nessuna sorgente viene assunta in silenzio: zone, caldaia, pompe,
meteo e sensori potenza/energia sono selezionati esplicitamente in
configurazione e modificabili in qualsiasi momento dalle opzioni.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_BOILER_SENSOR,
    CONF_CLIMATE_ZONES,
    CONF_ELECTRICITY_PRICE,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_GAS_PRICE,
    CONF_GAS_PRICE_ENTITY,
    CONF_HEAT_PUMPS,
    CONF_OUTDOOR_ENTITY,
    CONF_PUMP_ENERGY_SENSOR,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_POWER_W,
    CONF_SAMPLE_INTERVAL_MIN,
    DEFAULT_PUMP_POWER_W,
    DEFAULT_SAMPLE_INTERVAL_MIN,
    DOMAIN,
)
from .manager import entry_config

OPTIONAL_ENTITY_OPTIONS = (
    CONF_BOILER_SENSOR,
    CONF_OUTDOOR_ENTITY,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_ENERGY_SENSOR,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_GAS_PRICE_ENTITY,
)


def _number(minimum, maximum, step=1, unit=None):
    config = selector.NumberSelectorConfig(
        min=minimum, max=maximum, step=step,
        mode=selector.NumberSelectorMode.BOX)
    if unit is not None:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


def _schema(current: dict) -> vol.Schema:
    def opt_entity(key, domains):
        # EntitySelector rifiuta "" come entity_id: precompila solo se
        # un valore è davvero salvato, cancellare resta possibile.
        value = current.get(key)
        if value:
            return vol.Optional(key, description={"suggested_value": value})
        return vol.Optional(key)

    def entity_selector(domains, multiple=False):
        return selector.EntitySelector(selector.EntitySelectorConfig(
            domain=domains, multiple=multiple))

    return vol.Schema({
        vol.Required(
            CONF_CLIMATE_ZONES,
            default=list(current.get(CONF_CLIMATE_ZONES) or []),
        ): entity_selector("climate", multiple=True),
        opt_entity(CONF_BOILER_SENSOR, "binary_sensor"):
            entity_selector("binary_sensor"),
        vol.Required(
            CONF_HEAT_PUMPS,
            default=list(current.get(CONF_HEAT_PUMPS) or []),
        ): entity_selector("climate", multiple=True),
        opt_entity(CONF_OUTDOOR_ENTITY, ["weather", "sensor"]):
            entity_selector(["weather", "sensor"]),
        opt_entity(CONF_PUMP_POWER_SENSOR, "sensor"):
            entity_selector("sensor"),
        opt_entity(CONF_PUMP_ENERGY_SENSOR, "sensor"):
            entity_selector("sensor"),
        vol.Required(
            CONF_PUMP_POWER_W,
            default=current.get(CONF_PUMP_POWER_W, DEFAULT_PUMP_POWER_W),
        ): _number(0, 10000, 10, "W"),
        vol.Optional(
            CONF_ELECTRICITY_PRICE,
            default=current.get(CONF_ELECTRICITY_PRICE) or 0,
        ): _number(0, 5, 0.001, "€/kWh"),
        opt_entity(CONF_ELECTRICITY_PRICE_ENTITY, "sensor"):
            entity_selector("sensor"),
        opt_entity(CONF_GAS_PRICE_ENTITY, "sensor"):
            entity_selector("sensor"),
        vol.Optional(
            CONF_GAS_PRICE,
            default=current.get(CONF_GAS_PRICE) or 0,
        ): _number(0, 10, 0.001, "€/Smc"),
        vol.Required(
            CONF_SAMPLE_INTERVAL_MIN,
            default=current.get(CONF_SAMPLE_INTERVAL_MIN,
                                DEFAULT_SAMPLE_INTERVAL_MIN),
        ): _number(1, 30, 1, "min"),
    })


def _clean(user_input: dict) -> dict:
    data = dict(user_input)
    for key in OPTIONAL_ENTITY_OPTIONS:
        data[key] = str(user_input.get(key) or "").strip()
    data[CONF_CLIMATE_ZONES] = list(user_input.get(CONF_CLIMATE_ZONES) or [])
    data[CONF_HEAT_PUMPS] = list(user_input.get(CONF_HEAT_PUMPS) or [])
    return data


def _valid(data: dict) -> bool:
    return bool(data.get(CONF_CLIMATE_ZONES) or data.get(CONF_HEAT_PUMPS))


class HabixInsightsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Prima configurazione: modulo Clima con sorgenti esplicite."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            data = _clean(user_input)
            if not _valid(data):
                errors["base"] = "no_sources"
            else:
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Habix Insights", data=data)
        return self.async_show_form(
            step_id="user", data_schema=_schema({}), errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return HabixInsightsOptionsFlow(config_entry)


class HabixInsightsOptionsFlow(OptionsFlow):
    """Modifica sorgenti e parametri in qualsiasi momento."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            data = dict(self._entry.options)  # preserva chiavi nascoste
            data.update(_clean(user_input))
            if not _valid(data):
                errors["base"] = "no_sources"
            else:
                return self.async_create_entry(title="", data=data)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(entry_config(self._entry)),
            errors=errors)
