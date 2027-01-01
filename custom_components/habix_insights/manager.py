"""Manager Habix Insights: campionamento Clima, Store, riepiloghi.

Il modulo Energia/Prezzi ha un proprio coordinator
(energy_coordinator.EnergyCoordinator) agganciato qui come
``manager.energy``: ciclo di vita e cache indipendenti dal Clima,
così un guasto delle fonti PUN/PSV non blocca l'analisi clima.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .aggregates import (
    add_sample,
    daily_series,
    date_range,
    empty_bucket,
    hourly_series,
    merge_buckets,
    prune,
    summarize,
)
from .backfill import MAX_BACKFILL_DAYS, build_backfill_buckets, merge_backfill
from .climate_module import climate_snapshot, configured_entities
from .cold_radiators import ColdRadiatorTracker, alert_text
from .const import (
    CONF_CLIMATE_ZONES,
    CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
    CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY,
    CONF_NOTIFY,
    CONF_PREZZO_GAS,
    CONF_PREZZO_LUCE,
    CONF_QUOTA_GAS,
    CONF_QUOTA_LUCE,
    CONF_HEAT_PUMPS,
    CONF_SAMPLE_INTERVAL_MIN,
    CONF_STOVE_RISE,
    CONF_STOVE_ZONE,
    DEFAULT_STOVE_RISE_C,
    DAILY_RETENTION_DAYS,
    DEFAULT_PUMP_POWER_W,
    DEFAULT_SAMPLE_INTERVAL_MIN,
    DOMAIN,
    HOURLY_RETENTION_DAYS,
)
from .daily_consumption import (
    daily_summary, merge_daily_records, parse_daily_state,
    prune_daily_records,
)
from .energy_compare import merge_config
from .energy_module import energy_configured, imported_energy_keys
from .modules import modules_payload
from .proposals import climate_proposals
from .stove import StoveTracker

_LOGGER = logging.getLogger(__name__)


def entry_config(entry: ConfigEntry) -> dict[str, Any]:
    """Configurazione effettiva: opzioni sopra i dati iniziali.

    Un None esplicito nelle opzioni cancella il valore (semantica
    Indici Energia): svuotare un campo Energia lo rimuove davvero
    invece di far riemergere il valore iniziale. Chiavi Clima ed
    Energia convivono nella stessa entry; chiavi nascoste/sconosciute
    (es. billy_entity importata) passano intatte.
    """
    return merge_config(dict(entry.data), dict(entry.options))


def sources_status(config: dict) -> dict[str, Any]:
    """Cosa è configurato e cosa manca: mai sorgenti assunte in silenzio."""
    missing = []
    if not config.get(CONF_CLIMATE_ZONES):
        missing.append("zone riscaldamento")
    if not config.get(CONF_HEAT_PUMPS):
        missing.append("pompe di calore / climatizzatori")
    optional_missing = []
    if not config.get("boiler_sensor"):
        optional_missing.append("sensore richiesta caldaia")
    if not config.get("outdoor_entity"):
        optional_missing.append("meteo / temperatura esterna")
    return {
        "configured": not missing,
        "missing": missing,
        "optional_missing": optional_missing,
        "zones": list(config.get(CONF_CLIMATE_ZONES) or []),
        "heat_pumps": list(config.get(CONF_HEAT_PUMPS) or []),
        "boiler_sensor": config.get("boiler_sensor") or None,
        "outdoor_entity": config.get("outdoor_entity") or None,
        "pump_power_sensor": config.get("pump_power_sensor") or None,
        "pump_energy_sensor": config.get("pump_energy_sensor") or None,
        "daily_consumption_entity": config.get(
            CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY) or None,
        "stove_zone_entity": config.get(CONF_STOVE_ZONE) or None,
        "daily_gas_consumption_entity": config.get(
            CONF_CONSUMO_GIORNALIERO_GAS_ENTITY) or None,
        "energy": {
            "configured": energy_configured(config),
            "config_keys_present": imported_energy_keys(config),
        },
    }


class InsightsManager:
    """Campiona le sorgenti configurate e accumula bucket persistenti."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.config = entry_config(entry)
        self._store: Store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}")
        self._data: dict[str, Any] = {"hourly": {}, "daily": {}}
        self._backfill_lock = asyncio.Lock()
        self._last_sample_at = None
        self._previous_active: dict[str, bool] = {}
        self._last_energy_total: float | None = None
        self._unsubs: list = []
        self._listeners: list = []
        # Coordinator modulo Energia/Prezzi, impostato da __init__.
        self.energy = None
        self._cold_tracker = ColdRadiatorTracker()
        try:
            rise = float(self.config.get(CONF_STOVE_RISE,
                                         DEFAULT_STOVE_RISE_C))
        except (TypeError, ValueError):
            rise = DEFAULT_STOVE_RISE_C
        self._stove_tracker = StoveTracker(rise_c=rise)
        self._stove_payload = None

    @property
    def sample_interval_min(self) -> float:
        try:
            return max(1.0, float(self.config.get(
                CONF_SAMPLE_INTERVAL_MIN, DEFAULT_SAMPLE_INTERVAL_MIN)))
        except (TypeError, ValueError):
            return float(DEFAULT_SAMPLE_INTERVAL_MIN)

    async def async_start(self) -> None:
        try:
            stored = await self._store.async_load()
            if isinstance(stored, dict):
                if isinstance(stored.get("hourly"), dict):
                    self._data["hourly"] = stored["hourly"]
                if isinstance(stored.get("daily"), dict):
                    self._data["daily"] = stored["daily"]
                if isinstance(stored.get("backfill"), dict):
                    self._data["backfill"] = stored["backfill"]
                if isinstance(stored.get("energy_daily"), dict):
                    self._data["energy_daily"] = stored["energy_daily"]
                if isinstance(stored.get("energy_daily_meta"), dict):
                    self._data["energy_daily_meta"] = \
                        stored["energy_daily_meta"]
                if isinstance(stored.get("gas_daily"), dict):
                    self._data["gas_daily"] = stored["gas_daily"]
                if isinstance(stored.get("gas_daily_meta"), dict):
                    self._data["gas_daily_meta"] = stored["gas_daily_meta"]
        except Exception:  # noqa: BLE001 - store corrotto non blocca il setup
            _LOGGER.exception("Archivio Habix Insights non leggibile, riparto vuoto")
        interval = timedelta(minutes=self.sample_interval_min)
        self._unsubs.append(async_track_time_interval(
            self.hass, self._async_tick, interval))
        entities = configured_entities(self.config)
        if entities:
            self._unsubs.append(async_track_state_change_event(
                self.hass, entities, self._on_state_change))
        for kind, conf_key in (
                ("luce", CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY),
                ("gas", CONF_CONSUMO_GIORNALIERO_GAS_ENTITY)):
            daily_entity = self.config.get(conf_key)
            if not daily_entity:
                continue
            self._unsubs.append(async_track_state_change_event(
                self.hass, [daily_entity],
                lambda _e, k=kind: self._import_daily_current(k)))
            self._import_daily_current(kind)
            meta = self._data.get(self._daily_meta_key(kind)) or {}
            if meta.get("recorder_entity") != daily_entity:
                self.hass.async_create_background_task(
                    self.async_daily_recorder_import(kind),
                    f"habix_insights_consumo_giornaliero_{kind}_recorder")
        # Primo campione: fissa la base senza accumulare tempo ignoto.
        self._sample(initial=True)
        # Recupero storico una tantum dal recorder (background, mai
        # blocca il setup): flag persistente, rilanciabile dal servizio
        # habix_insights.recupera_storico in modo idempotente.
        if not (self._data.get("backfill") or {}).get("done"):
            self.hass.async_create_background_task(
                self.async_backfill(), "habix_insights_recupero_storico")

    def async_stop(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []

    def add_listener(self, listener) -> Any:
        self._listeners.append(listener)

        def _remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)
        return _remove

    @callback
    def _on_state_change(self, _event) -> None:
        self._sample()

    async def _async_tick(self, _now) -> None:
        self._sample()

    def _sample(self, *, initial: bool = False) -> None:
        now = dt_util.now()
        if self._last_sample_at is None or initial:
            self._last_sample_at = now
            snapshot = climate_snapshot(self.hass, self.config)
            self._previous_active = add_sample(
                empty_bucket(), snapshot, 0, self._previous_active)
            self._last_energy_total = snapshot.get("pump_energy_total_kwh")
            # Startup: episodio ignoto, nessun avviso da riavvio.
            self._cold_tracker.observe(now, None, snapshot.get("zones"))
            self._observe_stove(now, snapshot)
            return
        delta_min = (now - self._last_sample_at).total_seconds() / 60
        self._last_sample_at = now
        # Cap anti-gap: dopo restart/pausa lunga il tempo ignoto non si
        # attribuisce allo stato corrente.
        cap = max(2 * self.sample_interval_min, 5.0)
        minutes = min(delta_min, cap)
        if minutes <= 0:
            return
        snapshot = climate_snapshot(self.hass, self.config)
        self._check_cold_radiators(now, snapshot)
        snapshot["stove_state"] = self._observe_stove(now, snapshot)["state"]
        energy_total = snapshot.get("pump_energy_total_kwh")
        if energy_total is not None and self._last_energy_total is not None:
            delta_kwh = energy_total - self._last_energy_total
            # Reset contatore o salto anomalo: ignora.
            snapshot["pump_energy_delta_kwh"] = (
                delta_kwh if 0 <= delta_kwh <= 10 else None)
        if energy_total is not None:
            self._last_energy_total = energy_total
        hourly_key = now.strftime("%Y-%m-%dT%H")
        daily_key = now.strftime("%Y-%m-%d")
        hourly = self._data["hourly"].setdefault(hourly_key, empty_bucket())
        daily = self._data["daily"].setdefault(daily_key, empty_bucket())
        previous = self._previous_active
        self._previous_active = add_sample(hourly, snapshot, minutes, previous)
        add_sample(daily, snapshot, minutes, previous)
        prune(self._data, now.date(), HOURLY_RETENTION_DAYS,
              DAILY_RETENTION_DAYS)
        self._store.async_delay_save(lambda: self._data, 60)
        for listener in list(self._listeners):
            listener()


    def _observe_stove(self, now, snapshot) -> dict:
        zone_id = self.config.get(CONF_STOVE_ZONE)
        if not zone_id:
            self._stove_payload = {"configured": False}
            return {"state": "incerto"}
        zone = next((z for z in snapshot.get("zones") or []
                     if z.get("id") == zone_id), None)
        temp = zone.get("current") if zone else None
        boiler = snapshot.get("boiler_active")
        pumps = [p.get("active") for p in snapshot.get("pumps") or []]
        if boiler is True or any(p is True for p in pumps):
            heating = True
        elif boiler is False and all(p is False for p in pumps):
            heating = False
        else:
            heating = None
        payload = self._stove_tracker.observe(now, temp, heating)
        self._stove_payload = {
            "configured": True, "zone_id": zone_id,
            "zone_name": zone.get("name") if zone else zone_id,
            "temperature": temp, **payload}
        return payload

    def _check_cold_radiators(self, now, snapshot) -> None:
        alert = self._cold_tracker.observe(
            now, snapshot.get("boiler_active"), snapshot.get("zones"))
        if not alert:
            return
        service = str(self.config.get(CONF_NOTIFY) or "").strip()
        domain, _, name = service.partition(".")
        if not domain or not name:
            return
        title, message = alert_text(alert)
        self.hass.async_create_task(self.hass.services.async_call(
            domain, name, {"title": title, "message": message},
            blocking=False))

    # ------------------------------------ consumo giornaliero luce/gas
    @staticmethod
    def _daily_store_key(kind: str) -> str:
        return "gas_daily" if kind == "gas" else "energy_daily"

    @staticmethod
    def _daily_meta_key(kind: str) -> str:
        return "gas_daily_meta" if kind == "gas" else "energy_daily_meta"

    def _daily_entity(self, kind: str):
        return self.config.get(
            CONF_CONSUMO_GIORNALIERO_GAS_ENTITY if kind == "gas"
            else CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY)
    def _import_daily_current(self, kind: str = "luce") -> None:
        entity_id = self._daily_entity(kind)
        if not entity_id:
            return
        state = self.hass.states.get(entity_id)
        if state is None:
            return
        record = parse_daily_state(
            entity_id, state.state, dict(state.attributes or {}),
            state.last_updated or state.last_changed, kind=kind)
        if record:
            self._merge_daily([record], kind)

    def _merge_daily(self, records, kind: str = "luce") -> dict:
        store_key = self._daily_store_key(kind)
        merged, stats = merge_daily_records(
            self._data.get(store_key), records)
        self._data[store_key] = prune_daily_records(
            merged, dt_util.now().date())
        if stats["nuovi"] or stats["aggiornati"]:
            self._store.async_delay_save(lambda: self._data, 10)
            for listener in list(self._listeners):
                listener()
        return stats

    async def async_daily_recorder_import(
            self, kind: str = "luce") -> dict:
        """Recupero storico recorder dell'entità consumo giornaliero.

        Idempotente (dedup data+entità): rilanciabile a ogni cambio
        entità/fornitore. Attributi periodo dagli stati storici se
        presenti, altrimenti fallback giorno precedente dichiarato.
        """
        entity_id = self._daily_entity(kind)
        if not entity_id:
            return {"importato": False, "motivo": "non_configurata"}
        if "recorder" not in self.hass.config.components:
            return {"importato": False, "motivo": "recorder_assente"}
        now = dt_util.now()
        start = now - timedelta(days=400)
        try:
            from homeassistant.components.recorder import (
                get_instance, history,
            )
            recorder = get_instance(self.hass)
            states = await recorder.async_add_executor_job(
                history.get_significant_states,
                self.hass, dt_util.as_utc(start), dt_util.as_utc(now),
                [entity_id], None, True, False, False, False,
            )
        except Exception:  # noqa: BLE001 - mai bloccare l'integrazione
            _LOGGER.exception(
                "Recupero consumo giornaliero dal recorder fallito")
            return {"importato": False, "motivo": "errore_recorder"}
        records = []
        for state in (states or {}).get(entity_id) or []:
            record = parse_daily_state(
                entity_id, state.state, dict(state.attributes or {}),
                state.last_updated or state.last_changed, kind=kind)
            if record:
                records.append(record)
        stats = self._merge_daily(records, kind)
        self._data[self._daily_meta_key(kind)] = {
            "recorder_entity": entity_id,
            "recorder_import_at": now.isoformat(),
            "records": len(records), **stats,
        }
        await self._store.async_save(lambda: self._data)
        return {"importato": True, "records": len(records), **stats}

    def daily_consumption_summary(self, kind: str = "luce") -> dict:
        entity_id = self._daily_entity(kind)
        if not entity_id:
            return {"disponibile": False, "motivo": "non_configurata"}
        def _num(key):
            try:
                value = float(self.config.get(key))
                return value if value >= 0 else None
            except (TypeError, ValueError):
                return None
        gas = kind == "gas"
        return daily_summary(
            self._data.get(self._daily_store_key(kind)),
            dt_util.now().date(),
            price_eur_kwh=_num(CONF_PREZZO_GAS if gas else CONF_PREZZO_LUCE),
            fee_eur_month=_num(CONF_QUOTA_GAS if gas else CONF_QUOTA_LUCE),
            entity_id=entity_id, kind=kind)

    def daily_gas_consumption_summary(self) -> dict:
        return self.daily_consumption_summary("gas")

    # ------------------------------------------------- recupero storico
    def _backfill_boundary(self, now: datetime) -> datetime:
        """Inizio raccolta live stimato: prima ora già nei bucket.

        Il recupero riempie solo prima di questo confine, così i
        minuti già campionati dal vivo non vengono contati due volte.
        Senza bucket live il confine è adesso.
        """
        hourly = self._data.get("hourly") or {}
        if not hourly:
            return now
        first_key = min(hourly)
        try:
            boundary = datetime.strptime(first_key, "%Y-%m-%dT%H")
        except ValueError:
            return now
        return boundary.replace(tzinfo=now.tzinfo)

    def _display_names(self) -> dict[str, str]:
        snapshot = climate_snapshot(self.hass, self.config)
        names = {}
        for group in ("zones", "pumps"):
            for entity in snapshot.get(group) or []:
                if entity.get("id") and entity.get("name"):
                    names[entity["id"]] = entity["name"]
        return names

    async def async_backfill(self) -> dict[str, Any]:
        """Backfill Clima dal recorder, una tantum e idempotente."""
        async with self._backfill_lock:
            meta = self._data.get("backfill") or {}
            if meta.get("done"):
                return {"recuperato": False, "gia_fatto": True, **meta}
            # Solo sorgenti Clima: zone, pompe, caldaia, meteo.
            entities = list(dict.fromkeys(
                list(self.config.get(CONF_CLIMATE_ZONES) or [])
                + list(self.config.get(CONF_HEAT_PUMPS) or [])
                + ([self.config["boiler_sensor"]]
                   if self.config.get("boiler_sensor") else [])
                + ([self.config["outdoor_entity"]]
                   if self.config.get("outdoor_entity") else [])))
            if not entities:
                return {"recuperato": False, "motivo": "nessuna_sorgente"}
            if "recorder" not in self.hass.config.components:
                _LOGGER.warning(
                    "Recupero storico Habix Insights: recorder non "
                    "disponibile, riproverò al prossimo avvio/servizio")
                return {"recuperato": False, "motivo": "recorder_assente"}
            now = dt_util.now()
            end = self._backfill_boundary(now)
            start = end - timedelta(days=MAX_BACKFILL_DAYS)
            try:
                from homeassistant.components.recorder import (
                    get_instance, history,
                )
                recorder = get_instance(self.hass)
                states = await recorder.async_add_executor_job(
                    history.get_significant_states,
                    self.hass, dt_util.as_utc(start), dt_util.as_utc(end),
                    entities, None, True, False, False, False,
                )
            except Exception:  # noqa: BLE001 - mai bloccare l'integrazione
                _LOGGER.exception(
                    "Recupero storico Habix Insights fallito: "
                    "riproverò al prossimo avvio/servizio")
                return {"recuperato": False, "motivo": "errore_recorder"}
            # Stati recorder in ora locale per bucket coerenti col live.
            local_states = {}
            for entity_id, rows in (states or {}).items():
                converted = []
                for state in rows or []:
                    when = getattr(state, "last_changed", None) or \
                        getattr(state, "last_updated", None)
                    if when is None:
                        continue
                    converted.append({
                        "entity_id": entity_id,
                        "state": state.state,
                        "attributes": dict(state.attributes or {}),
                        "last_changed": dt_util.as_local(when),
                    })
                if converted:
                    local_states[entity_id] = converted
            names = self._display_names()
            built = await self.hass.async_add_executor_job(
                build_backfill_buckets, local_states, self.config,
                names, start, end)
            if not built["samples"]:
                _LOGGER.info(
                    "Recupero storico Habix Insights: nessuno stato "
                    "utile nel recorder per le sorgenti configurate")
                return {"recuperato": False, "motivo": "nessun_dato"}
            merge_backfill(self._data, built, end=end)
            first_at = built["first_at"]
            self._data["backfill"] = {
                "done": True,
                "from": first_at.isoformat() if first_at else None,
                "to": end.isoformat(),
                "samples": built["samples"],
                "entities": built["entities"],
                "completed_at": dt_util.now().isoformat(),
            }
            prune(self._data, now.date(), HOURLY_RETENTION_DAYS,
                  DAILY_RETENTION_DAYS)
            await self._store.async_save(lambda: self._data)
            for listener in list(self._listeners):
                listener()
            _LOGGER.info(
                "Recupero storico Habix Insights: %s campioni dal %s "
                "al %s", built["samples"],
                self._data["backfill"]["from"],
                self._data["backfill"]["to"])
            return {"recuperato": True, **self._data["backfill"]}

    # ---------------------------------------------------------- riepiloghi
    def _summary_kwargs(self) -> dict:
        def _price(key, entity_key):
            # Sorgente prezzo generica: entity configurata vince sul
            # valore fisso; nessuna dipendenza da Indici Energia.
            entity_id = self.config.get(entity_key)
            if entity_id:
                state = self.hass.states.get(entity_id)
                if state is not None:
                    try:
                        value = float(state.state)
                        if value > 0:
                            return value
                    except (TypeError, ValueError):
                        pass
            try:
                value = float(self.config.get(key))
                return value if value > 0 else None
            except (TypeError, ValueError):
                return None
        try:
            power = float(self.config.get("pump_power_w",
                                          DEFAULT_PUMP_POWER_W))
        except (TypeError, ValueError):
            power = float(DEFAULT_PUMP_POWER_W)
        return {"pump_power_w": power,
                "electricity_price": _price("electricity_price_eur_kwh",
                                            "electricity_price_entity")}

    def report(self, kind: str = "today", start: str | None = None,
               end: str | None = None) -> dict[str, Any]:
        today = dt_util.now().date()
        first, last = date_range(kind, today, start, end)
        days = (last - first).days + 1
        daily = self._data.get("daily") or {}
        kwargs = self._summary_kwargs()
        buckets = [daily[d.isoformat()] for d in
                   (first + timedelta(days=i) for i in range(days))
                   if d.isoformat() in daily]
        summary = summarize(merge_buckets(buckets), **kwargs)
        prev_first = first - timedelta(days=days)
        prev_buckets = [daily[d.isoformat()] for d in
                        (prev_first + timedelta(days=i) for i in range(days))
                        if d.isoformat() in daily]
        previous = summarize(merge_buckets(prev_buckets), **kwargs)
        series = daily_series(daily, first, last, **kwargs)
        days_with_data = sum(1 for item in series if item["has_data"])
        return {
            "range": {"kind": kind, "start": first.isoformat(),
                      "end": last.isoformat(), "days": days},
            "summary": summary,
            "previous": {
                "boiler_hours": previous["boiler_hours"],
                "pump_minutes": previous["pump_minutes"],
                "outdoor_avg": previous["outdoor_avg"],
            },
            "daily": series,
            "hourly_today": hourly_series(self._data.get("hourly") or {},
                                          today),
            "stove": self._stove_payload or {"configured": bool(
                self.config.get(CONF_STOVE_ZONE))},
            "proposals": climate_proposals(
                summary, days_with_data=days_with_data, period_days=days),
            "sources": sources_status(self.config),
            "backfill": self._data.get("backfill") or None,
            "limits": [
                "Ore caldaia = ore di richiesta calore stimata, non "
                "fiamma reale.",
                "Consumo pompe stimato dalla potenza tipica finché non "
                "è configurato un sensore energia reale.",
                "Stufa: stato e ore sono una stima dalla salita di "
                "temperatura con caldaia e pompe ferme, non una misura.",
            ],
            "prices": {
                "electricity_eur_kwh": kwargs["electricity_price"],
                "gas_eur_smc": self.config.get("gas_price_eur_smc"),
                "electricity_entity": self.config.get(
                    "electricity_price_entity") or None,
                "gas_entity": self.config.get("gas_price_entity") or None,
            },
            "modules": modules_payload(),
        }

    def energy_report(self) -> dict:
        """Report modulo Energia/Prezzi per websocket/card/Suite."""
        if self.energy is None:
            return {"module": "energy", "disponibile": False,
                    "motivo": "modulo_energia_non_avviato"}
        return self.energy.report()

    def today_summary(self) -> dict:
        return self.report("today")["summary"]
