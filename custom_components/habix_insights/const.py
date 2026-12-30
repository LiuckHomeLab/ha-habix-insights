"""Costanti Habix Insights."""

DOMAIN = "habix_insights"
VERSION = "0.1.0"
CARD_URL = "/habix_insights/habix-insights-climate-card.js"

CONF_CLIMATE_ZONES = "climate_zones"
CONF_BOILER_SENSOR = "boiler_sensor"
CONF_HEAT_PUMPS = "heat_pumps"
CONF_OUTDOOR_ENTITY = "outdoor_entity"
CONF_PUMP_POWER_W = "pump_power_w"
CONF_PUMP_POWER_SENSOR = "pump_power_sensor"
CONF_PUMP_ENERGY_SENSOR = "pump_energy_sensor"
CONF_ELECTRICITY_PRICE = "electricity_price_eur_kwh"
CONF_GAS_PRICE = "gas_price_eur_smc"
CONF_ELECTRICITY_PRICE_ENTITY = "electricity_price_entity"
CONF_GAS_PRICE_ENTITY = "gas_price_entity"
CONF_SAMPLE_INTERVAL_MIN = "sample_interval_min"

DEFAULT_PUMP_POWER_W = 1200
DEFAULT_SAMPLE_INTERVAL_MIN = 1

HOURLY_RETENTION_DAYS = 90
DAILY_RETENTION_DAYS = 400
