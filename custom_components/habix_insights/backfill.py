"""Recupero storico Clima dal recorder di Home Assistant.

Logica pura e testabile offline: riceve gli stati storici già letti
dal recorder (oggetti State HA o dict equivalenti) e ricostruisce i
bucket orari/giornalieri esistenti campionando a intervalli regolari.
Nessun dato inventato: entità senza stato noto, unavailable/unknown o
con ultimo stato troppo vecchio (gap) risultano ignote e non
accumulano minuti attivi né temperature.
"""

from __future__ import annotations

from bisect import bisect_right
from datetime import datetime, timedelta
from typing import Any

from .aggregates import add_sample, empty_bucket, merge_buckets
from .climate_module import climate_from_state

# Oltre questa età l'ultimo stato noto non viene più attribuito al
# presente del campione: potrebbe essere un buco del recorder (HA
# spento) e non uno stato davvero invariato.
MAX_STATE_AGE = timedelta(hours=12)
DEFAULT_STEP = timedelta(minutes=5)
MAX_BACKFILL_DAYS = 30


def _state_parts(state: Any) -> tuple[str, str, dict, datetime | None]:
    """Normalizza uno State HA o un dict di test."""
    if isinstance(state, dict):
        return (
            str(state.get("entity_id") or ""),
            str(state.get("state") or ""),
            dict(state.get("attributes") or {}),
            state.get("last_changed") or state.get("last_updated"),
        )
    return (
        str(getattr(state, "entity_id", "") or ""),
        str(getattr(state, "state", "") or ""),
        dict(getattr(state, "attributes", None) or {}),
        getattr(state, "last_changed", None)
        or getattr(state, "last_updated", None),
    )


class HistoryIndex:
    """Ultimo stato noto di ogni entità a un istante dato."""

    def __init__(self, history: dict[str, list] | None) -> None:
        self._times: dict[str, list[datetime]] = {}
        self._states: dict[str, list[tuple[str, dict]]] = {}
        self.first_at: datetime | None = None
        self.last_at: datetime | None = None
        for entity_id, states in (history or {}).items():
            rows = []
            for state in states or []:
                eid, value, attrs, when = _state_parts(state)
                if when is None:
                    continue
                rows.append((when, value, attrs))
            rows.sort(key=lambda row: row[0])
            if not rows:
                continue
            self._times[entity_id] = [row[0] for row in rows]
            self._states[entity_id] = [(row[1], row[2]) for row in rows]
            first, last = rows[0][0], rows[-1][0]
            self.first_at = first if self.first_at is None else min(
                self.first_at, first)
            self.last_at = last if self.last_at is None else max(
                self.last_at, last)

    @property
    def entities(self) -> list[str]:
        return sorted(self._times)

    def at(self, entity_id: str, when: datetime,
           max_age: timedelta = MAX_STATE_AGE) -> tuple[str, dict] | None:
        times = self._times.get(entity_id)
        if not times:
            return None
        index = bisect_right(times, when) - 1
        if index < 0:
            return None
        if when - times[index] > max_age:
            return None  # gap: non attribuire uno stato troppo vecchio
        return self._states[entity_id][index]


def historical_snapshot(index: HistoryIndex, config: dict,
                        names: dict[str, str], when: datetime) -> dict:
    """Snapshot aggregati da stati storici a `when` (nomi leggibili)."""
    def climate(entity_id: str, is_pump: bool) -> dict:
        found = index.at(entity_id, when)
        name = names.get(entity_id) or entity_id
        if found is None:
            return {"id": entity_id, "name": name, "active": None,
                    "current": None, "target": None}
        value, attrs = found
        return climate_from_state(entity_id, value, attrs,
                                  is_pump=is_pump, name=name)

    boiler = None
    boiler_entity = config.get("boiler_sensor")
    if boiler_entity:
        found = index.at(boiler_entity, when)
        if found is not None and found[0] in ("on", "off"):
            boiler = found[0] == "on"

    outdoor = None
    outdoor_entity = config.get("outdoor_entity")
    if outdoor_entity:
        found = index.at(outdoor_entity, when)
        if found is not None and found[0] not in ("unavailable", "unknown"):
            value, attrs = found
            for candidate in (attrs.get("temperature"), value):
                try:
                    outdoor = float(candidate)
                    break
                except (TypeError, ValueError):
                    outdoor = None

    return {
        "boiler_active": boiler,
        "outdoor": outdoor,
        # Potenza/energia pompe storiche non recuperate: restano stime
        # dichiarate dalla potenza tipica, come nel live senza pinza.
        "pump_power_w": None,
        "pump_energy_delta_kwh": None,
        "zones": [climate(e, False)
                  for e in config.get("climate_zones") or []],
        "pumps": [climate(e, True)
                  for e in config.get("heat_pumps") or []],
    }


def build_backfill_buckets(history: dict[str, list] | None, config: dict,
                           names: dict[str, str], start: datetime,
                           end: datetime,
                           step: timedelta = DEFAULT_STEP) -> dict:
    """Bucket orari/giornalieri ricostruiti per [start, end).

    Ritorna {"hourly": {...}, "daily": {...}, "samples": n,
    "first_at": datetime|None, "entities": [...]}. I bucket sono
    separati da quelli live: il merge avviene nel manager solo per
    intervalli precedenti alla raccolta live, senza doppi conteggi.
    """
    index = HistoryIndex(history)
    hourly: dict[str, dict] = {}
    daily: dict[str, dict] = {}
    if end <= start or index.first_at is None:
        return {"hourly": hourly, "daily": daily, "samples": 0,
                "first_at": index.first_at, "entities": index.entities}
    # Non campionare prima del primo stato noto di qualsiasi sorgente:
    # lì il recorder non ha nulla e i minuti sarebbero inventati.
    cursor = max(start, index.first_at)
    # Allinea al passo (5 min) per confini ora/giorno puliti.
    step_seconds = int(step.total_seconds())
    epoch = int(cursor.timestamp())
    aligned = epoch - (epoch % step_seconds)
    if aligned < epoch:
        aligned += step_seconds
    cursor = datetime.fromtimestamp(aligned, tz=cursor.tzinfo)

    previous = add_sample(
        empty_bucket(), historical_snapshot(index, config, names, cursor),
        0, {})
    samples = 0
    while cursor < end:
        interval_end = min(cursor + step, end)
        minutes = (interval_end - cursor).total_seconds() / 60
        if minutes <= 0:
            break
        snapshot = historical_snapshot(index, config, names, cursor)
        hour_bucket = hourly.setdefault(
            cursor.strftime("%Y-%m-%dT%H"), empty_bucket())
        day_bucket = daily.setdefault(
            cursor.strftime("%Y-%m-%d"), empty_bucket())
        next_previous = add_sample(hour_bucket, snapshot, minutes, previous)
        add_sample(day_bucket, snapshot, minutes, previous)
        previous = next_previous
        samples += 1
        cursor = interval_end
    return {"hourly": hourly, "daily": daily, "samples": samples,
            "first_at": index.first_at, "entities": index.entities}


def merge_backfill(data: dict, built: dict, *, end: datetime) -> None:
    """Fonde i bucket recuperati in quelli persistenti.

    Orari: solo chiavi con inizio ora precedente a `end` (confine
    raccolta live) e mai sovrascrivere un'ora già presente dal vivo.
    Giornalieri: somma, perché il giorno del confine contiene dal
    vivo solo minuti successivi a `end`.
    """
    hourly = data.setdefault("hourly", {})
    for key, bucket in (built.get("hourly") or {}).items():
        if key >= end.strftime("%Y-%m-%dT%H"):
            continue
        if key not in hourly:
            hourly[key] = bucket
    daily = data.setdefault("daily", {})
    for key, bucket in (built.get("daily") or {}).items():
        if key > end.strftime("%Y-%m-%d"):
            continue
        if key in daily:
            daily[key] = merge_buckets([daily[key], bucket])
        else:
            daily[key] = bucket
