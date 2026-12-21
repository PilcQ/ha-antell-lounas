// Antell lounas -puhelinsovellus. Lounaskortti on sama tiedosto kuin Home Assistant -integraatiossa,
// ja tämä tiedosto antaa sille samat tiedot, jotka integraation sensori antaisi.

import { weeklyUsers } from "./users.js";

// Home Assistantin peruselementti, jota kortti käyttää.
customElements.define(
  "ha-card",
  class extends HTMLElement {
    connectedCallback() {
      Object.assign(this.style, {
        display: "block", background: "var(--card-background-color)", color: "var(--primary-text-color)",
        borderRadius: "16px", boxShadow: "var(--card-shadow)",
      });
    }
  },
);
await import("./antell-lounas-card.js");

const ENTITY = "sensor.antell_lounas";
const BUILD = "__BUILD__"; // app/build.py vaihtaa tähän julkaisun tunnisteen
const REFRESH = 30 * 60 * 1000;
const STORE_KEY = "antell-restaurant";
const fi = !/^en\b/i.test(navigator.language || "fi");
const T = fi
  ? {
      loading: "Haetaan lounaslistaa…",
      failed: "Lounaslistaa ei saatu juuri nyt.",
      offline: "Ei yhteyttä. Näytetään viimeksi haettu lista.",
      missing: "Tämän ravintolan listaa ei ole juuri nyt saatavilla.",
      retry: "Yritä uudelleen",
      pick: "Valitse ravintola",
      city: "Kaupunki",
      restaurant: "Ravintola",
      ok: "Näytä lounas",
      cancel: "Peruuta",
      change: "Vaihda ravintola",
      changeNote: "Valinta muistetaan tässä puhelimessa",
      share: "Lähdetäänkö lounaalle?",
      shareNote: "Jaa päivän lounas kaverille",
      shareToday: (r, dishes) => `${r} tänään: ${dishes}.`,
      shareNoMenu: (r) => `${r}: lounaslista`,
      copied: "Viesti kopioitu. Liitä se keskusteluun.",
      install: "Lisää puhelimen aloitusnäytölle",
      installButton: "Asenna",
      ios: "Avaa Jaa-valikko ja valitse Lisää Koti-valikkoon.",
      close: "Sulje",
      users: ["≈ 1 käyttäjä viimeisen 7 päivän aikana", "≈ {n} käyttäjää viimeisen 7 päivän aikana"],
      about: "Epävirallinen sovellus. Lounaslistat: antell.fi. Antell ei ole tehnyt tätä sovellusta.",
    }
  : {
      loading: "Loading the lunch menu…",
      failed: "Could not get the lunch menu right now.",
      offline: "No connection. Showing the last loaded menu.",
      missing: "This restaurant's menu is not available right now.",
      retry: "Try again",
      pick: "Choose a restaurant",
      city: "City",
      restaurant: "Restaurant",
      ok: "Show lunch",
      cancel: "Cancel",
      change: "Change restaurant",
      changeNote: "Remembered on this phone",
      share: "Shall we go for lunch?",
      shareNote: "Share today's lunch with a friend",
      shareToday: (r, dishes) => `${r} today: ${dishes}.`,
      shareNoMenu: (r) => `${r}: lunch menu`,
      copied: "Message copied. Paste it into a chat.",
      install: "Add to your home screen",
      installButton: "Install",
      ios: "Open the Share menu and choose Add to Home Screen.",
      close: "Close",
      users: ["≈ 1 user in the last 7 days", "≈ {n} users in the last 7 days"],
      about: "Unofficial app. Menus in Finnish from antell.fi. Not made by Antell.",
    };

const $ = (id) => document.getElementById(id);
document.documentElement.lang = fi ? "fi" : "en";
$("about").textContent = T.about;
$("retry").textContent = T.retry;
$("picker-title").textContent = T.pick;
$("city-label").textContent = T.city;
$("restaurant-label").textContent = T.restaurant;
$("picker-ok").textContent = T.ok;
$("picker-cancel").textContent = T.cancel;
$("change-title").textContent = T.change;
$("change-note").textContent = T.changeNote;
$("share-title").textContent = T.share;
$("share-note").textContent = T.shareNote;

const store = {
  get: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* yksityinen selaus */ } },
};
const KEY_RE = /^[a-z0-9-]+\/[a-z0-9-]+$/;

// Kortin otsikon napautus avaa Home Assistantissa lisätiedot. Täällä se avaa ravintolan valinnan.
const CARD_STYLE = new CSSStyleSheet();
CARD_STYLE.replaceSync(".dish { cursor: default !important; }");

let index = null; // ravintolat kaupungeittain
let restaurant = null; // "kaupunki/slug"
let data = null; // valitun ravintolan lista
let loadedAt = 0;
let card = null;

function message(text, retry = false) {
  $("message").hidden = !text;
  $("message-text").textContent = text || "";
  $("retry").hidden = !retry;
}

function today() {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Helsinki", dateStyle: "short" }).format(new Date());
}

function restaurantName(key) {
  for (const c of index?.cities || []) {
    const r = c.restaurants.find((x) => x.id === key);
    if (r) return r.name;
  }
  return null;
}

// --- Ravintolan valinta --------------------------------------------------

// Tämän päivän lounasaika (viikonloppuna maanantain), esim. "10.45–13.30".
function lunchHours(r) {
  const rows = r.hours || [];
  const weekday = (new Date().getDay() + 6) % 7;
  const row = rows.find((h) => (h.weekdays || []).includes(weekday)) || rows.find((h) => (h.weekdays || []).includes(0)) || rows[0];
  if (!row?.hours) return "";
  const hours = row.hours.replace(/\s*[–-]\s*/, "–");
  return fi ? hours : hours.replace(/(\d{1,2})\.(\d{2})/g, "$1:$2");
}

function fillRestaurants(cityId, selected) {
  const city = index.cities.find((c) => c.id === cityId) || index.cities[0];
  $("restaurant").replaceChildren(...city.restaurants.map((r) => {
    // Kaikki ovat Antelleja, joten etuliite jätetään pois, jotta lounasaika mahtuu kapeallekin näytölle.
    const name = r.name.replace(/^Antell\s+/i, "");
    const hours = lunchHours(r);
    return new Option(hours ? `${name} · ${hours}` : name, r.id, false, r.id === selected);
  }));
}

function openPicker() {
  if (!index) return;
  const current = restaurant && index.cities.find((c) => c.restaurants.some((r) => r.id === restaurant));
  const cityId = current?.id || index.cities[0]?.id;
  $("city").replaceChildren(...index.cities.map((c) => new Option(c.name, c.id, false, c.id === cityId)));
  fillRestaurants(cityId, restaurant);
  $("picker-cancel").hidden = !data;
  $("picker").hidden = false;
  $("change").hidden = true;
  $("city").focus();
}

function closePicker() {
  $("picker").hidden = true;
  $("change").hidden = !restaurant;
}

$("city").addEventListener("change", () => fillRestaurants($("city").value));
$("picker-cancel").addEventListener("click", closePicker);
$("picker-ok").addEventListener("click", () => {
  choose($("restaurant").value);
  closePicker();
});
$("change").addEventListener("click", openPicker);

function choose(key) {
  if (!KEY_RE.test(key || "")) return;
  if (key !== restaurant) data = null;
  restaurant = key;
  store.set(STORE_KEY, key);
  // Osoitteeseen jää valinta, joten linkin voi jakaa tai tallentaa kirjanmerkiksi.
  const url = new URL(location.href);
  url.searchParams.set("r", key);
  history.replaceState(null, "", url);
  loadMenu();
}

// --- Kortti --------------------------------------------------------------

function draw() {
  if (!data) {
    $("card").replaceChildren();
    $("share").hidden = true;
    return;
  }
  if (!card) {
    card = document.createElement("antell-lounas-card");
    card.setConfig({ entity: ENTITY });
    card.addEventListener("hass-more-info", (e) => {
      e.stopPropagation();
      openPicker();
    });
  }
  if (!card.isConnected) $("card").replaceChildren(card);
  const name = data.restaurant || restaurantName(data.key) || "Antell";
  const day = data.week_menu.find((d) => d.date === today());
  card.hass = {
    language: fi ? "fi" : "en",
    locale: { language: fi ? "fi" : "en" },
    config: { time_zone: "Europe/Helsinki" },
    states: {
      [ENTITY]: {
        entity_id: ENTITY,
        state: day?.main_dishes?.join(", ") || "Ei lounasta",
        attributes: { ...data, restaurant: name, friendly_name: name },
        last_updated: data.updated,
      },
    },
    entities: {},
  };
  card.shadowRoot.adoptedStyleSheets = [CARD_STYLE];
  $("share").hidden = !touch;
}

async function getJson(url) {
  const resp = await fetch(url, { cache: "no-store" });
  if (!resp.ok) throw Object.assign(new Error(`HTTP ${resp.status}`), { status: resp.status });
  return { json: await resp.json(), cached: resp.headers.has("X-From-Cache") };
}

async function loadIndex() {
  try {
    index = (await getJson("data/restaurants.json")).json;
    return true;
  } catch (err) {
    console.warn(err);
    message(T.failed, true);
    return false;
  }
}

async function loadMenu() {
  if (!restaurant) return;
  if (!data) message(T.loading);
  try {
    const { json, cached } = await getJson(`data/${restaurant}.json`);
    data = json;
    loadedAt = Date.now();
    draw();
    // Service worker merkitsee vastauksen, joka tuli puhelimen muistista.
    message(cached ? T.offline : "", cached);
  } catch (err) {
    console.warn(err);
    draw();
    message(err.status === 404 ? T.missing : data ? T.offline : T.failed, err.status !== 404);
  }
  $("change").hidden = !$("picker").hidden;
}

async function start() {
  message(T.loading);
  if (!index && !(await loadIndex())) return;
  message("");
  const fromUrl = new URL(location.href).searchParams.get("r");
  const saved = store.get(STORE_KEY);
  const key = [fromUrl, saved].find((k) => KEY_RE.test(k || "") && restaurantName(k));
  if (key) choose(key);
  else openPicker();
}

// Puhelin pitää sovelluksen usein muistissa päiviä. Kun se tulee taas näkyviin, tarkistetaan,
// onko sovelluksesta julkaistu uusi versio, ja haetaan ravintolalista uudelleen.
async function checkForUpdate() {
  try {
    const { json } = await getJson("version.json");
    if (json.build && json.build !== BUILD && !BUILD.startsWith("__")) {
      location.reload();
      return true;
    }
    index = (await getJson("data/restaurants.json")).json;
    if (!$("picker").hidden) {
      const city = $("city").value;
      const selected = $("restaurant").value;
      fillRestaurants(city, selected);
    }
  } catch (err) {
    console.warn(err); // ei yhteyttä: jatketaan vanhalla
  }
  return false;
}

$("retry").addEventListener("click", () => (index ? loadMenu() : start()));
addEventListener("online", () => (index ? loadMenu() : start()));
document.addEventListener("visibilitychange", async () => {
  if (document.hidden) return;
  draw(); // päivä on voinut vaihtua
  if (Date.now() - loadedAt > 60_000 && !(await checkForUpdate())) loadMenu();
});
setInterval(() => {
  if (document.hidden) return;
  draw();
  if (Date.now() - loadedAt > REFRESH) checkForUpdate().then((reloading) => reloading || loadMenu());
}, 60_000);

// --- Jakaminen -----------------------------------------------------------

// Jakaminen ja aloitusnäytölle lisääminen näkyvät vain kosketusnäytöllä, ei tietokoneen selaimessa.
const touch = matchMedia("(pointer: coarse)").matches;

function shareText(menu, date) {
  const name = menu.restaurant || restaurantName(menu.key) || "Antell";
  const dishes = menu.week_menu.find((d) => d.date === date)?.main_dishes || [];
  return dishes.length ? T.shareToday(name, dishes.join(", ")) : T.shareNoMenu(name);
}

$("share").addEventListener("click", async () => {
  const text = `${T.share} ${shareText(data, today())}`;
  const url = new URL(`./?r=${restaurant}`, location.href).href;
  try {
    if (navigator.share) return await navigator.share({ text, url });
    await navigator.clipboard.writeText(`${text}\n${url}`); // selain ilman jakovalikkoa
    $("share-note").textContent = T.copied;
    setTimeout(() => ($("share-note").textContent = T.shareNote), 4000);
  } catch (err) {
    if (err.name !== "AbortError") console.warn(err); // käyttäjä sulki jakovalikon
  }
});

// --- Asennus aloitusnäytölle ---------------------------------------------

const installed = matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;
function offerInstall(text, prompt) {
  if (!touch || installed || store.get("antell-install-closed")) return;
  $("install-title").textContent = T.install;
  $("install-text").textContent = text;
  $("install-close").setAttribute("aria-label", T.close);
  $("install-button").textContent = T.installButton;
  $("install-button").hidden = !prompt;
  $("install-button").onclick = async () => {
    $("install").hidden = true;
    await prompt.prompt();
  };
  $("install").hidden = false;
}
$("install-close").addEventListener("click", () => {
  $("install").hidden = true;
  store.set("antell-install-closed", "1");
});
addEventListener("beforeinstallprompt", (e) => {
  e.preventDefault();
  offerInstall("", e);
});
addEventListener("appinstalled", () => ($("install").hidden = true));
const ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
if (ios) offerInstall(T.ios, null);

if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(console.warn);
start();
// Käyttäjämäärä ei saa hidastaa eikä rikkoa sivua: se näkyy vasta, kun luku on saatu.
weeklyUsers(localStorage).then((n) => {
  if (!n) return;
  // Liukuva 7 päivän jakso, ei kalenteriviikko: luku ei nollaudu maanantaisin.
  $("users").textContent = T.users[n === 1 ? 0 : 1].replace("{n}", n.toLocaleString(fi ? "fi-FI" : "en"));
  $("users").hidden = false;
}).catch(console.warn);
