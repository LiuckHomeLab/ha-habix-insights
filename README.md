# Habix Insights

Piattaforma generica di analisi per Home Assistant: legge **solo entità
già esistenti**, accumula aggregati orari e giornalieri persistenti e
produce riepiloghi, storico consultabile e proposte di miglioramento
spiegate dai numeri. Nessuna dipendenza da integrazioni sorgente,
nessuna sorgente assunta in silenzio: tutto si sceglie esplicitamente
in configurazione e si può modificare in qualsiasi momento.

## Moduli

- **Clima** (attivo): analisi utilizzo riscaldamento e pompe di calore.
- Futuri moduli previsti dall'architettura (non implementati): Energia/
  Prezzi, Elettrodomestici, Acqua. Ogni modulo si registra in
  `modules.py` con le proprie sorgenti esplicite e riusa core
  aggregati/proposte/card.

### Percorso futuro: modulo Energia/Prezzi (Indici Energia)

Indici Energia potrà in futuro essere assorbita come modulo
Energia/Prezzi di Habix Insights, senza migrazione ora e senza
dipendenza da quell'integrazione: le sorgenti prezzo sono già
generiche e configurabili (valore fisso oppure entity sensore).
Quando si farà la migrazione, da preservare per compatibilità:
entity_id e unique_id dei sensori Indici esistenti (o alias/migrazione
guidata), tipo card e chiavi di configurazione già usate nelle
plance, storico/statistiche a lungo termine già raccolti, e un periodo
di convivenza con entrambe le integrazioni installate prima di
rimuovere la vecchia.

## Modulo Clima

Card Lovelace `custom:habix-insights-climate-card`:

- sintesi del periodo (oggi, 7/30 giorni, personalizzato) con
  confronto col periodo precedente;
- ranking zone per ore di richiesta e quota percentuale;
- pompe di calore: ore, cicli, kWh misurati o stimati, costo stimato;
- timeline 24 ore caldaia/pompe/sovrapposizioni;
- grafico temperatura/target di oggi per zona selezionabile;
- proposte di miglioramento con evidenza numerica;
- storico giornaliero consultabile oltre i circa 10 giorni del
  recorder (bucket orari 90 giorni, giornalieri 400 giorni).
- stato **“Sorgenti da configurare”** con elenco di cosa manca.

Sensori riepilogo: ore richiesta caldaia oggi e proposta principale.

## Configurazione

Impostazioni → Dispositivi e servizi → Aggiungi integrazione →
**Habix Insights**. Per modificare le sorgenti in qualsiasi momento:
Impostazioni → Dispositivi e servizi → **Habix Insights** → **Configura**.

Sorgenti del modulo Clima, tutte scelte dall'utente:

- **Zone riscaldamento**: una o più entity `climate`.
- **Sensore richiesta caldaia** (opzionale): `binary_sensor`.
- **Pompe di calore / climatizzatori**: una o più entity `climate`.
- **Meteo / temperatura esterna** (opzionale): `weather` o `sensor`.
- **Sensore potenza pompe reale** e **sensore energia pompe reale**
  (opzionali): se presenti, kWh e potenza sono misurati.
- **Potenza tipica pompa**: usata solo per stimare i kWh senza sensore
  energia reale.
- **Prezzi luce/gas** (opzionali): valore fisso oppure entity sensore;
  l'entity configurata ha precedenza sul valore.
- **Intervallo campionamento** in minuti.

Richiesta reale di una zona: `hvac_action = heating`; se l'entità non
espone `hvac_action`, fallback: modalità `heat` e ambiente sotto
target di almeno 0,2 °C. Pompa attiva: `hvac_action = heating`,
fallback modalità `heat`.

## Limiti e stime (dichiarati anche in card)

- Le ore caldaia sono **ore di richiesta calore stimata** dal sensore
  configurato, non necessariamente ore di fiamma reale.
- Senza sensore energia reale, kWh e costi delle pompe sono **stimati**
  da ore di funzionamento × potenza tipica configurata.
- I primi giorni le proposte dichiarano “Dati in raccolta”: servono
  almeno 3 giorni di storico per indicazioni affidabili.
- Dopo restart o pause lunghe, il tempo ignoto non viene attribuito
  allo stato corrente (cap anti-gap sul campionamento).

## Privacy

Tutti i dati restano locali in Home Assistant (Store dell'integrazione).
Nessuna credenziale, nessun invio esterno.

## Installazione

Marketplace/HACS: aggiungi il repository personalizzato
`https://github.com/LiuckHomeLab/ha-habix-insights` come integrazione,
scarica **Habix Insights**, riavvia Home Assistant e aggiungi
l'integrazione da Impostazioni → Dispositivi e servizi. Poi crea una
plancia con la card `custom:habix-insights-climate-card`.
