"""Test offline recupero storico Clima dal recorder (stati fittizi)."""
import pathlib
import sys
import types
from datetime import datetime, timedelta, timezone

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "custom_components"))
pkg = types.ModuleType("habix_insights")
pkg.__path__ = [str(ROOT / "custom_components/habix_insights")]
sys.modules["habix_insights"] = pkg

from habix_insights.aggregates import empty_bucket, summarize  # noqa: E402
from habix_insights.backfill import (  # noqa: E402
    build_backfill_buckets, merge_backfill,
)

TZ = timezone(timedelta(hours=1))
T0 = datetime(2026, 12, 28, 8, 0, tzinfo=TZ)


def st(entity, state, when, **attrs):
    return {"entity_id": entity, "state": state, "attributes": attrs,
            "last_changed": when}


CONFIG = {
    "climate_zones": ["climate.sala"],
    "heat_pumps": ["climate.p1"],
    "boiler_sensor": "binary_sensor.caldaia",
    "outdoor_entity": "weather.meteo",
}
NAMES = {"climate.sala": "Sala/Cucina", "climate.p1": "Piano terra"}

# Zona in riscaldamento 08:00-09:00 (hvac_action), poi idle; caldaia
# on 08:00-08:30; pompa heat senza hvac_action 08:30-09:30 (fallback);
# meteo 5 °C. Refresh orari per non cadere nella regola anti-gap.
history = {"climate.sala": [], "climate.p1": [],
           "binary_sensor.caldaia": [], "weather.meteo": []}
for h in range(0, 4):
    t = T0 + timedelta(hours=h)
    history["climate.sala"].append(st(
        "climate.sala", "heat", t, current_temperature=18.0 + h * 0.5,
        temperature=20.0,
        hvac_action="heating" if h == 0 else "idle",
        friendly_name="Gateway piano terra Sala/Cucina"))
    history["climate.p1"].append(st(
        "climate.p1", "heat" if h in (0, 1) else "off", t,
        current_temperature=19.0, temperature=24.0))
    history["binary_sensor.caldaia"].append(st(
        "binary_sensor.caldaia", "on" if h == 0 else "off", t))
    history["weather.meteo"].append(st(
        "weather.meteo", "cloudy", t, temperature=5.0))
# Pompa accesa solo dalle 08:30: stato intermedio.
history["climate.p1"].insert(1, st(
    "climate.p1", "off", T0 + timedelta(minutes=0),
    current_temperature=19.0, temperature=24.0))
history["climate.p1"][0] = st(
    "climate.p1", "off", T0, current_temperature=19.0, temperature=24.0)
history["climate.p1"].insert(2, st(
    "climate.p1", "heat", T0 + timedelta(minutes=30),
    current_temperature=19.0, temperature=24.0))
history["binary_sensor.caldaia"].insert(1, st(
    "binary_sensor.caldaia", "off", T0 + timedelta(minutes=30)))

built = build_backfill_buckets(
    history, CONFIG, NAMES, T0 - timedelta(days=30),
    T0 + timedelta(hours=2))
assert built["samples"] == 24, built["samples"]  # 2 ore ogni 5 min
assert built["first_at"] == T0
day = summarize(built["daily"]["2026-12-28"], pump_power_w=1200)
assert day["boiler_minutes"] == 30, day
assert day["zones"][0]["name"] == "Sala/Cucina"  # nome leggibile
assert day["zones"][0]["active_minutes"] == 60, day["zones"]
assert day["pumps"][0]["active_minutes"] == 90, day["pumps"]  # 08:30-10:00
assert day["overlap_minutes"] == 0, day  # caldaia finisce 08:30
assert day["outdoor_avg"] == 5.0
assert set(built["hourly"]) == {"2026-12-28T08", "2026-12-28T09"}
print("backfill buckets ok")

# Gap: ultimo stato 3 giorni prima del campione -> ignoto, niente minuti.
old = {"climate.sala": [st("climate.sala", "heat", T0,
                           current_temperature=18.0, temperature=20.0,
                           hvac_action="heating")]}
built_gap = build_backfill_buckets(
    old, CONFIG, NAMES, T0, T0 + timedelta(days=3))
gap_day = summarize(built_gap["daily"]["2026-12-31"])
assert gap_day["zones"] == [] or \
    gap_day["zones"][0]["active_minutes"] == 0, gap_day
# Solo le prime 12 ore sono attribuite, non 3 giorni inventati.
total_active = sum(
    summarize(b)["zones"][0]["active_minutes"]
    for b in built_gap["daily"].values() if summarize(b)["zones"])
assert total_active == 12 * 60 + 5, total_active  # +campione a 12h esatte
print("backfill gap ok")

# Unavailable: nessun minuto attivo né temperatura.
unav = {"climate.sala": [st("climate.sala", "unavailable", T0),
                         st("climate.sala", "unavailable",
                            T0 + timedelta(hours=1))]}
built_unav = build_backfill_buckets(
    unav, CONFIG, NAMES, T0, T0 + timedelta(hours=2))
unav_day = summarize(built_unav["daily"]["2026-12-28"])
assert unav_day["zones"][0]["active_minutes"] == 0
assert unav_day["zones"][0]["temp_avg"] is None
print("backfill unavailable ok")

# Merge senza doppi conteggi: bucket live dell'ora di confine intatto,
# giorno di confine sommato solo per i minuti precedenti.
data = {"hourly": {"2026-12-28T10": empty_bucket()},
        "daily": {"2026-12-28": empty_bucket()}}
data["hourly"]["2026-12-28T10"]["boiler_minutes"] = 7.0
data["daily"]["2026-12-28"]["boiler_minutes"] = 7.0
merge_backfill(data, built, end=T0 + timedelta(hours=2))
assert data["hourly"]["2026-12-28T10"]["boiler_minutes"] == 7.0
assert data["daily"]["2026-12-28"]["boiler_minutes"] == 37.0
# Secondo merge identico degli orari: le ore recuperate non si
# sovrascrivono/sommano (idempotenza lato orari; il flag persistente
# nel manager impedisce comunque il secondo recupero).
merge_backfill(data, built, end=T0 + timedelta(hours=2))
assert summarize(data["hourly"]["2026-12-28T08"])["boiler_minutes"] == 30
print("backfill merge ok")
print("ALL BACKFILL TESTS OK")
