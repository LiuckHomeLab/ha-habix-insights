"""Modulo Clima di Habix Insights: legge entità HA esistenti.

Nessuna dipendenza da integrazioni sorgente: zone e pompe sono entity
climate qualsiasi, la richiesta caldaia un binary_sensor qualsiasi.
Richiesta reale zona: hvac_action=heating; se l'entità non espone
hvac_action, fallback documentato: modalità heat e ambiente sotto
target di almeno 0,2 °C. Pompa attiva: hvac_action=heating, fallback
modalità heat.
"""

from __future__ import annotations

from typing import Any
import re


def _num(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _display_name(hass, entity_id: str, friendly: str | None) -> str:
    """Nome leggibile: nome entità dal registry, senza prefisso gateway."""
    try:
        from homeassistant.helpers import entity_registry as er
        entry = er.async_get(hass).async_get(entity_id)
    except Exception:
        entry = None
    if entry is not None:
        for candidate in (entry.name, entry.original_name):
            if candidate:
                return _clean_name(str(candidate))
    return _clean_name(friendly or entity_id)


def _clean_name(name: str) -> str:
    cleaned = re.sub(
        r"^Gateway\s+(?:piano\s+terra|piano\s+primo|seminterrato)\s+",
        "", name.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"^Climatizzatore\s+", "", cleaned, flags=re.IGNORECASE)
    return cleaned[:1].upper() + cleaned[1:] if cleaned else name


def climate_from_state(entity_id: str, state: str, attrs: dict, *,
                       is_pump: bool, name: str) -> dict:
    """Snapshot zona/pompa da uno stato (live o storico del recorder)."""
    if state in ("unavailable", "unknown", ""):
        return {"id": entity_id, "name": name, "active": None,
                "current": None, "target": None}
    attrs = attrs or {}
    current = _num(attrs.get("current_temperature"))
    target = _num(attrs.get("temperature"))
    action = attrs.get("hvac_action")
    if action:
        active = action == "heating"
    elif state != "heat":
        active = False
    elif is_pump:
        active = True
    elif current is not None and target is not None:
        active = current < target - 0.2
    else:
        active = None
    return {"id": entity_id, "name": name, "active": active,
            "current": current, "target": target}


def _climate_snapshot(hass, entity_id: str, *, is_pump: bool) -> dict | None:
    state = hass.states.get(entity_id)
    if state is None:
        return {"id": entity_id, "name": entity_id, "active": None,
                "current": None, "target": None}
    attrs = state.attributes or {}
    return climate_from_state(
        entity_id, state.state, attrs, is_pump=is_pump,
        name=_display_name(hass, entity_id, attrs.get("friendly_name")))


def climate_snapshot(hass, config: dict) -> dict:
    """Snapshot normalizzato per il core aggregati."""
    boiler = None
    boiler_entity = config.get("boiler_sensor")
    if boiler_entity:
        state = hass.states.get(boiler_entity)
        if state is not None and state.state in ("on", "off"):
            boiler = state.state == "on"
    outdoor = None
    outdoor_entity = config.get("outdoor_entity")
    if outdoor_entity:
        state = hass.states.get(outdoor_entity)
        if state is not None:
            outdoor = _num((state.attributes or {}).get("temperature"))
            if outdoor is None:
                outdoor = _num(state.state)
    def _sensor_value(key):
        entity_id = config.get(key)
        if not entity_id:
            return None
        state = hass.states.get(entity_id)
        if state is None:
            return None
        value = _num(state.state)
        unit = str((state.attributes or {}).get("unit_of_measurement") or "")
        if value is not None and unit == "Wh":
            value /= 1000
        if value is not None and unit == "kW":
            value *= 1000
        return value

    return {
        "boiler_active": boiler,
        "outdoor": outdoor,
        "pump_power_w": _sensor_value("pump_power_sensor"),
        "pump_energy_total_kwh": _sensor_value("pump_energy_sensor"),
        "zones": [_climate_snapshot(hass, e, is_pump=False)
                  for e in config.get("climate_zones") or []],
        "pumps": [_climate_snapshot(hass, e, is_pump=True)
                  for e in config.get("heat_pumps") or []],
    }


def configured_entities(config: dict) -> list[str]:
    entities = list(config.get("climate_zones") or [])
    entities += list(config.get("heat_pumps") or [])
    for key in ("boiler_sensor", "outdoor_entity",
                "pump_power_sensor", "pump_energy_sensor"):
        if config.get(key):
            entities.append(config[key])
    return entities
