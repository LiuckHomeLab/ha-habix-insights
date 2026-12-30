"""Motore proposte Habix Insights: regole spiegabili sui riepiloghi.

Ogni proposta nasce solo da evidenza numerica presente nei dati; se i
dati sono pochi, l'unica proposta è dichiarare la raccolta in corso.
"""

from __future__ import annotations

from typing import Any


def _proposal(kind: str, title: str, evidence: str, action: str,
              saving: str | None = None) -> dict[str, Any]:
    return {"kind": kind, "title": title, "evidence": evidence,
            "action": action, "saving": saving}


def climate_proposals(summary: dict, *, days_with_data: int,
                      period_days: int) -> list[dict[str, Any]]:
    proposals: list[dict[str, Any]] = []
    observed_hours = (summary.get("minutes_observed") or 0) / 60
    if days_with_data < 3 or observed_hours < 12:
        proposals.append(_proposal(
            "collecting", "Dati in raccolta",
            f"{days_with_data} giorni con dati, {observed_hours:.1f} ore osservate.",
            "Lascia raccogliere qualche giorno: le proposte diventano "
            "affidabili con almeno 3 giorni di storico."))
        # Le regole evidenti qui sotto possono comunque emergere.
    zones = summary.get("zones") or []
    boiler_hours = summary.get("boiler_hours") or 0

    if zones and zones[0]["active_minutes"] >= 180 and zones[0]["share_pct"] >= 40:
        zone = zones[0]
        proposals.append(_proposal(
            "dominant_zone", f"{zone['name']} domina le richieste",
            f"{zone['active_hours']:.1f} ore di richiesta, "
            f"{zone['share_pct']:.0f}% del totale zone nel periodo.",
            "Valuta target più basso nelle ore in cui la stanza non è "
            "usata, o preriscaldamento solo prima dell'uso."))

    for zone in zones:
        gap = zone.get("gap_avg")
        if (zone["active_minutes"] >= 240 and gap is not None and gap >= 1.0
                and zone["below_minutes"] >= 180):
            proposals.append(_proposal(
                "unreachable_target",
                f"{zone['name']}: target difficile da raggiungere",
                f"{zone['active_hours']:.1f} ore in richiesta con scarto "
                f"medio di {gap:.1f} °C dal target.",
                "Controlla valvola, aria nel termosifone, bilanciamento "
                "e posizione del sensore; in alternativa abbassa il "
                "target o allunga il preriscaldamento."))
            break

    for zone in zones:
        cycles = zone["cycles"]
        if cycles >= 12 and zone["active_minutes"] / max(cycles, 1) < 15:
            proposals.append(_proposal(
                "short_cycles", f"{zone['name']}: cicli brevi e frequenti",
                f"{cycles} accensioni, media "
                f"{zone['active_minutes'] / cycles:.0f} minuti a ciclo.",
                "Possibile sensore troppo vicino al termosifone o "
                "target con isteresi stretta: verifica posizione e "
                "programmazione."))
            break

    overlap = summary.get("overlap_minutes") or 0
    if overlap >= 120:
        proposals.append(_proposal(
            "overlap", "Pompa e caldaia spesso insieme",
            f"{overlap / 60:.1f} ore di sovrapposizione nel periodo.",
            "Per i boost brevi valuta una sola sorgente per piano; "
            "riserva entrambe ai rientri da assenza lunga."))

    outdoor = summary.get("outdoor_avg")
    if outdoor is not None and outdoor >= 10 and boiler_hours >= 4 * max(period_days, 1):
        proposals.append(_proposal(
            "mild_weather", "Richieste alte con clima mite",
            f"Esterna media {outdoor:.1f} °C e {boiler_hours:.1f} ore "
            f"di richiesta caldaia in {period_days} giorni.",
            "Rivedi programmazione e target: con clima mite spesso "
            "bastano finestre più corte o un grado in meno."))

    pumps = summary.get("pumps") or []
    pump_minutes = summary.get("pump_minutes") or 0
    if pumps and pump_minutes >= 180 and boiler_hours >= 3:
        proposals.append(_proposal(
            "boost_mix", "Boost misto pompa + termosifoni",
            f"Pompe attive {pump_minutes / 60:.1f} ore e caldaia in "
            f"richiesta {boiler_hours:.1f} ore nel periodo.",
            "Confronta la velocità di salita per piano: a clima mite "
            "la pompa è di solito più efficiente per i boost brevi, "
            "i termosifoni per mantenere."))

    if not proposals:
        proposals.append(_proposal(
            "ok", "Nessuna anomalia evidente",
            f"{boiler_hours:.1f} ore di richiesta caldaia nel periodo, "
            "nessuna zona dominante o target irraggiungibile.",
            "Mantieni programmazione e target; ricontrolla dopo una "
            "settimana o al cambio di stagione."))
    return proposals[:6]
