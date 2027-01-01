/* Habix Insights pannello bundle: card Clima+Energia incluse */
/* Habix Insights - card Analisi Clima v0.3.15 */
(() => {
const HABIX_INSIGHTS_VERSION = "0.3.15";

class HabixInsightsClimateCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._range = "today";
    this._start = "";
    this._end = "";
    this._data = null;
    this._error = null;
    this._loading = true;
    this._zoneId = null;
    this._signature = "";
  }

  setConfig(config) {
    this._config = config || {};
    if (this._config.default_range) this._range = this._config.default_range;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._loadedOnce) {
      this._loadedOnce = true;
      this._load();
    }
  }

  getCardSize() { return 8; }

  static getConfigElement() {
    return document.createElement("habix-insights-climate-card-editor");
  }

  static getStubConfig() { return { title: "Analisi Clima" }; }

  async _load() {
    if (!this._hass) return;
    this._loading = true;
    this._error = null;
    this._render();
    try {
      const msg = { type: "habix_insights/climate_report", range: this._range };
      if (this._range === "custom") { msg.start = this._start; msg.end = this._end; }
      this._data = await this._hass.callWS(msg);
      const zones = this._data.summary.zones || [];
      if (!this._zoneId && zones.length) this._zoneId = zones[0].id;
    } catch (err) {
      this._error = (err && err.message) || "Dati non disponibili";
    }
    this._loading = false;
    this._render();
  }

  _fmtHours(hours) {
    if (hours == null) return "—";
    const total = Math.round(hours * 60);
    return `${Math.floor(total / 60)} h ${String(total % 60).padStart(2, "0")}`;
  }

  _esc(text) {
    return String(text ?? "").replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  _render() {
    const title = this._esc((this._config && this._config.title) || "Analisi Clima");
    let body = "";
    if (this._loading && !this._data) {
      body = `<div class="state">Caricamento analisi…</div>`;
    } else if (this._error) {
      body = `<div class="state error">Impossibile leggere i dati: ${this._esc(this._error)}
        <button data-action="retry">Riprova</button></div>`;
    } else if (this._data) {
      body = this._body(this._data);
    }
    const signature = title + body;
    if (signature === this._signature) return;
    this._signature = signature;
    this.shadowRoot.innerHTML = `
      <style>
        :host{display:block}
        ha-card{padding:16px;background:var(--ha-card-background,var(--card-background-color,#1b1c1e));
          color:var(--primary-text-color,#f5f5f5);border-radius:18px}
        h2{font-size:19px;margin:0 0 2px}.sub{font-size:12px;color:var(--secondary-text-color,#a8adb3)}
        .tabs{display:flex;gap:6px;flex-wrap:wrap;margin:12px 0}
        .tab{border:1px solid var(--divider-color,#333);background:transparent;color:inherit;
          padding:6px 12px;border-radius:999px;cursor:pointer;font-size:13px}
        .tab.active{background:#fff;color:#111;border-color:#fff}
        .dates{display:flex;gap:8px;align-items:center;margin:0 0 12px;font-size:13px}
        .dates input{background:#141516;color:inherit;border:1px solid var(--divider-color,#333);
          border-radius:8px;padding:6px}
        .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px}
        .tile{background:rgba(127,127,127,.12);border-radius:14px;padding:11px}
        .label{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--secondary-text-color,#a8adb3)}
        .value{font-size:21px;font-weight:700;margin:2px 0}.note{font-size:12px;color:var(--secondary-text-color,#a8adb3)}
        h3{font-size:14px;margin:18px 0 8px}
        .row{display:grid;grid-template-columns:1fr auto auto;align-items:center;
          column-gap:8px;row-gap:4px;font-size:13px;margin:10px 0}
        .row .name{font-weight:600;overflow-wrap:anywhere}
        .bar{grid-column:1/-1;height:8px;border-radius:99px;background:rgba(127,127,127,.25);overflow:hidden}
        .fill{height:100%;background:#e07a2f;border-radius:99px}.fill.blue{background:#3d8bfd}
        .timeline{display:grid;grid-template-columns:repeat(24,1fr);gap:2px}
        .hour{height:20px;border-radius:4px;background:rgba(127,127,127,.22)}
        .hour.on{background:#e07a2f}.hour.pump{background:#3d8bfd}
        .hour.both{background:linear-gradient(180deg,#e07a2f 50%,#3d8bfd 50%)}
        .legend{display:flex;gap:14px;font-size:11px;color:var(--secondary-text-color,#a8adb3);margin-top:6px}
        .tip{border-left:3px solid #f5b301;background:rgba(127,127,127,.10);
          border-radius:10px;padding:10px 11px;font-size:13px;margin:8px 0}
        .tip b{display:block;margin-bottom:2px}
        table{width:100%;border-collapse:collapse;font-size:12.5px}
        th,td{text-align:right;padding:6px 4px;border-bottom:1px solid rgba(127,127,127,.2)}
        th:first-child,td:first-child{text-align:left}
        .state{padding:18px 4px;font-size:14px}.error{color:#ff8a80}
        .warn{border:1px solid #f5b301;border-radius:12px;padding:12px;margin:12px 0;font-size:13.5px}
        select{background:#141516;color:inherit;border:1px solid var(--divider-color,#333);
          border-radius:8px;padding:6px;max-width:100%}
        button{cursor:pointer}
        .limits{font-size:11.5px;color:var(--secondary-text-color,#a8adb3);margin-top:14px}
      </style>
      <ha-card>
        <h2>${title}</h2>
        <div class="sub">Caldaia, zone e pompe di calore · Habix Insights ${HABIX_INSIGHTS_VERSION}</div>
        ${body}
      </ha-card>`;
    this.shadowRoot.querySelectorAll("[data-range]").forEach((el) =>
      el.addEventListener("click", () => { this._range = el.dataset.range; this._load(); }));
    const retry = this.shadowRoot.querySelector("[data-action=retry]");
    if (retry) retry.addEventListener("click", () => this._load());
    const apply = this.shadowRoot.querySelector("[data-action=apply]");
    if (apply) apply.addEventListener("click", () => {
      this._start = this.shadowRoot.querySelector("#start").value;
      this._end = this.shadowRoot.querySelector("#end").value;
      this._load();
    });
    const zoneSelect = this.shadowRoot.querySelector("#zone");
    if (zoneSelect) zoneSelect.addEventListener("change", () => {
      this._zoneId = zoneSelect.value;
      this._signature = "";
      this._render();
    });
  }

  _body(data) {
    const s = data.summary;
    const sources = data.sources || {};
    const tabs = [["today", "Oggi"], ["7d", "7 giorni"], ["30d", "30 giorni"],
      ["custom", "Personalizzato"]]
      .map(([key, label]) =>
        `<button class="tab ${this._range === key ? "active" : ""}" data-range="${key}">${label}</button>`)
      .join("");
    const dates = this._range === "custom" ? `
      <div class="dates"><input type="date" id="start" value="${this._esc(this._start)}">
      <span>→</span><input type="date" id="end" value="${this._esc(this._end)}">
      <button class="tab" data-action="apply">Applica</button></div>` : "";
    let warn = "";
    if (!sources.configured) {
      warn = `<div class="warn"><b>Sorgenti da configurare</b><br>
        Mancano: ${this._esc((sources.missing || []).join(", "))}.<br>
        Vai in Impostazioni → Dispositivi e servizi → Habix Insights → Configura
        e scegli le entità da analizzare.</div>`;
    } else if ((sources.optional_missing || []).length) {
      warn = `<div class="warn">Sorgenti opzionali non configurate:
        ${this._esc(sources.optional_missing.join(", "))}. Puoi aggiungerle da
        Impostazioni → Dispositivi e servizi → Habix Insights → Configura.</div>`;
    }
    const bf = data.backfill;
    const fmtDay = (iso) => iso ? `${String(iso).slice(8, 10)}/${String(iso).slice(5, 7)}/${String(iso).slice(0, 4)}` : "";
    const backfillNote = bf && bf.done
      ? `<div class="note" style="margin:0 0 12px">Storico recuperato da Home Assistant: dal ${fmtDay(bf.from)} al ${fmtDay(bf.to)}.</div>`
      : "";
    const prev = data.previous || {};
    const pumpKwh = s.pump_kwh_measured > 0
      ? `${s.pump_kwh_measured} kWh misurati`
      : (s.pump_kwh_estimated != null ? `≈ ${s.pump_kwh_estimated} kWh stimati` : "kWh non stimati");
    const stove = data.stove || {};
    const stoveTile = stove.configured ? `
        <div class="tile"><div class="label">Stufa (stima)</div>
          <div class="value">${this._esc(stove.label || "Incerto")}</div>
          <div class="note">${this._fmtHours(s.stove_hours)} nel periodo · ${this._esc(stove.zone_name || "")}<br>${this._esc(stove.reason || "")}</div></div>` : "";
    const tiles = `
      <div class="grid">
        <div class="tile"><div class="label">Richiesta caldaia</div>
          <div class="value">${this._fmtHours(s.boiler_hours)}</div>
          <div class="note">periodo precedente ${this._fmtHours(prev.boiler_hours)} · ${s.boiler_cycles} ${s.boiler_cycles === 1 ? "ciclo" : "cicli"}</div></div>
        <div class="tile"><div class="label">Pompe di calore</div>
          <div class="value">${this._fmtHours((s.pump_minutes || 0) / 60)}</div>
          <div class="note">${pumpKwh}${s.pump_cost_estimated != null ? ` · ≈ € ${s.pump_cost_estimated}` : ""}</div></div>
        <div class="tile"><div class="label">Temperatura esterna</div>
          <div class="value">${s.outdoor_avg != null ? `${Number(s.outdoor_avg).toFixed(1).replace(".", ",")} °C` : "—"}</div>
          <div class="note">${s.outdoor_min != null ? `min ${Number(s.outdoor_min).toFixed(1).replace(".", ",")} · max ${Number(s.outdoor_max).toFixed(1).replace(".", ",")} °C` : "meteo non configurato"}</div></div>
        ${stoveTile}
        <div class="tile"><div class="label">Sovrapposizione</div>
          <div class="value">${this._fmtHours((s.overlap_minutes || 0) / 60)}</div>
          <div class="note">pompa e caldaia insieme</div></div>
      </div>`;
    const maxZone = Math.max(1, ...(s.zones || []).map((z) => z.active_minutes));
    const ranking = (s.zones || []).map((z) => `
      <div class="row"><span class="name">${this._esc(z.name)}</span>
        <b>${this._fmtHours(z.active_hours)}</b>
        <div class="bar"><div class="fill" style="width:${Math.round(100 * z.active_minutes / maxZone)}%"></div></div></div>`).join("")
      || `<div class="note">Nessuna zona configurata o nessun dato nel periodo.</div>`;
    const maxPump = Math.max(1, ...(s.pumps || []).map((p) => p.active_minutes));
    const pumpRows = (s.pumps || []).map((p) => `
      <div class="row"><span class="name">${this._esc(p.name)}</span>
        <b>${this._fmtHours(p.active_hours)}</b><span class="note">${p.cycles} ${p.cycles === 1 ? "ciclo" : "cicli"}</span>
        <div class="bar"><div class="fill blue" style="width:${Math.round(100 * p.active_minutes / maxPump)}%"></div></div></div>`).join("");
    const timeline = (data.hourly_today || []).map((h) => {
      const cls = h.boiler_minutes > 0 && h.pump_minutes > 0 ? "both"
        : h.boiler_minutes > 0 ? "on" : h.pump_minutes > 0 ? "pump" : "";
      return `<div class="hour ${cls}" title="${h.label} caldaia ${Math.round(h.boiler_minutes)} min, pompe ${Math.round(h.pump_minutes)} min"></div>`;
    }).join("");
    const dailyRows = (data.daily || []).filter((d) => d.has_data).slice(-31).map((d) => `
      <tr><td>${this._esc(String(d.date).replace(/(\d{4})-(\d{2})-(\d{2})/, "$3/$2/$1"))}</td><td>${this._fmtHours(d.boiler_hours)}</td>
      <td>${this._fmtHours((d.pump_minutes || 0) / 60)}</td>
      <td>${d.outdoor_avg != null ? `${Number(d.outdoor_avg).toFixed(1).replace(".", ",")} °C` : "—"}</td></tr>`).join("");
    const proposals = (data.proposals || []).map((p) => `
      <div class="tip"><b>${this._esc(p.title)}</b>${this._esc(p.evidence)}<br>
      ${this._esc(p.action)}${p.saving ? `<br><span class="note">${this._esc(p.saving)}</span>` : ""}</div>`).join("");
    return `
      <div class="tabs">${tabs}</div>${dates}${warn}${backfillNote}${tiles}
      <h3>Chi ha chiesto calore</h3>${ranking}
      ${pumpRows ? `<h3>Pompe di calore</h3>${pumpRows}` : ""}
      <h3>Timeline di oggi</h3><div class="timeline">${timeline}</div>
      <div class="legend"><span>■ caldaia</span><span>■ pompe</span><span>■ entrambe</span></div>
      ${this._zoneChart(data)}
      <h3>Proposte di miglioramento</h3>${proposals}
      ${dailyRows ? `<h3>Storico giornaliero</h3><table>
        <tr><th>Giorno</th><th>Caldaia</th><th>Pompe</th><th>Esterna</th></tr>${dailyRows}</table>` : ""}
      <div class="limits">${(data.limits || []).map((l) => this._esc(l)).join("<br>")}</div>`;
  }

  _zoneChart(data) {
    const zones = data.summary.zones || [];
    if (!zones.length) return "";
    const options = zones.map((z) =>
      `<option value="${this._esc(z.id)}" ${z.id === this._zoneId ? "selected" : ""}>${this._esc(z.name)}</option>`).join("");
    const points = (data.hourly_today || []).map((h) => {
      const zone = (h.zones || {})[this._zoneId];
      return zone ? { hour: h.hour, temp: zone.temp_avg, target: zone.target_avg } : null;
    }).filter((p) => p && p.temp != null);
    let chart = `<div class="note">Dati temperatura di oggi non ancora disponibili.</div>`;
    if (points.length > 1) {
      const values = points.flatMap((p) => [p.temp, p.target]).filter((v) => v != null);
      const min = Math.min(...values) - 0.5;
      const max = Math.max(...values) + 0.5;
      const xy = (p, key) => `${(p.hour / 23 * 300).toFixed(1)},${(90 - (p[key] - min) / (max - min) * 80).toFixed(1)}`;
      const tempLine = points.map((p) => xy(p, "temp")).join(" ");
      const targetPoints = points.filter((p) => p.target != null);
      const targetLine = targetPoints.map((p) => xy(p, "target")).join(" ");
      chart = `<svg viewBox="0 0 300 100" width="100%" height="110" role="img"
          aria-label="Temperatura e target di oggi">
        ${targetLine ? `<polyline points="${targetLine}" fill="none" stroke="#8a8f98" stroke-dasharray="4 3" stroke-width="1.5"/>` : ""}
        <polyline points="${tempLine}" fill="none" stroke="#e07a2f" stroke-width="2.5"/>
      </svg><div class="legend"><span>— temperatura</span><span>- - target</span>
      <span>${min.toFixed(1)}–${max.toFixed(1)} °C</span></div>`;
    }
    return `<h3>Temperatura zona (oggi)</h3>
      <select id="zone">${options}</select>${chart}`;
  }
}

class HabixInsightsClimateCardEditor extends HTMLElement {
  setConfig(config) { this._config = config || {}; this._render(); }
  set hass(hass) { this._hass = hass; }
  _render() {
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `
      <div style="display:grid;gap:10px;padding:8px 0">
        <label>Titolo<br><input id="title" style="width:100%"
          value="${(this._config.title || "Analisi Clima").replace(/"/g, "&quot;")}"></label>
        <label>Intervallo iniziale<br>
          <select id="range" style="width:100%">
            ${[["today", "Oggi"], ["7d", "7 giorni"], ["30d", "30 giorni"]]
              .map(([v, l]) => `<option value="${v}" ${this._config.default_range === v ? "selected" : ""}>${l}</option>`).join("")}
          </select></label>
        <div style="font-size:12px;opacity:.75">Le sorgenti si scelgono in
          Impostazioni → Dispositivi e servizi → Habix Insights → Configura.</div>
      </div>`;
    const emit = () => this.dispatchEvent(new CustomEvent("config-changed", {
      detail: { config: {
        type: "custom:habix-insights-climate-card",
        title: this.shadowRoot.querySelector("#title").value,
        default_range: this.shadowRoot.querySelector("#range").value,
      } }, bubbles: true, composed: true }));
    this.shadowRoot.querySelector("#title").addEventListener("change", emit);
    this.shadowRoot.querySelector("#range").addEventListener("change", emit);
  }
}

if (!customElements.get("habix-insights-climate-card")) {
  customElements.define("habix-insights-climate-card", HabixInsightsClimateCard);
}
if (!customElements.get("habix-insights-climate-card-editor")) {
  customElements.define("habix-insights-climate-card-editor", HabixInsightsClimateCardEditor);
}
window.customCards = window.customCards || [];
window.customCards.push({
  type: "habix-insights-climate-card",
  name: "Habix Insights - Analisi Clima",
  description: "Analisi utilizzo riscaldamento e pompe di calore con proposte e storico.",
  preview: false,
});
window.__habixInsightsClimateCard = HabixInsightsClimateCard;
})();
/* Habix Insights - card Energia/Prezzi v0.3.15 */
// custom:habix-insights-energy-card (+ -luce-card / -gas-card) e alias
// di compatibilità custom:indici-energia-card, -luce-card, -gas-card
// (migrati da Indici Energia): ogni tag è registrato solo se non già
// definito, così in convivenza con la vecchia integrazione nessuna
// registrazione doppia rompe la sessione frontend, in qualsiasi
// ordine i due script vengano caricati.
(() => {
const VERSION = "0.3.15";
const MESI = ["gen","feb","mar","apr","mag","giu","lug","ago","set","ott","nov","dic"];
const MESI_L = ["gennaio","febbraio","marzo","aprile","maggio","giugno","luglio","agosto","settembre","ottobre","novembre","dicembre"];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = (v, d = 3) => v == null || isNaN(v) ? "—" : Number(v).toFixed(d).replace(".", ",");
const eur = v => v == null || isNaN(v) ? "—" : `${fmt(v, 2)} €`;
const eur0 = v => v == null || isNaN(v) ? "—" : `${fmt(Math.round(v), 0)} €`;
const pad2 = n => String(n).padStart(2, "0");
const dataIt = v => { const m = String(v ?? "").match(/(\d{4})-(\d{2})-(\d{2})/); return m ? `${m[3]}/${m[2]}/${m[1]}` : String(v ?? ""); };
const dateItInTesto = v => String(v ?? "").replace(/(\d{4})-(\d{2})-(\d{2})/g, "$3/$2/$1").replace("..", "–");
const hhmm = iso => iso ? String(iso).slice(11, 16) : "—";
const meseNome = key => key ? `${MESI_L[parseInt(String(key).slice(5, 7), 10) - 1]} ${String(key).slice(0, 4)}` : "";
const giornoPrefisso = (iso, refIso) => {
  if (!iso || !refIso) return "";
  const d = String(iso).slice(0, 10), r = String(refIso).slice(0, 10);
  if (d === r) return "";
  const diff = (Date.parse(d) - Date.parse(r)) / 86400000;
  return diff === 1 ? "domani " : `${d.slice(8, 10)}/${d.slice(5, 7)} `;
};
const MOTIVI = {
  prezzo_fisso_non_configurato: "prezzo fisso non configurato nelle opzioni",
  prezzo_fisso_alternativo_non_configurato: "inserisci un'offerta fissa da valutare nelle opzioni",
  spread_non_configurato: "spread indicizzato non configurato nelle opzioni",
  spread_alternativo_non_configurato: "spread dell'alternativa indicizzata non configurato nelle opzioni",
  tipo_tariffa_non_configurato: "scegli il tipo di tariffa attuale nelle opzioni",
  tipo_tariffa_non_valido: "tipo di tariffa non valido nelle opzioni",
  indice_mese_chiuso_non_disponibile: "nessun mese chiuso dell'indice disponibile",
  comune_non_configurato: "configura il comune nelle opzioni per le proposte ARERA",
  consumo_annuo_non_configurato: "configura il consumo per classificare le proposte",
  aggiornamento_in_corso: "aggiornamento proposte in corso",
  catalogo_arera_non_disponibile: "catalogo Open Data ARERA non disponibile al momento",
  nessuna_proposta_leggibile: "nessuna proposta leggibile per comune e consumi configurati",
  proposte_disattivate: "proposte disattivate nelle opzioni",
};
const NOTE_PENALI = "⚠ penali o costi di recesso dal contratto attuale inclusa solo se inserita manualmente nelle opzioni (vuoto = non considerata). Onere di recesso della nuova offerta mostrato quando presente negli Open Data. Esclusi oneri di rete e imposte; verificare scheda sintetica/CTE prima di sottoscrivere.";

const KIND = {
  luce: { icon: "💡", title: "Energia · Luce", index: "PUN", key: "valore_kwh",
    unit: "€/kWh", consUnit: "kWh", cls: "", entity: "pun_entity",
    defEntity: "sensor.indici_energia_pun_mensile" },
  gas: { icon: "🔥", title: "Energia · Gas", index: "PSV", key: "valore_smc",
    unit: "€/Smc", consUnit: "Smc", cls: "psv", entity: "psv_entity",
    defEntity: "sensor.indici_energia_psv_mensile" },
};

class HabixInsightsEnergyCommodityCard extends HTMLElement {
  constructor(kind) {
    super(); this._kind = kind; this._tab = "mese";
    this._loading = true; this._report = null; this._reportError = null;
    this._loadStarted = false; this._explicitEntity = false;
  }
  setConfig(config) {
    const k = KIND[this._kind];
    // Entità esplicita in plancia = comportamento storico Indici
    // (legge quel sensore). Senza override la card usa il report
    // websocket del modulo Energia: in convivenza mostra i dati
    // Habix Insights anche se gli entity_id hanno suffisso _2.
    this._explicitEntity = !!(config && (config[k.entity] ||
      config.pun_orario_entity || config.costo_avvio_entity));
    this._config = {
      [k.entity]: k.defEntity,
      pun_orario_entity: "sensor.indici_energia_pun_orario",
      costo_avvio_entity: "sensor.indici_energia_costo_avvio_elettrodomestico",
      mostra_orario: true, mostra_proposte: true, mostra_storico: true,
      title: null, ...config,
    };
    if (this._explicitEntity) this._loading = false;
    if (!this._hass) this._renderLoading();
  }
  set hass(hass) { this._hass = hass; this._maybeLoad(); this._render(); }

  _maybeLoad() {
    if (this._explicitEntity || this._loadStarted || !this._hass ||
        typeof this._hass.callWS !== "function") {
      if (this._explicitEntity) this._loading = false;
      return;
    }
    this._loadStarted = true;
    this._loadReport();
  }

  async _loadReport() {
    try {
      const report = await this._hass.callWS(
        { type: "habix_insights/energy_report" });
      if (report && (report.pun || report.psv)) this._report = report;
    } catch (err) {
      // Fallback dichiarato: restano i sensori indici_energia_*.
      this._reportError = (err && err.message) || "report non disponibile";
    }
    this._loading = false;
    this._render();
    if (this._onUpdate) this._onUpdate();
  }

  _renderLoading() {
    this.innerHTML = `<style>${IE_CSS}</style><div class="ie-card">
      <div class="sec"><h2>${KIND[this._kind].icon} ${esc(KIND[this._kind].title)}</h2>
      <div class="muted">Caricamento dati Energia…</div></div></div>`;
  }
  getCardSize() { return 10; }

  _state() {
    const k = KIND[this._kind];
    return this._hass && this._hass.states
      ? this._hass.states[this._config[k.entity]] : undefined;
  }

  _attrs() {
    if (this._report && !this._explicitEntity)
      return (this._kind === "luce" ? this._report.pun : this._report.psv) || {};
    const st = this._state();
    return (st && st.attributes) || {};
  }

  _verdict(a, cf) {
    const k = KIND[this._kind];
    if (!cf || cf.disponibile === false) {
      if (cf && cf.prezzo_attuale != null) {
        const tipo = cf.tipo_attuale === "indicizzata" ? "indicizzata" : "fissa";
        const pareggio = cf.tipo_attuale === "indicizzata"
          && cf.pareggio_prezzo_fisso_media_12_mesi != null
          ? ` Una fissa conviene sotto <b>${fmt(cf.pareggio_prezzo_fisso_media_12_mesi)} ${k.unit}</b> a parità di quota (media 12 mesi).`
          : "";
        return `<div class="verdict"><div class="vk">✓ VERDETTO ${this._kind.toUpperCase()}</div>
          <div class="vbig">La tua ${tipo}: ${fmt(cf.prezzo_attuale)} ${k.unit}</div>
          <p>${cf.mese_indice ? `${esc(meseNome(cf.mese_indice))}: ` : ""}${cf.tipo_attuale === "indicizzata" ? `${k.index} ${fmt(cf.indice)} + spread ${fmt(cf.spread)}` : "prezzo fisso configurato"}${cf.quota_attuale ? ` · quota ${fmt(cf.quota_attuale, 2)} €/mese` : ""}.${pareggio} Confronto con le proposte ARERA qui sotto; l'alternativa manuale è facoltativa.</p></div>`;
      }
      return `<div class="verdict warn"><div class="vk">◐ VERDETTO ${this._kind.toUpperCase()}</div>
        <div class="vbig">Confronto da completare</div>
        <p>${esc(MOTIVI[cf && cf.motivo] || "Configura tariffa attuale e alternativa nelle opzioni.")}</p></div>`;
    }
    const saving = cf.risparmio_cambio_mese_eur;
    const altWins = cf.conviene_valutare_cambio;
    const tipoAlt = cf.tipo_alternativa === "fissa" ? "una fissa" : "l'indicizzata";
    const tipoCur = cf.tipo_attuale === "fissa" ? "la fissa" : "l'indicizzata";
    let text;
    if (saving != null) {
      text = altWins
        ? `A ${esc(meseNome(cf.mese_indice))} con ${tipoAlt} avresti risparmiato <b>${eur(Math.abs(saving))}</b> a costo totale.`
        : `A ${esc(meseNome(cf.mese_indice))} hai risparmiato <b>${eur(Math.abs(saving))}</b> rispetto a ${tipoAlt}, a costo totale.`;
    } else {
      text = `Prezzo attuale <b>${fmt(cf.prezzo_attuale)} ${k.unit}</b>, alternativa <b>${fmt(cf.prezzo_alternativa)} ${k.unit}</b> (${esc(meseNome(cf.mese_indice))}). Configura il consumo per il confronto in euro.`;
    }
    if (cf.pareggio_indice != null)
      text += ` Pareggio ${k.index}: <b>${fmt(cf.pareggio_indice)} ${k.unit}</b> (quote incluse).`;
    return `<div class="verdict${altWins ? " warn" : ""}">
      <div class="vk">${altWins ? "◐" : "✓"} VERDETTO ${this._kind.toUpperCase()}</div>
      <div class="vbig">${altWins ? `Valuta ${tipoAlt}` : `Tieni ${tipoCur}`}</div>
      <p>${text}</p></div>`;
  }

  _kpis(a, cf) {
    const k = KIND[this._kind];
    const serie = a.serie_mensile || [];
    const last = serie[serie.length - 1] || {};
    const closed = [...serie].reverse().find(s => !s.parziale && !s.stima);
    const kpi = (label, value, small, cls = "") =>
      `<div class="kpi"><label>${esc(label)}</label><b class="${cls}">${value}</b><small>${small}</small></div>`;
    const curLabel = cf && cf.tipo_attuale === "indicizzata"
      ? `La tua indicizzata · ${closed ? MESI[parseInt(closed.mese.slice(5), 10) - 1] : ""}`
      : cf && cf.tipo_attuale === "fissa" ? "La tua fissa" : "Tariffa attuale";
    const altLabel = cf && cf.tipo_alternativa === "fissa"
      ? "Fissa da valutare" : "Indicizzata da valutare";
    return `<div class="kpis">
      ${kpi(`${k.index} ${last.mese ? MESI[parseInt(last.mese.slice(5), 10) - 1] : ""}${last.parziale || last.stima ? "*" : ""}`,
        fmt(last[k.key]), `${k.unit}${a.previsione_chiusura && Math.abs(a.previsione_chiusura.valore_kwh_stimato - last[k.key]) > 0.0005 ? ` · chiusura stimata ${fmt(a.previsione_chiusura.valore_kwh_stimato)}` : last.stima ? " · stima" : ""}`)}
      ${kpi(curLabel, cf && cf.prezzo_attuale != null ? fmt(cf.prezzo_attuale) : "—",
        cf && cf.quota_attuale != null ? `${k.unit} + ${fmt(cf.quota_attuale, 2)} €/mese` : k.unit, "green")}
      ${kpi(altLabel, cf && cf.prezzo_alternativa != null ? fmt(cf.prezzo_alternativa) : "—",
        cf && cf.prezzo_alternativa != null
          ? `${k.unit}${cf.quota_alternativa ? ` + ${fmt(cf.quota_alternativa, 2)} €/mese` : ""}`
          : "facoltativa · proposte sotto")}
      ${kpi("Media 12 mesi", fmt(a.media_12_mesi),
        `${k.unit}${a.variazione_anno_pct != null ? ` · anno ${a.variazione_anno_pct > 0 ? "+" : ""}${fmt(a.variazione_anno_pct, 1)}%` : ""}`,
        a.variazione_anno_pct > 0 ? "amber" : "")}
    </div>`;
  }

  _comparison(cf) {
    const k = KIND[this._kind];
    if (!cf || cf.disponibile === false) return "";
    const hasCost = cf.costo_mese_attuale_eur != null;
    const curWins = !cf.conviene_valutare_cambio;
    const box = (win, label, price, detail, cost) => `
      <div class="vsbox${win ? " win" : ""}"><div class="vslab">${esc(label)}</div>
      <div class="vsprice">${fmt(price)}</div><div class="vsunit">${detail}</div>
      ${cost != null ? `<div class="vsmonth">${eur(cost)}/mese</div>` : ""}
      ${win ? `<span class="vsbadge">✓ CONVIENE</span>` : ""}</div>`;
    const detail = tipo => tipo === "fissa"
      ? `${k.unit}${cf.quota_fissa ? ` + ${fmt(cf.quota_fissa, 2)} €/mese` : ""}`
      : `${k.index} ${fmt(cf.indice)} + spread ${fmt(cf.spread_tipico)}${cf.quota_indicizzata ? ` · quota ${fmt(cf.quota_indicizzata, 2)} €/mese` : ""}`;
    const tot = hasCost ? cf.costo_mese_attuale_eur + cf.costo_mese_alternativa_eur : 0;
    const wCur = hasCost && tot > 0 ? Math.round(cf.costo_mese_attuale_eur / tot * 100) : 50;
    return `<div class="sec"><h2>Confronto ${esc(meseNome(cf.mese_indice))}${cf.consumo_mese != null ? ` · ${fmt(cf.consumo_mese, 0)} ${k.consUnit}/mese` : ""}</h2>
      <div class="muted">Costo totale materia prima + quota fissa · consumo ${esc(cf.consumo_fonte === "manuale" ? "manuale dichiarato" : cf.consumo_fonte === "consumo_giornaliero_reale" ? "reale giornaliero" : cf.consumo_fonte ? "da sensore" : "non configurato")}</div>
      <div class="vs">
        ${box(curWins, `La tua ${cf.tipo_attuale}`, cf.prezzo_attuale, detail(cf.tipo_attuale),
          hasCost ? cf.costo_mese_attuale_eur : null)}
        <div class="vsmid">VS</div>
        ${box(!curWins, cf.tipo_alternativa === "fissa" ? "Offerta fissa" : "Indicizzata",
          cf.prezzo_alternativa, detail(cf.tipo_alternativa),
          hasCost ? cf.costo_mese_alternativa_eur : null)}
      </div>
      ${hasCost ? `<div class="vsbar"><i class="vsf" style="width:${wCur}%"></i><i class="vsi" style="width:${100 - wCur}%"></i></div>
      <div class="vslegend"><span>Attuale</span><span>Alternativa</span></div>` : ""}
      <div class="chips">
        ${cf.pareggio_indice != null ? `<span class="chip">Pareggio ${k.index} <b>${fmt(cf.pareggio_indice)} ${k.unit}</b></span>` : ""}
        ${cf.pareggio_prezzo_fisso_media_12_mesi != null ? `<span class="chip">Pareggio fisso su media 12 mesi <b>${fmt(cf.pareggio_prezzo_fisso_media_12_mesi)} ${k.unit}</b></span>` : ""}
      </div></div>`;
  }

  _chart(a, cf) {
    const k = KIND[this._kind];
    const serie = (a.serie_mensile || []).slice(-12);
    if (!serie.length) return "";
    const max = Math.max(...serie.map(s => s[k.key] || 0),
      cf && cf.prezzo_fisso ? cf.prezzo_fisso : 0, 0.0001);
    const bars = serie.map(s => {
      const h = Math.max(4, Math.round((s[k.key] / max) * 100));
      const mese = MESI[parseInt(s.mese.slice(5), 10) - 1];
      return `<div class="b" title="${esc(s.mese)}: ${fmt(s[k.key])} ${k.unit}${s.parziale || s.stima ? " (in corso/stima)" : ""}">
        <div class="bar ${k.cls}${s.parziale || s.stima ? " part" : ""}" style="height:${h}%"></div>
        <label>${mese}${s.parziale || s.stima ? "*" : ""}</label></div>`;
    }).join("");
    const fixed = cf && cf.prezzo_fisso != null
      ? `<div class="fixedline" style="bottom:${Math.round(cf.prezzo_fisso / max * 100)}%"><span>fissa ${fmt(cf.prezzo_fisso)}</span></div>` : "";
    const fasce = a.fasce && a.fasce.F1 != null
      ? `<div class="chips">${["F1","F2","F3"].map(f =>
          `<span class="chip">${f} <b>${fmt(a.fasce[f])}</b></span>`).join("")}</div>` : "";
    return `<div class="sec"><h2>${k.index} ultimi 12 mesi</h2>
      <div class="muted">${cf && cf.prezzo_fisso != null ? "Linea verde: prezzo fisso di confronto · " : ""}*mese in corso/stimato</div>
      <div class="bars">${fixed}${bars}</div>${fasce}</div>`;
  }

  _history(cf) {
    if (this._config.mostra_storico === false || !cf || !Array.isArray(cf.storico_confronto)
        || !cf.storico_confronto.length) return "";
    const rows = cf.storico_confronto.map(h => `<tr>
      <td>${esc(MESI_L[parseInt(h.mese.slice(5), 10) - 1])}</td>
      <td>${eur(h.costo_attuale_eur)}</td><td>${eur(h.costo_alternativa_eur)}</td>
      <td class="${h.differenza_eur > 0 ? "red" : "green"}">${h.differenza_eur == null ? "—" : `${h.differenza_eur > 0 ? "+" : ""}${eur(h.differenza_eur)}`}</td></tr>`).join("");
    const total = cf.storico_differenza_totale_eur;
    const title = cf.tipo_alternativa === "fissa"
      ? "Se avessi avuto una fissa" : "Se fossi stato indicizzato";
    return `<div class="sec"><h2>${title}</h2>
      <div class="muted">Simulazione stessi consumi, ultimi ${cf.storico_confronto.length} mesi chiusi</div>
      <table><tr><th>Mese</th><th>Attuale</th><th>Alternativa</th><th>Differenza</th></tr>${rows}
      ${total != null ? `<tr><td><b>Totale</b></td><td></td><td></td>
        <td><b class="${total > 0 ? "green" : "red"}">${total > 0 ? "risparmiati" : "pagati in più"} ${eur(Math.abs(total))}</b></td></tr>` : ""}
      </table></div>`;
  }

  _proposals(a, cf) {
    if (this._config.mostra_proposte === false) return "";
    const k = KIND[this._kind];
    const p = a.proposte || (cf && cf.proposte);
    let body = "";
    if (!p || p.disponibile === false) {
      body = `<div class="muted">${esc(MOTIVI[p && p.motivo] || "Proposte non disponibili.")}</div>`;
    } else {
      const cur = p.costo_annuo_attuale_eur != null ? `
        <div class="offer cur"><div><div class="who">La tua tariffa attuale</div>
        <div class="det">stima su indice medio 12 mesi</div></div>
        <div class="tot"><b>${eur(p.costo_annuo_attuale_eur)}</b><small>/anno</small></div></div>` : "";
      const offers = (p.proposte || []).map((o, i) => `
        <div class="offer${i === 0 && o.risparmio_annuo_eur > 0 ? " best" : ""}">
          <div><div class="who">${i + 1} · ${esc(o.venditore || "")} ${esc(o.nome || "")}</div>
          <div class="det">${o.tipo_prezzo === "fissa"
            ? `${fmt(o.prezzo, 4)} ${k.unit}`
            : `${k.index} + ${fmt(o.spread, 4)} · stimato ${fmt(o.prezzo_stimato, 4)} ${k.unit}`}
            · quota ${fmt(o.quota_mese_eur, 2)} €/mese
            ${o.validita_fino ? `<br>valida fino al ${esc(o.validita_fino)}` : ""}
            ${o.codice ? `<br>cod. ${esc(o.codice)}` : ""}
            ${o.onere_recesso_nuova_presente ? `<br>⚠ onere recesso nuova offerta${o.onere_recesso_nuova_eur != null ? `: max ${eur(o.onere_recesso_nuova_eur)}` : " presente (vedi scheda)"}` : ""}
            ${o.penale_recesso_attuale_eur != null ? `<br>primo anno con penale attuale: <b>${eur(o.costo_primo_anno_eur)}</b> · risparmio ${eur(o.risparmio_primo_anno_eur)}${o.ammortamento_penale_mesi != null ? ` · ammortamento ${fmt(o.ammortamento_penale_mesi, 1)} mesi` : ""}` : ""}
            ${o.link ? ` · <a href="${esc(o.link)}" target="_blank" rel="noopener">scheda</a>` : ""}</div></div>
          <div class="tot"><b class="${o.risparmio_annuo_eur > 0 ? "green" : ""}">${eur(o.costo_totale_annuo_eur)}</b>
          <small>${eur(o.parte_variabile_annua_eur)} + ${eur(o.quota_annua_eur)} quota</small>
          ${o.differenza_vs_attuale_eur != null ? `<small class="${o.differenza_vs_attuale_eur < 0 ? "green" : "red"}">${o.differenza_vs_attuale_eur > 0 ? "+" : ""}${eur(o.differenza_vs_attuale_eur)}/anno</small>` : ""}</div>
        </div>`).join("");
      body = `<div class="formula">Costo annuo materia prima = <b>consumo annuo × prezzo + quota fissa × 12</b><br>
        Base: ${fmt(p.consumo_annuo, 0)} ${k.consUnit}/anno (${esc(p.consumo_annuo_fonte === "mensile_x12" ? "mensile × 12" : p.consumo_annuo_fonte === "consumo_giornaliero_reale" ? "consumo giornaliero reale" : "configurato")})
        · indicizzate stimate su ${k.index} medio 12 mesi ${fmt(p.indice_medio_12_mesi)} ${k.unit}</div>
        ${cur}${offers}`;
    }
    return `<div class="sec"><h2>Proposte cambio offerta · ${this._kind === "luce" ? "Luce" : "Gas"}</h2>
      <div class="muted">Migliori alternative da Open Data Portale Offerte (ARERA/Acquirente Unico), ordinate per <b>costo totale annuo</b> — non per prezzo unitario.</div>
      ${body}<p class="note">${NOTE_PENALI}</p></div>`;
  }

  _scadenze(a) {
    const items = [];
    if (a.scadenza) items.push(`Scadenza tariffa attuale: <b>${esc(a.scadenza.scadenza)}</b> (${a.scadenza.giorni_alla_scadenza} giorni)`);
    if (a.scadenza_alternativa) items.push(`Scadenza alternativa: <b>${esc(a.scadenza_alternativa.scadenza)}</b>`);
    return items.length ? `<div class="sec"><h2>Scadenze</h2><div class="muted">${items.join("<br>")}</div></div>` : "";
  }

  _orarioSection() {
    const c = this._config;
    const st = this._hass.states[c.pun_orario_entity];
    const a = (this._report && !this._explicitEntity
      ? this._report.pun_orario : (st && st.attributes)) || {};
    const serie = Array.isArray(a.serie_oraria) ? a.serie_oraria : [];
    const oggi = a.ora_inizio ? String(a.ora_inizio).slice(0, 10) : null;
    const ore = serie.filter(s => s && s.valore_kwh != null &&
      (!oggi || s.giorno === oggi)).sort((x, y) => x.ora - y.ora);
    const curVal = a.valore_kwh != null ? Number(a.valore_kwh)
      : st ? parseFloat(st.state) : NaN;
    let html;
    if (isNaN(curVal) || !ore.length) {
      html = `<div class="sec"><h2>PUN orario</h2>
        <div class="muted">Prezzi orari GME non disponibili al momento: nessun valore stimato.</div></div>`;
    } else {
      const curOra = a.ora_inizio
        ? parseInt(String(a.ora_inizio).slice(11, 13), 10)
        : new Date().getHours();
      const max = Math.max(...ore.map(s => s.valore_kwh), 0.0001);
      const byOra = {}; ore.forEach(s => { byOra[s.ora] = s; });
      let bars = "";
      for (let h = 0; h < 24; h++) {
        const slot = byOra[h];
        const cls = !slot ? "missing" : h < curOra ? "past" : h === curOra ? "cur" : "future";
        const height = slot ? Math.max(4, Math.round((slot.valore_kwh / max) * 100)) : 4;
        bars += `<div class="b" title="${slot ? `${pad2(h)}:00 · ${fmt(slot.valore_kwh)} €/kWh` : `${pad2(h)}:00 · non pubblicato`}">
          <div class="hbar ${cls}" style="height:${height}%"></div>
          <label>${h % 3 === 0 || h === 23 ? pad2(h) : ""}</label></div>`;
      }
      const domani = serie.filter(s => s.giorno && oggi && s.giorno > oggi);
      const domaniHtml = domani.length ? `<div class="muted" style="margin-top:8px">Domani: min ${fmt(Math.min(...domani.map(s => s.valore_kwh)))} · max ${fmt(Math.max(...domani.map(s => s.valore_kwh)))} €/kWh</div>` : "";
      html = `<div class="sec"><h2>PUN orario · ${fmt(curVal)} €/kWh</h2>
        <div class="muted">Ora ${pad2(curOra)}${a.fascia ? ` · ${esc(a.fascia)}` : ""} · domani ${a.domani_disponibile ? "disponibile" : "non ancora pubblicato"}</div>
        <div class="hbars">${bars}</div>${domaniHtml}</div>`;
    }
    return html + this._avvioBox();
  }

  _avvioBox() {
    const st = this._hass.states[this._config.costo_avvio_entity];
    const a = (this._report && !this._explicitEntity
      ? this._report.costo_avvio : (st && st.attributes)) || {};
    if (!st && !this._report) return `<div class="sec"><h2>Costo avvio elettrodomestico</h2>
      <div class="muted">Sensore costo avvio non trovato (${esc(this._config.costo_avvio_entity)}).</div></div>`;
    if (a.disponibile !== true || a.costo_ora_eur == null) {
      return `<div class="sec"><h2>Costo avvio elettrodomestico</h2>
        <div class="muted">Non disponibile: ${esc(a.motivo || "dati mancanti")}. Configura potenza, durata e tariffa nelle opzioni.</div></div>`;
    }
    const fissa = a.tariffa === "fissa";
    const oraOra = Array.isArray(a.confronto) && a.confronto.length ? a.confronto[0].inizio : null;
    const risparmio = Number(a.risparmio_eur || 0);
    return `<div class="sec"><h2>Costo avvio elettrodomestico${a.potenza_w ? ` · ${fmt(a.potenza_w, 0)} W · ${fmt(a.durata_minuti, 0)} min` : ""}</h2>
      <div class="avviogrid">
        <div><div class="avviolab">Ora (${hhmm(oraOra)})</div><div class="avvioval">${eur(a.costo_ora_eur)}</div></div>
        <div><div class="avviolab">Ora migliore ${fissa ? "qualsiasi ora" : `${giornoPrefisso(a.ora_migliore, oraOra)}${hhmm(a.ora_migliore)}`}</div>
        <div class="avvioval${risparmio > 0 ? " green" : ""}">${eur(a.costo_migliore_eur)}</div></div>
        <div><div class="avviolab">Risparmio stimato</div><div class="avvioval${risparmio > 0 ? " green" : ""}">${eur(risparmio)}</div></div>
      </div><div class="muted" style="margin-top:8px">${esc(a.messaggio || "Solo materia prima; oneri, imposte e quota fissa esclusi.")}</div></div>`;
  }

  _consumoReale() {
    if (this._kind !== "luce" || !this._report) return "";
    const c = this._report.consumo_reale;
    if (!c || !c.disponibile) return "";
    const giorni = (c.ultimi_giorni || []).map(g =>
      `<span class="chip">${esc(String(g.data).slice(8, 10))}/${esc(String(g.data).slice(5, 7))} <b>${fmt(g.kwh, 1)} kWh</b></span>`).join("");
    return `<div class="sec"><h2>Consumo reale</h2>
      <div class="muted">Ultimo giorno registrato ${esc(dataIt(c.ultimo_giorno))}: <b>${fmt(c.ultimo_kwh, 2)} kWh</b> · media ${fmt(c.media_giornaliera_30g_kwh, 2)} kWh/giorno · ${esc(dateItInTesto(c.base_dati))}</div>
      <div class="chips">${giorni}</div>
      <div class="muted" style="margin-top:8px">Mese ${esc(c.mese_riferimento ? meseNome(c.mese_riferimento) : "")}: ${fmt(c.mese_kwh_registrati, 1)} kWh in ${c.mese_giorni_registrati}/${c.mese_giorni_totali} giorni${c.costo_mese_registrato_eur != null ? ` · costo stimato ${eur(c.costo_mese_registrato_eur)}` : ""} · mese stimato ${fmt(c.consumo_mensile_stimato_kwh, 0)} kWh${c.costo_mensile_stimato_eur != null ? ` (${eur(c.costo_mensile_stimato_eur)})` : ""} · anno stimato ${fmt(c.consumo_annuale_stimato_kwh, 0)} kWh. Dato del fornitore, può arrivare retrodatato: conta la data del periodo.</div></div>`;
  }


  _proposteData(a, cf) { return a.proposte || (cf && cf.proposte) || {}; }
  _bestOffer(a, cf) {
    const p = this._proposteData(a, cf);
    return p && Array.isArray(p.proposte) && p.proposte.length ? p.proposte[0] : null;
  }

  _answer(a, cf) {
    const kindLabel = this._kind === "luce" ? "luce" : "gas";
    const p = this._proposteData(a, cf);
    const best = this._bestOffer(a, cf);
    const bestSavingYear = best && best.risparmio_annuo_eur != null
      ? Number(best.risparmio_annuo_eur) : null;
    const bestSavingMonth = bestSavingYear != null ? bestSavingYear / 12 : null;
    let title, lead, warn = false;
    if (cf && cf.disponibile !== false && cf.conviene_valutare_cambio) {
      warn = true;
      title = `Valuta di cambiare ${kindLabel}`;
      lead = cf.risparmio_cambio_mese_eur != null
        ? `A ${esc(meseNome(cf.mese_indice))} con l'alternativa avresti risparmiato circa <b>${eur0(Math.abs(cf.risparmio_cambio_mese_eur))} in un mese</b>.`
        : `L'alternativa risulta più conveniente della tua offerta attuale.`;
    } else if (cf && cf.disponibile !== false) {
      title = this._kind === "luce" ? "Tieni la tua offerta luce" : "Tieni anche il gas, per ora";
      const parts = [];
      if (cf.risparmio_cambio_mese_eur != null)
        parts.push(`A ${esc(meseNome(cf.mese_indice))} hai pagato circa <b>${eur0(Math.abs(cf.risparmio_cambio_mese_eur))} in meno</b> rispetto all'alternativa confrontata.`);
      if (bestSavingMonth != null && bestSavingMonth > 0)
        parts.push(`Anche la migliore alternativa trovata ti farebbe risparmiare solo <b>${eur0(bestSavingMonth)} al mese</b>: non vale il cambio, per ora.`);
      else if (best)
        parts.push(`Nessuna alternativa trovata costa meno della tua offerta.`);
      lead = parts.join(" ") || "La tua offerta resta la più conveniente tra quelle confrontate.";
    } else if (bestSavingMonth != null && bestSavingMonth > 0) {
      title = `Valuta di cambiare ${kindLabel}`; warn = true;
      lead = `La migliore alternativa ti farebbe risparmiare circa <b>${eur0(bestSavingMonth)} al mese</b>.`;
    } else {
      title = `La tua offerta ${kindLabel}`;
      lead = esc(MOTIVI[cf && cf.motivo] || "Confronto da completare nelle opzioni.");
      warn = true;
    }
    const pills = [];
    if (a.scadenza && a.scadenza.scadenza)
      pills.push(`La tua offerta scade il <b>${esc(dataIt(a.scadenza.scadenza))}</b>`);
    const penale = p && p.penale_recesso_attuale_eur != null
      ? Number(p.penale_recesso_attuale_eur)
      : (cf && cf.penale_recesso_attuale_eur != null ? Number(cf.penale_recesso_attuale_eur) : null);
    if (penale === 0) pills.push("Nessuna penale se cambi");
    else if (penale > 0) pills.push(`Penale se cambi: <b>${eur0(penale)}</b>`);
    if (cf && cf.consumo_mese != null)
      pills.push(`Consumo usato: <b>${fmt(cf.consumo_mese, 0)} ${KIND[this._kind].consUnit}/mese</b>`);
    pills.push("Ti avviso se conviene davvero");
    return `<div class="ie-answer${warn ? " warn" : ""}">
      <div class="vk">${warn ? "◐" : "✓"} LA RISPOSTA</div>
      <div class="ie-big">${esc(title)}</div>
      <div class="ie-lead">${lead}</div>
      <div class="ie-pills">${pills.map(x => `<span class="ie-pill">${x}</span>`).join("")}</div>
    </div>`;
  }

  _consumptionSimple(a, cf) {
    const k = KIND[this._kind];
    const num = (label, value, small) => `<div class="ie-num"><label>${esc(label)}</label><b>${value}</b>${small ? `<small>${small}</small>` : ""}</div>`;
    const real = this._report && (this._kind === "gas"
      ? this._report.consumo_reale_gas : this._report.consumo_reale);
    if (real && real.disponibile) {
      const c = real;
      const u = this._kind === "gas" ? "smc" : "kwh";
      const unit = this._kind === "gas" ? "Smc" : "kWh";
      const price = cf && cf.prezzo_attuale != null ? Number(cf.prezzo_attuale) : null;
      const last = c[`ultimo_${u}`] ?? c.ultimo_kwh;
      const lastCost = price != null && last != null ? last * price : null;
      const yearCost = c.costo_mensile_stimato_eur != null ? c.costo_mensile_stimato_eur * 12 : null;
      const days = (c.ultimi_giorni || []).slice(-7).map(g =>
        `<span class="ie-day">${esc(String(g.data).slice(8, 10))}/${esc(String(g.data).slice(5, 7))} <b>${fmt(g[u] ?? g.valore ?? g.kwh, 1)}</b></span>`).join("");
      return `<div class="sec ie-box"><h2>Quanto consumi</h2>
        <div class="muted">Consumi reali del fornitore, aggiornati al ${esc(dataIt(c.ultimo_giorno))}.</div>
        <div class="ie-numrow">
          ${num(`Ultimo giorno · ${String(c.ultimo_giorno || "").slice(8, 10)}/${String(c.ultimo_giorno || "").slice(5, 7)}`, `${fmt(last, 1)} ${unit}`, lastCost != null ? `circa ${eur(lastCost)} di energia` : "")}
          ${num("Media al giorno", `${fmt(c[`media_giornaliera_30g_${u}`] ?? c.media_giornaliera_30g_kwh, 1)} ${unit}`, esc(dateItInTesto(c.base_dati || "")))}
          ${num(`${c.mese_riferimento ? meseNome(c.mese_riferimento) : "Mese"} finora`, `${fmt(c[`mese_${u}_registrati`] ?? c.mese_kwh_registrati, 0)} ${unit}`, `${c.mese_giorni_registrati}/${c.mese_giorni_totali} giorni${c.costo_mese_registrato_eur != null ? ` · circa ${eur0(c.costo_mese_registrato_eur)}` : ""}`)}
          ${num("Stima anno", `${fmt(c[`consumo_annuale_stimato_${u}`] ?? c.consumo_annuale_stimato_kwh, 0)} ${unit}`, yearCost != null ? `circa ${eur0(yearCost)} di energia` : "")}
        </div>${days ? `<div class="ie-days">${days}</div>` : ""}</div>`;
    }
    const p = this._proposteData(a, cf);
    const month = cf && cf.consumo_mese != null ? cf.consumo_mese
      : (p.consumo_annuo != null ? p.consumo_annuo / 12 : null);
    const year = p.consumo_annuo != null ? p.consumo_annuo
      : (month != null ? month * 12 : null);
    const monthCost = cf && cf.costo_mese_attuale_eur != null ? cf.costo_mese_attuale_eur
      : (p.costo_annuo_attuale_eur != null ? p.costo_annuo_attuale_eur / 12 : null);
    const yearCost = p.costo_annuo_attuale_eur != null ? p.costo_annuo_attuale_eur
      : (monthCost != null ? monthCost * 12 : null);
    if (month == null && year == null) return "";
    return `<div class="sec ie-box"><h2>Quanto consumi</h2>
      <div class="muted">${this._kind === "gas" ? "Consumo dichiarato nelle opzioni." : "Consumo dichiarato nelle opzioni."}</div>
      <div class="ie-numrow">
        ${num("Al mese", `${fmt(month, 0)} ${k.consUnit}`, monthCost != null ? `circa ${eur0(monthCost)}` : "media dichiarata")}
        ${num("All'anno", `${fmt(year, 0)} ${k.consUnit}`, yearCost != null ? `circa ${eur0(yearCost)}` : "")}
      </div></div>`;
  }

  _why(a, cf) {
    const k = KIND[this._kind];
    const p = this._proposteData(a, cf);
    const best = this._bestOffer(a, cf);
    let cur = cf && cf.costo_mese_attuale_eur != null ? Number(cf.costo_mese_attuale_eur) : null;
    let alt = cf && cf.costo_mese_alternativa_eur != null ? Number(cf.costo_mese_alternativa_eur) : null;
    let altLabel = cf && cf.tipo_alternativa === "fissa" ? "Offerta fissa tipo" : "Offerta indicizzata tipo";
    if (cur == null && p.costo_annuo_attuale_eur != null) cur = p.costo_annuo_attuale_eur / 12;
    if (alt == null && best && best.costo_totale_annuo_eur != null) {
      alt = best.costo_totale_annuo_eur / 12; altLabel = "Migliore alternativa";
    }
    if (cur == null || alt == null) return "";
    const max = Math.max(cur, alt, 0.01);
    const bar = (label, value, cls) => `<div class="ie-bar-row">
      <div class="ie-bar-lab"><span>${label}</span><b>${eur0(value)}/mese</b></div>
      <div class="ie-bar"><i class="${cls}" style="width:${Math.max(4, Math.round(value / max * 100))}%"></i></div></div>`;
    const curLabel = `<b>La tua offerta</b>${cf && cf.tipo_attuale === "fissa" ? " · prezzo bloccato" : cf && cf.tipo_attuale === "indicizzata" ? " · segue il mercato" : ""}`;
    let note = "";
    if (cf && cf.pareggio_indice != null && cf.tipo_attuale === "fissa")
      note = `In parole semplici: il prezzo di mercato è salito, il tuo è rimasto fermo. L'indicizzata tornerebbe conveniente solo se il mercato scendesse sotto <b>${fmt(cf.pareggio_indice)} ${k.unit}</b> per un po'.`;
    else if (this._kind === "gas")
      note = "Il prezzo del gas segue il mercato: può scendere, ma anche risalire in fretta d'inverno.";
    else
      note = "Stesso consumo per entrambe: cambia solo il prezzo dell'energia e la quota mensile.";
    return `<div class="sec ie-box"><h2>Perché conviene ${cur <= alt ? "tenerla" : "valutare il cambio"}</h2>
      <div class="muted">Stesso consumo${cf && cf.consumo_mese != null ? `, circa ${fmt(cf.consumo_mese, 0)} ${k.consUnit} al mese` : ""}. Solo energia e quota mensile, senza oneri e imposte.</div>
      ${bar(curLabel, cur, "green")}${bar(esc(altLabel), alt, "amber")}
      <p class="ie-note">${note}</p></div>`;
  }

  _alternatives(a, cf) {
    if (this._config.mostra_proposte === false) return "";
    const p = this._proposteData(a, cf);
    if (!p || p.disponibile === false || !Array.isArray(p.proposte) || !p.proposte.length)
      return `<div class="sec ie-box"><h2>Le migliori alternative</h2>
        <div class="muted">${esc(MOTIVI[p && p.motivo] || "Proposte non disponibili.")}</div></div>`;
    const rows = [];
    if (p.costo_annuo_attuale_eur != null)
      rows.push(`<div class="offer cur"><div><div class="who">La tua offerta attuale</div>
        <div class="det">${cf && cf.tipo_attuale === "fissa" ? "prezzo bloccato" : "la tua tariffa di oggi"}${a.scadenza && a.scadenza.scadenza ? ` fino al ${esc(dataIt(a.scadenza.scadenza))}` : ""}</div></div>
        <div class="tot"><b>${eur0(p.costo_annuo_attuale_eur)}</b><small>all'anno circa</small></div></div>`);
    for (const o of p.proposte.slice(0, 3)) {
      const saving = o.risparmio_annuo_eur != null ? Number(o.risparmio_annuo_eur) : null;
      const badge = saving > 0 ? `<span class="ie-badge">−${eur0(saving)}/anno</span>` : "";
      const det = o.tipo_prezzo === "fissa"
        ? (saving > 0 && saving < 100 ? "risparmio piccolo, prezzo bloccato" : "prezzo bloccato")
        : "segue il mercato: può salire e scendere";
      rows.push(`<div class="offer${saving > 0 ? " best" : ""}"><div>
        <div class="who">${esc(o.venditore || "")} · ${esc(o.nome || "")}${badge}</div>
        <div class="det">${det}${o.validita_fino ? ` · valida fino al ${esc(dataIt(o.validita_fino))}` : ""}${o.link ? ` · <a href="${esc(o.link)}" target="_blank" rel="noopener">scheda</a>` : ""}</div></div>
        <div class="tot"><b>${eur0(o.costo_totale_annuo_eur)}</b><small>all'anno circa</small></div></div>`);
    }
    return `<div class="sec ie-box"><h2>Le migliori alternative</h2>
      <div class="muted">Ordinate per costo annuo totale, non per prezzo unitario.</div>${rows.join("")}</div>`;
  }

  _details(a, cf) {
    const orario = this._kind === "luce" && this._config.mostra_orario !== false
      ? this._orarioSection() : "";
    return `<details class="ie-details"><summary>Dettagli tecnici</summary>
      <div class="ie-det-body">${this._kpis(a, cf)}${this._comparison(cf)}
      ${this._chart(a, cf)}${this._history(cf)}${orario}
      ${this._proposals(a, cf)}${this._scadenze(a)}
      <div class="src">Fonti: ${this._kind === "luce" ? "GME (PUN mensile/orario)" : "ARERA CMEM,m (PSV mesi chiusi), mese corrente stimato"} · proposte Open Data Portale Offerte · oneri, imposte e IVA esclusi: i confronti sono tra offerte, non la bolletta finale.</div>
      </div></details>`;
  }

  _content() {
    const k = KIND[this._kind];
    const a = this._attrs();
    const cf = a.confronto;
    if (!(a.serie_mensile || []).length) {
      if (this._loading && !this._explicitEntity)
        return `<div class="sec"><h2>${k.icon} ${esc(this._config.title || k.title)}</h2>
          <div class="muted">Caricamento dati Energia…</div></div>`;
      return `<div class="sec"><h2>${k.icon} ${esc(this._config.title || k.title)}</h2>
        <div class="muted">Dati Energia non disponibili.${this._reportError
          ? ` Report modulo Energia: ${esc(this._reportError)}.` : ""}
        Sensore cercato: ${esc(this._config[k.entity])} — in convivenza
        con Indici Energia gli entity_id Habix Insights possono avere
        suffisso _2: verifica in Impostazioni → Entità o imposta
        ${esc(k.entity)} nella card.</div>
        ${this._reportError ? `<button data-retry class="retry">Riprova</button>` : ""}</div>`;
    }
    return `<div class="head"><div><div class="title">${k.icon} ${esc(this._config.title || k.title)}</div>
      <div class="sub">La risposta prima, i dettagli solo se servono</div></div>
      <div class="upd">● aggiornato<br>${esc(dataIt(a.aggiornato || ""))}</div></div>
      <div class="ie-grid">${this._answer(a, cf)}${this._consumptionSimple(a, cf)}
      ${this._why(a, cf)}${this._alternatives(a, cf)}${this._details(a, cf)}</div>`;
  }

  _render() {
    if (!this._hass || !this._config) return;
    this.innerHTML = `<style>${IE_CSS}</style><div class="ie-card">${this._content()}</div>`;
    this.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => {
      this._tab = b.dataset.tab; this._render();
    });
    this.querySelectorAll("[data-retry]").forEach(b => b.onclick = () => {
      this._loadStarted = false; this._reportError = null;
      this._loading = true; this._maybeLoad(); this._render();
    });
  }
}

// Ogni tag ha la propria sottoclasse: lo stesso costruttore non può
// essere registrato sotto più nomi. I tag indici-energia-* sono alias
// di compatibilità per le plance esistenti.
class HabixInsightsEnergyLuceCard extends HabixInsightsEnergyCommodityCard {
  constructor() { super("luce"); }
  static getConfigElement() { return document.createElement("habix-insights-energy-luce-card-editor"); }
  static getStubConfig() { return { mostra_orario: true }; }
}
class HabixInsightsEnergyGasCard extends HabixInsightsEnergyCommodityCard {
  constructor() { super("gas"); }
  static getConfigElement() { return document.createElement("habix-insights-energy-gas-card-editor"); }
  static getStubConfig() { return {}; }
}
class IndiciEnergiaLuceCard extends HabixInsightsEnergyCommodityCard {
  constructor() { super("luce"); }
  static getConfigElement() { return document.createElement("indici-energia-luce-card-editor"); }
  static getStubConfig() { return { mostra_orario: true }; }
}
class IndiciEnergiaGasCard extends HabixInsightsEnergyCommodityCard {
  constructor() { super("gas"); }
  static getConfigElement() { return document.createElement("indici-energia-gas-card-editor"); }
  static getStubConfig() { return {}; }
}

// Card combinata: Luce (con orario) + Gas nella stessa card.
class HabixInsightsEnergyCombinedCard extends HTMLElement {
  constructor() { super(); this._kind = "luce"; }
  setConfig(config) {
    this._config = { mostra_orario: true, ...config };
    this._luce = document.createElement("habix-insights-energy-luce-card");
    this._gas = document.createElement("habix-insights-energy-gas-card");
    this._luce.setConfig(config || {});
    this._gas.setConfig(config || {});
    const refresh = () => { if (this._hass) this._renderCombined(); };
    this._luce._onUpdate = refresh;
    this._gas._onUpdate = refresh;
    if (!this._hass) this._renderCombined();
  }
  set hass(hass) {
    this._hass = hass;
    if (!this._luce) this.setConfig(this._config || {});
    this._luce._hass = hass; this._gas._hass = hass;
    this._luce._maybeLoad(); this._gas._maybeLoad();
    this._renderCombined();
  }
  _renderCombined() {
    const sub = this._kind === "gas" ? this._gas : this._luce;
    this.innerHTML = `<style>${IE_CSS}</style>
      <div class="ie-kind-tabs">
        <button data-kind="luce" class="${this._kind === "luce" ? "on" : ""}">💡 Luce</button>
        <button data-kind="gas" class="${this._kind === "gas" ? "on" : ""}">🔥 Gas</button>
      </div>
      <div class="ie-card">${sub._content()}</div>`;
    this.querySelectorAll("[data-kind]").forEach(b => b.onclick = () => {
      this._kind = b.dataset.kind; this._renderCombined();
    });
    this.querySelectorAll("[data-retry]").forEach(b => b.onclick = () => {
      for (const item of [this._luce, this._gas]) {
        item._loadStarted = false; item._reportError = null;
        item._loading = true; item._maybeLoad();
      }
      this._renderCombined();
    });
  }
  getCardSize() { return 16; }
  static getStubConfig() { return { mostra_orario: true }; }
}
class HabixInsightsEnergyCard extends HabixInsightsEnergyCombinedCard {
  static getConfigElement() { return document.createElement("habix-insights-energy-card-editor"); }
}
class IndiciEnergiaCard extends HabixInsightsEnergyCombinedCard {
  static getConfigElement() { return document.createElement("indici-energia-card-editor"); }
}

const IE_CSS = `
  .ie-combined{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;align-items:start}
  @media(min-width:900px){.ie-combined{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
  .ie-card{background:var(--ha-card-background,var(--card-background-color,#1b1c1e));border-radius:18px;
    border:1px solid var(--divider-color,rgba(255,255,255,.09));
    padding:18px;color:var(--primary-text-color);font-family:var(--primary-font-family,Arial,sans-serif);
    box-shadow:var(--ha-card-box-shadow,none);box-sizing:border-box}
  .ie-card *{box-sizing:border-box}
  .head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
  .title{font-size:20px;font-weight:800}.sub{color:var(--secondary-text-color);font-size:12px;margin-top:2px}
  .upd{color:var(--success-color,#34d399);font-size:11px;text-align:right;white-space:nowrap}
  .verdict{margin-top:16px;background:rgba(52,211,153,.10);border:1px solid rgba(52,211,153,.35);
    border-radius:18px;padding:16px;color:var(--primary-text-color,#f5f5f5)}
  .verdict.warn{background:rgba(251,191,36,.10);border-color:rgba(251,191,36,.35)}
  .vk{color:var(--success-color,#34d399);font-size:12px;font-weight:800;letter-spacing:.06em}
  .verdict.warn .vk{color:var(--warning-color,#fbbf24)}
  .vbig{font-size:25px;font-weight:850;margin:5px 0}
  .verdict p{margin:0;color:var(--secondary-text-color,#a8adb3);line-height:1.45;font-size:14px}
  .ie-tabs{display:grid;grid-template-columns:1fr 1fr;background:var(--secondary-background-color);
    border-radius:999px;padding:4px;margin:16px 0 4px}
  .ie-tabs button{border:0;background:transparent;color:var(--secondary-text-color);
    padding:9px;border-radius:999px;font-weight:700;cursor:pointer;font-size:14px}
  .ie-tabs button.on{background:var(--primary-text-color,#f5f5f5);color:var(--card-background-color,#111)}
  .kpis{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:12px}
  .kpi{background:var(--secondary-background-color);border-radius:18px;padding:14px;min-width:0}
  .kpi label{color:var(--secondary-text-color);font-size:12px}
  .kpi b{display:block;font-size:24px;margin:4px 0;overflow-wrap:anywhere}
  .kpi small{color:var(--secondary-text-color)}
  .green{color:var(--success-color,#34d399)}.red{color:var(--error-color,#f87171)}.amber{color:var(--warning-color,#fbbf24)}
  .sec{background:var(--secondary-background-color,#232527);border-radius:18px;padding:16px;margin-top:12px}
  .sec h2{font-size:16px;margin:0 0 4px}
  .muted{color:var(--secondary-text-color);font-size:12.5px;line-height:1.45}
  .vs{display:grid;grid-template-columns:1fr auto 1fr;gap:10px;align-items:stretch;margin-top:12px}
  .vsbox{background:var(--ha-card-background,var(--card-background-color));border-radius:16px;padding:13px;text-align:center;min-width:0}
  .vsbox.win{outline:2px solid #34d399}
  .vslab{color:var(--secondary-text-color);font-size:11px;text-transform:uppercase}
  .vsprice{font-size:25px;font-weight:800;margin:5px}
  .vsunit{font-size:12px;color:var(--secondary-text-color);line-height:1.4}
  .vsmonth{font-size:15px;margin-top:8px}
  .vsbadge{display:inline-block;background:#34d399;color:#111;border-radius:999px;
    padding:3px 9px;font-size:11px;font-weight:850;margin-top:8px}
  .vsmid{align-self:center;color:var(--secondary-text-color);font-weight:800}
  .vsbar{height:10px;border-radius:999px;background:var(--divider-color);margin-top:12px;overflow:hidden;display:flex}
  .vsbar i{display:block;height:100%}.vsf{background:#34d399}.vsi{background:#f87171}
  .vslegend{display:flex;justify-content:space-between;font-size:11px;color:var(--secondary-text-color);margin-top:4px}
  .chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
  .chip{background:var(--ha-card-background,var(--card-background-color));border-radius:999px;padding:7px 11px;font-size:12.5px}
  .chip b{color:#ffd60a}
  .bars{display:flex;align-items:flex-end;gap:5px;height:150px;margin-top:16px;
    border-bottom:1px solid var(--divider-color);position:relative}
  .b{flex:1;display:flex;flex-direction:column;align-items:center;gap:5px;height:100%;
    justify-content:flex-end;min-width:0}
  .bar{width:100%;border-radius:5px 5px 0 0;background:#ffd60a}
  .bar.psv{background:#64d2ff}
  .bar.part{opacity:.75;background:repeating-linear-gradient(45deg,#ffd60a 0 6px,#a98d00 6px 12px)}
  .bar.psv.part{background:repeating-linear-gradient(45deg,#64d2ff 0 6px,#2f7ea6 6px 12px)}
  .b label{font-size:10px;color:var(--secondary-text-color)}
  .fixedline{position:absolute;left:0;right:0;border-top:2px dashed #34d399;pointer-events:none}
  .fixedline span{position:absolute;right:0;top:-18px;color:var(--success-color,#34d399);font-size:11px;
    background:var(--secondary-background-color);padding:0 4px}
  table{width:100%;border-collapse:collapse;margin-top:10px;font-size:13px}
  td,th{padding:8px 4px;border-bottom:1px solid var(--divider-color);text-align:right}
  td:first-child,th:first-child{text-align:left}
  th{color:var(--secondary-text-color);font-weight:600}
  .formula{background:var(--ha-card-background,var(--card-background-color));border-radius:12px;
    padding:9px 12px;font-size:12px;margin-top:10px;line-height:1.5}
  .offer{display:flex;justify-content:space-between;gap:10px;
    background:var(--ha-card-background,var(--card-background-color));
    border-radius:14px;padding:11px 13px;margin-top:8px;align-items:center}
  .offer.best{outline:2px solid #34d399}.offer.cur{outline:1px dashed #64d2ff}
  .offer .who{font-weight:750;font-size:13.5px;overflow-wrap:anywhere}
  .offer .det{color:var(--secondary-text-color);font-size:11.5px;line-height:1.4;margin-top:2px;overflow-wrap:anywhere}
  .offer .tot{text-align:right;white-space:nowrap}.offer .tot b{font-size:17px}
  .offer .tot small{display:block;color:var(--secondary-text-color);font-size:10.5px}
  .note{color:var(--warning-color,#fbbf24);font-size:11.5px;line-height:1.5;margin-top:10px}
  .hbars{display:flex;align-items:flex-end;gap:3px;height:110px;margin-top:14px;
    border-bottom:1px solid var(--divider-color)}
  .hbar{width:100%;border-radius:4px 4px 0 0;background:#ffd60a}
  .hbar.past{background:var(--disabled-text-color,#7d838a)}.hbar.cur{background:#ff9f0a}
  .hbar.missing{background:var(--divider-color);opacity:.4}
  .avviogrid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-top:10px}
  .avviolab{color:var(--secondary-text-color);font-size:12px;min-height:28px}
  .avvioval{font-size:24px;font-weight:800}
  .src{color:var(--secondary-text-color);font-size:11px;margin-top:12px;line-height:1.4}
  .retry{margin-top:10px;border:1px solid var(--divider-color);background:transparent;
    color:var(--primary-text-color);border-radius:999px;padding:7px 14px;
    font-weight:700;cursor:pointer}

  .ie-kind-tabs{display:flex;gap:8px;margin:0 0 12px;flex-wrap:wrap}
  .ie-kind-tabs button{border:1px solid var(--divider-color,#333);
    background:var(--ha-card-background,var(--card-background-color,#1b1c1e));
    color:var(--primary-text-color,#f5f5f5);border-radius:999px;
    padding:10px 22px;font-size:15px;cursor:pointer}
  .ie-kind-tabs button.on{background:var(--primary-text-color,#f5f5f5);
    color:var(--card-background-color,#111);font-weight:700}
  .ie-grid{display:grid;grid-template-columns:minmax(0,1fr);gap:12px;margin-top:14px;align-items:start}
  @media(min-width:860px){.ie-grid{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}
    .ie-answer,.ie-details{grid-column:1/-1}}
  .ie-answer{background:linear-gradient(160deg,rgba(18,53,42,.92),rgba(23,61,46,.92));
    border:1px solid rgba(52,211,153,.45);border-radius:20px;padding:20px;color:#f5f5f5}
  .ie-answer.warn{background:linear-gradient(160deg,rgba(61,48,18,.92),rgba(71,56,20,.92));
    border-color:rgba(251,191,36,.45)}
  .ie-answer .vk{color:#7ee2ae}
  .ie-answer.warn .vk{color:#fbbf24}
  .ie-big{font-size:32px;font-weight:850;margin:8px 0 6px;line-height:1.12}
  .ie-lead{font-size:17px;line-height:1.45;color:#e8f5ee}
  .ie-pills{display:flex;flex-wrap:wrap;gap:8px;margin-top:16px}
  .ie-pill{background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.14);
    border-radius:999px;padding:8px 13px;font-size:13.5px}
  .ie-box{margin-top:0}
  .ie-box h2{font-size:19px}
  .ie-numrow{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:12px}
  .ie-num{background:var(--ha-card-background,var(--card-background-color));border-radius:16px;padding:14px;min-width:0}
  .ie-num label{display:block;color:var(--secondary-text-color);font-size:12.5px;margin-bottom:5px}
  .ie-num b{font-size:24px;overflow-wrap:anywhere}
  .ie-num small{display:block;color:var(--secondary-text-color);margin-top:4px;line-height:1.35}
  .ie-days{display:flex;gap:7px;flex-wrap:wrap;margin-top:12px}
  .ie-day{background:var(--ha-card-background,var(--card-background-color));border-radius:999px;padding:7px 11px;font-size:13.5px}
  .ie-day b{color:#ffd54f}
  .ie-bar-row{margin:15px 0}
  .ie-bar-lab{display:flex;justify-content:space-between;gap:10px;margin-bottom:7px}
  .ie-bar-lab span{color:var(--secondary-text-color)}
  .ie-bar{height:16px;background:var(--divider-color,rgba(255,255,255,.12));border-radius:999px;overflow:hidden}
  .ie-bar i{display:block;height:100%;border-radius:999px}
  .ie-bar i.green{background:#35c759}.ie-bar i.amber{background:#f5b301}
  .ie-note{color:var(--secondary-text-color);line-height:1.45}
  .ie-badge{display:inline-block;background:rgba(52,211,153,.16);color:#7ee2ae;
    border-radius:999px;padding:3px 9px;font-size:12px;font-weight:800;margin-left:6px}
  .ie-details{background:var(--secondary-background-color,#232527);
    border:1px solid var(--divider-color,rgba(255,255,255,.09));border-radius:20px;padding:4px 18px}
  .ie-details summary{cursor:pointer;font-size:17px;font-weight:750;padding:16px 0;list-style:none}
  .ie-details summary::-webkit-details-marker{display:none}
  .ie-details summary:after{content:"＋";float:right;color:var(--secondary-text-color)}
  .ie-details[open] summary:after{content:"－"}
  .ie-det-body{padding-bottom:16px}
  .ie-det-body .kpis{margin-top:0}
  @media(max-width:420px){.kpis{grid-template-columns:1fr 1fr}.vsprice{font-size:21px}
    .avvioval{font-size:19px}.offer{align-items:flex-start}}
`;

// Editor visivi: chiavi ignote preservate, vuoti/default rimossi.
function ieSchema(kind) {
  const common = [
    { name: "title", label: "Titolo (vuoto = predefinito)", selector: { text: {} } },
    { name: "mostra_proposte", label: "Mostra proposte cambio offerta ARERA",
      default: true, selector: { boolean: {} } },
    { name: "mostra_storico", label: "Mostra simulazione storica",
      default: true, selector: { boolean: {} } },
  ];
  if (kind === "luce") return [
    { name: "mostra_orario", label: "Mostra scheda PUN orario e costo avvio",
      default: true, selector: { boolean: {} } },
    ...common,
    { name: "pun_entity", label: "Sensore PUN mensile",
      default: "sensor.indici_energia_pun_mensile", selector: { entity: { domain: "sensor" } } },
    { name: "pun_orario_entity", label: "Sensore PUN orario",
      default: "sensor.indici_energia_pun_orario", selector: { entity: { domain: "sensor" } } },
    { name: "costo_avvio_entity", label: "Sensore costo avvio elettrodomestico",
      default: "sensor.indici_energia_costo_avvio_elettrodomestico",
      selector: { entity: { domain: "sensor" } } },
  ];
  if (kind === "gas") return [
    ...common,
    { name: "psv_entity", label: "Sensore PSV mensile",
      default: "sensor.indici_energia_psv_mensile", selector: { entity: { domain: "sensor" } } },
  ];
  return [
    { name: "mostra_orario", label: "Mostra PUN orario e costo avvio",
      default: true, selector: { boolean: {} } },
    ...common,
    { name: "pun_entity", label: "Sensore PUN mensile",
      default: "sensor.indici_energia_pun_mensile", selector: { entity: { domain: "sensor" } } },
    { name: "psv_entity", label: "Sensore PSV mensile",
      default: "sensor.indici_energia_psv_mensile", selector: { entity: { domain: "sensor" } } },
    { name: "pun_orario_entity", label: "Sensore PUN orario",
      default: "sensor.indici_energia_pun_orario", selector: { entity: { domain: "sensor" } } },
    { name: "costo_avvio_entity", label: "Sensore costo avvio elettrodomestico",
      default: "sensor.indici_energia_costo_avvio_elettrodomestico",
      selector: { entity: { domain: "sensor" } } },
  ];
}
function ieEditorClass(kind) {
  return class extends HTMLElement {
    setConfig(config) {
      const next = { ...(config || {}) };
      if (this._rendered && JSON.stringify(next) === JSON.stringify(this._config)) return;
      this._config = next;
      this._render();
    }
    set hass(hass) {
      this._hass = hass;
      const form = this.querySelector("ha-form");
      if (form) form.hass = hass;
    }
    _render() {
      this._rendered = true;
      const schema = ieSchema(kind);
      this.innerHTML = `<div style="display:grid;gap:12px;padding:8px 0">
        <div style="color:var(--secondary-text-color);font-size:.9em">Tariffa attuale, alternativa, consumi e proposte ARERA si configurano nelle opzioni dell'integrazione Habix Insights (modulo Energia/Prezzi) o dalla pagina Habix, non nella card.</div>
      </div>`;
      const form = document.createElement("ha-form");
      form.hass = this._hass;
      const data = { ...(this._config || {}) };
      for (const f of schema)
        if (data[f.name] === undefined && f.default !== undefined) data[f.name] = f.default;
      form.data = data;
      form.schema = schema;
      form.computeLabel = field => field.label || field.name;
      form.addEventListener("value-changed", ev => {
        const config = { ...(this._config || {}) };
        for (const f of schema) {
          const v = ev.detail.value ? ev.detail.value[f.name] : undefined;
          if (v === "" || v === null || v === undefined ||
              (f.default !== undefined && v === f.default)) delete config[f.name];
          else config[f.name] = v;
        }
        this._config = config;
        this.dispatchEvent(new CustomEvent("config-changed", {
          detail: { config }, bubbles: true, composed: true,
        }));
      });
      this.firstElementChild.appendChild(form);
    }
  };
}
// Registrazione protetta: in convivenza con Indici Energia gli alias
// possono essere già definiti dal suo script (o viceversa): chi arriva
// secondo non ridefinisce nulla e non rompe la sessione. I tag
// habix-insights-energy-* sono sempre nuovi e vengono definiti qui.
function defineIfMissing(tag, cls) {
  if (!customElements.get(tag)) customElements.define(tag, cls);
}
for (const [tag, cls] of [
  ["habix-insights-energy-card", HabixInsightsEnergyCard],
  ["habix-insights-energy-luce-card", HabixInsightsEnergyLuceCard],
  ["habix-insights-energy-gas-card", HabixInsightsEnergyGasCard],
  ["habix-insights-energy-card-editor", ieEditorClass("combinata")],
  ["habix-insights-energy-luce-card-editor", ieEditorClass("luce")],
  ["habix-insights-energy-gas-card-editor", ieEditorClass("gas")],
  ["indici-energia-card", IndiciEnergiaCard],
  ["indici-energia-luce-card", IndiciEnergiaLuceCard],
  ["indici-energia-gas-card", IndiciEnergiaGasCard],
  ["indici-energia-card-editor", ieEditorClass("combinata")],
  ["indici-energia-luce-card-editor", ieEditorClass("luce")],
  ["indici-energia-gas-card-editor", ieEditorClass("gas")],
]) {
  defineIfMissing(tag, cls);
}
window.customCards = window.customCards || [];
for (const card of [
  { type: "habix-insights-energy-luce-card", name: "Habix Insights · Energia Luce",
    description: "PUN, confronto bidirezionale fissa/indicizzata, proposte ARERA a costo totale, PUN orario e costo avvio.",
    preview: true },
  { type: "habix-insights-energy-gas-card", name: "Habix Insights · Energia Gas",
    description: "PSV, confronto bidirezionale indicizzata/fissa, proposte ARERA a costo totale e storico.",
    preview: true },
  { type: "habix-insights-energy-card", name: "Habix Insights · Energia",
    description: "Card combinata Luce + Gas del modulo Energia/Prezzi: preferire le card separate.",
    preview: true },
  { type: "indici-energia-luce-card", name: "Indici Energia · Luce (compatibilità)",
    description: "Alias di compatibilità della card Energia Luce per le plance esistenti.",
    preview: true },
  { type: "indici-energia-gas-card", name: "Indici Energia · Gas (compatibilità)",
    description: "Alias di compatibilità della card Energia Gas per le plance esistenti.",
    preview: true },
  { type: "indici-energia-card", name: "Indici Energia (compatibilità)",
    description: "Alias di compatibilità della card combinata Luce + Gas per le plance esistenti.",
    preview: true },
]) {
  if (!window.customCards.some(c => c.type === card.type))
    window.customCards.push(card);
}
console.info(`Habix Insights Energia card ${VERSION}`);
window.__habixInsightsEnergyCard = HabixInsightsEnergyCard;
})();
/* Habix Insights - pannello v0.3.15 (non modificabile, stile Habix) */
(() => {
const PANEL_VERSION = "0.3.15";

// Classi fresche per il pannello: un costruttore gia registrato in
// sessione non puo essere registrato con un altro tag (Illegal
// constructor). Copia dei descrittori su una classe nuova.
function freshCardClass(cls, init) {
  class Fresh extends HTMLElement {
    constructor() { super(); if (init) init(this); }
  }
  let proto = cls.prototype;
  while (proto && proto !== HTMLElement.prototype) {
    Object.defineProperties(Fresh.prototype,
      Object.getOwnPropertyDescriptors(proto));
    proto = Object.getPrototypeOf(proto);
  }
  return Fresh;
}
if (!customElements.get("habix-insights-climate-card-0-3-15")) {
  customElements.define("habix-insights-climate-card-0-3-15",
    freshCardClass(window.__habixInsightsClimateCard, (el) => {
      el.attachShadow({ mode: "open" });
      el._range = "today"; el._start = ""; el._end = "";
      el._data = null; el._error = null; el._loading = true;
      el._zoneId = null; el._signature = "";
    }));
}
if (!customElements.get("habix-insights-energy-card-0-3-15")) {
  customElements.define("habix-insights-energy-card-0-3-15",
    freshCardClass(window.__habixInsightsEnergyCard));
}
const MODULES = [
  { id: "clima", label: "Clima", tag: "habix-insights-climate-card-0-3-15",
    url: "/habix_insights/habix-insights-climate-card.js" },
  { id: "energia", label: "Energia e prezzi", tag: "habix-insights-energy-card-0-3-15",
    url: "/habix_insights/habix-insights-energy-card.js" },
];

class HabixInsightsPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._module = "clima";
    this._card = null;
  }

  set hass(hass) {
    this._hass = hass;
    if (this._card) this._card.hass = hass;
    if (!this._rendered) this._render();
  }

  get hass() { return this._hass; }

  connectedCallback() { this._render(); }

  _render() {
    this._rendered = true;
    const tabs = MODULES.map((m) =>
      `<button class="tab ${m.id === this._module ? "active" : ""}" data-module="${m.id}">${m.label}</button>`
    ).join("");
    this.shadowRoot.innerHTML = `
      <style>
        :host{display:block;min-height:100%;background:var(--primary-background-color,#101112);
          color:var(--primary-text-color,#f5f5f5);font-family:var(--paper-font-body1_-_font-family,Roboto,sans-serif)}
        header{display:flex;align-items:center;gap:12px;padding:12px 16px;
          border-bottom:1px solid var(--divider-color,rgba(255,255,255,.12))}
        .menu{background:none;border:0;color:inherit;font-size:22px;cursor:pointer;padding:4px}
        .logo{width:34px;height:34px;border-radius:9px;overflow:hidden;flex:none}
        .logo img{display:block;width:34px;height:34px}
        h1{font-size:19px;margin:0;font-weight:600}
        .sub{font-size:12px;color:var(--secondary-text-color,#a8adb3)}
        main{max-width:980px;margin:0 auto;padding:14px}
        .tabs{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 14px}
        .tab{border:1px solid var(--divider-color,#333);background:transparent;color:inherit;
          padding:8px 16px;border-radius:999px;cursor:pointer;font-size:14px}
        .tab.active{background:#fff;color:#111;border-color:#fff;font-weight:600}
        .loading{padding:24px 4px;font-size:14px;color:var(--secondary-text-color,#a8adb3)}
      </style>
      <header>
        <button class="menu" id="menu" aria-label="Menu">☰</button>
        <div class="logo"><img src="/habix_insights/logo.png" alt="" width="34" height="34"></div>
        <div><h1>Habix Insights</h1><div class="sub">Analisi, storico e proposte · v${PANEL_VERSION}</div></div>
      </header>
      <main>
        <div class="tabs">${tabs}</div>
        <div id="content"><div class="loading">Caricamento…</div></div>
      </main>`;
    this.shadowRoot.querySelector("#menu").addEventListener("click", () => {
      this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }));
    });
    this.shadowRoot.querySelectorAll("[data-module]").forEach((el) =>
      el.addEventListener("click", () => {
        this._module = el.dataset.module;
        this._render();
      }));
    this._mountCard();
  }

  async _mountCard() {
    const mod = MODULES.find((m) => m.id === this._module) || MODULES[0];
    const content = this.shadowRoot.querySelector("#content");
    try {
      // Card incluse in questo stesso file: nessun caricamento
      // dinamico (import/script restavano appesi in Companion).
      if (!customElements.get(mod.tag)) throw new Error("modulo assente");
    } catch (err) {
      content.innerHTML = `<div class="loading">Modulo non caricato.
        <button class="tab" id="retry">Riprova</button></div>`;
      const retry = content.querySelector("#retry");
      if (retry) retry.addEventListener("click", () => this._render());
      return;
    }
    if (this._module !== mod.id) return;
    try {
      const card = document.createElement(mod.tag);
      if (card.setConfig) card.setConfig({ type: `custom:${mod.tag}` });
      if (this._hass) card.hass = this._hass;
      this._card = card;
      content.replaceChildren(card);
    } catch (err) {
      content.innerHTML = `<div class="loading">Errore modulo: ${String(err && err.message || err)}</div>`;
    }
  }
}

// Solo il tag corrente, come classe fresca: sottoclassare una classe
// gia registrata in sessione e illegale e blocca tutto lo script.
if (!customElements.get("habix-insights-panel-0-3-15")) {
  customElements.define("habix-insights-panel-0-3-15",
    freshCardClass(HabixInsightsPanel, (el) => {
      el.attachShadow({ mode: "open" });
      el._hass = null; el._module = "clima"; el._card = null;
    }));
}
})();
