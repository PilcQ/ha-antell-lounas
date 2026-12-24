/*
 * Antell lounaslista -kortti Home Assistantiin.
 *
 * Näyttää Antell lounaslista -integraation sensorin päivän lounaan
 * lisukkeineen ja hintoineen sekä viikon päivät, joista voi valita
 * toisen päivän listan. Kortti seuraa Home Assistantin teemaa ja kieltä.
 *
 * Integraatio lataa tämän tiedoston automaattisesti, joten erillistä
 * resurssia ei tarvitse lisätä.
 */

const CARD_VERSION = "0.5.0";

const STRINGS = {
  fi: {
    name: "Antell lounaslista",
    description: "Päivän lounas lisukkeineen ja hintoineen sekä viikon lista.",
    today: "Tänään",
    lunch: "Lounas",
    tomorrow: "Huomenna",
    week: "Viikko",
    no_lunch: "Ei lounasta tänä päivänä",
    next_lunch: "Seuraava lounas",
    next_unknown: "Seuraava lounaspäivä ei ole vielä listalla.",
    no_menu: "Lounaslistaa ei ole saatavilla",
    unavailable: "Sensori ei ole käytettävissä",
    pick_entity: "Valitse Antell lounaslista -sensori",
    price: "Hinta",
    updated: "Päivitetty",
    ago_now: "juuri nyt",
    ago_min: (n) => `${n} min sitten`,
    ago_h: (n) => `${n} h sitten`,
    ago_d: (n) => `${n} pv sitten`,
    entity: "Sensori",
    title: "Otsikko (valinnainen)",
    show_side_dishes: "Näytä lisukkeet ja jälkiruoat",
    show_diets: "Näytä ruokavaliomerkinnät",
    show_week: "Näytä viikon päivät",
    diets: "Oma ruokavalio (sopivat ruoat korostetaan)",
    opens_in: (n) => `Avautuu ${n} min päästä`,
    closes_in: (n) => `Sulkeutuu ${n} min päästä`,
    open: "Avoinna nyt",
    ended: "Tämän päivän lounas päättyi",
    explain: "Mitä merkit tarkoittavat?",
    suits: "Sopii ruokavalioosi",
    check: "Varmista allergeenit ravintolan henkilökunnalta.",
    marks: {
      A: "Sisältää allergeeneja",
      G: "Gluteeniton, valmistettu tiloissa, joissa käsitellään gluteenia",
      L: "Laktoositon",
      M: "Maidoton",
      VL: "Vähälaktoosinen",
      VEG: "Vegaaninen",
      "PYYDÄ GLUT.": "Gluteeniton vaihtoehto saatavilla pyydettäessä",
    },
  },
  en: {
    name: "Antell lunch menu",
    description: "Today's lunch with side dishes and price, plus the week's menu.",
    today: "Today",
    lunch: "Lunch",
    tomorrow: "Tomorrow",
    week: "Week",
    no_lunch: "No lunch on this day",
    next_lunch: "Next lunch",
    next_unknown: "The next lunch day is not on the menu yet.",
    no_menu: "No lunch menu available",
    unavailable: "Sensor is unavailable",
    pick_entity: "Choose an Antell lunch menu sensor",
    price: "Price",
    updated: "Updated",
    ago_now: "just now",
    ago_min: (n) => `${n} min ago`,
    ago_h: (n) => `${n} h ago`,
    ago_d: (n) => `${n} d ago`,
    entity: "Sensor",
    title: "Title (optional)",
    show_side_dishes: "Show side dishes and desserts",
    show_diets: "Show diet labels",
    show_week: "Show week days",
    diets: "My diet (matching dishes are highlighted)",
    opens_in: (n) => `Opens in ${n} min`,
    closes_in: (n) => `Closes in ${n} min`,
    open: "Open now",
    ended: "Today's lunch has ended",
    explain: "What do the labels mean?",
    suits: "Suits your diet",
    check: "Check allergens with the restaurant staff.",
    marks: {
      A: "Contains allergens",
      G: "Gluten-free, made in a kitchen that handles gluten",
      L: "Lactose-free",
      M: "Milk-free",
      VL: "Low-lactose",
      VEG: "Vegan",
      "PYYDÄ GLUT.": "Gluten-free option available on request",
    },
  },
};

const lang = (hass) => {
  const code = (hass?.locale?.language || hass?.language || "en").slice(0, 2);
  return STRINGS[code] ? code : "en";
};
// Asetuslomake ei saa hass-oliota, joten kieli luetaan Home Assistantin sivulta.
const formLang = () => {
  const code = (document.documentElement.lang || navigator.language || "en").slice(0, 2);
  return STRINGS[code] ? code : "en";
};
const t = (hass, key) => STRINGS[lang(hass)][key];

const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const isAntellSensor = (state) =>
  state && Array.isArray(state.attributes?.week_menu) && String(state.attributes?.url || "").includes("antell.fi");

const localDate = (iso) => {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
};

// Ravintolat ovat Suomessa, joten päivä ja kellonaika luetaan Suomen ajassa laitteen aikavyöhykkeestä riippumatta.
const FI_TIME = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Helsinki", dateStyle: "short", timeStyle: "short" });
const finnishNow = () => {
  const [date, time] = FI_TIME.format(new Date()).split(" ");
  const [h, m] = time.split(":").map(Number);
  return { date, minutes: h * 60 + m };
};
const todayIso = () => finnishNow().date;

const hasDishes = (day) => (day?.groups || []).some((g) => (g.dishes || []).length);
const nextLunchDay = (week, after) => week.find((d) => d.date > after && hasDishes(d));

// "10.45 – 13.30" -> [645, 810] minuutteina keskiyöstä, tai null jos aikaa ei tunnisteta.
const parseHours = (hours) => {
  const m = String(hours || "").match(/(\d{1,2})(?:[.:](\d{2}))?\s*[–—-]\s*(\d{1,2})(?:[.:](\d{2}))?/);
  if (!m) return null;
  const start = Number(m[1]) * 60 + Number(m[2] || 0);
  const end = Number(m[3]) * 60 + Number(m[4] || 0);
  return end > start ? [start, end] : null;
};

const hoursFor = (week, iso) => {
  const weekday = (localDate(iso).getDay() + 6) % 7;
  return (week || []).find((h) => (h.weekdays || []).includes(weekday))?.hours;
};

// Lounasajan vaihe. Minuutit kerrotaan vain viimeisen tunnin ajalta: muuten kellonaika riittää.
const lunchPhase = (hours, minutes) => {
  const range = parseHours(hours);
  if (!range) return null;
  const [start, end] = range;
  if (minutes >= end) return { key: "ended" };
  if (minutes >= start) return end - minutes <= 60 ? { key: "closes_in", n: end - minutes } : { key: "open" };
  return start - minutes <= 60 ? { key: "opens_in", n: start - minutes } : null;
};

// Ruokavaliot, jotka voi valita. A ei ole mukana: se tarkoittaa "sisältää allergeeneja".
const DIET_CHOICES = ["G", "L", "VL", "M", "VEG"];
// Maidoton ruoka on myös laktoositon, ja laktoositon myös vähälaktoosinen.
const DIET_COVERED_BY = { L: ["L", "M"], VL: ["VL", "L", "M"] };

// "yes": täyttää kaikki valinnat, "ask": gluteenittoman saa pyytämällä, "no": ei merkintää.
const dietMatch = (marks, wanted) => {
  const have = (marks || []).map((x) => x.toUpperCase());
  let result = "yes";
  for (const diet of wanted) {
    if ((DIET_COVERED_BY[diet] || [diet]).some((x) => have.includes(x))) continue;
    if (diet === "G" && have.includes("PYYDÄ GLUT.")) result = "ask";
    else return "no";
  }
  return result;
};

const ICON_FORK = "M11,9H9V2H7V9H5V2H3V9C3,11.12 4.66,12.84 6.75,12.97V22H9.25V12.97C11.34,12.84 13,11.12 13,9V2H11V9M16,6V14H18.5V22H21V2C18.24,2 16,4.24 16,6Z";

const ICON_CHECK = "M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z";

class AntellLounasCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._selected = null; // käyttäjän valitsema päivä
    this._selectedOn = null; // päivä, jona valinta tehtiin
    this._explained = null; // ruoka, jonka merkkien selitys on auki
    this._lastKey = null;
  }

  connectedCallback() {
    // Lounasajan tila etenee, vaikka sensori ei muuttuisi.
    clearInterval(this._timer);
    this._timer = setInterval(() => this._refresh(), 20000);
    this._refresh();
  }

  disconnectedCallback() {
    clearInterval(this._timer);
  }

  static getStubConfig(hass) {
    const entity = Object.keys(hass?.states || {}).find(
      (id) => id.startsWith("sensor.") && isAntellSensor(hass.states[id])
    );
    return { entity: entity || "" };
  }

  static getConfigForm() {
    return {
      schema: [
        { name: "entity", required: true, selector: { entity: { filter: [{ integration: "antell_lounas", domain: "sensor" }] } } },
        { name: "title", selector: { text: {} } },
        {
          type: "grid",
          name: "",
          schema: [
            { name: "show_side_dishes", selector: { boolean: {} } },
            { name: "show_diets", selector: { boolean: {} } },
            { name: "show_week", selector: { boolean: {} } },
          ],
        },
        {
          name: "diets",
          selector: {
            select: {
              multiple: true,
              mode: "list",
              options: DIET_CHOICES.map((value) => ({ value, label: `${value} – ${STRINGS[formLang()].marks[value].split(",")[0]}` })),
            },
          },
        },
      ],
      computeLabel: (schema, hass) => STRINGS[lang(hass)][schema.name] || schema.name,
    };
  }

  setConfig(config) {
    // Ei heitetä virhettä puuttuvasta sensorista: kortti pyytää valitsemaan sen,
    // jolloin Home Assistant ei näytä "Configuration error" -korttia.
    this._config = { show_side_dishes: true, show_diets: true, show_week: true, ...(config || {}) };
    this._lastKey = null;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._refresh();
  }

  get _diets() {
    const value = this._config?.diets;
    return (Array.isArray(value) ? value : value ? [value] : [])
      .map((x) => String(x).toUpperCase())
      .filter((x) => DIET_CHOICES.includes(x));
  }

  // Piirretään uudelleen vain, kun jokin näkyvä muuttuu.
  _refresh() {
    const hass = this._hass;
    if (!hass || !this._config) return;
    const state = hass.states?.[this._config.entity];
    const now = finnishNow();
    const phase = lunchPhase(hoursFor(state?.attributes?.lunch_hours_week, now.date), now.minutes);
    const key = [state?.state, state?.last_updated, lang(hass), hass.themes?.darkMode, now.date, phase?.key, phase?.n].join("|");
    if (key !== this._lastKey) {
      this._lastKey = key;
      this._render();
    }
  }

  // Näytettävä päivä: käyttäjän valinta, muuten tänään, ja lounaan päätyttyä listan seuraava lounaspäivä.
  _shownDate(week, today, ended) {
    const dates = week.map((d) => d.date);
    if (this._selectedOn === today && dates.includes(this._selected)) return this._selected;
    const next = nextLunchDay(week, today)?.date;
    if (dates.includes(today)) return (ended && next) || today;
    return dates.find((d) => d > today) || dates[dates.length - 1] || today;
  }

  getCardSize() {
    return 6;
  }

  getGridOptions() {
    return { columns: 6, min_columns: 4, rows: "auto" };
  }

  _moreInfo() {
    const ev = new Event("hass-more-info", { bubbles: true, composed: true });
    ev.detail = { entityId: this._config.entity };
    this.dispatchEvent(ev);
  }

  _ago(iso) {
    const hass = this._hass;
    const mins = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
    if (mins < 1) return t(hass, "ago_now");
    if (mins < 60) return t(hass, "ago_min")(mins);
    if (mins < 60 * 24) return t(hass, "ago_h")(Math.round(mins / 60));
    return t(hass, "ago_d")(Math.round(mins / 1440));
  }

  _dayLabel(iso, today) {
    const hass = this._hass;
    const d = localDate(iso);
    const locale = hass?.locale?.language || "fi";
    const weekday = d.toLocaleDateString(locale, { weekday: "short" });
    const date = `${d.getDate()}.${d.getMonth() + 1}.`;
    const diff = Math.round((d - localDate(today)) / 86400000);
    const rel = diff === 0 ? t(hass, "today") : diff === 1 ? t(hass, "tomorrow") : null;
    return { rel, weekday, date };
  }

  // Lounaaton päivä: seuraava lounaspäivä yhdellä napautuksella, jos se on jo listalla.
  _renderNoLunch(day, week, today) {
    const hass = this._hass;
    const empty = `<div class="empty">${esc(t(hass, "no_lunch"))}`;
    if (!day || day.date < today) return `${empty}</div>`;
    const next = nextLunchDay(week, day.date);
    if (!next) return `${empty}<div class="next-unknown">${esc(t(hass, "next_unknown"))}</div></div>`;
    const l = this._dayLabel(next.date, today);
    return `${empty}<button type="button" class="next" data-date="${esc(next.date)}">${esc(t(hass, "next_lunch"))}: ${esc(l.weekday)} ${esc(l.date)}</button></div>`;
  }

  _renderDay(day, week, today) {
    const cfg = this._config;
    const hass = this._hass;
    if (!hasDishes(day)) {
      return this._renderNoLunch(day, week, today);
    }
    let groups = day.groups.filter((g) => (g.dishes || []).length || g.price);
    if (!cfg.show_side_dishes) {
      if (day.style === "buffet") {
        groups = groups.filter((g) => g.name.toLowerCase().startsWith("pääruoaksi")).slice(0, 1);
        if (!groups.length) groups = day.groups.slice(0, 1);
      } else {
        groups = groups.map((g) => ({ ...g, dishes: (g.dishes || []).slice(0, 1) }));
      }
    }
    const wanted = this._diets;
    return groups
      .map((g, gi) => {
        const dishes = (g.dishes || [])
          .map((d, di) => {
            const id = `${day.date}/${gi}/${di}`;
            const match = wanted.length ? dietMatch(d.diets, wanted) : "";
            const tick =
              match === "yes"
                ? `<svg class="tick" viewBox="0 0 24 24" role="img" aria-label="${esc(t(hass, "suits"))}"><path d="${ICON_CHECK}"/></svg>`
                : "";
            const shown = cfg.show_diets && d.diets?.length;
            const open = shown && this._explained === id;
            const diets = shown
              ? `<button type="button" class="diets" data-explain="${esc(id)}" aria-expanded="${open}" title="${esc(t(hass, "explain"))}">${d.diets
                  .map((x) => `<span class="diet${x === "VEG" ? " veg" : ""}">${esc(x)}</span>`)
                  .join("")}</button>`
              : "";
            const marks = t(hass, "marks");
            const legend = open
              ? `<div class="legend"><dl>${d.diets
                  .map((x) => `<dt>${esc(x)}</dt><dd>${esc(marks[x.toUpperCase()] || x)}</dd>`)
                  .join("")}</dl><p>${esc(t(hass, "check"))}</p></div>`
              : "";
            return `<li class="dish ${match}" data-more-info>${tick}<span class="dish-name">${esc(d.name)}</span>${diets}${legend}</li>`;
          })
          .join("");
        const price = g.price ? `<span class="group-price">${esc(g.price)}</span>` : "";
        return `<section class="group">
            <div class="group-head"><span class="group-name">${esc(g.name)}</span>${price}</div>
            ${dishes ? `<ul>${dishes}</ul>` : ""}
          </section>`;
      })
      .join("");
  }

  _render() {
    if (!this._config || !this.shadowRoot) return;
    const hass = this._hass;
    const state = hass?.states?.[this._config.entity];
    const today = todayIso();

    let body;
    let headerName = this._config.title || "Antell";
    let chip = "";
    let subtitle = "";
    let footer = "";

    if (!hass) {
      body = "";
    } else if (!state || state.state === "unavailable") {
      body = `<div class="empty">${esc(state ? t(hass, "unavailable") : t(hass, "pick_entity"))}</div>`;
    } else {
      const a = state.attributes;
      headerName = this._config.title || a.restaurant || a.friendly_name || "Antell";
      const week = (a.week_menu || []).slice().sort((x, y) => x.date.localeCompare(y.date));
      const now = finnishNow();
      const todayMenu = week.find((d) => d.date === today);
      const phase = hasDishes(todayMenu) ? lunchPhase(hoursFor(a.lunch_hours_week, today), now.minutes) : null;
      const shownDate = this._shownDate(week, today, phase?.key === "ended");
      const day = week.find((d) => d.date === shownDate);
      let status = "";
      // Tila koskee tätä päivää: se näkyy tämän päivän kohdalla ja silloin, kun kortti siirtyi itse seuraavaan päivään.
      if (phase && (shownDate === today || (phase.key === "ended" && this._selectedOn !== today))) {
        const text = t(hass, phase.key);
        status = `<span class="status ${phase.key}">${esc(phase.n ? text(phase.n) : text)}</span>`;
      }
      const price = day?.price || (day?.groups || []).map((g) => g.price).find(Boolean);
      if (price) chip = `<span class="chip">${esc(price)}</span>`;
      const hours = hoursFor(a.lunch_hours_week, shownDate);
      if (hours) {
        const shown = lang(hass) === "fi" ? hours : hours.replace(/(\d{1,2})\.(\d{2})/g, "$1:$2");
        subtitle = `<span class="hours">${esc(t(hass, "lunch"))} ${esc(shown.replace(/\s*[–-]\s*/, "–"))}</span>`;
      }

      const label = this._dayLabel(shownDate, today);
      const dayTitle = `<div class="day-title"><span class="rel">${esc(label.rel || label.weekday)}</span>
          <span class="date">${esc(label.rel ? `${label.weekday} ${label.date}` : label.date)}</span>${status}</div>`;

      let weekHtml = "";
      if (this._config.show_week && week.length) {
        const weekNo = String(a.week || "").match(/(\d+)/);
        weekHtml = `<div class="week-title">${esc(t(hass, "week"))}${weekNo ? ` ${esc(weekNo[1])}` : ""}</div>
          <div class="week">${week
            .map((d) => {
              const l = this._dayLabel(d.date, today);
              const has = hasDishes(d);
              const cls = ["tile", d.date === shownDate ? "sel" : "", d.date === today ? "today" : "", has ? "" : "none", d.date < today ? "past" : ""]
                .filter(Boolean)
                .join(" ");
              return `<button type="button" class="${cls}" aria-pressed="${d.date === shownDate}" data-date="${esc(d.date)}"><span class="wd">${esc(l.weekday)}</span><span class="dt">${esc(l.date)}</span></button>`;
            })
            .join("")}</div>`;
      }

      body = week.length
        ? `${dayTitle}<div class="menu">${this._renderDay(day, week, today)}</div>${weekHtml}`
        : `<div class="empty">${esc(t(hass, "no_menu"))}</div>`;

      const host = a.url ? new URL(a.url).host.replace(/^www\./, "") : "antell.fi";
      footer = `<div class="footer"><a href="${esc(a.url || "https://antell.fi")}" target="_blank" rel="noopener">${esc(host)}</a>
          <span>${esc(t(hass, "updated"))} ${esc(this._ago(state.last_updated))}</span></div>`;
    }

    // Piirto korvaa painikkeet, joten näppäimistön kohdistus palautetaan samaan painikkeeseen.
    const active = this.shadowRoot.activeElement?.dataset;
    const focus = active?.date ? `[data-date="${active.date}"]` : active?.explain ? `[data-explain="${active.explain}"]` : null;
    this.shadowRoot.innerHTML = `<style>${AntellLounasCard.styles}</style>
      <ha-card>
        <div class="header" data-more-info>
          <svg viewBox="0 0 24 24" class="icon"><path d="${ICON_FORK}"/></svg>
          <span class="titles"><span class="name">${esc(headerName)}</span>${subtitle}</span>${chip}
        </div>
        <div class="content">${body}</div>
        ${footer}
      </ha-card>`;

    this.shadowRoot.querySelectorAll("[data-more-info]").forEach((el) => el.addEventListener("click", () => this._moreInfo()));
    this.shadowRoot.querySelectorAll("[data-date]").forEach((el) =>
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._selected = el.dataset.date;
        this._selectedOn = todayIso();
        this._explained = null;
        this._render();
      })
    );
    this.shadowRoot.querySelectorAll("[data-explain]").forEach((el) =>
      el.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._explained = this._explained === el.dataset.explain ? null : el.dataset.explain;
        this._render();
      })
    );
    this.shadowRoot.querySelectorAll(".legend").forEach((el) => el.addEventListener("click", (ev) => ev.stopPropagation()));
    if (focus) this.shadowRoot.querySelector(focus)?.focus({ preventScroll: true });
  }

  static get styles() {
    return `
      :host { display: block; }
      ha-card { overflow: hidden; }
      .header {
        display: flex; align-items: center; gap: 10px; cursor: pointer;
        padding: 14px 16px 22px; color: #fff;
        background: linear-gradient(135deg, #2e7d32 0%, #43a047 60%, #66bb6a 100%);
        clip-path: polygon(0 0, 100% 0, 100% calc(100% - 8px), 0 100%);
      }
      .icon { width: 22px; height: 22px; fill: currentColor; flex: none; }
      .titles { display: flex; flex-direction: column; flex: 1; min-width: 0; }
      .name { font-size: 1.2em; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .hours { font-size: 0.85em; opacity: 0.9; margin-top: 1px; white-space: nowrap; }
      .chip {
        background: rgba(255,255,255,0.22); border: 1px solid rgba(255,255,255,0.45);
        border-radius: 999px; padding: 3px 10px; font-weight: 600; font-size: 0.9em; white-space: nowrap;
      }
      .content { padding: 4px 16px 8px; }
      .day-title { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 8px; margin: 4px 0 6px; }
      .rel { font-size: 1.1em; font-weight: 600; color: var(--primary-text-color); text-transform: capitalize; }
      .date { color: var(--secondary-text-color); }
      .status { margin-left: auto; font-size: 0.85em; color: var(--secondary-text-color); }
      .status.open, .status.closes_in { font-weight: 600; color: var(--primary-text-color); }
      .group { padding: 8px 0; border-top: 1px solid var(--divider-color, rgba(127,127,127,0.2)); }
      .group:first-child { border-top: none; }
      .group-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
      .group-name {
        font-size: 0.75em; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
        color: var(--secondary-text-color);
      }
      .group-price { font-size: 0.9em; font-weight: 600; color: var(--primary-text-color); white-space: nowrap; }
      ul { list-style: none; margin: 4px 0 0; padding: 0; }
      .dish {
        display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; cursor: pointer;
        padding: 4px 0 4px 14px; position: relative; color: var(--primary-text-color); line-height: 1.35;
      }
      .dish::before {
        content: ""; position: absolute; left: 2px; top: 0.85em; width: 6px; height: 6px; border-radius: 50%;
        background: #43a047;
      }
      .dish.yes .dish-name { font-weight: 600; }
      .dish.yes::before { display: none; }
      .tick { position: absolute; left: -4px; top: 0.4em; width: 16px; height: 16px; fill: #43a047; }
      .dish.no .dish-name { color: var(--secondary-text-color); }
      .dish.no::before { background: var(--secondary-text-color); opacity: 0.5; }
      .diets {
        display: inline-flex; gap: 3px; flex-wrap: wrap; margin: -8px -6px; padding: 8px 6px;
        border: 0; background: none; font: inherit; cursor: pointer; border-radius: 6px;
      }
      .diets:focus-visible, .tile:focus-visible { outline: 2px solid var(--primary-color, #03a9f4); outline-offset: -2px; }
      .legend {
        flex-basis: 100%; margin: 2px 0 6px; padding: 8px 10px; border-radius: 8px; cursor: default; font-size: 0.85em;
        background: var(--secondary-background-color, rgba(127,127,127,0.12));
      }
      .legend dl { display: grid; grid-template-columns: auto 1fr; gap: 3px 10px; margin: 0; }
      .legend dt { font-weight: 700; }
      .legend dd { margin: 0; }
      .legend p { margin: 6px 0 0; color: var(--secondary-text-color); }
      .diet {
        font-size: 0.68em; font-weight: 600; padding: 1px 5px; border-radius: 4px;
        color: var(--secondary-text-color); background: var(--secondary-background-color, rgba(127,127,127,0.12));
      }
      .diet.veg { color: #2e7d32; background: rgba(67,160,71,0.16); }
      .empty { padding: 18px 0; color: var(--secondary-text-color); text-align: center; }
      .next-unknown { margin-top: 4px; font-size: 0.9em; }
      .next {
        display: block; min-height: 44px; margin: 12px auto 0; padding: 0 16px; cursor: pointer;
        border: 0; border-radius: 22px; font: inherit; font-weight: 600;
        color: var(--primary-text-color); background: var(--secondary-background-color, rgba(127,127,127,0.12));
      }
      .next:focus-visible { outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 2px; }
      .week-title {
        margin: 10px 0 6px; padding-top: 10px; border-top: 1px solid var(--divider-color, rgba(127,127,127,0.2));
        font-size: 0.75em; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--secondary-text-color);
      }
      .week { display: grid; grid-template-columns: repeat(auto-fit, minmax(48px, 1fr)); gap: 6px; }
      .tile {
        display: flex; flex-direction: column; align-items: center; gap: 2px; padding: 6px 2px; cursor: pointer;
        border-radius: 8px; border: 1.5px solid transparent; font: inherit;
        background: var(--secondary-background-color, rgba(127,127,127,0.1)); color: var(--primary-text-color);
      }
      .tile .wd { font-weight: 600; text-transform: capitalize; }
      .tile .dt { font-size: 0.75em; color: var(--secondary-text-color); }
      .tile.past { opacity: 0.55; }
      .tile.none .dt { color: var(--error-color, #db4437); }
      .tile.today .wd { color: #43a047; }
      .tile.sel { border-color: var(--primary-color, #03a9f4); }
      .footer {
        display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap;
        padding: 8px 16px 12px; font-size: 0.75em; color: var(--secondary-text-color);
      }
      .footer a { color: var(--primary-color); text-decoration: none; }
    `;
  }
}

const registerCard = () => {
  if (customElements.get("antell-lounas-card")) return;
  customElements.define("antell-lounas-card", AntellLounasCard);
  window.customCards = window.customCards || [];
  const code = (navigator.language || "en").slice(0, 2);
  const s = STRINGS[STRINGS[code] ? code : "en"];
  window.customCards.push({
    type: "antell-lounas-card",
    name: s.name,
    description: s.description,
    preview: true,
    documentationURL: "https://github.com/PilcQ/ha-antell-lounas#lounaskortti",
  });
  console.info(`%c ANTELL-LOUNAS-CARD %c ${CARD_VERSION} `, "color:#fff;background:#2e7d32;font-weight:700", "color:#2e7d32");
};

// Home Assistant vaihtaa window.customElements-rekisterin omaansa käynnistyessään, ja sitä ennen
// määritelty kortti katoaa ("Custom element doesn't exist"). Siksi kortti odottaa sovellusta.
if (document.querySelector("home-assistant") && !customElements.get("home-assistant")) {
  customElements.whenDefined("home-assistant").then(registerCard);
} else {
  registerCard();
}
