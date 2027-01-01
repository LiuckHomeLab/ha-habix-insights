"""Inferenza stufa a legna: logica pura, nessuna dipendenza HA.

Stima conservativa: probabile accesa solo se la zona configurata sale
di almeno ``rise_c`` in 30 minuti mentre caldaia e pompe sono ferme
per tutta la finestra. Se una sorgente di calore è attiva o mancano
dati, stato ``incerto`` (mai attribuire salite ad altre sorgenti).
Spegnimento stimato: dopo accesa, 45 minuti senza salita netta
(<=0,1 °C) con sorgenti ferme -> ``spenta``. Allo startup/gap stato
incerto finché non c'è una finestra completa osservata.
"""

from __future__ import annotations

import datetime as dt

WINDOW_MINUTES = 30
OFF_AFTER_MINUTES = 45
MAX_GAP_MINUTES = 15
DEFAULT_RISE_C = 0.5


class StoveTracker:
    def __init__(self, *, rise_c: float = DEFAULT_RISE_C,
                 window_minutes: float = WINDOW_MINUTES,
                 off_after_minutes: float = OFF_AFTER_MINUTES,
                 max_gap_minutes: float = MAX_GAP_MINUTES) -> None:
        self.rise_c = max(0.2, float(rise_c))
        self.window = dt.timedelta(minutes=window_minutes)
        self.off_after = dt.timedelta(minutes=off_after_minutes)
        self.max_gap = dt.timedelta(minutes=max_gap_minutes)
        self.state = "incerto"  # acceso | spento | incerto
        self.since: dt.datetime | None = None
        self._samples: list[tuple[dt.datetime, float, bool]] = []
        self._last_seen: dt.datetime | None = None
        self._last_rise_at: dt.datetime | None = None
        self._peak: float | None = None
        self.reason = "in attesa di una finestra completa di osservazione"

    def _set(self, state: str, now, reason: str) -> None:
        if self.state != state:
            self.state = state
            self.since = now
        self.reason = reason

    def observe(self, now: dt.datetime, temp: float | None,
                heating_active: bool | None) -> dict:
        """heating_active: True caldaia/pompa attiva, False tutte ferme,
        None ignoto."""
        if self._last_seen is not None and now - self._last_seen > self.max_gap:
            self._samples = []
            self._set("incerto", now, "osservazione interrotta")
        self._last_seen = now
        if temp is None or heating_active is None:
            self._samples = []
            self._set("incerto", now, "temperatura o sorgenti non disponibili")
            return self.payload()
        if heating_active:
            self._samples = []
            self._set("incerto", now,
                      "caldaia o pompa attiva: salita non attribuibile alla stufa")
            return self.payload()
        self._samples.append((now, float(temp), False))
        cutoff = now - max(self.window, self.off_after)
        self._samples = [s for s in self._samples if s[0] >= cutoff]
        # Finestra 30 min: serve campione vicino all'inizio.
        start = None
        for sample in self._samples:
            if sample[0] <= now - self.window + dt.timedelta(minutes=5):
                start = sample
        if start is not None and now - start[0] >= self.window - dt.timedelta(minutes=5):
            rise = float(temp) - start[1]
            recent = [s for s in self._samples
                      if s[0] >= now - dt.timedelta(minutes=10)]
            recent_fall = (max(s[1] for s in recent) - float(temp)
                           if recent else 0.0)
            if rise >= self.rise_c and recent_fall <= 0.2:
                self._last_rise_at = now
                self._peak = max(self._peak or float(temp), float(temp))
                self._set("acceso", now,
                          f"salita di {rise:.1f} °C in 30 minuti con "
                          "caldaia e pompe ferme")
                return self.payload()
            if self.state == "acceso":
                # Resta acceso finché non passa off_after senza salita.
                ref = self._last_rise_at or self.since or now
                if now - ref >= self.off_after and rise <= 0.1:
                    self._peak = None
                    self._set("spento", now,
                              "nessuna salita da 45 minuti con sorgenti ferme")
                else:
                    self.reason = "probabile accesa, in attesa di conferma spegnimento"
                return self.payload()
            if rise <= 0.1:
                self._set("spento", now,
                          "temperatura stabile o in calo con sorgenti ferme")
                return self.payload()
            self._set("incerto", now,
                      f"salita di {rise:.1f} °C sotto la soglia prudente")
            return self.payload()
        if self.state != "acceso":
            self._set("incerto", now,
                      "in attesa di una finestra completa di osservazione")
        return self.payload()

    def payload(self) -> dict:
        labels = {"acceso": "Probabilmente accesa",
                  "spento": "Probabilmente spenta",
                  "incerto": "Incerto"}
        return {"state": self.state, "label": labels[self.state],
                "since": self.since.isoformat() if self.since else None,
                "reason": self.reason, "rise_threshold_c": self.rise_c}
