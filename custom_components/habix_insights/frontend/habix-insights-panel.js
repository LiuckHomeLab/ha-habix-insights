/* Habix Insights - pannello v0.2.5 (non modificabile, stile Habix) */
const PANEL_VERSION = "0.2.5";
const MODULES = [
  { id: "clima", label: "Clima", tag: "habix-insights-climate-card",
    url: "/habix_insights/habix-insights-climate-card.js" },
  { id: "energia", label: "Energia e prezzi", tag: "habix-insights-energy-card",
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
        .logo{width:34px;height:34px;border-radius:9px;background:#f4f6f8;
          display:flex;align-items:center;justify-content:center}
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
        <div class="logo"><svg viewBox="0 0 100 100" width="26" height="26" aria-hidden="true">
          <defs><linearGradient id="hg" x1="0" x2="1"><stop offset="0" stop-color="#0091c9"/>
          <stop offset="1" stop-color="#673ab7"/></linearGradient></defs>
          <path d="M18 46 L50 18 L82 46" fill="none" stroke="url(#hg)" stroke-width="10"
            stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M20 68 Q35 55 50 68 T80 68" fill="none" stroke="#f5b301" stroke-width="9"
            stroke-linecap="round"/>
          <path d="M20 84 Q35 71 50 84 T80 84" fill="none" stroke="url(#hg)" stroke-width="9"
            stroke-linecap="round" opacity=".55"/></svg></div>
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
      if (!customElements.get(mod.tag)) {
        try {
          await import(`${mod.url}?v=${PANEL_VERSION}`);
        } catch (importErr) {
          await new Promise((resolve, reject) => {
            const script = document.createElement("script");
            script.src = `${mod.url}?v=${PANEL_VERSION}`;
            script.onload = resolve;
            script.onerror = reject;
            document.head.appendChild(script);
          });
        }
      }
      await Promise.race([
        customElements.whenDefined(mod.tag),
        new Promise((_, reject) =>
          setTimeout(() => reject(new Error("timeout")), 10000)),
      ]);
    } catch (err) {
      content.innerHTML = `<div class="loading">Modulo non caricato.
        <button class="tab" id="retry">Riprova</button></div>`;
      const retry = content.querySelector("#retry");
      if (retry) retry.addEventListener("click", () => this._render());
      return;
    }
    if (this._module !== mod.id) return;
    const card = document.createElement(mod.tag);
    if (card.setConfig) card.setConfig({ type: `custom:${mod.tag}` });
    if (this._hass) card.hass = this._hass;
    this._card = card;
    content.replaceChildren(card);
  }
}

for (const tag of ["habix-insights-panel", "habix-insights-panel-0-2-2",
                   "habix-insights-panel-0-2-3", "habix-insights-panel-0-2-4",
                   "habix-insights-panel-0-2-5"]) {
  if (!customElements.get(tag)) {
    customElements.define(tag, class extends HabixInsightsPanel {});
  }
}
