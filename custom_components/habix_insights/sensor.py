"""Sensori Habix Insights: riepilogo Clima + modulo Energia/Prezzi.

Sensori Energia migrati da Indici Energia: stessi nomi, stesse unità
e stessi attributi; entity_id suggeriti indici_energia_* per
compatibilità con plance/automazioni, unique_id distinti con
prefisso habix_insights_ per la convivenza temporanea con la vecchia
integrazione (entity_id finale può diventare _2 finché è installata).
"""

from __future__ import annotations

import datetime as dt

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from . import energy_compare as compare
from .const import (
    CONF_ANTICIPO_SCADENZA,
    CONF_SCADENZA_GAS,
    CONF_SCADENZA_LUCE,
    DEFAULT_ANTICIPO_SCADENZA,
    DOMAIN,
    VERSION,
)
from .energy_module import (
    energy_unique_id,
    pun_attributes,
    pun_orario_attributes,
    psv_attributes,
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    manager = hass.data[DOMAIN][entry.entry_id]
    entities = [
        BoilerHoursTodaySensor(entry, manager),
        MainProposalSensor(entry, manager),
    ]
    coordinator = manager.energy
    if coordinator is not None:
        entities += [
            PunSensor(coordinator),
            PsvSensor(coordinator),
            PunOrarioSensor(coordinator),
            CostoAvvioSensor(coordinator),
        ]
        # Scadenza non configurata = entità assente (niente valori
        # inventati); salvare le opzioni ricarica e le crea/rimuove.
        for kind, key in (("luce", CONF_SCADENZA_LUCE),
                          ("gas", CONF_SCADENZA_GAS)):
            if compare.parse_date(coordinator.config.get(key)) is not None:
                entities.append(ScadenzaSensor(coordinator, kind, key))
    async_add_entities(entities)


def _device_info(entry_id: str) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry_id)},
        name="Habix Insights",
        manufacturer="Habix",
        model="Analisi Clima ed Energia/Prezzi",
        sw_version=VERSION,
    )


class _BaseSensor(SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, manager) -> None:
        self._manager = manager
        self._attr_device_info = _device_info(entry.entry_id)
        self._unsub = None

    async def async_added_to_hass(self) -> None:
        self._unsub = self._manager.add_listener(self._refresh)

    async def async_will_remove_from_hass(self) -> None:
        if self._unsub:
            self._unsub()

    @callback
    def _refresh(self) -> None:
        self.async_write_ha_state()


class BoilerHoursTodaySensor(_BaseSensor):
    _attr_name = "Ore richiesta caldaia oggi"
    _attr_icon = "mdi:fire"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = "h"
    _attr_suggested_object_id = "habix_insights_ore_caldaia_oggi"

    def __init__(self, entry, manager) -> None:
        super().__init__(entry, manager)
        self._attr_unique_id = f"{entry.entry_id}_boiler_hours_today"

    @property
    def native_value(self):
        return self._manager.today_summary()["boiler_hours"]


class MainProposalSensor(_BaseSensor):
    _attr_name = "Proposta principale clima"
    _attr_icon = "mdi:lightbulb-outline"
    _attr_suggested_object_id = "habix_insights_proposta_clima"

    def __init__(self, entry, manager) -> None:
        super().__init__(entry, manager)
        self._attr_unique_id = f"{entry.entry_id}_main_proposal"

    @property
    def native_value(self):
        proposals = self._manager.report("7d")["proposals"]
        return proposals[0]["title"] if proposals else None

    @property
    def extra_state_attributes(self):
        proposals = self._manager.report("7d")["proposals"]
        return {"proposals": proposals}


# ------------------------------------------------------- modulo Energia

class _EnergyBase(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_suggested_display_precision = 3

    def __init__(self, coordinator, key: str, name: str,
                 object_id: str, icon: str) -> None:
        super().__init__(coordinator)
        # unique_id distinto da Indici Energia (prefisso
        # habix_insights_): convivenza senza conflitti nel registry.
        self._attr_unique_id = energy_unique_id(
            coordinator.entry.entry_id, key)
        self._attr_name = name
        # entity_id suggerito storico indici_energia_*: se la vecchia
        # integrazione è ancora installata HA assegna _2; dopo la
        # disinstallazione si rinomina nel registry (vedi README).
        self._attr_suggested_object_id = object_id
        self._attr_icon = icon
        self._attr_device_info = _device_info(coordinator.entry.entry_id)

    @property
    def _series(self) -> list[dict]:
        return (self.coordinator.data or {}).get(self._key, [])

    @property
    def available(self) -> bool:
        return bool(self._series)


class _HourlyTick:
    """Riscrive lo stato a ogni cambio ora (valore dipende dall'ora)."""

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()  # type: ignore[misc]
        self.async_on_remove(  # type: ignore[attr-defined]
            async_track_time_change(
                self.hass, self._hour_changed,  # type: ignore[attr-defined]
                minute=0, second=5,
            )
        )

    @callback
    def _hour_changed(self, _now) -> None:
        self.async_write_ha_state()  # type: ignore[attr-defined]


class PunSensor(_EnergyBase):
    _key = "pun"
    # Niente device_class monetary: EUR/kWh è un prezzo unitario.
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "EUR/kWh"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "pun_mensile", "PUN mensile",
                         "indici_energia_pun_mensile",
                         "mdi:transmission-tower")

    @property
    def native_value(self) -> float | None:
        return self._series[-1]["valore_kwh"] if self._series else None

    @property
    def extra_state_attributes(self) -> dict:
        return pun_attributes(self.coordinator.data, dt.date.today())


class PsvSensor(_EnergyBase):
    _key = "psv"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "EUR/Smc"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "psv_mensile", "PSV mensile",
                         "indici_energia_psv_mensile", "mdi:fire")

    @property
    def native_value(self) -> float | None:
        return self._series[-1]["valore_smc"] if self._series else None

    @property
    def extra_state_attributes(self) -> dict:
        return psv_attributes(self.coordinator.data)


class ScadenzaSensor(_EnergyBase):
    """Giorni alla scadenza della tariffa (negativo = scaduta)."""

    _key = "scadenze"
    _attr_native_unit_of_measurement = "giorni"
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator, kind: str, config_key: str) -> None:
        super().__init__(
            coordinator, f"scadenza_{kind}_giorni",
            f"Scadenza tariffa {kind}",
            f"indici_energia_scadenza_{kind}_giorni",
            "mdi:calendar-clock",
        )
        self._kind = kind
        self._config_key = config_key

    @property
    def _status(self) -> dict | None:
        anticipo = self.coordinator.config.get(CONF_ANTICIPO_SCADENZA)
        return compare.expiry_status(
            self.coordinator.config.get(self._config_key),
            dt.date.today(),
            DEFAULT_ANTICIPO_SCADENZA if anticipo is None else int(anticipo),
        )

    @property
    def available(self) -> bool:
        return self._status is not None

    @property
    def native_value(self) -> int | None:
        status = self._status
        return status["giorni_alla_scadenza"] if status else None

    @property
    def extra_state_attributes(self) -> dict:
        return dict(self._status or {})


class PunOrarioSensor(_HourlyTick, _EnergyBase):
    """PUN dell'ora corrente (€/kWh) dagli XML orari GME MGP.

    Domani compare in `serie_oraria` solo dopo la pubblicazione GME
    del pomeriggio; prima `domani_disponibile` è false e nessun
    valore viene stimato.
    """

    _key = "pun"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "EUR/kWh"
    _attr_suggested_display_precision = 4

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "pun_orario", "PUN orario",
                         "indici_energia_pun_orario", "mdi:clock-outline")

    @property
    def _attrs(self) -> dict:
        return pun_orario_attributes(self.coordinator.data, dt_util.now())

    @property
    def available(self) -> bool:
        return self._attrs["valore_kwh"] is not None

    @property
    def native_value(self) -> float | None:
        return self._attrs["valore_kwh"]

    @property
    def extra_state_attributes(self) -> dict:
        attrs = dict(self._attrs)
        attrs.pop("valore_kwh", None)
        return attrs


class CostoAvvioSensor(_HourlyTick, _EnergyBase):
    """Costo materia prima per avviare ora l'elettrodomestico (€).

    Potenza/durata/tariffa dalle opzioni; attributi con confronto
    ora vs ore successive e risparmio stimato. Senza configurazione
    o senza prezzi orari pubblicati resta unavailable con `motivo`.
    Con tariffa fissa il risparmio è 0 dichiarato.
    """

    _key = "pun"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "EUR"
    _attr_suggested_display_precision = 3

    def __init__(self, coordinator) -> None:
        super().__init__(
            coordinator, "costo_avvio", "Costo avvio elettrodomestico",
            "indici_energia_costo_avvio_elettrodomestico",
            "mdi:washing-machine",
        )

    @property
    def _result(self) -> dict:
        return self.coordinator.costo_avvio()

    @property
    def available(self) -> bool:
        return bool(self._result.get("disponibile"))

    @property
    def native_value(self) -> float | None:
        result = self._result
        return result.get("costo_ora_eur") if result.get(
            "disponibile") else None

    @property
    def extra_state_attributes(self) -> dict:
        return dict(self._result)
