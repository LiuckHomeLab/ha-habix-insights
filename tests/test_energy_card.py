"""Test statici card Energia: versioni, alias, guard, orario/avvio."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
PKG = ROOT / "custom_components" / "habix_insights"
CARD = (PKG / "frontend" / "habix-insights-energy-card.js").read_text()
CLIMATE_CARD = (PKG / "frontend" / "habix-insights-climate-card.js").read_text()


def test_versioni_allineate():
    # Manifest, VERSION integrazione (registra le risorse card con
    # ?v=) e VERSION di entrambe le card devono coincidere,
    # altrimenti i telefoni servono la card vecchia dalla cache.
    manifest = json.loads((PKG / "manifest.json").read_text())
    const = re.search(r'VERSION = "([^"]+)"',
                      (PKG / "const.py").read_text()).group(1)
    card = re.search(r'const VERSION = "([^"]+)"', CARD).group(1)
    climate = re.search(r'VERSION = "([^"]+)"', CLIMATE_CARD).group(1)
    assert manifest["version"] == const == card == climate == "0.3.13"
    assert (ROOT / f"RELEASE-{manifest['version']}.md").exists()
    init = (PKG / "__init__.py").read_text()
    # Niente JS globale (0.2.8): le card le carica solo il pannello.
    assert "add_extra_js_url" not in init
    const_text = (PKG / "const.py").read_text()
    assert "habix-insights-climate-card.js" in const_text
    assert "habix-insights-energy-card.js" in const_text


def test_tag_habix_e_alias_indici_con_guard():
    # Tag primari Habix + alias compatibilità Indici, registrati solo
    # se non già definiti: in convivenza nessuna doppia registrazione
    # deve rompere la sessione, in qualsiasi ordine di caricamento.
    for tag in ("habix-insights-energy-card",
                "habix-insights-energy-luce-card",
                "habix-insights-energy-gas-card",
                "indici-energia-card",
                "indici-energia-luce-card",
                "indici-energia-gas-card",
                "habix-insights-energy-card-editor",
                "indici-energia-card-editor"):
        assert f'"{tag}"' in CARD, tag
    assert "function defineIfMissing(tag, cls)" in CARD
    assert "if (!customElements.get(tag)) customElements.define(tag, cls)" in CARD
    # Nessun define fuori dalla guardia.
    assert CARD.count("customElements.define") == 1
    # Sottoclassi distinte per tag (stesso costruttore non riusabile).
    for cls in ("HabixInsightsEnergyCard", "HabixInsightsEnergyLuceCard",
                "HabixInsightsEnergyGasCard", "IndiciEnergiaCard",
                "IndiciEnergiaLuceCard", "IndiciEnergiaGasCard"):
        assert f"class {cls} extends" in CARD, cls


def test_loading_error_e_report_websocket():
    for testo in ("Caricamento dati Energia…",
                  "Dati Energia non disponibili.",
                  "habix_insights/energy_report",
                  "data-retry", "Riprova",
                  "suffisso _2"):
        assert testo in CARD, testo


def test_sezione_orario_avvio():
    assert "sensor.indici_energia_pun_orario" in CARD
    assert ("sensor.indici_energia_costo_avvio_elettrodomestico"
            in CARD)
    for testo in ("PUN orario", "Domani:", "non ancora pubblicato",
                  "Costo avvio elettrodomestico", "Ora migliore",
                  "Risparmio stimato", "qualsiasi ora",
                  "Prezzi orari GME non disponibili",
                  "Non disponibile:", "mostra_orario"):
        assert testo in CARD, testo


def test_nessun_default_personale_in_card():
    assert "potenza_w: 1000" not in CARD
    assert "durata_minuti: 120" not in CARD
    assert "spread_kwh: 0.02" not in CARD


def test_editor_visivo_e_selettore():
    assert "static getConfigElement()" in CARD
    for editor in ("habix-insights-energy-luce-card-editor",
                   "habix-insights-energy-gas-card-editor",
                   "habix-insights-energy-card-editor",
                   "indici-energia-luce-card-editor",
                   "indici-energia-gas-card-editor",
                   "indici-energia-card-editor"):
        assert f'document.createElement("{editor}")' in CARD, editor
    for campo in ("mostra_orario", "mostra_proposte", "mostra_storico",
                  "pun_entity", "psv_entity", "pun_orario_entity",
                  "costo_avvio_entity"):
        assert f'name: "{campo}"' in CARD, campo
    assert "{ ...(this._config || {}) }" in CARD
    assert "delete config[f.name]" in CARD
    assert "preview: true" in CARD
    assert 'name: "Habix Insights · Energia Luce"' in CARD
    assert 'name: "Habix Insights · Energia Gas"' in CARD
    assert 'name: "Indici Energia · Luce (compatibilità)"' in CARD
    assert "getStubConfig() { return { mostra_orario: true }; }" in CARD
    assert "window.customCards.some(c => c.type === card.type)" in CARD


def test_card_separate_luce_gas():
    for testo in ("Proposte cambio offerta", "costo totale annuo",
                  "penali o costi di recesso",
                  "inclusa solo se inserita manualmente",
                  "onere recesso nuova offerta",
                  "Se avessi avuto una fissa",
                  "Se fossi stato indicizzato",
                  "mostra_proposte", "preview: true",
                  "VERDETTO", "Tieni", "Valuta"):
        assert testo in CARD, testo
    assert 'fornitore_luce: "Octopus"' not in CARD
    assert 'default: "Octopus"' not in CARD
    assert 'default: "Duferco"' not in CARD


def test_combinata_schede_luce_gas_e_layout_semplice():
    # Render semplice approvato: Luce/Gas una alla volta, risposta,
    # consumo, confronto euro/mese, alternative max 3, dettagli chiusi.
    for testo in ('data-kind="luce"', 'data-kind="gas"', "LA RISPOSTA",
                  "Quanto consumi", "Perché conviene",
                  "Le migliori alternative", "Dettagli tecnici",
                  'class="ie-details"', "slice(0, 3)", "eur0(value)}/mese"):
        assert testo in CARD, testo
    assert "<details class=\"ie-details\" open" not in CARD
