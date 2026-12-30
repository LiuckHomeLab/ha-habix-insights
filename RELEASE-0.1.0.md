# Habix Insights 0.1.0

Prima versione della piattaforma generica di analisi Habix Insights.

## Modulo Clima

- Analisi utilizzo riscaldamento e pompe di calore da entità Home
  Assistant esistenti, senza dipendenza da integrazioni sorgente.
- Sorgenti sempre configurate esplicitamente dall'utente e
  modificabili in qualsiasi momento: zone `climate`, sensore richiesta
  caldaia opzionale, pompe/climatizzatori `climate`, meteo/temperatura
  esterna opzionale, sensori potenza/energia reali opzionali, prezzi
  luce/gas come valore o entity.
- Aggregati persistenti orari (90 giorni) e giornalieri (400 giorni):
  minuti richiesta, cicli, temperature/target, scarto, sovrapposizione
  pompa+caldaia, energia pompe misurata o stimata.
- Card `custom:habix-insights-climate-card`: sintesi con confronto,
  ranking zone/pompe, timeline 24 ore, grafico temperatura/target,
  storico giornaliero, proposte di miglioramento con evidenza
  numerica, stato "Sorgenti da configurare" se mancano sorgenti.
- Sensori riepilogo: ore richiesta caldaia oggi, proposta principale.
- Limiti dichiarati in card: ore caldaia = richiesta stimata, kWh
  pompe stimati senza sensore energia reale.

## Architettura

- Core aggregati/proposte separato dai moduli sorgente; registry
  moduli estensibile (`modules.py`) predisposto per futuri moduli
  Energia/Prezzi (possibile assorbimento di Indici Energia, con
  compatibilità entity/card da preservare), Elettrodomestici, Acqua.
