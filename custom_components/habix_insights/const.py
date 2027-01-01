"""Costanti Habix Insights (moduli Clima ed Energia/Prezzi)."""

DOMAIN = "habix_insights"
VERSION = "0.3.15"
CARD_URL = "/habix_insights/habix-insights-climate-card.js"
ENERGY_CARD_URL = "/habix_insights/habix-insights-energy-card.js"
CARD_URLS = (CARD_URL, ENERGY_CARD_URL)
PANEL_URL = "/habix_insights/habix-insights-panel.js"
PANEL_ELEMENT = f"habix-insights-panel-{VERSION.replace('.', '-')}"
PANEL_URL_PATH = "habix-insights"
PANEL_TITLE = "Habix Insights"
PANEL_ICON = "mdi:chart-line"

# --- Modulo Clima (chiavi invariate dalla 0.1.0) ---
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
CONF_STOVE_ZONE = "stove_zone_entity"
CONF_STOVE_RISE = "stove_rise_c_30min"
DEFAULT_STOVE_RISE_C = 0.5

DEFAULT_PUMP_POWER_W = 1200
DEFAULT_SAMPLE_INTERVAL_MIN = 1

HOURLY_RETENTION_DAYS = 90
DAILY_RETENTION_DAYS = 400

# --- Modulo Energia/Prezzi (migrato da Indici Energia 0.6.6) ---
# CONTRATTO DI COMPATIBILITÀ: i nomi chiave qui sotto riusano VERBATIM
# quelli di Indici Energia, così una configurazione esistente è
# importabile senza rinomine e la pagina Suite può editarle con gli
# stessi nomi. Non rinominare senza migrazione guidata.
CONF_MONTHS = "months"
DEFAULT_MONTHS = 24
MONTH_CHOICES = [12, 24, 36]

CONF_PREZZO_LUCE = "prezzo_luce"            # €/kWh fisso attuale
CONF_QUOTA_LUCE = "quota_luce"              # €/mese
CONF_QUOTA_IND_LUCE = "quota_indicizzata_luce"
CONF_CONSUMO_LUCE = "consumo_luce_kwh"      # kWh/mese tipici
CONF_SPREAD_LUCE = "spread_luce"            # spread indicizzato tipico
CONF_PREZZO_GAS = "prezzo_gas"              # €/Smc fisso attuale
CONF_QUOTA_GAS = "quota_gas"
CONF_QUOTA_IND_GAS = "quota_indicizzata_gas"
CONF_CONSUMO_GAS = "consumo_gas_smc"        # Smc/mese tipici
CONF_SPREAD_GAS = "spread_gas"
CONF_SCADENZA_LUCE = "scadenza_tariffa_luce"  # data ISO opzionale
CONF_SCADENZA_GAS = "scadenza_tariffa_gas"    # data ISO opzionale
CONF_CONSUMO_LUCE_ENTITY = "consumo_luce_entity"  # sensore kWh/mese
CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY = (
    "consumo_giornaliero_luce_entity")  # sensore kWh/giorno, generico
CONF_CONSUMO_GAS_ENTITY = "consumo_gas_entity"    # sensore Smc/mese
CONF_CONSUMO_GIORNALIERO_GAS_ENTITY = (
    "consumo_giornaliero_gas_entity")  # sensore Smc/giorno, generico
CONF_ANTICIPO_SCADENZA = "anticipo_scadenza_giorni"
CONF_NOTIFY = "notify_service"              # es. notify.famiglia, vuoto = nessuna
CONF_TIPO_TARIFFA_LUCE = "tipo_tariffa_luce"  # "fissa" | "indicizzata"
CONF_TIPO_TARIFFA_GAS = "tipo_tariffa_gas"
CONF_SCADENZA_ALT_LUCE = "scadenza_alternativa_luce"
CONF_SCADENZA_ALT_GAS = "scadenza_alternativa_gas"
# Proposte cambio offerta da Open Data Portale Offerte (ARERA/Acquirente
# Unico): nessun comune/consumo personale di default.
CONF_COMUNE = "comune"
CONF_CAP = "cap"
CONF_CONSUMO_ANNUO_LUCE = "consumo_annuo_luce_kwh"
CONF_CONSUMO_ANNUO_GAS = "consumo_annuo_gas_smc"
CONF_PROPOSTE_ATTIVE = "proposte_arera_attive"
CONF_TIPO_PROPOSTE = "tipo_proposte"  # tutte | fisse | indicizzate
CONF_SOGLIA_PROPOSTE = "soglia_risparmio_proposte_eur"
CONF_PENALE_LUCE = "penale_recesso_luce_eur"
CONF_PENALE_GAS = "penale_recesso_gas_eur"
PROPOSTE_TUTTE = "tutte"
PROPOSTE_FISSE = "fisse"
PROPOSTE_INDICIZZATE = "indicizzate"
DEFAULT_PROPOSTE_ATTIVE = True
DEFAULT_TIPO_PROPOSTE = PROPOSTE_TUTTE
DEFAULT_SOGLIA_PROPOSTE = 0
CONF_POTENZA_AVVIO = "potenza_avvio_w"        # W medi del ciclo
CONF_DURATA_AVVIO = "durata_avvio_minuti"     # durata del ciclo
CONF_ORE_CONFRONTO_AVVIO = "ore_confronto_avvio"
TARIFFA_FISSA = "fissa"
TARIFFA_INDICIZZATA = "indicizzata"
DEFAULT_ORE_CONFRONTO_AVVIO = 24
# Chiave storica Indici Energia: Billy non espone il prezzo della
# materia prima, quindi non è letta. A differenza di Indici (che la
# cancellava al salvataggio), qui viene PRESERVATA se presente nelle
# opzioni importate: le chiavi nascoste non si perdono nei salvataggi.
CONF_BILLY_ENTITY = "billy_entity"

DEFAULT_ANTICIPO_SCADENZA = 30

# Tutte le chiavi opzioni Energia del contratto di compatibilità.
ENERGY_CONFIG_KEYS = (
    CONF_PREZZO_LUCE, CONF_QUOTA_LUCE, CONF_QUOTA_IND_LUCE,
    CONF_CONSUMO_LUCE, CONF_SPREAD_LUCE,
    CONF_PREZZO_GAS, CONF_QUOTA_GAS, CONF_QUOTA_IND_GAS,
    CONF_CONSUMO_GAS, CONF_SPREAD_GAS,
    CONF_SCADENZA_LUCE, CONF_SCADENZA_GAS,
    CONF_CONSUMO_LUCE_ENTITY, CONF_CONSUMO_GAS_ENTITY,
    CONF_ANTICIPO_SCADENZA, CONF_NOTIFY,
    CONF_TIPO_TARIFFA_LUCE, CONF_TIPO_TARIFFA_GAS,
    CONF_SCADENZA_ALT_LUCE, CONF_SCADENZA_ALT_GAS,
    CONF_COMUNE, CONF_CAP,
    CONF_CONSUMO_ANNUO_LUCE, CONF_CONSUMO_ANNUO_GAS,
    CONF_PROPOSTE_ATTIVE, CONF_TIPO_PROPOSTE, CONF_SOGLIA_PROPOSTE,
    CONF_PENALE_LUCE, CONF_PENALE_GAS,
    CONF_POTENZA_AVVIO, CONF_DURATA_AVVIO, CONF_ORE_CONFRONTO_AVVIO,
    CONF_BILLY_ENTITY, CONF_MONTHS,
    CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY,
    CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
)

# Chiavi Energia opzionali mostrate nel form: assenti/vuote = None
# esplicito al salvataggio (cancellare cancella davvero, come Indici).
# billy_entity non è nel form e non viene toccata.
ENERGY_OPTIONAL_KEYS = (
    CONF_PREZZO_LUCE, CONF_QUOTA_LUCE, CONF_QUOTA_IND_LUCE,
    CONF_SCADENZA_LUCE, CONF_CONSUMO_LUCE_ENTITY, CONF_CONSUMO_LUCE,
    CONF_SPREAD_LUCE, CONF_TIPO_TARIFFA_LUCE, CONF_SCADENZA_ALT_LUCE,
    CONF_CONSUMO_ANNUO_LUCE, CONF_PENALE_LUCE,
    CONF_POTENZA_AVVIO, CONF_DURATA_AVVIO,
    CONF_PREZZO_GAS, CONF_QUOTA_GAS, CONF_QUOTA_IND_GAS,
    CONF_SCADENZA_GAS, CONF_CONSUMO_GAS_ENTITY, CONF_CONSUMO_GAS,
    CONF_SPREAD_GAS, CONF_TIPO_TARIFFA_GAS, CONF_SCADENZA_ALT_GAS,
    CONF_CONSUMO_ANNUO_GAS, CONF_PENALE_GAS,
    CONF_COMUNE, CONF_CAP, CONF_NOTIFY,
    CONF_CONSUMO_GIORNALIERO_LUCE_ENTITY,
    CONF_CONSUMO_GIORNALIERO_GAS_ENTITY,
)

# €/Smc = €/MWh * fattore (PCS riferimento ARERA 0,038520 GJ/Smc).
PSV_SMC_FACTOR = 0.010700

# Alcuni siti (GME/ARERA) rifiutano o rallentano gli user agent generici.
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

GME_URL = (
    "https://gme.mercatoelettrico.org/DesktopModules/GmeDownload/API/"
    "ExcelDownload/downloadzipfile"
)
GME_HEADERS = {
    "moduleid": "12103",
    "tabid": "1749",
    "userid": "-1",
    "referer": (
        "https://gme.mercatoelettrico.org/en-us/Home/Results/Electricity/"
        "MGP/Download?valore=Prezzi"
    ),
}
ARERA_URL = (
    "https://www.arera.it/area-operatori/prezzi-e-tariffe/"
    "valore-cmemm-vulnerabili"
)
AMECONVIENE_URL = "https://ameconviene.it/psv-oggi/"

MONTHS_IT = [
    "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno",
    "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre",
]

# Open Data Portale Offerte: cataloghi giornalieri mercato libero/PLACET.
ARERA_OFFERTE_URL = "https://www.ilportaleofferte.it/portaleOfferte/it/open-data.page"
