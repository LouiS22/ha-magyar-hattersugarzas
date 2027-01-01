/**
 * Háttérsugárzás kártyák Home Assistanthoz.
 * Minden kártya egyetlen helyszín adatát mutatja. Az integráció tölti be,
 * külön Lovelace-erőforrást nem kell felvenni.
 */
(() => {
  "use strict";

  const PLATFORM = "hattersugarzas";
  const UNIT = "nSv/h";
  const SCALE_MAX = 600;

  // Határértékek és színek az adatforrás „Magyarázat” táblázatából.
  const LEVELS = [
    { key: "normal", range: "0 – 250", from: 0, to: 250, color: "#008000", ink: "#fff", icon: "mdi:check-circle" },
    { key: "warning", range: "250 – 500", from: 250, to: 500, color: "#ff8000", ink: "#000", icon: "mdi:alert" },
    { key: "alert", range: "> 500", from: 500, to: SCALE_MAX, color: "#ff0000", ink: "#000", icon: "mdi:alarm-light" },
  ];
  const levelFor = (v) => (v > 500 ? LEVELS[2] : v > 250 ? LEVELS[1] : LEVELS[0]);

  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

  /* ---------- Szövegek ---------- */

  const TEXT = {
    hu: {
      locale: "hu-HU",
      levels: { normal: "Normál érték", warning: "Figyelmeztetés", alert: "Riasztás" },
      radiation: "Háttérsugárzás",
      measured: (time) => `Mérés: ${time}`,
      stale: "24 órán túl nincs új mérés",
      noData: "Jelenleg nincs friss mérési adat erről a helyszínről.",
      noDataShort: "Nincs friss adat",
      noStation: "Nincs beállított helyszín. Vedd fel a „Háttérsugárzás Magyarország” integrációt, vagy válaszd ki a helyszín szenzorát a kártya beállításai között.",
      loading: "Előzmények betöltése…",
      loadError: "Az előzmények nem tölthetők be.",
      noHistory: "Még nincs elég előzmény, a grafikon a mérésekkel együtt épül fel.",
      min: "Min.", avg: "Átlag", max: "Max.",
      form: { entity: "Helyszín szenzora", name: "Egyedi név", language: "Nyelv / Language", hours: "Időtartam" },
      help: { language: "Üresen hagyva az integrációban választott nyelv." },
      hours: { 12: "12 óra", 24: "24 óra", 72: "3 nap", 168: "7 nap", 720: "30 nap" },
      cards: {
        gauge: ["Háttérsugárzás – műszer", "Félköríves műszer a három színzónával."],
        scale: ["Háttérsugárzás – színskála", "Vízszintes skála a hivatalos színkódok magyarázatával."],
        symbol: ["Háttérsugárzás – sugárjel", "Nagy sugárjel, amely a szint színére vált."],
        history: ["Háttérsugárzás – idősor", "Grafikon 12 órától 30 napig, minimummal, átlaggal, maximummal."],
        compact: ["Háttérsugárzás – kompakt", "Egysoros kártya."],
      },
    },
    en: {
      locale: "en-GB",
      levels: { normal: "Normal", warning: "Warning", alert: "Alert" },
      radiation: "Background radiation",
      measured: (time) => `Measured: ${time}`,
      stale: "No new data for over 24 hours",
      noData: "There is no recent measurement from this location.",
      noDataShort: "No recent data",
      noStation: "No location is set up. Add the “Háttérsugárzás Magyarország” integration, or select the location's sensor in the card settings.",
      loading: "Loading history…",
      loadError: "The history could not be loaded.",
      noHistory: "Not enough history yet. The chart fills up as measurements arrive.",
      min: "Min.", avg: "Average", max: "Max.",
      form: { entity: "Sensor of the location", name: "Custom name", language: "Nyelv / Language", hours: "Time range" },
      help: { language: "Leave empty to use the language chosen in the integration." },
      hours: { 12: "12 hours", 24: "24 hours", 72: "3 days", 168: "7 days", 720: "30 days" },
      cards: {
        gauge: ["Background radiation – gauge", "Semicircular gauge with the three colour zones."],
        scale: ["Background radiation – colour scale", "Horizontal scale with the official colour codes explained."],
        symbol: ["Background radiation – symbol", "Large radiation symbol in the colour of the level."],
        history: ["Background radiation – history", "Chart from 12 hours to 30 days with minimum, average and maximum."],
        compact: ["Background radiation – compact", "Single-row card."],
      },
    },
  };
  for (const t of Object.values(TEXT)) {
    t.time = new Intl.DateTimeFormat(t.locale, {
      timeZone: "Europe/Budapest", month: "short", day: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    });
    t.num = (v) => Math.round(v).toLocaleString(t.locale);
  }

  const TREFOIL = (() => {
    const p = (r, deg) => {
      const a = (deg * Math.PI) / 180;
      return `${(50 + r * Math.sin(a)).toFixed(2)} ${(50 - r * Math.cos(a)).toFixed(2)}`;
    };
    const blade = (d) =>
      `M${p(13, d - 30)}L${p(42, d - 30)}A42 42 0 0 1 ${p(42, d + 30)}L${p(13, d + 30)}A13 13 0 0 0 ${p(13, d - 30)}Z`;
    return `<path d="${[60, 180, 300].map(blade).join("")}"/><circle cx="50" cy="50" r="8.5"/>`;
  })();

  /* ---------- Entitás megkeresése ---------- */

  // A fordítási kulcs nyelvet is tartalmaz: radiation_hu, radiation_en.
  const isKind = (e, kind) =>
    e?.platform === PLATFORM && (e.translation_key || "").replace(/_(hu|en)$/, "") === kind;
  const isRadiation = (e) => isKind(e, "radiation");

  /** A kártyán megadott nyelv, aztán az integrációban választott, végül a magyar. A HA nyelve nem számít. */
  const pickLang = (config, hass, id) =>
    [config?.language, hass?.entities?.[id]?.translation_key?.split("_").at(-1)].find((l) => TEXT[l]) ?? "hu";

  // A szerkesztő és a kártyaválasztó nem kapja meg a kártya beállításait, ezért megjegyezzük.
  let formLanguage;
  const currentText = (language) => {
    const hass = document.querySelector("home-assistant")?.hass;
    return TEXT[pickLang({ language }, hass, findEntity(hass))];
  };

  function sibling(hass, entityId, key) {
    const deviceId = hass.entities?.[entityId]?.device_id;
    if (!deviceId) return undefined;
    return Object.values(hass.entities).find(
      (e) => e.device_id === deviceId && isKind(e, key)
    )?.entity_id;
  }

  function findEntity(hass, configured) {
    if (!hass) return undefined;
    if (!configured) return Object.values(hass.entities || {}).find(isRadiation)?.entity_id;
    // Ha a felhasználó a szint- vagy időpont-szenzort választotta, a mért értékre váltunk.
    if (isRadiation(hass.entities?.[configured])) return configured;
    return sibling(hass, configured, "radiation") || configured;
  }

  /**
   * Helyszíncsere után a kártyán megadott szenzor már nem létezik. Ha csak egy helyszín
   * van, a kártya arra vált. Egyedi névnél nem, mert az a régi helyszínt nevezheti meg.
   */
  function entityOf(hass, config) {
    const id = config.entity;
    if (id && !config.name && !hass.entities?.[id] && !hass.states[id]) {
      const all = Object.values(hass.entities || {}).filter(isRadiation);
      if (all.length === 1) return all[0].entity_id;
    }
    return findEntity(hass, id);
  }

  /* ---------- Közös alap ---------- */

  const BASE_CSS = `
    :host { display: block; height: 100%; container-type: inline-size; }
    ha-card { height: 100%; box-sizing: border-box; padding: 16px; color: var(--primary-text-color);
      display: flex; flex-direction: column; gap: 12px; overflow: hidden; }
    .tap { cursor: pointer; }
    .tap:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; border-radius: 8px; }
    .head { display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 8px; }
    .title { min-width: 0; }
    .name { font-size: 16px; font-weight: 500; line-height: 1.3; overflow-wrap: anywhere; }
    .sub { font-size: 12px; line-height: 1.4; color: var(--secondary-text-color); }
    .badge { display: inline-flex; align-items: center; gap: 4px; flex: none; padding: 3px 10px 3px 7px;
      border-radius: 999px; font-size: 12px; font-weight: 600; line-height: 18px; white-space: nowrap; }
    .badge ha-icon { --mdc-icon-size: 16px; display: inline-flex; }
    .value { font-size: 40px; font-weight: 600; line-height: 1; }
    .unit { font-size: 14px; font-weight: 400; color: var(--secondary-text-color); margin-left: 4px; }
    .stale { display: flex; align-items: center; gap: 6px; padding: 6px 10px; border-radius: 6px; font-size: 13px; font-weight: 600;
      line-height: 1.3; background: var(--secondary-background-color); color: var(--primary-text-color); }
    .stale ha-icon { --mdc-icon-size: 18px; display: inline-flex; flex: none; }
    .empty { padding: 12px 0; color: var(--secondary-text-color); line-height: 1.45; }
    svg { display: block; }
    svg text { fill: var(--secondary-text-color); font-family: inherit; }
  `;

  class BaseCard extends HTMLElement {
    static css = "";
    static noData = "noData";
    static size = 3;
    static grid = { columns: 12, min_columns: 6 };

    static getConfigForm() {
      return {
        schema: [
          { name: "entity", selector: { entity: { filter: { integration: PLATFORM } } } },
          { name: "name", selector: { text: {} } },
          {
            name: "language",
            selector: { select: { mode: "dropdown", options: [{ value: "hu", label: "Magyar" }, { value: "en", label: "English" }] } },
          },
        ],
        computeLabel: (field) => currentText(formLanguage).form[field.name],
        computeHelper: (field) => currentText(formLanguage).help[field.name],
      };
    }

    static getStubConfig(hass) {
      const entity = findEntity(hass);
      return entity ? { entity } : {};
    }

    setConfig(config) {
      if (!config) throw new Error("Hiányzó kártyabeállítás / Missing card configuration");
      if (config.language && !TEXT[config.language]) {
        throw new Error(`Ismeretlen nyelv / Unknown language: ${config.language}. hu, en`);
      }
      formLanguage = config.language;
      this._config = config;
      this._last = undefined;
      this._update();
    }

    set hass(hass) {
      this._hass = hass;
      this._update();
    }

    getCardSize() {
      return this.constructor.size;
    }

    getGridOptions() {
      return this.constructor.grid;
    }

    _update() {
      if (!this._hass || !this._config) return;
      this._entity = entityOf(this._hass, this._config);
      const state = this._hass.states[this._entity];
      const lang = pickLang(this._config, this._hass, this._entity);
      if (this._last && this._last.state === state && this._last.entity === this._entity && this._last.lang === lang) return;
      this._last = { state, entity: this._entity, lang };
      this._t = TEXT[lang];
      this._render(this._read(state));
    }

    _read(state) {
      const registry = this._hass.entities?.[this._entity];
      const device = this._hass.devices?.[registry?.device_id];
      const attrs = state?.attributes || {};
      const value = state ? parseFloat(state.state) : NaN;
      const measured =
        attrs.measured_at || this._hass.states[sibling(this._hass, this._entity, "measured_at")]?.state;
      const date = measured ? new Date(measured) : undefined;
      return {
        exists: !!state,
        ok: Number.isFinite(value),
        value,
        level: levelFor(value),
        name: this._config.name || attrs.station || device?.name || this._t.radiation,
        operator: attrs.operator,
        stale: attrs.stale === true,
        date: date && !isNaN(date) ? date : undefined,
      };
    }

    _time(d) {
      if (!d.date) return "";
      return this._t.measured(esc(this._t.time.format(d.date)));
    }

    /** Jelzés, ha 24 órán túl sem érkezett új mérés; a feltételt az integráció számolja. */
    _stale(d) {
      return d.stale ? `<div class="stale"><ha-icon icon="mdi:clock-alert-outline"></ha-icon>${this._t.stale}</div>` : "";
    }

    _badge(level) {
      return `<span class="badge" style="background:${level.color};color:${level.ink}">
        <ha-icon icon="${level.icon}"></ha-icon>${this._t.levels[level.key]}</span>`;
    }

    _head(d) {
      const sub = [d.operator && esc(d.operator), this._time(d)].filter(Boolean).join(" · ");
      return `<div class="head"><div class="title"><div class="name">${esc(d.name)}</div>
        <div class="sub">${sub}</div></div>${d.ok ? this._badge(d.level) : ""}</div>${this._stale(d)}`;
    }

    _render(d) {
      if (!this.shadowRoot) this.attachShadow({ mode: "open" });
      let body;
      if (!d.exists) {
        body = `<div class="empty">${this._t.noStation}</div>`;
      } else if (!d.ok) {
        body = `${this._head(d)}<div class="empty">${this._t[this.constructor.noData]}</div>`;
      } else {
        body = this._body(d);
      }
      this.shadowRoot.innerHTML =
        `<style>${BASE_CSS}${this.constructor.css}</style><ha-card>${body}</ha-card>`;
      if (d.exists) this._bindTap(this._tapTarget(d));
      if (d.ok) this._after(d);
    }

    _tapTarget() {
      return this.shadowRoot.querySelector("ha-card");
    }

    _bindTap(el) {
      const open = () =>
        this.dispatchEvent(
          new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: this._entity } })
        );
      el.classList.add("tap");
      el.tabIndex = 0;
      el.setAttribute("role", "button");
      el.addEventListener("click", open);
      el.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          open();
        }
      });
    }

    _after() {}
  }

  /* ---------- 1. Műszer ---------- */

  class GaugeCard extends BaseCard {
    static size = 4;
    static css = `
      .dial { width: 100%; max-width: 340px; margin: 0 auto; }
      .dial svg { width: 100%; height: auto; }
      .dial .num { font-size: 44px; font-weight: 600; fill: var(--primary-text-color); }
      .dial .lbl { font-size: 11px; }
      .dial .u { font-size: 13px; }
      @container (max-width: 240px) { .dial .lbl { font-size: 20px; } .dial .u { font-size: 22px; } }
    `;

    _body(d) {
      const cx = 140, cy = 132, r = 100;
      const pt = (radius, v) => {
        const a = Math.PI * (1 - clamp(v, 0, SCALE_MAX) / SCALE_MAX);
        return [(cx + radius * Math.cos(a)).toFixed(2), (cy - radius * Math.sin(a)).toFixed(2)];
      };
      const gap = 2.5; // a zónák közti kis hézag, a skála egységében
      const arcs = LEVELS.map((l, i) => {
        const a = pt(r, l.from + (i ? gap : 0));
        const b = pt(r, l.to - (i < 2 ? gap : 0));
        const on = l === d.level;
        return `<path d="M${a.join(" ")}A${r} ${r} 0 0 1 ${b.join(" ")}" fill="none" stroke="${l.color}"
          stroke-width="${on ? 18 : 12}" opacity="${on ? 1 : 0.45}"/>`;
      }).join("");
      const ticks = [0, 250, 500]
        .map((t) => {
          const [x, y] = pt(t ? r + 18 : r, t);
          return `<text class="lbl" x="${x}" y="${t ? y : cy + 14}" text-anchor="middle">${t}</text>`;
        })
        .join("");
      const deg = (clamp(d.value, 0, SCALE_MAX) / SCALE_MAX) * 180;
      const pointer = `<g transform="rotate(${deg.toFixed(2)} ${cx} ${cy})">
        <path d="M${cx - r + 6} ${cy}l19 -7.5v15z" fill="var(--primary-text-color)"
          stroke="var(--ha-card-background, var(--card-background-color, #fff))" stroke-width="2"/></g>`;
      return `${this._head(d)}<div class="dial"><svg viewBox="0 0 280 150" role="img"
        aria-label="${this._t.num(d.value)} ${UNIT}, ${this._t.levels[d.level.key]}">${arcs}${ticks}${pointer}
        <text class="num" x="${cx}" y="${cy - 20}" text-anchor="middle">${this._t.num(d.value)}</text>
        <text class="u" x="${cx}" y="${cy}" text-anchor="middle">${UNIT}</text></svg></div>`;
    }
  }

  /* ---------- 2. Színskála ---------- */

  class ScaleCard extends BaseCard {
    static size = 5;
    static css = `
      .bar { position: relative; padding-top: 14px; }
      .segs { display: flex; gap: 2px; height: 14px; border-radius: 4px; overflow: hidden; }
      .pin { position: absolute; top: 0; width: 0; height: 32px; }
      .pin::before { content: ""; position: absolute; left: -7px; top: 0; border: 7px solid transparent;
        border-top: 10px solid var(--primary-text-color); border-bottom: 0; }
      .pin::after { content: ""; position: absolute; left: -2px; top: 9px; width: 2px; height: 21px;
        background: var(--primary-text-color); border: 1px solid var(--ha-card-background, var(--card-background-color, #fff)); }
      .axis { position: relative; height: 18px; font-size: 11px; color: var(--secondary-text-color); }
      .axis span { position: absolute; top: 4px; transform: translateX(-50%); }
      .axis span:first-child { transform: none; }
      .legend { display: grid; gap: 4px; font-size: 13px; }
      .row { display: grid; grid-template-columns: 28px minmax(76px, auto) 1fr; gap: 10px; align-items: center;
        padding: 5px 8px; border-radius: 6px; color: var(--secondary-text-color); }
      .row i { height: 14px; border-radius: 3px; }
      .row.on { background: var(--secondary-background-color); color: var(--primary-text-color); font-weight: 600; }
      @container (max-width: 270px) {
        .row { grid-template-columns: 16px 1fr; gap: 0 8px; } .row i { grid-row: span 2; height: 100%; }
      }
    `;

    _body(d) {
      const pct = (v) => (clamp(v, 0, SCALE_MAX) / SCALE_MAX) * 100;
      return `${this._head(d)}
        <div><span class="value">${this._t.num(d.value)}</span><span class="unit">${UNIT}</span></div>
        <div><div class="bar"><div class="segs">${LEVELS.map(
          (l) => `<div style="flex:${l.to - l.from} 0 0;background:${l.color}"></div>`
        ).join("")}</div><div class="pin" style="left:${pct(d.value).toFixed(2)}%"></div></div>
        <div class="axis">${[0, 250, 500].map((t) => `<span style="left:${pct(t).toFixed(2)}%">${t}</span>`).join("")}</div></div>
        <div class="legend">${LEVELS.map(
          (l) => `<div class="row ${l === d.level ? "on" : ""}"><i style="background:${l.color}"></i>
            <span>${esc(l.range)}</span><span>${this._t.levels[l.key]}</span></div>`
        ).join("")}</div>`;
    }
  }

  /* ---------- 3. Sugárjel ---------- */

  class SymbolCard extends BaseCard {
    static size = 4;
    static grid = { columns: 6, min_columns: 5 };
    static css = `
      ha-card { align-items: center; text-align: center; }
      .disc { position: relative; width: 116px; height: 116px; margin: 6px; }
      .disc svg { position: relative; width: 100%; height: 100%; }
      .ring { position: absolute; inset: 0; border-radius: 50%; border: 3px solid var(--c); opacity: 0; }
      .warning .ring { animation: pulse 2.4s ease-out infinite; }
      .alert .ring { animation: pulse 1.1s ease-out infinite; }
      @keyframes pulse { from { transform: scale(.94); opacity: .8; } to { transform: scale(1.16); opacity: 0; } }
      @media (prefers-reduced-motion: reduce) { .ring { animation: none !important; opacity: .8; } }
    `;

    _body(d) {
      const c = d.level.color;
      const sub = [d.operator && esc(d.operator), this._time(d)].filter(Boolean).join(" · ");
      return `<div class="title"><div class="name">${esc(d.name)}</div><div class="sub">${sub}</div></div>${this._stale(d)}
        <div class="disc ${d.level.key}" style="--c:${c}"><div class="ring"></div>
          <svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="48.5" fill="${c}" fill-opacity=".14"
            stroke="${c}" stroke-width="3"/><g fill="${c}">${TREFOIL}</g></svg></div>
        <div><span class="value">${this._t.num(d.value)}</span><span class="unit">${UNIT}</span></div>
        ${this._badge(d.level)}`;
    }
  }

  /* ---------- 4. Kompakt ---------- */

  class CompactCard extends BaseCard {
    static size = 1;
    static noData = "noDataShort";
    static grid = { columns: 12, rows: 1, min_columns: 6 };
    static css = `
      ha-card { flex-direction: row; align-items: center; padding: 8px 14px 8px 10px; min-height: 56px; }
      .ico { flex: none; width: 38px; height: 38px; border-radius: 50%; padding: 5px; box-sizing: border-box; }
      .ico svg { width: 100%; height: 100%; }
      .title { flex: 1; }
      .name { font-size: 14px; }
      .name, .sub { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
      .value { font-size: 22px; } .unit { font-size: 12px; }
      .num { flex: none; white-space: nowrap; }
      .empty { padding: 0; font-size: 13px; }
      .head { flex: 1; min-width: 0; } .head .title { width: 100%; }
      @container (max-width: 240px) {
        ha-card { gap: 8px; padding: 8px; } .ico { width: 30px; height: 30px; padding: 4px; }
        .name { font-size: 13px; } .num { text-align: right; } .unit { display: block; margin: 2px 0 0; }
      }
    `;

    _body(d) {
      return `<div class="ico" style="background:${d.level.color}"><svg viewBox="0 0 100 100" fill="${d.level.ink}"
          aria-hidden="true">${TREFOIL}</svg></div>
        <div class="title"><div class="name">${esc(d.name)}</div><div class="sub">${d.stale ? this._t.stale : this._t.levels[d.level.key]}</div></div>
        <div class="num"><span class="value">${this._t.num(d.value)}</span><span class="unit">${UNIT}</span></div>`;
    }
  }

  /* ---------- 5. Idősor ---------- */

  class HistoryCard extends BaseCard {
    static size = 5;
    static css = `
      .now { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 6px 16px; }
      .stats { display: flex; gap: 14px; font-size: 12px; color: var(--secondary-text-color); }
      .stats b { color: var(--primary-text-color); font-weight: 600; }
      .plot { position: relative; height: 170px; touch-action: pan-y; }
      .plot svg { position: absolute; inset: 0; width: 100%; height: 100%; }
      .plot text { font-size: 11px; }
      .plot .lim { paint-order: stroke; stroke: var(--ha-card-background, var(--card-background-color, #fff)); stroke-width: 4px; }
      .msg { position: absolute; inset: 0; display: grid; place-items: center; text-align: center; font-size: 13px;
        color: var(--secondary-text-color); }
      .tip { position: absolute; top: 0; pointer-events: none; padding: 4px 8px; border-radius: 6px; font-size: 12px;
        white-space: nowrap; background: var(--primary-text-color); color: var(--card-background-color, #fff); }
      [hidden] { display: none !important; }
    `;

    static getConfigForm() {
      const form = super.getConfigForm();
      form.schema.push({
        name: "hours",
        selector: {
          select: {
            mode: "dropdown",
            options: Object.entries(currentText(formLanguage).hours).map(([value, label]) => ({ value, label })),
          },
        },
      });
      return form;
    }

    static getStubConfig(hass) {
      return { ...super.getStubConfig(hass), hours: "24" };
    }

    connectedCallback() {
      this._observer = new ResizeObserver(() => this._draw());
      const plot = this.shadowRoot?.querySelector(".plot");
      if (plot) this._observer.observe(plot);
    }

    disconnectedCallback() {
      this._observer?.disconnect();
      this._observer = undefined;
    }

    get _hours() {
      return clamp(Number(this._config.hours) || 24, 1, 8760);
    }

    _tapTarget(d) {
      return d.ok ? this.shadowRoot.querySelector(".head") : super._tapTarget();
    }

    _body(d) {
      return `${this._head(d)}<div class="now"><div><span class="value">${this._t.num(d.value)}</span>
        <span class="unit">${UNIT}</span></div><div class="stats"></div></div>
        <div class="plot"><svg></svg><div class="tip" hidden></div><div class="msg">${this._t.loading}</div></div>`;
    }

    _after(d) {
      const plot = this.shadowRoot.querySelector(".plot");
      this._observer?.observe(plot);
      plot.addEventListener("pointermove", (ev) => this._hover(ev));
      plot.addEventListener("pointerdown", (ev) => this._hover(ev));
      plot.addEventListener("pointerleave", () => this._hover());
      this._draw();
      this._load(d.value);
    }

    async _load(current) {
      const token = (this._token = {});
      const id = this._entity;
      const end = Date.now();
      const start = end - this._hours * 36e5;
      let points;
      try {
        points = this._hours > 72 ? await this._statistics(id, start) : await this._history(id, start, end);
      } catch (err) {
        console.error("hattersugarzas-history-card", err);
        if (token === this._token) this._message(this._t.loadError);
        return;
      }
      if (token !== this._token) return;
      // Az utolsó ismert érték a jelenig érvényes.
      points.push([end, current]);
      this._data = { points, start, end, id };
      this._draw();
    }

    async _history(id, start, end) {
      const res = await this._hass.callWS({
        type: "history/history_during_period", start_time: new Date(start).toISOString(),
        end_time: new Date(end).toISOString(), entity_ids: [id], minimal_response: true, no_attributes: true,
        significant_changes_only: false,
      });
      return (res[id] || []).map((s) => {
        const v = parseFloat(s.s);
        return [Math.max(start, (s.lc ?? s.lu) * 1000), Number.isFinite(v) ? v : null];
      });
    }

    async _statistics(id, start) {
      const res = await this._hass.callWS({
        type: "recorder/statistics_during_period", start_time: new Date(start).toISOString(),
        statistic_ids: [id], period: "hour", types: ["mean"],
      });
      const out = [];
      for (const s of res[id] || []) {
        const t = (Number(new Date(s.start)) + Number(new Date(s.end))) / 2;
        if (out.length && t - out[out.length - 1][0] > 2 * 36e5) out.push([t - 1, null]);
        out.push([t, s.mean]);
      }
      return out;
    }

    _message(text) {
      const el = this.shadowRoot?.querySelector(".msg");
      if (!el) return;
      el.hidden = !text;
      el.textContent = text || "";
    }

    _draw() {
      const plot = this.shadowRoot?.querySelector(".plot");
      const data = this._data;
      if (!plot || !data || data.id !== this._entity) return;
      const w = plot.clientWidth, h = plot.clientHeight;
      if (!w) return;
      const vals = data.points.filter((p) => p[1] !== null).map((p) => p[1]);
      if (vals.length < 2) return this._message(this._t.noHistory);
      this._message("");

      const min = Math.min(...vals), max = Math.max(...vals);
      const avg = this._average(data.points);
      this.shadowRoot.querySelector(".stats").innerHTML =
        `<span>${this._t.min} <b>${this._t.num(min)}</b></span><span>${this._t.avg} <b>${this._t.num(avg)}</b></span><span>${this._t.max} <b>${this._t.num(max)}</b></span>`;

      // Legalább 40 nSv/h tartomány, hogy a szokásos ingadozás ne tűnjön kiugrásnak.
      const pad = Math.max((max - min) * 0.12, (40 - (max - min)) / 2, 0);
      const step = [10, 20, 50, 100, 200, 500, 1000].find((s) => (max - min + 2 * pad) / s <= 4.5) || 5000;
      const lo = Math.max(0, Math.floor((min - pad) / step) * step);
      const hi = Math.ceil((max + pad) / step) * step;
      const box = { l: String(hi).length * 7 + 8, r: w - 8, t: 8, b: h - 22 };
      const x = (t) => box.l + ((t - data.start) / (data.end - data.start)) * (box.r - box.l);
      const y = (v) => box.b - ((v - lo) / (hi - lo)) * (box.b - box.t);
      this._geo = { x, y, box, w };

      let svg = "";
      for (let v = lo; v <= hi; v += step) {
        svg += `<line x1="${box.l}" x2="${box.r}" y1="${y(v)}" y2="${y(v)}" stroke="var(--divider-color)"/>
          <text x="${box.l - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`;
      }
      for (const l of LEVELS.slice(1)) {
        if (l.from <= lo || l.from >= hi) continue;
        svg += `<line x1="${box.l}" x2="${box.r}" y1="${y(l.from)}" y2="${y(l.from)}" stroke="${l.color}"
          stroke-width="1.5" stroke-dasharray="5 4"/><text class="lim" x="${box.l + 4}" y="${y(l.from) - 5}">${this._t.levels[l.key]}: ${l.from}</text>`;
      }
      svg += this._timeAxis(x, box, h, data);

      // A vonal színe a színkódhatároknál vált.
      const stops = LEVELS.flatMap((l, i) => {
        const at = (v) => clamp((v - lo) / (hi - lo), 0, 1);
        return [`<stop offset="${at(l.from)}" stop-color="${l.color}"/>`,
          `<stop offset="${i < 2 ? at(l.to) : 1}" stop-color="${l.color}"/>`];
      }).join("");
      const seg = [];
      let cur = null;
      for (const [t, v] of data.points) {
        if (v === null) {
          // A kiesésig az utolsó érték látszik, utána szakadás van.
          if (cur) cur.push([x(t), cur[cur.length - 1][1]]);
          cur = null;
          continue;
        }
        if (!cur) seg.push((cur = []));
        cur.push([x(t), y(v)]);
      }
      const line = seg.map((s) => "M" + s.map((p) => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join("L")).join("");
      const last = seg[seg.length - 1].slice(-1)[0];
      svg = `<defs><linearGradient id="lv" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${box.b}" y2="${box.t}">${stops}</linearGradient></defs>
        ${svg}<path d="${line}" fill="none" stroke="url(#lv)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
        <circle cx="${last[0]}" cy="${last[1]}" r="4" fill="${levelFor(vals[vals.length - 1]).color}"
          stroke="var(--ha-card-background, var(--card-background-color, #fff))" stroke-width="2"/>
        <g class="cross" visibility="hidden"><line y1="${box.t}" y2="${box.b}" stroke="var(--secondary-text-color)"/>
        <circle r="4.5" stroke="var(--ha-card-background, var(--card-background-color, #fff))" stroke-width="2"/></g>`;
      const el = plot.querySelector("svg");
      el.setAttribute("viewBox", `0 0 ${w} ${h}`);
      el.innerHTML = svg;
    }

    /** Idővel súlyozott átlag, mert az előzmény csak a változásokat tartalmazza. */
    _average(points) {
      let sum = 0, time = 0;
      for (let i = 0; i < points.length - 1; i++) {
        if (points[i][1] === null) continue;
        const dt = points[i + 1][0] - points[i][0];
        sum += points[i][1] * dt;
        time += dt;
      }
      return time ? sum / time : points[points.length - 1][1];
    }

    _timeAxis(x, box, h, data) {
      const days = this._hours > 48;
      const f = new Intl.DateTimeFormat(this._t.locale, days ? { month: "short", day: "numeric" } : { hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
      const count = clamp(Math.floor((box.r - box.l) / 60), 2, 8);
      const size = [1, 2, 3, 4, 6, 8, 12, 24, 48, 72, 120, 168, 720, 2160].find((s) => this._hours / s <= count) || 8760;
      const d = new Date(data.start);
      d.setMinutes(0, 0, 0);
      d.setHours(size >= 24 ? 24 : Math.ceil((d.getHours() + 1) / size) * size);
      let out = "";
      while (d.getTime() <= data.end) {
        const px = x(d.getTime());
        if (px > box.l + 18 && px < box.r - 18) {
          out += `<text x="${px}" y="${h - 5}" text-anchor="middle">${esc(f.format(d))}</text>`;
        }
        d.setHours(d.getHours() + size);
      }
      return out;
    }

    _hover(ev) {
      const plot = this.shadowRoot.querySelector(".plot");
      const tip = plot?.querySelector(".tip");
      const cross = plot?.querySelector(".cross");
      if (!tip || !cross) return;
      if (!ev || !this._geo) {
        tip.hidden = true;
        cross.setAttribute("visibility", "hidden");
        return;
      }
      const { x, y, w } = this._geo;
      const px = ev.clientX - plot.getBoundingClientRect().left;
      let best;
      for (const p of this._data.points) {
        if (p[1] !== null && (!best || Math.abs(x(p[0]) - px) < Math.abs(x(best[0]) - px))) best = p;
      }
      const bx = x(best[0]);
      cross.setAttribute("visibility", "visible");
      cross.setAttribute("transform", `translate(${bx} 0)`);
      const dot = cross.querySelector("circle");
      dot.setAttribute("cy", y(best[1]));
      dot.setAttribute("fill", levelFor(best[1]).color);
      tip.hidden = false;
      tip.textContent = `${this._t.time.format(best[0])} – ${this._t.num(best[1])} ${UNIT}`;
      tip.style.left = `${clamp(bx - tip.offsetWidth / 2, 0, w - tip.offsetWidth)}px`;
    }
  }

  /* ---------- Regisztráció ---------- */

  const CARDS = { gauge: GaugeCard, scale: ScaleCard, symbol: SymbolCard, history: HistoryCard, compact: CompactCard };
  const typeOf = (key) => `${PLATFORM}-${key}-card`;

  window.customCards = window.customCards || [];
  for (const key of Object.keys(CARDS)) {
    const type = typeOf(key);
    if (window.customCards.some((c) => c.type === type)) continue;
    window.customCards.push({
      type, preview: true,
      documentationURL: "https://github.com/LouiS22/ha-magyar-hattersugarzas#kártyák",
      // A kártyaválasztó megnyitásakor dől el, hogy az integráció nyelve éppen mi.
      get name() { return currentText().cards[key][0]; },
      get description() { return currentText().cards[key][1]; },
      // A kártyaválasztó „Entitás szerint” füle ebből tudja, hogy a szenzorainkhoz ezt a kártyát ajánlja.
      getEntitySuggestion: (hass, id) =>
        hass.entities?.[id]?.platform === PLATFORM
          ? { config: { type: `custom:${type}`, entity: findEntity(hass, id) } }
          : null,
    });
  }
  // A felület indulás közben lecseréli a customElements nyilvántartást. Ami előtte
  // kerül bele, azt később nem találja („Konfigurációs hiba”), ezért megvárjuk.
  customElements.whenDefined("home-assistant").then(() => {
    for (const [key, cls] of Object.entries(CARDS)) {
      if (!window.customElements.get(typeOf(key))) window.customElements.define(typeOf(key), cls);
    }
  });
})();
