# Habix Insights 0.3.13

- Avviso termosifoni freddi: se la caldaia resta in richiesta continua per oltre 60 minuti e le zone richiedenti non salgono di temperatura, notifica al destinatario configurato (`notify_service`), una volta per episodio. Episodi iniziati prima di un riavvio o con buchi di osservazione non generano avvisi.
- Consumo gas giornaliero reale generico: nuova opzione `consumo_giornaliero_gas_entity` (Smc/giorno, qualsiasi fornitore, anche retrodatato con data da `period_start`/`period_end`), storico 400 giorni con dedup/correzione, sezione Gas "Quanto consumi" reale e confronto/proposte sul consumo reale con almeno 7 giorni registrati.
