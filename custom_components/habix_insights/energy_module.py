"""Modulo Energia/Prezzi di Habix Insights (migrato da Indici Energia).

Logica pura, nessuna dipendenza da Home Assistant: contratto di
compatibilità (chiavi opzioni verbatim, entity_id suggeriti, unique_id
distinti), normalizzazione configurazione importata, pulizia input del
form e costruzione degli attributi condivisi da sensori e report
websocket. Parser/confronto/proposte vivono in energy_sources,
energy_compare ed energy_offers (portati da Indici Energia 0.6.6).
"""

from __future__ import annotations

import datetime as dt
from typing import Any

from . import energy_compare as compare
from . import energy_sources as sources
from .const import (
    CONF_ANTICIPO_SCADENZA,
    CONF_CAP,
    CONF_COMUNE,
    CONF_CONSUMO_ANNUO_GAS,
    CONF_CONSUMO_ANNUO_LUCE,
    CONF_CONSUMO_GAS,
    CONF_CONSUMO_GAS_ENTITY,
    CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
    CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY,
    CONF_CONSUMO_LUCE,
    CONF_CONSUMO_LUCE_ENTITY,
    CONF_DURATA_AVVIO,
    CONF_MONTHS,
    CONF_NOTIFY,
    CONF_ORE_CONFRONTO_AVVIO,
    CONF_PENALE_GAS,
    CONF_PENALE_LUCE,
    CONF_POTENZA_AVVIO,
    CONF_PREZZO_GAS,
    CONF_PREZZO_LUCE,
    CONF_PROPOSTE_ATTIVE,
    CONF_QUOTA_GAS,
    CONF_QUOTA_IND_GAS,
    CONF_QUOTA_IND_LUCE,
    CONF_QUOTA_LUCE,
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
    DEFAULT_SOGLIA_PROPOSTE,
    DEFAULT_TIPO_PROPOSTE,
    DOMAIN,
    ENERGY_CONFIG_KEYS,
    ENERGY_OPTIONAL_KEYS,
    MONTH_CHOICES,
    PROPOSTE_FISSE,
    PROPOSTE_INDICIZZATE,
    PROPOSTE_TUTTE,
    TARIFFA_FISSA,
    TARIFFA_INDICIZZATA,
)

# Entità Energia: entity_id suggeriti identici a Indici Energia
# (indici_energia_*), unique_id DISTINTI con prefisso habix_insights_
# per la convivenza temporanea con la vecchia integrazione: nessuna
# collisione nel registry, ma finché la vecchia è installata HA può
# assegnare entity_id con suffisso _2 alle nuove; dopo la
# disinstallazione della vecchia si può rinominare nel registry per
# ripristinare gli entity_id storici (vedi README, migrazione).
ENERGY_ENTITIES: tuple[dict[str, str], ...] = (
    {"platform": "sensor", "key": "pun_mensile", "name": "PUN mensile",
     "suggested_object_id": "indici_energia_pun_mensile"},
    {"platform": "sensor", "key": "psv_mensile", "name": "PSV mensile",
     "suggested_object_id": "indici_energia_psv_mensile"},
    {"platform": "sensor", "key": "pun_orario", "name": "PUN orario",
     "suggested_object_id": "indici_energia_pun_orario"},
    {"platform": "sensor", "key": "costo_avvio",
     "name": "Costo avvio elettrodomestico",
     "suggested_object_id": "indici_energia_costo_avvio_elettrodomestico"},
    {"platform": "sensor", "key": "scadenza_luce_giorni",
     "name": "Scadenza tariffa luce",
     "suggested_object_id": "indici_energia_scadenza_luce_giorni"},
    {"platform": "sensor", "key": "scadenza_gas_giorni",
     "name": "Scadenza tariffa gas",
     "suggested_object_id": "indici_energia_scadenza_gas_giorni"},
    {"platform": "binary_sensor", "key": "cambio_luce",
     "name": "Conviene valutare cambio luce",
     "suggested_object_id": "indici_energia_cambio_luce"},
    {"platform": "binary_sensor", "key": "cambio_gas",
     "name": "Conviene valutare cambio gas",
     "suggested_object_id": "indici_energia_cambio_gas"},
    {"platform": "binary_sensor", "key": "scadenza_luce",
     "name": "Promemoria scadenza tariffa luce",
     "suggested_object_id": "indici_energia_scadenza_luce"},
    {"platform": "binary_sensor", "key": "scadenza_gas",
     "name": "Promemoria scadenza tariffa gas",
     "suggested_object_id": "indici_energia_scadenza_gas"},
)


def energy_unique_id(entry_id: str, key: str) -> str:
    """unique_id Energia Insights: prefisso distinto da Indici Energia.

    Indici usava ``{entry_id}_{key}``; qui ``habix_insights_`` davanti
    garantisce convivenza senza conflitti anche a parità di entry_id
    (impossibile in pratica, ma il prefisso rende l'origine leggibile
    nel registry e la migrazione reversibile).
    """
    return f"{DOMAIN}_{entry_id}_{key}"


_NUMERIC_KEYS = (
    CONF_PREZZO_LUCE, CONF_QUOTA_LUCE, CONF_QUOTA_IND_LUCE,
    CONF_CONSUMO_LUCE, CONF_SPREAD_LUCE, CONF_CONSUMO_ANNUO_LUCE,
    CONF_PENALE_LUCE, CONF_POTENZA_AVVIO, CONF_DURATA_AVVIO,
    CONF_PREZZO_GAS, CONF_QUOTA_GAS, CONF_QUOTA_IND_GAS,
    CONF_CONSUMO_GAS, CONF_SPREAD_GAS, CONF_CONSUMO_ANNUO_GAS,
    CONF_PENALE_GAS, CONF_SOGLIA_PROPOSTE,
)
_INT_KEYS = (CONF_MONTHS, CONF_ANTICIPO_SCADENZA, CONF_ORE_CONFRONTO_AVVIO)
_TEXT_KEYS = (
    CONF_COMUNE, CONF_CAP, CONF_NOTIFY,
    CONF_CONSUMO_LUCE_ENTITY, CONF_CONSUMO_GAS_ENTITY,
    CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
    CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY,
    CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
)
_DATE_KEYS = (
    CONF_SCADENZA_LUCE, CONF_SCADENZA_GAS,
    CONF_SCADENZA_ALT_LUCE, CONF_SCADENZA_ALT_GAS,
)


def _to_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        value = value.strip().replace(",", ".")
        if not value:
            return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    number = _to_float(value)
    return int(number) if number is not None else None


def _to_bool(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("true", "1", "si", "sì", "yes", "on"):
            return True
        if low in ("false", "0", "no", "off", ""):
            return False
    if isinstance(value, (int, float)):
        return bool(value)
    return None


def normalize_energy_config(config: dict | None) -> dict:
    """Configurazione Energia tollerante all'importazione.

    Le chiavi sono quelle verbatim di Indici Energia; i valori possono
    arrivare dal form HA, dalla pagina Suite o da un import manuale
    (numeri come stringhe con virgola, CAP numerico, date come oggetti
    date, booleani come stringhe): qui vengono normalizzati ai tipi
    attesi da confronto/proposte. Chiavi non Energia (Clima, nascoste,
    sconosciute) passano intatte. Valori non interpretabili diventano
    assenti, mai inventati.
    """
    result = dict(config or {})
    for key in _NUMERIC_KEYS:
        if key in result:
            value = _to_float(result[key])
            if value is None:
                result.pop(key, None)
            else:
                result[key] = value
    for key in _INT_KEYS:
        if key in result:
            value = _to_int(result[key])
            if value is None:
                result.pop(key, None)
            else:
                result[key] = value
    if result.get(CONF_MONTHS) not in MONTH_CHOICES:
        if CONF_MONTHS in result:
            result[CONF_MONTHS] = DEFAULT_MONTHS
    for key in _TEXT_KEYS:
        if key in result:
            value = result[key]
            text = "" if value is None else str(value).strip()
            if text:
                result[key] = text
            else:
                result.pop(key, None)
    for key in _DATE_KEYS:
        if key in result:
            parsed = compare.parse_date(result[key])
            if parsed is None:
                result.pop(key, None)
            else:
                result[key] = parsed.isoformat()
    for key in (CONF_TIPO_TARIFFA_LUCE, CONF_TIPO_TARIFFA_GAS):
        if result.get(key) not in (TARIFFA_FISSA, TARIFFA_INDICIZZATA):
            result.pop(key, None)
    if result.get(CONF_TIPO_PROPOSTE) not in (
            PROPOSTE_TUTTE, PROPOSTE_FISSE, PROPOSTE_INDICIZZATE):
        result.pop(CONF_TIPO_PROPOSTE, None)
    if CONF_PROPOSTE_ATTIVE in result:
        value = _to_bool(result[CONF_PROPOSTE_ATTIVE])
        if value is None:
            result.pop(CONF_PROPOSTE_ATTIVE, None)
        else:
            result[CONF_PROPOSTE_ATTIVE] = value
    return result


def energy_configured(config: dict | None) -> bool:
    """True se almeno un parametro Energia significativo è impostato."""
    cfg = normalize_energy_config(config)
    meaningful = (
        CONF_PREZZO_LUCE, CONF_SPREAD_LUCE, CONF_PREZZO_GAS,
        CONF_SPREAD_GAS, CONF_COMUNE, CONF_CAP, CONF_TIPO_TARIFFA_LUCE,
        CONF_TIPO_TARIFFA_GAS, CONF_CONSUMO_LUCE, CONF_CONSUMO_GAS,
        CONF_CONSUMO_ANNUO_LUCE, CONF_CONSUMO_ANNUO_GAS,
        CONF_POTENZA_AVVIO, CONF_SCADENZA_LUCE, CONF_SCADENZA_GAS,
        CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
    CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY,
        CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
    )
    return any(cfg.get(key) not in (None, "") for key in meaningful)


def clean_energy_input(user_input: dict | None) -> dict:
    """Valori Energia da salvare dal form (stessa semantica di Indici).

    Opzionali assenti/vuoti = None esplicito: con merge_config un None
    nelle opzioni cancella davvero il valore, senza far riemergere
    quello iniziale. billy_entity e le chiavi nascoste non sono qui:
    le preserva chi fonde con le opzioni esistenti.
    """
    user_input = user_input or {}
    anticipo = _to_int(user_input.get(CONF_ANTICIPO_SCADENZA))
    ore = _to_int(user_input.get(CONF_ORE_CONFRONTO_AVVIO))
    months = _to_int(user_input.get(CONF_MONTHS))
    soglia = _to_float(user_input.get(CONF_SOGLIA_PROPOSTE))
    proposte = _to_bool(user_input.get(CONF_PROPOSTE_ATTIVE))
    data = {
        CONF_MONTHS: months if months in MONTH_CHOICES else DEFAULT_MONTHS,
        CONF_ORE_CONFRONTO_AVVIO: max(1, min(
            48, ore if ore is not None else DEFAULT_ORE_CONFRONTO_AVVIO)),
        CONF_ANTICIPO_SCADENZA: (
            anticipo if anticipo is not None
            else DEFAULT_ANTICIPO_SCADENZA),
        CONF_PROPOSTE_ATTIVE: (
            proposte if proposte is not None else DEFAULT_PROPOSTE_ATTIVE),
        CONF_TIPO_PROPOSTE: (
            user_input.get(CONF_TIPO_PROPOSTE)
            if user_input.get(CONF_TIPO_PROPOSTE) in (
                PROPOSTE_TUTTE, PROPOSTE_FISSE, PROPOSTE_INDICIZZATE)
            else DEFAULT_TIPO_PROPOSTE),
        CONF_SOGLIA_PROPOSTE: max(
            0.0, soglia if soglia is not None else DEFAULT_SOGLIA_PROPOSTE),
    }
    for key in ENERGY_OPTIONAL_KEYS:
        value = user_input.get(key)
        if isinstance(value, str):
            value = value.strip() or None
        elif isinstance(value, (dt.date, dt.datetime)):
            value = compare.parse_date(value)
            value = value.isoformat() if value else None
        data[key] = value
    return normalize_energy_config(data) | {
        key: data[key] for key in ENERGY_OPTIONAL_KEYS
        if data.get(key) is None
    }


def merge_preserving_hidden(existing: dict | None, cleaned: dict) -> dict:
    """Fonde i valori del form nelle opzioni senza perdere chiavi.

    Tutto ciò che non è nel form (chiavi Clima quando si salva Energia
    e viceversa, billy_entity, chiavi future/sconosciute scritte dalla
    Suite) resta com'era.
    """
    merged = dict(existing or {})
    merged.update(cleaned or {})
    return merged


def imported_energy_keys(config: dict | None) -> list[str]:
    """Chiavi Energia del contratto presenti (import da Indici/Suite)."""
    cfg = config or {}
    return [key for key in ENERGY_CONFIG_KEYS
            if cfg.get(key) not in (None, "")]


# ------------------------------------------------------------- attributi
# Stesse strutture esposte dai sensori Indici Energia: card, plance e
# automazioni che leggono gli attributi continuano a funzionare.

def pun_attributes(data: dict | None, today: dt.date) -> dict:
    data = data or {}
    series = data.get("pun") or []
    if not series:
        return {}
    last = series[-1]
    return {
        "serie_mensile": series,
        "mese": last["mese"],
        "parziale": last["parziale"],
        "giorni_inclusi": last["giorni"],
        "fasce": last.get("fasce", {}),
        "fonte": "GME (MGP, media oraria del mese)",
        "aggiornato": data.get("aggiornato"),
        "errore_aggiornamento": (data.get("errori") or {}).get("pun"),
        "previsione_chiusura": compare.forecast_pun(series, today),
        "confronto": (data.get("confronto") or {}).get("luce"),
        "proposte": (data.get("proposte") or {}).get("luce"),
        "scadenza": (data.get("scadenze") or {}).get("luce"),
        "scadenza_alternativa": (data.get("scadenze") or {}).get(
            "alternativa_luce"),
        **compare.series_stats(series, "valore_kwh"),
        **sources.variations(series, "valore_kwh"),
    }


def psv_attributes(data: dict | None) -> dict:
    data = data or {}
    series = data.get("psv") or []
    if not series:
        return {}
    last = series[-1]
    closed = [s for s in series if not s.get("stima")]
    return {
        "serie_mensile": series,
        "mese": last["mese"],
        "parziale": last["parziale"],
        "stima": bool(last.get("stima")),
        "fonte_mese_corrente": data.get("fonte_mese_corrente", "arera"),
        "ultimo_mese_chiuso": closed[-1] if closed else None,
        "fonte": "ARERA CMEM,m (mesi chiusi); mese corrente stimato",
        "aggiornato": data.get("aggiornato"),
        "errore_aggiornamento": (data.get("errori") or {}).get("psv"),
        "confronto": (data.get("confronto") or {}).get("gas"),
        "proposte": (data.get("proposte") or {}).get("gas"),
        "scadenza": (data.get("scadenze") or {}).get("gas"),
        "scadenza_alternativa": (data.get("scadenze") or {}).get(
            "alternativa_gas"),
        **compare.series_stats(series, "valore_smc"),
        **sources.variations(series, "valore_smc"),
    }


def pun_orario_attributes(data: dict | None, now: dt.datetime) -> dict:
    data = data or {}
    hourly = data.get("pun_orario") or []
    current_start = now.replace(
        minute=0, second=0, microsecond=0, tzinfo=None)
    current = next(
        (i for i in hourly if i.get("inizio") == current_start.isoformat()),
        None,
    )
    tomorrow = (now.date() + dt.timedelta(days=1)).isoformat()
    upcoming = [
        i for i in hourly
        if current and i["inizio"] >= current["inizio"]
    ]
    return {
        "valore_kwh": current["valore_kwh"] if current else None,
        "ora_inizio": current["inizio"] if current else None,
        "fascia": current["fascia"] if current else None,
        "serie_oraria": hourly,
        "domani_disponibile": any(
            i.get("giorno") == tomorrow for i in hourly),
        "dati_fino_a": (
            (dt.datetime.fromisoformat(hourly[-1]["inizio"])
             + dt.timedelta(hours=1)).isoformat() if hourly else None),
        "minimo_prossime_ore": (
            min(upcoming, key=lambda i: i["valore_kwh"])
            if upcoming else None),
        "massimo_prossime_ore": (
            max(upcoming, key=lambda i: i["valore_kwh"])
            if upcoming else None),
        "fonte": "GME (MGP, prezzi orari pubblicati)",
        "aggiornato": data.get("aggiornato"),
        "errore_aggiornamento": (data.get("errori") or {}).get("pun"),
    }


def energy_report_payload(data: dict | None, config: dict | None,
                          now: dt.datetime, avvio: dict | None,
                          consumo_reale: dict | None = None,
                          consumo_reale_gas: dict | None = None) -> dict:
    """Report Energia per websocket/card/Suite (strutture = attributi)."""
    data = data or {}
    pun = data.get("pun") or []
    psv = data.get("psv") or []
    return {
        "module": "energy",
        "disponibile": bool(pun or psv),
        "motivo": None if (pun or psv) else "aggiornamento_in_corso",
        "aggiornato": data.get("aggiornato"),
        "scaricato_il": data.get("scaricato_il"),
        "errori": data.get("errori") or {},
        "fonte_mese_corrente": data.get("fonte_mese_corrente"),
        "pun": {
            "valore_kwh": pun[-1]["valore_kwh"] if pun else None,
            **pun_attributes(data, now.date()),
        },
        "psv": {
            "valore_smc": psv[-1]["valore_smc"] if psv else None,
            **psv_attributes(data),
        },
        "pun_orario": pun_orario_attributes(data, now),
        "costo_avvio": avvio or {},
        "consumo_reale": consumo_reale or {"disponibile": False},
        "consumo_reale_gas": consumo_reale_gas or {"disponibile": False},
        "confronto": data.get("confronto") or {},
        "proposte": data.get("proposte") or {},
        "scadenze": data.get("scadenze") or {},
        "config_keys_present": imported_energy_keys(config),
        "entities": {
            item["key"]: f"{item['platform']}.{item['suggested_object_id']}"
            for item in ENERGY_ENTITIES
        },
        "limits": [
            "PSV mese corrente stimato; mesi chiusi ufficiali ARERA.",
            "Proposte ARERA ordinate per costo totale annuo; penali "
            "recesso attuale incluse solo se inserite nelle opzioni.",
            "Costo avvio: solo materia prima, oneri/imposte esclusi.",
        ],
    }
