"""Avviso termosifoni freddi: logica pura, nessuna dipendenza HA.

Un episodio è valido solo se osservato dall'inizio: serve una
transizione caldaia spenta -> in richiesta vista dal vivo. Allo
startup lo stato è ignoto (anche se la caldaia risulta già attiva):
niente avvisi per episodi iniziati prima del riavvio. Buchi di
osservazione oltre ``max_gap`` azzerano l'episodio.
"""

from __future__ import annotations

import datetime as dt

ALERT_AFTER_MINUTES = 60
MAX_GAP_MINUTES = 15


def _fmt_temp(value: float) -> str:
    return f"{value:.1f}".replace(".", ",") + " °C"


class ColdRadiatorTracker:
    """Segue richiesta caldaia continua e temperature zone."""

    def __init__(self, *, alert_after_minutes: float = ALERT_AFTER_MINUTES,
                 max_gap_minutes: float = MAX_GAP_MINUTES) -> None:
        self.alert_after = dt.timedelta(minutes=alert_after_minutes)
        self.max_gap = dt.timedelta(minutes=max_gap_minutes)
        self._boiler: bool | None = None  # None = ignoto (startup/gap)
        self._last_seen: dt.datetime | None = None
        self._episode_start: dt.datetime | None = None
        self._zones: dict[str, dict] = {}
        self._notified = False

    def _reset_episode(self) -> None:
        self._episode_start = None
        self._zones = {}
        self._notified = False

    def observe(self, now: dt.datetime, boiler_active: bool | None,
                zones: list[dict]) -> dict | None:
        """Osserva un campione; ritorna l'avviso una volta per episodio."""
        if self._last_seen is not None and \
                now - self._last_seen > self.max_gap:
            self._boiler = None
            self._reset_episode()
        self._last_seen = now
        if boiler_active is None:
            self._boiler = None
            self._reset_episode()
            return None
        if not boiler_active:
            self._boiler = False
            self._reset_episode()
            return None
        # Caldaia in richiesta.
        if self._boiler is None:
            # Startup/gap con caldaia già attiva: episodio ignoto,
            # non si conta tempo non osservato.
            return None
        if self._boiler is False:
            self._episode_start = now
            self._zones = {}
            self._notified = False
        self._boiler = True
        requesting = {}
        for zone in zones or []:
            if zone.get("active") is True and \
                    zone.get("current") is not None and zone.get("id"):
                requesting[zone["id"]] = zone
        # Zone non più richiedenti: escono dal seguimiento.
        for zone_id in list(self._zones):
            if zone_id not in requesting:
                del self._zones[zone_id]
        for zone_id, zone in requesting.items():
            if zone_id not in self._zones:
                self._zones[zone_id] = {
                    "name": zone.get("name") or zone_id,
                    "start": now,
                    "start_temp": float(zone["current"]),
                }
        if self._notified or self._episode_start is None:
            return None
        if now - self._episode_start <= self.alert_after:
            return None
        cold = []
        for zone_id, tracked in self._zones.items():
            if now - tracked["start"] <= self.alert_after:
                continue
            current = float(requesting[zone_id]["current"])
            if current <= tracked["start_temp"]:
                cold.append({
                    "id": zone_id,
                    "name": tracked["name"],
                    "start_temp": tracked["start_temp"],
                    "current_temp": current,
                    "minutes": int((now - tracked["start"])
                                   .total_seconds() // 60),
                })
        if not cold:
            return None
        self._notified = True
        minutes = int((now - self._episode_start).total_seconds() // 60)
        return {"minutes": minutes, "zones": cold}


def alert_text(alert: dict) -> tuple[str, str]:
    """Titolo (icona all'inizio) e messaggio semplici per la notifica."""
    details = "; ".join(
        f"{z['name']} {_fmt_temp(z['current_temp'])} "
        f"(era {_fmt_temp(z['start_temp'])})"
        for z in alert.get("zones") or [])
    title = "⚠️ Termosifoni forse freddi"
    message = (
        f"La caldaia è in richiesta da {alert.get('minutes')} minuti, "
        f"ma queste zone non si scaldano: {details}. "
        "Controlla pressione impianto e valvole dei termosifoni.")
    return title, message
