"""Registry moduli Habix Insights.

La piattaforma è generica: ogni modulo dichiara le proprie chiavi di
configurazione esplicite e riusa core aggregati/proposte/card.
Moduli attivi: Clima ed Energia/Prezzi (quest'ultimo migrato da
Indici Energia 0.6.6 nella 0.2.0, con chiavi opzioni verbatim per
compatibilità con configurazioni esistenti e pagina Suite).
Non registrare moduli non implementati.
"""

from __future__ import annotations

from dataclasses import dataclass

from .const import ENERGY_CONFIG_KEYS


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
    ModuleDefinition(
        id="energy",
        name="Energia/Prezzi",
        description=(
            "PUN/PSV, confronto fisso/indicizzato luce e gas, proposte "
            "ARERA a costo totale annuo, scadenze e costo avvio "
            "elettrodomestico (migrato da Indici Energia)"
        ),
        # Chiavi verbatim Indici Energia: contratto di compatibilità
        # con configurazioni esistenti e pagina Suite.
        config_keys=ENERGY_CONFIG_KEYS,
        card_type="custom:habix-insights-energy-card",
    ),
    # Futuri moduli (Elettrodomestici, Acqua) si registrano qui quando
    # implementati, con le proprie sorgenti esplicite.
)


def modules_payload() -> list[dict]:
    return [
        {"id": m.id, "name": m.name, "description": m.description,
         "config_keys": list(m.config_keys), "card_type": m.card_type}
        for m in MODULES
    ]
