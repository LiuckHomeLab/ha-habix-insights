# Habix Insights 0.2.3

- **Recupero storico Clima dal recorder di Home Assistant**: al primo avvio dopo l'aggiornamento, in background e una tantum, ricostruisce bucket orari/giornalieri per quanto il recorder mette a disposizione (max 30 giorni, campionamento ogni 5 minuti) da zone, sensore richiesta caldaia, pompe e meteo configurati.
- Niente doppi conteggi: il recupero riempie solo il periodo precedente all'inizio della raccolta live; flag persistente nello Store, riavvii/reload non lo ripetono.
- Servizio `habix_insights.recupera_storico` per rilancio manuale idempotente (se già fatto, non fa nulla).
- Card Clima dichiara il periodo recuperato («Storico recuperato da Home Assistant: dal … al …»).
- Limiti: profondità dipende da `purge_keep_days` del recorder (default HA 10 giorni); attributi storici mancanti o stati unavailable/gap restano ignoti, senza dati inventati; potenza/energia pompe storiche non recuperate (stima da potenza tipica).
