"""Config flow Habix Insights: moduli Clima ed Energia/Prezzi.

Nessuna sorgente viene assunta in silenzio: sorgenti Clima e
parametri Energia sono selezionati esplicitamente e modificabili in
qualsiasi momento dalle opzioni (o dalla pagina Suite, che scrive le
stesse chiavi). Le chiavi Energia riusano verbatim i nomi di Indici
Energia: una configurazione importata da lì (o scritta dalla Suite)
viene letta e precompilata senza rinomine. Nei salvataggi le chiavi
nascoste Clima+Energia (billy_entity inclusa) e quelle sconosciute
vengono preservate.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_ANTICIPO_SCADENZA,
    CONF_BOILER_SENSOR,
    CONF_CAP,
    CONF_CLIMATE_ZONES,
    CONF_COMUNE,
    CONF_CONSUMO_ANNUO_GAS,
    CONF_CONSUMO_ANNUO_LUCE,
    CONF_CONSUMO_GAS,
    CONF_CONSUMO_GAS_ENTITY,
    CONF_CONSUMO_LUCE,
    CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
    CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY,
    CONF_CONSUMO_LUCE_ENTITY,
    CONF_DURATA_AVVIO,
    CONF_ELECTRICITY_PRICE,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_GAS_PRICE,
    CONF_GAS_PRICE_ENTITY,
    CONF_HEAT_PUMPS,
    CONF_MONTHS,
    CONF_NOTIFY,
    CONF_ORE_CONFRONTO_AVVIO,
    CONF_OUTDOOR_ENTITY,
    CONF_PENALE_GAS,
    CONF_PENALE_LUCE,
    CONF_POTENZA_AVVIO,
    CONF_PREZZO_GAS,
    CONF_PREZZO_LUCE,
    CONF_PROPOSTE_ATTIVE,
    CONF_PUMP_ENERGY_SENSOR,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_POWER_W,
    CONF_QUOTA_GAS,
    CONF_QUOTA_IND_GAS,
    CONF_QUOTA_IND_LUCE,
    CONF_QUOTA_LUCE,
    CONF_SAMPLE_INTERVAL_MIN,
    CONF_STOVE_RISE,
    CONF_STOVE_ZONE,
    CONF_SCADENZA_ALT_GAS,
    CONF_SCADENZA_ALT_LUCE,
    CONF_SCADENZA_GAS,
    CONF_SCADENZA_LUCE,
    CONF_SOGLIA_PROPOSTE,
    CONF_SPREAD_GAS,
    CONF_SPREAD_LUCE,
    CONF_TIPO_PROPOSTE,
    CONF_TIPO_TARIFFA_GAS,
    CONF_TIPO_TARIFFA_LUCE,
    DEFAULT_ANTICIPO_SCADENZA,
    DEFAULT_MONTHS,
    DEFAULT_ORE_CONFRONTO_AVVIO,
    DEFAULT_PROPOSTE_ATTIVE,
    DEFAULT_PUMP_POWER_W,
    DEFAULT_SAMPLE_INTERVAL_MIN,
    DEFAULT_STOVE_RISE_C,
    DEFAULT_SOGLIA_PROPOSTE,
    DEFAULT_TIPO_PROPOSTE,
    DOMAIN,
    MONTH_CHOICES,
    PROPOSTE_FISSE,
    PROPOSTE_INDICIZZATE,
    PROPOSTE_TUTTE,
    TARIFFA_FISSA,
    TARIFFA_INDICIZZATA,
)
from .energy_compare import merge_config
from .energy_module import (
    clean_energy_input,
    energy_configured,
    merge_preserving_hidden,
    normalize_energy_config,
)
from .manager import entry_config

OPTIONAL_ENTITY_OPTIONS = (
    CONF_STOVE_ZONE,
    CONF_BOILER_SENSOR,
    CONF_OUTDOOR_ENTITY,
    CONF_PUMP_POWER_SENSOR,
    CONF_PUMP_ENERGY_SENSOR,
    CONF_ELECTRICITY_PRICE_ENTITY,
    CONF_GAS_PRICE_ENTITY,
)

CLIMATE_KEYS = (
    CONF_CLIMATE_ZONES, CONF_BOILER_SENSOR, CONF_HEAT_PUMPS,
    CONF_OUTDOOR_ENTITY, CONF_PUMP_POWER_SENSOR, CONF_PUMP_ENERGY_SENSOR,
    CONF_PUMP_POWER_W, CONF_ELECTRICITY_PRICE,
    CONF_ELECTRICITY_PRICE_ENTITY, CONF_GAS_PRICE,
    CONF_GAS_PRICE_ENTITY, CONF_SAMPLE_INTERVAL_MIN,
    CONF_STOVE_ZONE, CONF_STOVE_RISE,
)


def _number(minimum, maximum, step=1, unit=None):
    # step "any" o >= 0.001: prezzi/spread hanno 4+ decimali.
    config = selector.NumberSelectorConfig(
        min=minimum, max=maximum, step=step,
        mode=selector.NumberSelectorMode.BOX)
    if unit is not None:
        config["unit_of_measurement"] = unit
    return selector.NumberSelector(config)


def _num_any(unit, maximum):
    return _number(0, maximum, "any", unit)


def _entity_selector(domains, multiple=False):
    return selector.EntitySelector(selector.EntitySelectorConfig(
        domain=domains, multiple=multiple))


def _tipo_selector(index_name):
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                selector.SelectOptionDict(value=TARIFFA_FISSA, label="Fissa"),
                selector.SelectOptionDict(
                    value=TARIFFA_INDICIZZATA,
                    label=f"Indicizzata ({index_name} + spread)",
                ),
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )


def _schema(current: dict) -> vol.Schema:
    # Valori Energia importati (Indici/Suite) normalizzati per il form:
    # numeri-stringa, CAP numerico e date oggetto diventano valori
    # validi per i selettori; le chiavi restano verbatim.
    current = normalize_energy_config(current)

    def opt(key):
        # Opzionale senza default vuoto: EntitySelector rifiuta "" come
        # entity_id e i selettori numerici/data non vogliono vuoti.
        # Precompila solo se un valore è davvero salvato; cancellare
        # resta possibile e al salvataggio diventa None esplicito.
        value = current.get(key)
        if value is not None and value != "":
            return vol.Optional(key, description={"suggested_value": value})
        return vol.Optional(key)

    def _float_or(key, fallback):
        try:
            return float(current.get(key))
        except (TypeError, ValueError):
            return fallback

    fields: dict = {
        # --- Modulo Clima (chiavi invariate) ---
        vol.Required(
            CONF_CLIMATE_ZONES,
            default=list(current.get(CONF_CLIMATE_ZONES) or []),
        ): _entity_selector("climate", multiple=True),
        opt(CONF_BOILER_SENSOR): _entity_selector("binary_sensor"),
        vol.Required(
            CONF_HEAT_PUMPS,
            default=list(current.get(CONF_HEAT_PUMPS) or []),
        ): _entity_selector("climate", multiple=True),
        opt(CONF_OUTDOOR_ENTITY): _entity_selector(["weather", "sensor"]),
        opt(CONF_PUMP_POWER_SENSOR): _entity_selector("sensor"),
        opt(CONF_PUMP_ENERGY_SENSOR): _entity_selector("sensor"),
        vol.Required(
            CONF_PUMP_POWER_W,
            default=_float_or(CONF_PUMP_POWER_W, DEFAULT_PUMP_POWER_W),
        ): _number(0, 10000, 10, "W"),
        vol.Optional(
            CONF_ELECTRICITY_PRICE,
            default=_float_or(CONF_ELECTRICITY_PRICE, 0),
        ): _number(0, 5, 0.001, "€/kWh"),
        opt(CONF_ELECTRICITY_PRICE_ENTITY): _entity_selector("sensor"),
        vol.Optional(
            CONF_GAS_PRICE,
            default=_float_or(CONF_GAS_PRICE, 0),
        ): _number(0, 10, 0.001, "€/Smc"),
        opt(CONF_GAS_PRICE_ENTITY): _entity_selector("sensor"),
        opt(CONF_STOVE_ZONE): _entity_selector("climate"),
        vol.Required(
            CONF_STOVE_RISE,
            default=_float_or(CONF_STOVE_RISE, DEFAULT_STOVE_RISE_C),
        ): _number(0.2, 2, 0.1, "°C/30 min"),
        vol.Required(
            CONF_SAMPLE_INTERVAL_MIN,
            default=_float_or(CONF_SAMPLE_INTERVAL_MIN,
                              DEFAULT_SAMPLE_INTERVAL_MIN),
        ): _number(1, 30, 1, "min"),
        # --- Modulo Energia/Prezzi (chiavi verbatim Indici Energia) ---
        vol.Required(
            CONF_MONTHS,
            default=str(current.get(CONF_MONTHS) or DEFAULT_MONTHS),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value=str(m), label=f"{m} mesi")
                    for m in MONTH_CHOICES
                ],
                mode=selector.SelectSelectorMode.LIST,
            )
        ),
    }
    # Tutti opzionali e senza default inventati: svuotare cancella.
    for key, sel in [
        (CONF_PREZZO_LUCE, _num_any("€/kWh", 2)),
        (CONF_QUOTA_LUCE, _num_any("€/mese", 100)),
        (CONF_QUOTA_IND_LUCE, _num_any("€/mese", 100)),
        (CONF_SCADENZA_LUCE, selector.DateSelector()),
        (CONF_CONSUMO_LUCE_ENTITY, _entity_selector("sensor")),
        (CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
    CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY,
         _entity_selector("sensor")),
        (CONF_CONSUMO_LUCE, _num_any("kWh/mese", 10000)),
        (CONF_SPREAD_LUCE, _num_any("€/kWh", 1)),
        (CONF_TIPO_TARIFFA_LUCE, _tipo_selector("PUN")),
        (CONF_SCADENZA_ALT_LUCE, selector.DateSelector()),
        (CONF_CONSUMO_ANNUO_LUCE, _num_any("kWh/anno", 100000)),
        (CONF_PENALE_LUCE, _num_any("€", 10000)),
        (CONF_POTENZA_AVVIO, _num_any("W", 20000)),
        (CONF_DURATA_AVVIO, _num_any("minuti", 1440)),
        (CONF_PREZZO_GAS, _num_any("€/Smc", 5)),
        (CONF_QUOTA_GAS, _num_any("€/mese", 100)),
        (CONF_QUOTA_IND_GAS, _num_any("€/mese", 100)),
        (CONF_SCADENZA_GAS, selector.DateSelector()),
        (CONF_CONSUMO_GAS_ENTITY, _entity_selector("sensor")),
        (CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
         _entity_selector("sensor")),
        (CONF_CONSUMO_GAS, _num_any("Smc/mese", 5000)),
        (CONF_SPREAD_GAS, _num_any("€/Smc", 1)),
        (CONF_TIPO_TARIFFA_GAS, _tipo_selector("PSV")),
        (CONF_SCADENZA_ALT_GAS, selector.DateSelector()),
        (CONF_CONSUMO_ANNUO_GAS, _num_any("Smc/anno", 50000)),
        (CONF_PENALE_GAS, _num_any("€", 10000)),
        (CONF_COMUNE, selector.TextSelector()),
        (CONF_CAP, selector.TextSelector()),
        (CONF_NOTIFY, selector.TextSelector()),
    ]:
        fields[opt(key)] = sel
    fields[vol.Required(
        CONF_ORE_CONFRONTO_AVVIO,
        default=current.get(CONF_ORE_CONFRONTO_AVVIO,
                            DEFAULT_ORE_CONFRONTO_AVVIO),
    )] = _number(1, 48, 1, "ore")
    fields[vol.Required(
        CONF_PROPOSTE_ATTIVE,
        default=current.get(CONF_PROPOSTE_ATTIVE, DEFAULT_PROPOSTE_ATTIVE),
    )] = selector.BooleanSelector()
    fields[vol.Required(
        CONF_TIPO_PROPOSTE,
        default=current.get(CONF_TIPO_PROPOSTE) or DEFAULT_TIPO_PROPOSTE,
    )] = selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                selector.SelectOptionDict(value=PROPOSTE_TUTTE, label="Tutte"),
                selector.SelectOptionDict(
                    value=PROPOSTE_FISSE, label="Solo fisse"),
                selector.SelectOptionDict(
                    value=PROPOSTE_INDICIZZATE, label="Solo indicizzate"),
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )
    )
    fields[vol.Required(
        CONF_SOGLIA_PROPOSTE,
        default=current.get(CONF_SOGLIA_PROPOSTE, DEFAULT_SOGLIA_PROPOSTE),
    )] = _num_any("€/anno", 10000)
    fields[vol.Required(
        CONF_ANTICIPO_SCADENZA,
        default=current.get(CONF_ANTICIPO_SCADENZA,
                            DEFAULT_ANTICIPO_SCADENZA),
    )] = _number(1, 365, 1, "giorni")
    return vol.Schema(fields)


def _clean(user_input: dict) -> dict:
    """Valori Clima+Energia del form, pronti da fondere nelle opzioni."""
    user_input = user_input or {}
    data = {key: user_input.get(key) for key in CLIMATE_KEYS}
    for key in OPTIONAL_ENTITY_OPTIONS:
        data[key] = str(user_input.get(key) or "").strip()
    data[CONF_CLIMATE_ZONES] = list(user_input.get(CONF_CLIMATE_ZONES) or [])
    data[CONF_HEAT_PUMPS] = list(user_input.get(CONF_HEAT_PUMPS) or [])
    data.update(clean_energy_input(user_input))
    return data


def _valid(data: dict) -> bool:
    """Almeno un modulo configurato: sorgenti Clima o parametri Energia."""
    return bool(
        data.get(CONF_CLIMATE_ZONES)
        or data.get(CONF_HEAT_PUMPS)
        or energy_configured(data)
    )


class HabixInsightsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Prima configurazione: moduli Clima ed Energia/Prezzi."""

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
    """Modifica sorgenti Clima e parametri Energia in qualsiasi momento.

    Se le opzioni contengono già chiavi Energia (import da Indici
    Energia o scrittura della pagina Suite) vengono usate e
    precompilate così come sono; il salvataggio preserva le chiavi
    nascoste Clima+Energia e quelle sconosciute.
    """

    def __init__(self, config_entry: ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            data = merge_preserving_hidden(
                dict(self._entry.options), _clean(user_input))
            if not _valid(merge_config(dict(self._entry.data), data)):
                errors["base"] = "no_sources"
            else:
                return self.async_create_entry(title="", data=data)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(entry_config(self._entry)),
            errors=errors)
