"""Compatibilità migrazione Indici Energia -> Habix Insights Energia.

Chiavi opzioni verbatim (contratto con pagina Suite), entity_id
suggeriti indici_energia_*, unique_id distinti habix_insights_,
normalizzazione config importata, preservazione chiavi nascoste,
report websocket e regole selettori del config flow.
"""
import datetime as dt
import json
import pathlib
import re
import sys
import types

ROOT = pathlib.Path(__file__).parents[1]
PKG = ROOT / "custom_components" / "habix_insights"
sys.path.insert(0, str(ROOT / "custom_components"))
pkg = types.ModuleType("habix_insights")
pkg.__path__ = [str(PKG)]
sys.modules.setdefault("habix_insights", pkg)

from habix_insights.const import ENERGY_CONFIG_KEYS, ENERGY_OPTIONAL_KEYS  # noqa: E402
from habix_insights.energy_module import (  # noqa: E402
    ENERGY_ENTITIES,
    clean_energy_input,
    energy_configured,
    energy_report_payload,
    energy_unique_id,
    imported_energy_keys,
    merge_preserving_hidden,
    normalize_energy_config,
)
from habix_insights.modules import MODULES, modules_payload  # noqa: E402

# Contratto condiviso con la pagina Suite: nomi chiave verbatim.
CONTRACT_KEYS = {
    "prezzo_luce", "quota_luce", "quota_indicizzata_luce",
    "consumo_luce_kwh", "spread_luce", "prezzo_gas", "quota_gas",
    "quota_indicizzata_gas", "consumo_gas_smc", "spread_gas",
    "scadenza_tariffa_luce", "scadenza_tariffa_gas",
    "consumo_luce_entity", "consumo_gas_entity",
    "anticipo_scadenza_giorni", "notify_service", "tipo_tariffa_luce",
    "tipo_tariffa_gas", "scadenza_alternativa_luce",
    "scadenza_alternativa_gas", "comune", "cap",
    "consumo_annuo_luce_kwh", "consumo_annuo_gas_smc",
    "proposte_arera_attive", "tipo_proposte",
    "soglia_risparmio_proposte_eur", "penale_recesso_luce_eur",
    "penale_recesso_gas_eur", "potenza_avvio_w", "durata_avvio_minuti",
    "ore_confronto_avvio", "billy_entity", "months",
    "consumo_giornaliero_luce_entity", "consumo_giornaliero_gas_entity",
}
CLIMATE_KEYS = {
    "climate_zones", "boiler_sensor", "heat_pumps", "outdoor_entity",
    "pump_power_sensor", "pump_energy_sensor", "pump_power_w",
    "electricity_price_eur_kwh", "electricity_price_entity",
    "gas_price_eur_smc", "gas_price_entity", "sample_interval_min",
}


def test_chiavi_energia_verbatim_contratto_suite():
    assert set(ENERGY_CONFIG_KEYS) == CONTRACT_KEYS
    assert len(ENERGY_CONFIG_KEYS) == len(CONTRACT_KEYS) == 36
    # billy_entity è nel contratto ma non nel form (storica, preservata).
    assert "billy_entity" not in ENERGY_OPTIONAL_KEYS
    assert set(ENERGY_OPTIONAL_KEYS) < CONTRACT_KEYS


def test_registry_moduli_clima_ed_energia():
    by_id = {m.id: m for m in MODULES}
    assert set(by_id) == {"climate", "energy"}
    assert set(by_id["climate"].config_keys) == CLIMATE_KEYS
    assert set(by_id["energy"].config_keys) == CONTRACT_KEYS
    assert by_id["energy"].card_type == "custom:habix-insights-energy-card"
    payload = modules_payload()
    assert [m["id"] for m in payload] == ["climate", "energy"]


def test_entity_suggeriti_e_unique_id_convivenza():
    suggested = {e["suggested_object_id"] for e in ENERGY_ENTITIES}
    assert suggested == {
        "indici_energia_pun_mensile", "indici_energia_psv_mensile",
        "indici_energia_pun_orario",
        "indici_energia_costo_avvio_elettrodomestico",
        "indici_energia_scadenza_luce_giorni",
        "indici_energia_scadenza_gas_giorni",
        "indici_energia_cambio_luce", "indici_energia_cambio_gas",
        "indici_energia_scadenza_luce", "indici_energia_scadenza_gas",
    }
    # unique_id distinti da Indici ({entry_id}_{key}) con prefisso.
    for entity in ENERGY_ENTITIES:
        uid = energy_unique_id("ENTRY", entity["key"])
        assert uid == f"habix_insights_ENTRY_{entity['key']}"
        assert uid != f"ENTRY_{entity['key']}"
    # I file piattaforma usano davvero mappa/prefisso dichiarati.
    sensor = (PKG / "sensor.py").read_text()
    binary = (PKG / "binary_sensor.py").read_text()
    for oid in suggested:
        assert oid in sensor or oid in binary or "_scadenza_" in oid \
            or "_cambio_" in oid, oid
    assert "energy_unique_id(" in sensor and "energy_unique_id(" in binary


def test_normalize_import_indici_e_suite():
    imported = {
        "prezzo_luce": "0,1496", "spread_gas": "0.045", "cap": 37060,
        "comune": "  Mozzecane ", "months": "24",
        "scadenza_tariffa_luce": dt.date(2027, 1, 31),
        "proposte_arera_attive": "false", "tipo_tariffa_gas": "indicizzata",
        "tipo_tariffa_luce": "sbagliato", "billy_entity": "sensor.billy",
        "climate_zones": ["climate.sala"], "chiave_sconosciuta": 1,
        "notify_service": "", "quota_luce": "non-numero",
    }
    cfg = normalize_energy_config(imported)
    assert cfg["prezzo_luce"] == 0.1496
    assert cfg["spread_gas"] == 0.045
    assert cfg["cap"] == "37060" and cfg["comune"] == "Mozzecane"
    assert cfg["months"] == 24
    assert cfg["scadenza_tariffa_luce"] == "2027-01-31"
    assert cfg["proposte_arera_attive"] is False
    assert cfg["tipo_tariffa_gas"] == "indicizzata"
    assert "tipo_tariffa_luce" not in cfg  # mai inventato/corretto a caso
    assert cfg["billy_entity"] == "sensor.billy"  # nascosta preservata
    assert cfg["climate_zones"] == ["climate.sala"]
    assert cfg["chiave_sconosciuta"] == 1
    assert "notify_service" not in cfg and "quota_luce" not in cfg
    assert energy_configured(imported) is True
    assert energy_configured({}) is False
    assert "prezzo_luce" in imported_energy_keys(imported)


def test_clean_e_preservazione_chiavi_nascoste():
    cleaned = clean_energy_input({
        "months": "12", "prezzo_luce": 0.15, "comune": " Mozzecane ",
        "ore_confronto_avvio": 99, "anticipo_scadenza_giorni": None,
    })
    assert cleaned["months"] == 12
    assert cleaned["prezzo_luce"] == 0.15
    assert cleaned["comune"] == "Mozzecane"
    assert cleaned["ore_confronto_avvio"] == 48  # clamp come Indici
    assert cleaned["anticipo_scadenza_giorni"] == 30
    # Opzionali vuoti = None esplicito (cancellare cancella davvero).
    assert cleaned["spread_luce"] is None
    assert cleaned["notify_service"] is None
    assert "billy_entity" not in cleaned
    existing = {
        "climate_zones": ["climate.sala"], "billy_entity": "sensor.billy",
        "chiave_suite_futura": {"x": 1}, "prezzo_luce": 0.99,
    }
    merged = merge_preserving_hidden(existing, cleaned)
    assert merged["climate_zones"] == ["climate.sala"]
    assert merged["billy_entity"] == "sensor.billy"
    assert merged["chiave_suite_futura"] == {"x": 1}
    assert merged["prezzo_luce"] == 0.15


def test_config_flow_selettori_e_sezione_energia():
    flow = (PKG / "config_flow.py").read_text()
    # Tutte le chiavi del contratto tranne billy (nascosta) sono nel
    # form; billy non viene toccata dal salvataggio.
    for key in CONTRACT_KEYS - {"billy_entity"}:
        assert f'"{key}"' in (PKG / "const.py").read_text(), key
    assert "clean_energy_input" in flow
    assert "merge_preserving_hidden" in flow
    # EntitySelector opzionale senza default="".
    assert 'default=""' not in flow
    assert "suggested_value" in flow
    # NumberSelector: step "any" per i decimali, mai step < 0.001.
    steps = re.findall(r"_number\([^)]*?,\s*([0-9.]+|\"any\")\s*[,)]", flow)
    assert steps, "nessuno step trovato"
    for step in steps:
        assert step == '"any"' or float(step) >= 0.001, step
    assert '_num_any' in flow and '"any"' in flow
    # Etichette form per ogni campo (12 Clima + 34 Energia).
    for name in ("strings.json", "translations/it.json",
                 "translations/en.json"):
        data = json.loads((PKG / name).read_text())
        labels = data["config"]["step"]["user"]["data"]
        assert len(labels) == 47, (name, len(labels))
        assert set(labels) == CLIMATE_KEYS | (CONTRACT_KEYS - {"billy_entity"})
        assert data["options"]["step"]["init"]["data"].keys() == labels.keys()


def test_websocket_energy_report_async_response():
    ws = (PKG / "websocket.py").read_text()
    assert '"habix_insights/energy_report"' in ws
    assert '"habix_insights/climate_report"' in ws
    # Ogni handler async avvolto in async_response (regola HA panel).
    assert ws.count("@websocket_api.async_response") == 2
    assert ws.count("async def _") == 2


def test_report_payload_strutture_sensori():
    data = {
        "pun": [{"mese": "2026-11", "valore_kwh": 0.12, "parziale": False,
                 "giorni": 30, "fasce": {"F1": 0.13}},
                {"mese": "2026-12", "valore_kwh": 0.14, "parziale": True,
                 "giorni": 20, "fasce": {}, "giornaliero": []}],
        "psv": [{"mese": "2026-12", "valore_smc": 0.9, "parziale": True,
                 "stima": True}],
        "pun_orario": [{"inizio": "2026-12-30T21:00:00",
                        "giorno": "2026-12-30", "ora": 21,
                        "fascia": "F2", "valore_kwh": 0.2}],
        "confronto": {"luce": {"disponibile": True}, "gas": {}},
        "proposte": {"luce": {"proposte": []}, "gas": {}},
        "scadenze": {"luce": None, "gas": None},
        "aggiornato": "2026-12-30", "errori": {},
    }
    report = energy_report_payload(
        data, {"prezzo_luce": 0.15, "comune": "Mozzecane"},
        dt.datetime(2026, 12, 30, 21, 30),
        {"disponibile": True, "costo_ora_eur": 0.3})
    assert report["disponibile"] is True
    assert report["pun"]["valore_kwh"] == 0.14
    assert report["pun"]["serie_mensile"] == data["pun"]
    assert report["pun"]["confronto"] == {"disponibile": True}
    assert report["psv"]["valore_smc"] == 0.9
    assert report["pun_orario"]["valore_kwh"] == 0.2
    assert report["costo_avvio"]["costo_ora_eur"] == 0.3
    assert report["entities"]["pun_mensile"] == \
        "sensor.indici_energia_pun_mensile"
    assert report["config_keys_present"] == ["prezzo_luce", "comune"]
    empty = energy_report_payload(None, {}, dt.datetime(2026, 12, 30), None)
    assert empty["disponibile"] is False
    assert empty["motivo"] == "aggiornamento_in_corso"


def test_coordinator_store_proprio_e_servizio():
    coord = (PKG / "energy_coordinator.py").read_text()
    assert 'f"{DOMAIN}_energy_cache"' in coord
    assert "indici_energia.cache" not in coord
    assert "normalize_energy_config" in coord
    init = (PKG / "__init__.py").read_text()
    assert 'SERVICE_COSTO_AVVIO = "costo_avvio"' in init
    assert "Platform.BINARY_SENSOR" in init
    assert "_async_energy_first_refresh" in init
