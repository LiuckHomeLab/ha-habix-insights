"""Registry moduli Habix Insights.

La piattaforma è generica: ogni modulo dichiara sorgenti configurabili
e riusa core aggregati/proposte/card. Oggi è attivo solo Clima; un
futuro modulo Energia/Prezzi potrà assorbire le funzioni di Indici
Energia senza dipendenze da quella integrazione e senza cambiare il
core. Non registrare moduli non implementati.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ModuleDefinition:
    id: str
    name: str
    description: str
    config_keys: tuple[str, ...]
    card_type: str | None = None


MODULES: tuple[ModuleDefinition, ...] = (
    ModuleDefinition(
        id="climate",
        name="Clima",
        description="Analisi riscaldamento e pompe di calore",
        config_keys=(
            "climate_zones", "boiler_sensor", "heat_pumps",
            "outdoor_entity", "pump_power_sensor", "pump_energy_sensor",
            "pump_power_w", "electricity_price_eur_kwh",
            "electricity_price_entity", "gas_price_eur_smc",
            "gas_price_entity", "sample_interval_min",
        ),
        card_type="custom:habix-insights-climate-card",
    ),
    # Futuri moduli (Energia/Prezzi, Elettrodomestici, Acqua) si
    # registrano qui quando implementati, con le proprie sorgenti
    # esplicite e lo stesso core aggregati/proposte.
)


def modules_payload() -> list[dict]:
    return [
        {"id": m.id, "name": m.name, "description": m.description,
         "config_keys": list(m.config_keys), "card_type": m.card_type}
        for m in MODULES
    ]
