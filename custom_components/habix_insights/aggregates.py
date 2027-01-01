"""Core generico Habix Insights: bucket orari/giornalieri e riepiloghi.

Nessuna dipendenza da Home Assistant o da integrazioni sorgente: i moduli
(Clima oggi, altri domani) forniscono snapshot normalizzati, il core li
accumula in bucket persistenti e li riassume per intervalli di date.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

ENTITY_FIELDS = (
    "active_minutes", "cycles", "temp_weighted", "temp_minutes",
    "target_weighted", "target_minutes", "below_minutes", "gap_weighted",
)


def _num(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if result == result else None  # scarta NaN


def empty_bucket() -> dict[str, Any]:
    return {
        "minutes_observed": 0.0,
        "boiler_minutes": 0.0,
        "boiler_cycles": 0,
        "stove_minutes": 0.0,
        "stove_cycles": 0,
        "overlap_minutes": 0.0,
        "pump_energy_kwh": 0.0,
        "pump_power_weighted": 0.0,
        "pump_power_minutes": 0.0,
        "outdoor_weighted": 0.0,
        "outdoor_minutes": 0.0,
        "outdoor_min": None,
        "outdoor_max": None,
        "zones": {},
        "pumps": {},
    }


def _entity_bucket(bucket: dict, group: str, entity_id: str) -> dict:
    entities = bucket.setdefault(group, {})
    item = entities.get(entity_id)
    if not isinstance(item, dict):
        item = {"name": entity_id, "temp_min": None, "temp_max": None}
        for field in ENTITY_FIELDS:
            item[field] = 0
        entities[entity_id] = item
    return item


def add_sample(
    bucket: dict,
    snapshot: dict,
    minutes: float,
    previous_active: dict[str, bool] | None = None,
) -> dict[str, bool]:
    """Accumula uno snapshot per `minutes` minuti; ritorna gli attivi.

    Snapshot: {"boiler_active": bool|None, "outdoor": float|None,
    "zones": [{id,name,active,current,target}], "pumps": [...]}.
    `active=None` significa ignoto: non accumula e non conta cicli.
    """
    previous_active = previous_active or {}
    active_now: dict[str, bool] = {}
    if minutes <= 0:
        # Campione base: registra solo chi è attivo, senza accumulare.
        if isinstance(snapshot.get("boiler_active"), bool):
            active_now["boiler"] = snapshot["boiler_active"]
        if snapshot.get("stove_state") in ("acceso", "spento"):
            active_now["stove"] = snapshot["stove_state"] == "acceso"
        for group in ("zones", "pumps"):
            for entity in snapshot.get(group) or []:
                if isinstance(entity, dict) and entity.get("id") and \
                        isinstance(entity.get("active"), bool):
                    active_now[f"{group}:{entity['id']}"] = entity["active"]
        return active_now
    bucket["minutes_observed"] = bucket.get("minutes_observed", 0.0) + minutes

    boiler = snapshot.get("boiler_active")
    if isinstance(boiler, bool):
        active_now["boiler"] = boiler
        if boiler:
            bucket["boiler_minutes"] = bucket.get("boiler_minutes", 0.0) + minutes
            if previous_active.get("boiler") is False:
                bucket["boiler_cycles"] = bucket.get("boiler_cycles", 0) + 1

    stove = snapshot.get("stove_state")
    if stove in ("acceso", "spento"):
        active_now["stove"] = stove == "acceso"
        if stove == "acceso":
            bucket["stove_minutes"] = bucket.get("stove_minutes", 0.0) + minutes
            if previous_active.get("stove") is False:
                bucket["stove_cycles"] = bucket.get("stove_cycles", 0) + 1
    outdoor = _num(snapshot.get("outdoor"))
    if outdoor is not None:
        bucket["outdoor_weighted"] = bucket.get("outdoor_weighted", 0.0) + outdoor * minutes
        bucket["outdoor_minutes"] = bucket.get("outdoor_minutes", 0.0) + minutes
        for key, fn in (("outdoor_min", min), ("outdoor_max", max)):
            current = bucket.get(key)
            bucket[key] = outdoor if current is None else fn(current, outdoor)

    pump_active = False
    for group in ("zones", "pumps"):
        for entity in snapshot.get(group) or []:
            if not isinstance(entity, dict) or not entity.get("id"):
                continue
            entity_id = str(entity["id"])
            item = _entity_bucket(bucket, group, entity_id)
            if entity.get("name"):
                item["name"] = str(entity["name"])
            active = entity.get("active")
            if isinstance(active, bool):
                key = f"{group}:{entity_id}"
                active_now[key] = active
                if active:
                    item["active_minutes"] += minutes
                    if previous_active.get(key) is False:
                        item["cycles"] += 1
                    if group == "pumps":
                        pump_active = True
            current = _num(entity.get("current"))
            target = _num(entity.get("target"))
            if current is not None:
                item["temp_weighted"] += current * minutes
                item["temp_minutes"] += minutes
                item["temp_min"] = current if item["temp_min"] is None else min(item["temp_min"], current)
                item["temp_max"] = current if item["temp_max"] is None else max(item["temp_max"], current)
            if target is not None:
                item["target_weighted"] += target * minutes
                item["target_minutes"] += minutes
            if current is not None and target is not None:
                gap = target - current
                item["gap_weighted"] += gap * minutes
                if gap > 0.2:
                    item["below_minutes"] += minutes

    energy_delta = _num(snapshot.get("pump_energy_delta_kwh"))
    if energy_delta is not None and energy_delta >= 0:
        bucket["pump_energy_kwh"] = bucket.get("pump_energy_kwh", 0.0) + energy_delta
    power = _num(snapshot.get("pump_power_w"))
    if power is not None and power >= 0:
        bucket["pump_power_weighted"] = bucket.get("pump_power_weighted", 0.0) + power * minutes
        bucket["pump_power_minutes"] = bucket.get("pump_power_minutes", 0.0) + minutes
    if boiler is True and pump_active:
        bucket["overlap_minutes"] = bucket.get("overlap_minutes", 0.0) + minutes
    return active_now


def _merge_entity(dst: dict, src: dict) -> None:
    if src.get("name"):
        dst["name"] = src["name"]
    for field in ENTITY_FIELDS:
        dst[field] = dst.get(field, 0) + (src.get(field) or 0)
    for key, fn in (("temp_min", min), ("temp_max", max)):
        value = src.get(key)
        if value is not None:
            dst[key] = value if dst.get(key) is None else fn(dst[key], value)


def merge_buckets(buckets: list[dict]) -> dict:
    total = empty_bucket()
    for bucket in buckets:
        if not isinstance(bucket, dict):
            continue
        for field in ("minutes_observed", "boiler_minutes", "stove_minutes", "overlap_minutes",
                      "outdoor_weighted", "outdoor_minutes", "pump_energy_kwh",
                      "pump_power_weighted", "pump_power_minutes"):
            total[field] += bucket.get(field) or 0
        total["boiler_cycles"] += bucket.get("boiler_cycles") or 0
        total["stove_cycles"] += bucket.get("stove_cycles") or 0
        for key, fn in (("outdoor_min", min), ("outdoor_max", max)):
            value = bucket.get(key)
            if value is not None:
                total[key] = value if total[key] is None else fn(total[key], value)
        for group in ("zones", "pumps"):
            for entity_id, item in (bucket.get(group) or {}).items():
                if isinstance(item, dict):
                    _merge_entity(_entity_bucket(total, group, entity_id), item)
    return total


def _entity_summary(entity_id: str, item: dict) -> dict:
    temp_minutes = item.get("temp_minutes") or 0
    target_minutes = item.get("target_minutes") or 0
    observed = max(temp_minutes, target_minutes)
    return {
        "id": entity_id,
        "name": item.get("name") or entity_id,
        "active_minutes": round(item.get("active_minutes") or 0, 1),
        "active_hours": round((item.get("active_minutes") or 0) / 60, 2),
        "cycles": int(item.get("cycles") or 0),
        "temp_avg": round(item["temp_weighted"] / temp_minutes, 2) if temp_minutes else None,
        "temp_min": item.get("temp_min"),
        "temp_max": item.get("temp_max"),
        "target_avg": round(item["target_weighted"] / target_minutes, 2) if target_minutes else None,
        "gap_avg": round(item["gap_weighted"] / observed, 2) if observed else None,
        "below_minutes": round(item.get("below_minutes") or 0, 1),
    }


def summarize(bucket: dict, *, pump_power_w: float = 0,
              electricity_price: float | None = None) -> dict:
    zones = [_entity_summary(k, v) for k, v in (bucket.get("zones") or {}).items()]
    pumps = [_entity_summary(k, v) for k, v in (bucket.get("pumps") or {}).items()]
    zones.sort(key=lambda z: z["active_minutes"], reverse=True)
    pumps.sort(key=lambda p: p["active_minutes"], reverse=True)
    zone_minutes = sum(z["active_minutes"] for z in zones)
    for zone in zones:
        zone["share_pct"] = round(100 * zone["active_minutes"] / zone_minutes, 1) if zone_minutes else 0
    pump_minutes = sum(p["active_minutes"] for p in pumps)
    pump_kwh = round(pump_minutes / 60 * pump_power_w / 1000, 2) if pump_power_w else None
    outdoor_minutes = bucket.get("outdoor_minutes") or 0
    return {
        "minutes_observed": round(bucket.get("minutes_observed") or 0, 1),
        "boiler_minutes": round(bucket.get("boiler_minutes") or 0, 1),
        "boiler_hours": round((bucket.get("boiler_minutes") or 0) / 60, 2),
        "boiler_cycles": int(bucket.get("boiler_cycles") or 0),
        "stove_minutes": round(bucket.get("stove_minutes") or 0, 1),
        "stove_hours": round((bucket.get("stove_minutes") or 0) / 60, 2),
        "stove_cycles": int(bucket.get("stove_cycles") or 0),
        "overlap_minutes": round(bucket.get("overlap_minutes") or 0, 1),
        "outdoor_avg": round(bucket["outdoor_weighted"] / outdoor_minutes, 2) if outdoor_minutes else None,
        "outdoor_min": bucket.get("outdoor_min"),
        "outdoor_max": bucket.get("outdoor_max"),
        "zones": zones,
        "pumps": pumps,
        "pump_minutes": round(pump_minutes, 1),
        "pump_kwh_estimated": pump_kwh,
        "pump_kwh_measured": round(bucket.get("pump_energy_kwh") or 0, 3),
        "pump_power_avg_w": round(bucket["pump_power_weighted"] / bucket["pump_power_minutes"])
        if bucket.get("pump_power_minutes") else None,
        "pump_cost_estimated": (
            round(pump_kwh * electricity_price, 2)
            if pump_kwh is not None and electricity_price else None
        ),
    }


def date_range(kind: str, today: date, start: str | None = None,
               end: str | None = None) -> tuple[date, date]:
    """Intervallo inclusivo per today/7d/30d/custom; custom sanificato."""
    if kind == "7d":
        return today - timedelta(days=6), today
    if kind == "30d":
        return today - timedelta(days=29), today
    if kind == "custom":
        try:
            first = date.fromisoformat(str(start))
            last = date.fromisoformat(str(end))
        except ValueError:
            return today, today
        if last < first:
            first, last = last, first
        if (last - first).days > 399:
            first = last - timedelta(days=399)
        return first, last
    return today, today


def prune(store: dict, today: date, hourly_days: int, daily_days: int) -> None:
    hourly = store.get("hourly") or {}
    cutoff = (today - timedelta(days=hourly_days - 1)).isoformat()
    for key in [k for k in hourly if k[:10] < cutoff]:
        del hourly[key]
    daily = store.get("daily") or {}
    cutoff = (today - timedelta(days=daily_days - 1)).isoformat()
    for key in [k for k in daily if k < cutoff]:
        del daily[key]


def daily_series(daily: dict, first: date, last: date, **kwargs) -> list[dict]:
    series = []
    day = first
    while day <= last:
        bucket = daily.get(day.isoformat())
        item = summarize(bucket or empty_bucket(), **kwargs)
        item["date"] = day.isoformat()
        item["has_data"] = bool(bucket and bucket.get("minutes_observed"))
        series.append(item)
        day += timedelta(days=1)
    return series


def hourly_series(hourly: dict, day: date) -> list[dict]:
    series = []
    for hour in range(24):
        bucket = hourly.get(f"{day.isoformat()}T{hour:02d}") or empty_bucket()
        zones = {
            k: {"name": v.get("name") or k,
                "active_minutes": round(v.get("active_minutes") or 0, 1),
                "temp_avg": round(v["temp_weighted"] / v["temp_minutes"], 2)
                if v.get("temp_minutes") else None,
                "target_avg": round(v["target_weighted"] / v["target_minutes"], 2)
                if v.get("target_minutes") else None}
            for k, v in (bucket.get("zones") or {}).items()
        }
        series.append({
            "hour": hour,
            "label": f"{hour:02d}:00",
            "boiler_minutes": round(bucket.get("boiler_minutes") or 0, 1),
            "stove_minutes": round(bucket.get("stove_minutes") or 0, 1),
            "pump_minutes": round(sum(
                v.get("active_minutes") or 0
                for v in (bucket.get("pumps") or {}).values()), 1),
            "overlap_minutes": round(bucket.get("overlap_minutes") or 0, 1),
            "zones": zones,
        })
    return series


def parse_timestamp(value: Any) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
