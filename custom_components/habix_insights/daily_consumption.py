"""Consumo giornaliero generico luce/gas (qualsiasi fornitore).

Logica pura: nessuna dipendenza da Home Assistant né da un fornitore
specifico. La sorgente è un'entità sensor configurata dall'utente il
cui stato è il consumo di un giorno (kWh luce, Smc gas), anche
ritardo (retrodatato). Se gli attributi ``period_start`` /
``period_end`` sono presenti, la data vera del consumo è l'inizio del
periodo; altrimenti si assume il giorno precedente all'aggiornamento
dello stato, dichiarato come base dati ``giorno_precedente``.
"""

from __future__ import annotations

import calendar
import datetime as dt
from typing import Any

MAX_DAILY_KWH = 1000.0
MAX_DAILY_SMC = 500.0
UNITS = {"luce": ("kWh", "kwh", MAX_DAILY_KWH),
         "gas": ("Smc", "smc", MAX_DAILY_SMC)}
RETENTION_DAYS = 400


def _parse_dt(value: Any) -> dt.datetime | None:
    if isinstance(value, dt.datetime):
        return value
    if isinstance(value, dt.date):
        return dt.datetime(value.year, value.month, value.day)
    if isinstance(value, str) and value.strip():
        text = value.strip().replace("Z", "+00:00")
        try:
            return dt.datetime.fromisoformat(text)
        except ValueError:
            try:
                day = dt.date.fromisoformat(text[:10])
            except ValueError:
                return None
            return dt.datetime(day.year, day.month, day.day)
    return None


def parse_daily_state(entity_id: str, state: Any,
                      attributes: dict | None,
                      updated_at: Any, kind: str = "luce") -> dict | None:
    """Record giornaliero da uno stato, o None se non interpretabile.

    kind "luce": kWh; kind "gas": Smc (accetta anche m³/m3).
    """
    if not entity_id or state in (None, "", "unknown", "unavailable"):
        return None
    attrs = attributes or {}
    expected_unit, value_key, max_value = UNITS.get(kind, UNITS["luce"])
    unit = attrs.get("unit_of_measurement")
    accepted = {expected_unit} | ({"m³", "m3"} if kind == "gas" else set())
    if unit is not None and unit not in accepted:
        return None
    try:
        value = float(str(state).replace(",", "."))
    except (TypeError, ValueError):
        return None
    if not 0 <= value <= max_value:
        return None
    start = _parse_dt(attrs.get("period_start"))
    end = _parse_dt(attrs.get("period_end"))
    if start is not None:
        day = start.date()
        basis = "periodo"
        # Periodo più lungo di un giorno: non è un consumo giornaliero.
        if end is not None and (end - start) > dt.timedelta(days=1, hours=1):
            return None
    else:
        updated = _parse_dt(updated_at)
        if updated is None:
            return None
        day = updated.date() - dt.timedelta(days=1)
        basis = "giorno_precedente"
    return {
        "data": day.isoformat(),
        value_key: round(value, 3),
        "valore": round(value, 3),
        "unita": expected_unit,
        "entita": entity_id,
        "base_data": basis,
        "periodo_inizio": start.isoformat() if start else None,
        "periodo_fine": end.isoformat() if end else None,
    }


def _record_value(record: dict):
    for key in ("kwh", "smc", "valore"):
        if record.get(key) is not None:
            return record[key]
    return None


def merge_daily_records(store: dict | None,
                        records: list[dict]) -> tuple[dict, dict]:
    """Import idempotente: dedup per data+entità, correzioni aggiornano.

    Lo store è ``{data_iso: {entity_id: record}}``: cambiare fornitore
    (nuova entità) non cancella lo storico della precedente, e per la
    stessa data+entità vince l'ultimo valore letto (correzione).
    """
    result = {day: dict(items) for day, items in (store or {}).items()
              if isinstance(items, dict)}
    stats = {"nuovi": 0, "aggiornati": 0, "invariati": 0}
    for record in records or []:
        if not record or not record.get("data") or not record.get("entita"):
            continue
        day_items = result.setdefault(record["data"], {})
        previous = day_items.get(record["entita"])
        if previous is None:
            stats["nuovi"] += 1
        elif _record_value(previous) != _record_value(record):
            stats["aggiornati"] += 1
        else:
            stats["invariati"] += 1
            continue
        day_items[record["entita"]] = dict(record)
    return result, stats


def prune_daily_records(store: dict | None, today: dt.date,
                        retention_days: int = RETENTION_DAYS) -> dict:
    floor = (today - dt.timedelta(days=retention_days)).isoformat()
    return {day: items for day, items in (store or {}).items()
            if day >= floor}


def _day_value(items: dict) -> float | None:
    """Valore del giorno: se più entità (cambio fornitore) hanno la
    stessa data, vince quella con periodo dichiarato; a parità, la
    prima in ordine alfabetico, in modo deterministico."""
    records = [r for r in items.values() if isinstance(r, dict)]
    if not records:
        return None
    records.sort(key=lambda r: (r.get("base_data") != "periodo",
                                r.get("entita") or ""))
    return _record_value(records[0])


def daily_summary(store: dict | None, today: dt.date, *,
                  price_eur_kwh: float | None = None,
                  fee_eur_month: float | None = None,
                  entity_id: str | None = None,
                  kind: str = "luce") -> dict:
    """Riepilogo consumo reale: ultimi giorni, mese, medie, costi stimati."""
    days = []
    for day in sorted(store or {}):
        value = _day_value((store or {})[day])
        if value is not None:
            days.append({"data": day, "kwh": value, "smc": value,
                         "valore": value})
    if not days:
        return {"disponibile": False, "entita": entity_id,
                "motivo": "nessun_dato" if entity_id else "non_configurata"}
    last7 = days[-7:]
    last30 = days[-30:]
    month_prefix = today.strftime("%Y-%m")
    month_days = [d for d in days if d["data"].startswith(month_prefix)]
    # Mese di riferimento per media/costo: mese corrente se ha dati,
    # altrimenti ultimo mese con dati (il dato arriva retrodatato).
    ref_days = month_days or [d for d in days
                              if d["data"][:7] == days[-1]["data"][:7]]
    ref_month = ref_days[0]["data"][:7]
    year, month = int(ref_month[:4]), int(ref_month[5:7])
    days_in_month = calendar.monthrange(year, month)[1]
    avg30 = sum(d["kwh"] for d in last30) / len(last30)
    month_total = sum(d["kwh"] for d in ref_days)
    monthly_estimate = avg30 * days_in_month
    annual_estimate = avg30 * 365
    summary = {
        "disponibile": True,
        "entita": entity_id,
        "giorni_registrati": len(days),
        "primo_giorno": days[0]["data"],
        "ultimo_giorno": days[-1]["data"],
        "ultimo_kwh": days[-1]["kwh"],
        "ultimi_giorni": last7,
        "media_giornaliera_30g_kwh": round(avg30, 3),
        "mese_riferimento": ref_month,
        "mese_kwh_registrati": round(month_total, 3),
        "mese_giorni_registrati": len(ref_days),
        "mese_giorni_totali": days_in_month,
        "consumo_mensile_stimato_kwh": round(monthly_estimate, 1),
        "consumo_annuale_stimato_kwh": round(annual_estimate, 1),
        "base_dati": (f"media ultimi {len(last30)} giorni registrati "
                      f"({last30[0]['data']}..{last30[-1]['data']})"),
    }
    # Alias generici/gas: stessi numeri, chiavi con unità corretta.
    unit = UNITS.get(kind, UNITS["luce"])[1]
    summary[f"ultimo_{unit}"] = summary["ultimo_kwh"]
    summary[f"media_giornaliera_30g_{unit}"] = \
        summary["media_giornaliera_30g_kwh"]
    summary[f"mese_{unit}_registrati"] = summary["mese_kwh_registrati"]
    summary[f"consumo_mensile_stimato_{unit}"] = \
        summary["consumo_mensile_stimato_kwh"]
    summary[f"consumo_annuale_stimato_{unit}"] = \
        summary["consumo_annuale_stimato_kwh"]
    summary["unita"] = UNITS.get(kind, UNITS["luce"])[0]
    if price_eur_kwh is not None:
        fee = fee_eur_month or 0.0
        summary["costo_mese_registrato_eur"] = round(
            month_total * price_eur_kwh
            + fee * len(ref_days) / days_in_month, 2)
        summary["costo_mensile_stimato_eur"] = round(
            monthly_estimate * price_eur_kwh + fee, 2)
        summary["prezzo_usato_eur_kwh"] = price_eur_kwh
        summary[f"prezzo_usato_eur_{unit}"] = price_eur_kwh
    return summary
