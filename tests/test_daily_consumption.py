"""Test consumo giornaliero generico: periodo, dedup, fallback."""
import datetime as dt
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "custom_components"))
pkg = types.ModuleType("habix_insights")
pkg.__path__ = [str(ROOT / "custom_components/habix_insights")]
sys.modules.setdefault("habix_insights", pkg)

from habix_insights.daily_consumption import (  # noqa: E402
    daily_summary, merge_daily_records, parse_daily_state,
)

ENTITY = "sensor.fornitore_qualsiasi_consumo_giornaliero"


def test_periodo_dichiara_data_vera_retrodatata():
    record = parse_daily_state(
        ENTITY, "6.405",
        {"unit_of_measurement": "kWh",
         "period_start": "2026-12-29T00:00:00+01:00",
         "period_end": "2026-12-30T00:00:00+01:00"},
        "2026-12-31T07:29:00+01:00")
    assert record["data"] == "2026-12-29"
    assert record["kwh"] == 6.405
    assert record["base_data"] == "periodo"


def test_fallback_giorno_precedente_dichiarato():
    record = parse_daily_state(
        ENTITY, "8,5", {"unit_of_measurement": "kWh"},
        "2026-12-31T07:29:00+01:00")
    assert record["data"] == "2026-12-30"
    assert record["base_data"] == "giorno_precedente"


def test_rifiuta_unita_periodo_lungo_e_valori_assurdi():
    assert parse_daily_state(
        ENTITY, "6", {"unit_of_measurement": "W"},
        "2026-12-31T07:00:00+01:00") is None
    assert parse_daily_state(
        ENTITY, "180", {"unit_of_measurement": "kWh",
                        "period_start": "2026-12-01T00:00:00+01:00",
                        "period_end": "2026-12-31T00:00:00+01:00"},
        "2026-12-31T07:00:00+01:00") is None
    assert parse_daily_state(
        ENTITY, "unavailable", {}, "2026-12-31T07:00:00+01:00") is None
    assert parse_daily_state(
        ENTITY, "-1", {}, "2026-12-31T07:00:00+01:00") is None


def test_dedup_correzione_e_cambio_fornitore():
    first = parse_daily_state(
        ENTITY, "6.0",
        {"period_start": "2026-12-29T00:00:00+01:00",
         "period_end": "2026-12-30T00:00:00+01:00"},
        "2026-12-31T07:00:00+01:00")
    store, stats = merge_daily_records({}, [first, first])
    assert stats == {"nuovi": 1, "aggiornati": 0, "invariati": 1}
    corrected = dict(first, kwh=6.405)
    store, stats = merge_daily_records(store, [corrected])
    assert stats["aggiornati"] == 1
    assert store["2026-12-29"][ENTITY]["kwh"] == 6.405
    other = parse_daily_state(
        "sensor.altro_fornitore_giorno", "7.0",
        {"period_start": "2026-12-30T00:00:00+01:00",
         "period_end": "2026-12-31T00:00:00+01:00"},
        "2027-01-01T07:00:00+01:00")
    store, stats = merge_daily_records(store, [other])
    assert stats["nuovi"] == 1
    assert set(store) == {"2026-12-29", "2026-12-30"}


def test_riepilogo_media_mese_costo_e_base_dati():
    records = []
    for i in range(30):
        day = dt.date(2026, 12, 1) + dt.timedelta(days=i)
        records.append({
            "data": day.isoformat(), "kwh": 10.0, "entita": ENTITY,
            "base_data": "periodo", "periodo_inizio": None,
            "periodo_fine": None})
    store, _ = merge_daily_records({}, records)
    summary = daily_summary(
        store, dt.date(2026, 12, 31), price_eur_kwh=0.15,
        fee_eur_month=6.0, entity_id=ENTITY)
    assert summary["disponibile"] is True
    assert summary["media_giornaliera_30g_kwh"] == 10.0
    assert summary["mese_kwh_registrati"] == 300.0
    assert summary["consumo_mensile_stimato_kwh"] == 310.0
    assert summary["consumo_annuale_stimato_kwh"] == 3650.0
    assert summary["costo_mensile_stimato_eur"] == 52.5
    assert "media ultimi 30 giorni" in summary["base_dati"]


def test_senza_sorgente_nessun_dato_inventato():
    assert daily_summary({}, dt.date(2026, 12, 31)) == {
        "disponibile": False, "entita": None, "motivo": "non_configurata"}


def test_nessun_fornitore_hardcoded_nel_codice():
    forbidden = ("octopus", "kraken", "amphio")
    for path in (ROOT / "custom_components/habix_insights").rglob("*"):
        if path.suffix in (".py", ".js", ".json", ".yaml"):
            text = path.read_text(encoding="utf-8").lower()
            for word in forbidden:
                assert word not in text, f"{word} in {path.name}"


def test_gas_smc_periodo_dedup_correzione_e_riepilogo():
    rec = parse_daily_state(
        "sensor.gas_giorno", "4,2",
        {"unit_of_measurement": "Smc",
         "period_start": "2026-12-29T00:00:00+01:00",
         "period_end": "2026-12-30T00:00:00+01:00"},
        "2026-12-31T07:00:00+01:00", kind="gas")
    assert rec["data"] == "2026-12-29" and rec["smc"] == 4.2
    assert parse_daily_state(
        "sensor.gas_giorno", "4", {"unit_of_measurement": "kWh"},
        "2026-12-31T07:00:00+01:00", kind="gas") is None
    records = []
    for i in range(10):
        day = dt.date(2026, 12, 20) + dt.timedelta(days=i)
        records.append(parse_daily_state(
            "sensor.gas_giorno", "5",
            {"unit_of_measurement": "m³",
             "period_start": f"{day.isoformat()}T00:00:00+01:00",
             "period_end": f"{(day + dt.timedelta(days=1)).isoformat()}"
                           "T00:00:00+01:00"},
            "2026-12-31T07:00:00+01:00", kind="gas"))
    store, _ = merge_daily_records({}, records + records)
    summary = daily_summary(store, dt.date(2026, 12, 31),
                            price_eur_kwh=0.8, fee_eur_month=5,
                            entity_id="sensor.gas_giorno", kind="gas")
    assert summary["giorni_registrati"] == 10
    assert summary["ultimo_smc"] == 5
    assert summary["consumo_mensile_stimato_smc"] == 155.0
    assert summary["consumo_annuale_stimato_smc"] == 1825.0
    assert summary["unita"] == "Smc"
