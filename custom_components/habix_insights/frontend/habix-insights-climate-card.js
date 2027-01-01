/* Habix Insights - card Analisi Clima v0.3.14 */
(() => {
const HABIX_INSIGHTS_VERSION = "0.3.14";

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
