# Habix Insights 0.2.0

Modulo **Energia/Prezzi** migrato da **Indici Energia 0.6.6** dentro
Habix Insights, accanto al modulo Clima (invariato). Preparata in
locale: installazione e verifica su Home Assistant restano da fare
con conferma esplicita.

## Modulo Energia/Prezzi

- **PUN/PSV** con le stesse fonti e parser di Indici Energia: PUN
  mensile e orario da GME (oggi/domani dopo la pubblicazione del
  pomeriggio), PSV mesi chiusi ARERA CMEM,m e mese corrente stimato
  ed etichettato.
- **Confronto bidirezionale fisso ↔ indicizzato** luce e gas a costo
  totale (materia prima + quota fissa), verdetto, pareggio,
  simulazione ultimi 6 mesi chiusi, **penali di recesso** incluse
  solo se inserite nelle opzioni.
- **Proposte ARERA** dagli Open Data del Portale Offerte ordinate per
  **costo totale annuo** (consumo annuo × prezzo + quota × 12),
  migliori 3 per fornitura, con esclusioni conteggiate e motivo
  dichiarato quando non disponibili.
- **Alert scadenza tariffa e cambio offerta**: binary sensor e
  notifiche opzionali solo alla transizione (`notify_service` vuoto
  = nessuna notifica).
- **Costo avvio elettrodomestico** ora vs ore successive (sensore e
  servizio `habix_insights.costo_avvio` con risposta, stessa schema
  di `indici_energia.costo_avvio`).
- Card `custom:habix-insights-energy-card` (combinata),
  `custom:habix-insights-energy-luce-card` e
  `custom:habix-insights-energy-gas-card`, con editor visivo,
  stato di caricamento ed errore in pagina. Senza entità esplicite
  in plancia leggono il report websocket
  `habix_insights/energy_report`; con `pun_entity`/`psv_entity`/
  `pun_orario_entity`/`costo_avvio_entity` esplicite leggono quei
  sensori come prima.
- Websocket `habix_insights/energy_report` (handler
  `async_response`) con le stesse strutture degli attributi dei
  sensori, per card e pagina Suite.

## Compatibilità con Indici Energia

- **Chiavi opzioni verbatim**: tutte le 34 chiavi di Indici Energia
  (`prezzo_luce`, `spread_gas`, `comune`, `months`, `billy_entity`,
  …) sono riusate con gli stessi nomi in Habix Insights, così la
  configurazione esistente è importabile senza rinomine e la pagina
  Suite può editarle. Le chiavi Clima sono invariate; nei salvataggi
  le chiavi nascoste di entrambi i moduli vengono preservate.
- **entity_id suggeriti** `indici_energia_*` identici
  (`sensor.indici_energia_pun_mensile`, …) e stessi attributi.
- **unique_id distinti** con prefisso `habix_insights_` per la
  convivenza temporanea: finché Indici Energia è installata, HA può
  assegnare alle nuove entità entity_id con suffisso `_2`; dopo la
  disinstallazione della vecchia si rinomina nel registry per
  ripristinare gli entity_id storici (vedi README).
- **Alias card** `custom:indici-energia-card`,
  `custom:indici-energia-luce-card` e
  `custom:indici-energia-gas-card` registrati solo se non già
  definiti (guard `customElements.get`): le plance esistenti
  continuano a funzionare in convivenza, in qualsiasi ordine di
  caricamento degli script.
- Cache PUN/PSV/proposte **propria** di Habix Insights: al primo
  avvio lo storico viene riscaricato in background senza bloccare
  setup e modulo Clima; un guasto delle fonti lascia i sensori
  Energia unavailable con motivo dichiarato.
- In convivenza, se `notify_service` è impostato in entrambe le
  integrazioni le notifiche arrivano doppie: svuotarlo in una delle
  due durante la verifica.

## Versioni

Manifest, costante `VERSION` backend e versioni di entrambe le card
(Clima ed Energia) allineate a **0.2.0**; risorse card registrate con
`?v={VERSION}`.
