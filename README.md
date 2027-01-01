# Habix Insights

Piattaforma generica di analisi per Home Assistant: accumula
aggregati persistenti e produce riepiloghi, storico consultabile e
proposte di miglioramento spiegate dai numeri. Nessuna sorgente
assunta in silenzio: tutto si sceglie esplicitamente in
configurazione (opzioni dell'integrazione o pagina Habix Suite) e si
può modificare in qualsiasi momento.

## Moduli

- **Clima**: analisi utilizzo riscaldamento e pompe di calore da
  entità HA esistenti.
- **Energia/Prezzi** (dalla 0.2.0, migrato da Indici Energia 0.6.6):
  PUN/PSV, confronto fisso/indicizzato luce e gas, proposte ARERA a
  costo totale annuo, scadenze, alert e costo avvio
  elettrodomestico.
- Futuri moduli previsti dall'architettura (non implementati):
  Elettrodomestici, Acqua. Ogni modulo si registra in `modules.py`
  con le proprie chiavi esplicite e riusa core aggregati/proposte/card.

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

**Recupero storico dal recorder** (dalla 0.2.3): al primo avvio,
in background e una tantum, Habix Insights ricostruisce i bucket
Clima per quanto il recorder di Home Assistant mette a disposizione
(max 30 giorni, campione ogni 5 minuti) dalle sorgenti configurate,
solo per il periodo precedente all'inizio della raccolta live
(niente doppi conteggi, flag persistente). La card dichiara il
periodo recuperato; il servizio `habix_insights.recupera_storico`
rilancia il recupero in modo idempotente. Limiti reali: la
profondità dipende da `purge_keep_days` del recorder (default HA
circa 10 giorni); attributi storici mancanti, stati
unavailable/unknown e buchi lunghi restano ignoti senza dati
inventati; potenza/energia storica delle pompe non è recuperata
(resta la stima da potenza tipica).

## Modulo Energia/Prezzi

Andamento mensile di **PUN** (luce) e **PSV** (gas), per confrontare
le bollette e valutare un cambio offerta: confronto **bidirezionale**
fissa ↔ indicizzata (anche gas indicizzato verso un'offerta fissa) e
**proposte di cambio offerta** dagli Open Data del Portale Offerte,
ordinate per **costo totale annuo**. In più il **PUN orario** (oggi e
domani, appena GME lo pubblica) e il **costo di avvio di un
elettrodomestico** ora rispetto alle ore successive.

- **Card Luce e Gas** (`custom:habix-insights-energy-luce-card`,
  `custom:habix-insights-energy-gas-card`, combinata
  `custom:habix-insights-energy-card`) con verdetto a costo totale
  (materia prima + quota fissa), KPI, confronto attuale/alternativa,
  grafico 12 mesi con linea del prezzo fisso, simulazione degli
  ultimi 6 mesi chiusi, proposte ARERA e scadenze tariffa. La card
  Luce aggiunge la scheda **Orario** con PUN orario oggi/domani e
  costo avvio elettrodomestico. Stato di caricamento ed errore sono
  mostrati in card; senza entità esplicite in plancia la card legge
  il report websocket `habix_insights/energy_report`, con
  `pun_entity`/`psv_entity`/`pun_orario_entity`/`costo_avvio_entity`
  esplicite legge quei sensori (comportamento storico Indici).
- **Confronto bidirezionale**: dichiari tipo di tariffa attuale
  (fissa o indicizzata), prezzo fisso, spread e quote; il prezzo
  fisso è l'attuale se sei fisso, l'alternativa da valutare se sei
  indicizzato (e viceversa per lo spread). Nessun default inventato:
  se manca un dato, la sezione è dichiarata non disponibile con il
  motivo. **Penali di recesso** del contratto attuale incluse solo
  se inserite nelle opzioni (`penale_recesso_luce_eur` /
  `penale_recesso_gas_eur`), con risparmio primo anno e
  ammortamento.
- **Proposte cambio offerta** dagli Open Data del Portale Offerte:
  migliori 3 alternative per fornitura con la formula
  `costo annuo = consumo annuo × prezzo + quota fissa × 12` — un
  prezzo unitario più basso con quota alta può quindi perdere.
- **PUN orario e costo avvio**: quanto costa avviare ora
  l'elettrodomestico configurato rispetto alle ore successive, con
  ora migliore e risparmio. Servizio con risposta
  `habix_insights.costo_avvio` (stessi parametri di
  `indici_energia.costo_avvio`).
- **Consumo giornaliero reale** (dalla 0.3.1): entità sensor
  configurabile `consumo_giornaliero_luce_entity` con i kWh di un
  giorno da **qualsiasi fornitore o integrazione**, anche pubblicato
  retrodatato. Se il sensore dichiara `period_start`/`period_end`
  conta la data vera del periodo, altrimenti si assume il giorno
  precedente all'aggiornamento (base dati dichiarata). Import
  idempotente con recupero dal recorder, dedup per data+entità e
  correzioni che aggiornano; cambiando fornitore lo storico resta.
  La card Luce mostra ultimi giorni, media, mese e costo stimato;
  confronto e proposte usano consumo mensile/annuale reale quando
  disponibile. Senza sorgente, comportamento invariato.
- **Alert cambio offerta e scadenze**: binary sensor e notifiche
  opzionali (vuoto di default = nessuna notifica) solo alla
  transizione.

### Sensori Energia

Stessi entity_id suggeriti e attributi di Indici Energia:

- `sensor.indici_energia_pun_mensile` — media PUN del mese in corso
  in €/kWh (parziale, si consolida a fine mese). Attributi:
  `serie_mensile` (12/24/36 mesi), `fasce` F1/F2/F3,
  `mese_precedente`, `variazione_mese_pct`, `variazione_anno_pct`,
  `giorni_inclusi`, `confronto`, `proposte`, `scadenza`.
- `sensor.indici_energia_psv_mensile` — PSV del mese in corso in
  €/Smc, **stimato** ed etichettato (`stima: true`); i mesi chiusi
  sono i valori ufficiali ARERA CMEM,m.
- `sensor.indici_energia_pun_orario` — PUN dell'ora corrente in
  €/kWh, con `serie_oraria` (oggi e domani) e `domani_disponibile`.
- `sensor.indici_energia_costo_avvio_elettrodomestico` — costo in €
  per avviare ora l'elettrodomestico configurato.
- `binary_sensor.indici_energia_cambio_luce` / `_cambio_gas` —
  accesi quando l'alternativa (o la migliore proposta ARERA oltre
  soglia) costa meno a costo totale su un mese chiuso.
- Con data di scadenza configurata:
  `sensor.indici_energia_scadenza_luce_giorni` /
  `_scadenza_gas_giorni` e i binary sensor di promemoria
  `binary_sensor.indici_energia_scadenza_luce` / `_gas` (anticipo
  predefinito 30 giorni). Senza data le entità non vengono create.

### Fonti e limiti Energia

- **PUN**: download pubblico GME (mercato MGP), media aritmetica
  delle ore del mese; fasce F1/F2/F3 con festività nazionali.
- **PSV mesi chiusi**: ARERA, componente CMEM,m. Conversione
  €/Smc = €/MWh × 0,010700 (PCS di riferimento). **PSV mese
  corrente**: stima dalla media mensile in corso di ameconviene.it
  su dati GME; se non disponibile si mostra l'ultimo mese chiuso.
- **Proposte**: cataloghi giornalieri Open Data rilevati dalla
  pagina ufficiale a ogni refresh; indicizzate stimate con l'indice
  medio degli ultimi 12 mesi; escluse e conteggiate dual fuel, non
  domestiche, scadute, fuori zona, senza quota/prezzo leggibile.
  Oneri di rete e imposte esclusi (uguali tra offerte); sconti e
  condizioni vanno verificati sulla scheda dell'offerta.
- **Costo avvio**: solo materia prima, potenza media costante;
  avvii non coperti dai prezzi pubblicati esclusi, mai stimati.
- Storico mensile in cache locale propria di Habix Insights. Se una
  fonte cambia formato, i sensori restano sugli ultimi dati e
  compare un avviso in *Riparazioni*.

## Migrazione da Indici Energia e convivenza

Dalla 0.2.0 il modulo Energia/Prezzi sostituisce Indici Energia.
Compatibilità progettata per una convivenza temporanea verificata
prima di disinstallare la vecchia integrazione:

- **Chiavi opzioni verbatim**: tutte le chiavi di Indici Energia
  (`prezzo_luce`, `quota_luce`, `quota_indicizzata_luce`,
  `consumo_luce_kwh`, `spread_luce`, `prezzo_gas`, `quota_gas`,
  `quota_indicizzata_gas`, `consumo_gas_smc`, `spread_gas`,
  `scadenza_tariffa_luce/gas`, `consumo_luce_entity/gas_entity`,
  `anticipo_scadenza_giorni`, `notify_service`,
  `tipo_tariffa_luce/gas`, `scadenza_alternativa_luce/gas`,
  `comune`, `cap`, `consumo_annuo_luce_kwh/gas_smc`,
  `proposte_arera_attive`, `tipo_proposte`,
  `soglia_risparmio_proposte_eur`,
  `penale_recesso_luce_eur/gas_eur`, `potenza_avvio_w`,
  `durata_avvio_minuti`, `ore_confronto_avvio`, `billy_entity`,
  `months`) sono riusate con gli stessi nomi nelle opzioni di
  Habix Insights. Le chiavi Clima sono invariate e nei salvataggi
  le chiavi nascoste di entrambi i moduli vengono preservate
  (`billy_entity`, storica e non letta, inclusa).
- **Import configurazione**: se le opzioni di Habix Insights
  contengono già chiavi Energia (copiate da Indici o scritte dalla
  pagina Suite) vengono usate e precompilate così come sono, anche
  con valori tolleranti (numeri come stringhe con virgola, CAP
  numerico, date ISO). La migrazione può quindi essere **manuale**
  (reinserire i valori nelle opzioni Energia o nella pagina Suite)
  oppure **automatica lato Suite** (copiare le opzioni della entry
  Indici Energia nelle opzioni Habix Insights: nessuna rinomina
  necessaria). Non c'è import automatico dentro l'integrazione:
  Habix Insights non legge la entry di Indici Energia.
- **Entity**: entity_id suggeriti `indici_energia_*` identici e
  stessi attributi, ma **unique_id distinti** con prefisso
  `habix_insights_`: nessun conflitto nel registry durante la
  convivenza. Finché Indici Energia è installata, HA può assegnare
  alle nuove entità entity_id con suffisso `_2` (es.
  `sensor.indici_energia_pun_mensile_2`): le card senza entità
  esplicite mostrano comunque i dati Insights via websocket, e in
  plancia si può puntare `pun_entity` ecc. agli entity_id `_2` per
  verificarli. Dopo la disinstallazione di Indici Energia,
  rinominare le entità Insights nel registry (Impostazioni →
  Dispositivi e servizi → Entità) togliendo `_2` ripristina gli
  entity_id storici per plance e automazioni. Lo storico recorder/
  statistiche già raccolto sotto gli entity_id storici resta legato
  a quegli entity_id: la rinomina lo riaggancia alle entità
  Insights.
- **Card**: alias `custom:indici-energia-card`,
  `custom:indici-energia-luce-card` e
  `custom:indici-energia-gas-card` registrati solo se non già
  definiti (guard `customElements.get`): in convivenza, in
  qualsiasi ordine di caricamento, nessuna doppia registrazione
  rompe la sessione e le plance esistenti continuano a funzionare.
  A migrazione completata si possono aggiornare i tipi card a
  `custom:habix-insights-energy-*`.
- **Cache**: propria di Habix Insights (store distinto): al primo
  avvio lo storico PUN/PSV viene riscaricato in background (qualche
  MB, a blocchi) senza bloccare setup e modulo Clima. Le due
  integrazioni in convivenza scaricano in modo indipendente.
- **Notifiche**: se `notify_service` è impostato in entrambe le
  integrazioni, alert e scadenze arrivano doppi durante la
  convivenza: svuotarlo in una delle due finché la vecchia non è
  disinstallata.
- **Servizio**: `habix_insights.costo_avvio` affianca
  `indici_energia.costo_avvio` con la stessa schema; aggiornare le
  automazioni alla disinstallazione della vecchia.

## Configurazione

Impostazioni → Dispositivi e servizi → Aggiungi integrazione →
**Habix Insights**. Per modificare in qualsiasi momento:
Impostazioni → Dispositivi e servizi → **Habix Insights** →
**Configura**, oppure la pagina Habix Suite. Il form contiene la
sezione Clima e la sezione Energia/Prezzi con tutti i parametri.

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
- **Zona della stufa a legna** (opzionale) e **soglia salita**:
  senza sonda, stato e ore stufa sono stimati dalla salita di
  temperatura di quella zona (default +0,5 °C in 30 minuti) mentre
  caldaia e pompe sono ferme; con sorgenti attive o dati mancanti lo
  stato è dichiarato incerto.
- **Intervallo campionamento** in minuti.

Richiesta reale di una zona: `hvac_action = heating`; se l'entità non
espone `hvac_action`, fallback: modalità `heat` e ambiente sotto
target di almeno 0,2 °C. Pompa attiva: `hvac_action = heating`,
fallback modalità `heat`.

Parametri del modulo Energia/Prezzi (chiavi verbatim Indici Energia,
tutti opzionali tranne mesi/orizzonti con default dichiarati):
tariffa attuale e alternativa luce/gas (tipo, prezzo fisso, spread,
quote, scadenze), consumi mensili manuali o da sensore, consumi
annui, comune/CAP per le proposte ARERA, tipo proposte e soglia
risparmio, penali di recesso, potenza/durata elettrodomestico e
orizzonte confronto avvio, servizio notifica e anticipo scadenze,
mesi di storico (12/24/36). Svuotare un campo opzionale lo cancella
davvero.

## Limiti e stime Clima (dichiarati anche in card)

- Le ore caldaia sono **ore di richiesta calore stimata** dal sensore
  configurato, non necessariamente ore di fiamma reale.
- Senza sensore energia reale, kWh e costi delle pompe sono **stimati**
  da ore di funzionamento × potenza tipica configurata.
- I primi giorni le proposte dichiarano “Dati in raccolta”: servono
  almeno 3 giorni di storico per indicazioni affidabili.
- Dopo restart o pause lunghe, il tempo ignoto non viene attribuito
  allo stato corrente (cap anti-gap sul campionamento).

## Privacy

Dati Clima locali in Home Assistant (Store dell'integrazione).
Il modulo Energia scarica solo dati pubblici (GME, ARERA, Open Data
Portale Offerte, stima PSV): nessuna credenziale, nessun invio di
dati personali; comune/CAP restano locali e servono solo a filtrare
le proposte in locale.

## Installazione

Marketplace/HACS: aggiungi il repository personalizzato
`https://github.com/LiuckHomeLab/ha-habix-insights` come integrazione,
scarica **Habix Insights**, riavvia Home Assistant e aggiungi
l'integrazione da Impostazioni → Dispositivi e servizi. Poi crea le
plance con `custom:habix-insights-climate-card` e
`custom:habix-insights-energy-luce-card` /
`custom:habix-insights-energy-gas-card`.
