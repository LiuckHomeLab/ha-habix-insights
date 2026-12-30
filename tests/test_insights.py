"""Test offline Habix Insights: aggregati, proposte, modulo Clima."""
import pathlib
import sys
import types
from datetime import date

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "custom_components"))
pkg = types.ModuleType("habix_insights")
pkg.__path__ = [str(ROOT / "custom_components/habix_insights")]
sys.modules["habix_insights"] = pkg

from habix_insights.aggregates import (  # noqa: E402
    add_sample, daily_series, date_range, empty_bucket, hourly_series,
    merge_buckets, prune, summarize,
)
from habix_insights.climate_module import climate_snapshot  # noqa: E402
from habix_insights.proposals import climate_proposals  # noqa: E402


def snap(boiler=True, zone_active=True, pump_active=True, temp=17.0):
    return {
        "boiler_active": boiler, "outdoor": 5.0,
        "zones": [{"id": "climate.sala", "name": "Sala",
                   "active": zone_active, "current": temp, "target": 20.0},
                  {"id": "climate.bagno", "name": "Bagno",
                   "active": False, "current": 19.0, "target": 19.0}],
        "pumps": [{"id": "climate.p1", "name": "Pompa P1",
                   "active": pump_active, "current": 18.0, "target": 24.0}],
        "pump_energy_delta_kwh": 0.02, "pump_power_w": 900,
    }


# Aggregati: minuti, cicli solo su transizione off->on, sovrapposizione.
bucket = empty_bucket()
prev = add_sample(bucket, snap(boiler=False, zone_active=False,
                               pump_active=False), 0, {})
prev = add_sample(bucket, snap(), 30, prev)
prev = add_sample(bucket, snap(temp=18.0), 30, prev)
prev = add_sample(bucket, snap(boiler=False, zone_active=False,
                               pump_active=False), 30, prev)
prev = add_sample(bucket, snap(), 30, prev)
summary = summarize(bucket, pump_power_w=1200, electricity_price=0.25)
assert summary["boiler_minutes"] == 90 and summary["boiler_cycles"] == 2
assert summary["overlap_minutes"] == 90
assert summary["zones"][0]["name"] == "Sala"
assert summary["zones"][0]["active_minutes"] == 90
assert summary["zones"][0]["cycles"] == 2
assert summary["zones"][0]["share_pct"] == 100
assert summary["pump_kwh_measured"] == 0.08
assert summary["pump_power_avg_w"] == 900
assert summary["outdoor_avg"] == 5.0
print("aggregates ok")

# Merge + serie giornaliere/orarie + intervalli.
daily = {"2026-12-30": bucket}
series = daily_series(daily, date(2026, 12, 29), date(2026, 12, 30))
assert [s["has_data"] for s in series] == [False, True]
assert summarize(merge_buckets([bucket, bucket]))["boiler_minutes"] == 180
hourly = hourly_series({"2026-12-30T19": bucket}, date(2026, 12, 30))
assert hourly[19]["boiler_minutes"] == 90
assert hourly[19]["zones"]["climate.sala"]["temp_avg"] is not None
assert date_range("7d", date(2026, 12, 30)) == (date(2026, 12, 24),
                                                  date(2026, 12, 30))
assert date_range("custom", date(2026, 12, 30),
                  "2026-12-30", "2026-12-01")[0] == date(2026, 12, 1)
assert date_range("custom", date(2026, 12, 30), "x", "y") == (
    date(2026, 12, 30), date(2026, 12, 30))
store = {"hourly": {"2026-01-01T00": {}}, "daily": {"2025-01-01": {}}}
prune(store, date(2026, 12, 30), 90, 400)
assert store["hourly"] == {} and store["daily"] == {}
print("ranges ok")

# Proposte: raccolta dati, zona dominante, target irraggiungibile.
props = climate_proposals(summary, days_with_data=1, period_days=1)
assert props[0]["kind"] == "collecting"
big = {
    "minutes_observed": 7 * 24 * 60, "boiler_hours": 40,
    "overlap_minutes": 300, "outdoor_avg": 12.0, "pump_minutes": 600,
    "zones": [{"name": "Seminterrato", "active_minutes": 1800,
               "active_hours": 30, "share_pct": 75, "cycles": 30,
               "gap_avg": 1.5, "below_minutes": 900}],
    "pumps": [{"name": "P1", "active_minutes": 600}],
}
kinds = [p["kind"] for p in climate_proposals(
    big, days_with_data=7, period_days=7)]
assert "dominant_zone" in kinds and "unreachable_target" in kinds
assert "overlap" in kinds and "mild_weather" in kinds
print("proposals ok")


# Modulo Clima: hvac_action, fallback, unavailable, unità Wh/kW.
class FakeStates:
    def __init__(self, states):
        self._states = states

    def get(self, entity_id):
        return self._states.get(entity_id)


def state(value, **attrs):
    return types.SimpleNamespace(state=value, attributes=attrs)


hass = types.SimpleNamespace(states=FakeStates({
    "climate.zona": state("heat", friendly_name="Zona",
                          current_temperature=17, temperature=20,
                          hvac_action="idle"),
    "climate.zona2": state("heat", friendly_name="Zona2",
                           current_temperature=17, temperature=20),
    "climate.pompa": state("heat", friendly_name="Pompa",
                           current_temperature=18, temperature=24),
    "binary_sensor.caldaia": state("on"),
    "weather.meteo": state("rainy", temperature=5.5),
    "sensor.potenza": state("1.2", unit_of_measurement="kW"),
    "sensor.energia": state("5000", unit_of_measurement="Wh"),
}))
snapshot = climate_snapshot(hass, {
    "climate_zones": ["climate.zona", "climate.zona2", "climate.manca"],
    "heat_pumps": ["climate.pompa"],
    "boiler_sensor": "binary_sensor.caldaia",
    "outdoor_entity": "weather.meteo",
    "pump_power_sensor": "sensor.potenza",
    "pump_energy_sensor": "sensor.energia",
})
assert snapshot["zones"][0]["active"] is False  # idle nonostante heat
assert snapshot["zones"][1]["active"] is True   # fallback sotto target
assert snapshot["zones"][2]["active"] is None   # mancante = ignoto
assert snapshot["pumps"][0]["active"] is True
assert snapshot["boiler_active"] is True and snapshot["outdoor"] == 5.5
assert snapshot["pump_power_w"] == 1200
assert snapshot["pump_energy_total_kwh"] == 5.0
print("climate module ok")
