# Habix Insights 0.3.1

- Consumo elettrico giornaliero reale generico: entità sensor configurabile (qualsiasi fornitore/integrazione, kWh/giorno, anche retrodatato). Data vera da attributi `period_start`/`period_end` se presenti, altrimenti giorno precedente all'aggiornamento dichiarato come base dati.
- Import idempotente nei bucket giornalieri Energia (dedup data+entità, correzioni aggiornano, cambio fornitore conserva lo storico), recupero storico dal recorder dell'entità configurata.
- Card/report Energia: sezione Consumo reale (ultimi giorni, media, mese, costo stimato con tariffa configurata); confronto e proposte usano consumo mensile/annuale reale quando disponibile, con base dati dichiarata. Senza sorgente comportamento invariato.
- Nessun riferimento a fornitori specifici nel codice.
