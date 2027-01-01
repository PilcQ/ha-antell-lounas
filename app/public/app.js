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
const FAVORITES_KEY = "antell-favorites";
const DIETS_KEY = "antell-diets";
const fi = !/^en\b/i.test(navigator.language || "fi");
const T = fi
  ? {
      loading: "Haetaan lounaslistaa…",
      failed: "Lounaslistaa ei saatu juuri nyt.",
      offline: "Yhteys on hidas tai poikki. Näytetään viimeksi haettu lista.",
      missing: "Tämän ravintolan listaa ei ole juuri nyt saatavilla.",
      retry: "Yritä uudelleen",
      pick: "Valitse ravintola",
      city: "Kaupunki",
      restaurant: "Ravintola",
      ok: "Näytä lounas",
      nearest: "Lähin ravintola",
      locating: "Haetaan sijaintia…",
      noLocation: "Sijaintia ei saatu. Valitse kaupunki listasta.",
      nearestFound: (r, km) => `Lähin: ${r}, noin ${km}`,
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
      favorites: "Suosikkiravintolat",
      addFavorite: "Lisää suosikkeihin",
      removeFavorite: "Poista suosikeista",
      diet: "Oma ruokavalio",
      dietNone: "Korosta sinulle sopivat ruoat",
      dietHelp: "Valinta muistetaan tässä puhelimessa. Varmista allergeenit ravintolan henkilökunnalta.",
      diets: { G: "Gluteeniton", L: "Laktoositon", VL: "Vähälaktoosinen", M: "Maidoton", VEG: "Vegaaninen" },
      users: ["≈ 1 käyttäjä viimeisen 7 päivän aikana", "≈ {n} käyttäjää viimeisen 7 päivän aikana"],
      about: "Epävirallinen sovellus. Lounaslistat: antell.fi. Antell ei ole tehnyt tätä sovellusta. Sijainnit © OpenStreetMapin tekijät.",
    }
  : {
      loading: "Loading the lunch menu…",
      failed: "Could not get the lunch menu right now.",
      offline: "Slow or no connection. Showing the last loaded menu.",
      missing: "This restaurant's menu is not available right now.",
      retry: "Try again",
      pick: "Choose a restaurant",
      city: "City",
      restaurant: "Restaurant",
      ok: "Show lunch",
      nearest: "Nearest restaurant",
      locating: "Locating…",
      noLocation: "Location not available. Choose a city from the list.",
      nearestFound: (r, km) => `Nearest: ${r}, about ${km}`,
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
      favorites: "Favourite restaurants",
      addFavorite: "Add to favourites",
      removeFavorite: "Remove from favourites",
      diet: "My diet",
      dietNone: "Highlight the dishes that suit you",
      dietHelp: "Remembered on this phone. Check allergens with the restaurant staff.",
      diets: { G: "Gluten-free", L: "Lactose-free", VL: "Low-lactose", M: "Milk-free", VEG: "Vegan" },
      users: ["≈ 1 user in the last 7 days", "≈ {n} users in the last 7 days"],
      about: "Unofficial app. Menus in Finnish from antell.fi. Not made by Antell. Locations © OpenStreetMap contributors.",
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
$("nearest-label").textContent = T.nearest;
$("change-title").textContent = T.change;
$("change-note").textContent = T.changeNote;
$("share-title").textContent = T.share;
$("favorites").setAttribute("aria-label", T.favorites);
$("diet-title").textContent = T.diet;
$("diet-help").textContent = T.dietHelp;
$("share-note").textContent = T.shareNote;

const store = {
  get: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* yksityinen selaus */ } },
};
// Luettelo tekstejä muistista. Rikkinäinen tai vieras arvo ei saa estää sovellusta avautumasta.
const storedList = (key, valid) => {
  try {
    const list = JSON.parse(store.get(key));
    return Array.isArray(list) ? [...new Set(list.filter((x) => typeof x === "string" && valid(x)))] : [];
  } catch {
    return [];
  }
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
    // Kaupungin ainoan ravintolan etäisyys näkyy jo kaupungin perässä.
    const km = city.restaurants.length > 1 ? distance(r) : null;
    const label = [name, km === null ? "" : formatKm(km), lunchHours(r)].filter(Boolean).join(" · ");
    return new Option(label, r.id, false, r.id === selected);
  }));
}

function fillCities(selected) {
  const away = (c) => Math.min(...c.restaurants.map((r) => distance(r) ?? Infinity));
  const cities = origin ? [...index.cities].sort((a, b) => away(a) - away(b)) : index.cities;
  $("city").replaceChildren(...cities.map((c) => {
    const label = Number.isFinite(away(c)) ? `${c.name} · ${formatKm(away(c))}` : c.name;
    return new Option(label, c.id, false, c.id === selected);
  }));
}

// --- Lähin ravintola ------------------------------------------------------

// Sijainti pysyy puhelimessa: etäisyydet lasketaan täällä eikä sijaintia lähetetä eikä tallenneta.
let origin = null;

function distance(r) {
  if (!origin || !Number.isFinite(r.lat) || !Number.isFinite(r.lon)) return null;
  const rad = Math.PI / 180;
  const a = Math.sin(((r.lat - origin.lat) * rad) / 2) ** 2
    + Math.cos(origin.lat * rad) * Math.cos(r.lat * rad) * Math.sin(((r.lon - origin.lon) * rad) / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(a));
}

const formatKm = (km) =>
  `${new Intl.NumberFormat(fi ? "fi-FI" : "en-GB", { maximumFractionDigits: km < 10 ? 1 : 0 }).format(km)} km`;

function chooseNearest(coords) {
  origin = { lat: coords.latitude, lon: coords.longitude };
  const all = index.cities.flatMap((c) => c.restaurants.map((r) => ({ city: c.id, r, km: distance(r) })));
  const best = all.filter((x) => x.km !== null).sort((a, b) => a.km - b.km)[0];
  if (!best) return ($("nearest-status").textContent = T.noLocation);
  fillCities(best.city);
  fillRestaurants(best.city, best.r.id);
  $("nearest-status").textContent = T.nearestFound(best.r.name, formatKm(best.km));
}

$("nearest").addEventListener("click", () => {
  const failed = () => ($("nearest-status").textContent = T.noLocation);
  if (!navigator.geolocation) return failed();
  $("nearest-status").textContent = T.locating;
  navigator.geolocation.getCurrentPosition((pos) => chooseNearest(pos.coords), failed, { timeout: 10000, maximumAge: 300000 });
});

function openPicker() {
  if (!index) return;
  const current = restaurant && index.cities.find((c) => c.restaurants.some((r) => r.id === restaurant));
  const cityId = current?.id || index.cities[0]?.id;
  $("nearest-status").textContent = "";
  fillCities(cityId);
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
  drawFavorites();
  loadMenu();
}

// --- Suosikkiravintolat ---------------------------------------------------

let favorites = storedList(FAVORITES_KEY, (k) => KEY_RE.test(k));
const STAR = "M12,17.27L18.18,21L16.54,13.97L22,9.24L14.81,8.62L12,2L9.19,8.62L2,9.24L7.45,13.97L5.82,21L12,17.27Z";
const STAR_OUTLINE = "M12,15.39L8.24,17.66L9.23,13.38L5.91,10.5L10.29,10.13L12,6.09L13.71,10.13L18.09,10.5L14.77,13.38L15.76,17.66M22,9.24L14.81,8.63L12,2L9.19,8.63L2,9.24L7.45,13.97L5.82,21L12,17.27L18.18,21L16.54,13.97L22,9.24Z";

function svgIcon(path) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", path);
  svg.append(p);
  return svg;
}

function drawFavorites() {
  $("favorites").hidden = !restaurant || !index;
  if ($("favorites").hidden) return;
  // Listalta poistunut ravintola jää muistiin, mutta sitä ei näytetä.
  const chips = favorites.filter(restaurantName).map((key) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = restaurantName(key).replace(/^Antell\s+/i, "");
    if (key === restaurant) chip.setAttribute("aria-current", "true");
    chip.addEventListener("click", () => {
      closePicker();
      choose(key);
      $("favorites").querySelector("[aria-current]")?.focus({ preventScroll: true });
    });
    return chip;
  });
  const saved = favorites.includes(restaurant);
  const label = saved ? T.removeFavorite : T.addFavorite;
  const star = document.createElement("button");
  star.type = "button";
  star.className = "chip star";
  star.append(svgIcon(saved ? STAR : STAR_OUTLINE));
  // Teksti näkyy, kunnes ensimmäinen suosikki on lisätty. Sen jälkeen tähti riittää.
  if (chips.length) {
    star.setAttribute("aria-label", label);
    star.title = label;
  } else {
    star.append(label);
  }
  star.addEventListener("click", () => {
    favorites = saved ? favorites.filter((k) => k !== restaurant) : [...favorites, restaurant];
    store.set(FAVORITES_KEY, JSON.stringify(favorites));
    drawFavorites();
    $("favorites").querySelector(".star").focus({ preventScroll: true });
  });
  $("favorites").replaceChildren(star, ...chips);
  $("favorites").querySelector("[aria-current]")?.scrollIntoView({ block: "nearest", inline: "nearest" });
}

// --- Oma ruokavalio -------------------------------------------------------

let diets = storedList(DIETS_KEY, (d) => d in T.diets);

function drawDiets() {
  $("diet-note").textContent = diets.length ? diets.map((d) => T.diets[d]).join(", ") : T.dietNone;
  for (const button of $("diet-choices").children) {
    button.setAttribute("aria-pressed", String(diets.includes(button.dataset.diet)));
  }
}

$("diet-choices").append(...Object.entries(T.diets).map(([id, name]) => {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "chip";
  button.dataset.diet = id;
  button.textContent = name;
  button.addEventListener("click", () => {
    diets = Object.keys(T.diets).filter((d) => (d === id ? !diets.includes(d) : diets.includes(d)));
    store.set(DIETS_KEY, JSON.stringify(diets));
    drawDiets();
    card?.setConfig(cardConfig());
  });
  return button;
}));
drawDiets();
$("diet").addEventListener("click", () => {
  const open = $("diet-panel").hidden;
  $("diet-panel").hidden = !open;
  $("diet").setAttribute("aria-expanded", String(open));
});

// --- Kortti --------------------------------------------------------------

const cardConfig = () => ({ entity: ENTITY, diets });

function draw() {
  $("diet").hidden = !data;
  if (!data) {
    $("diet-panel").hidden = true;
    $("diet").setAttribute("aria-expanded", "false");
    $("card").replaceChildren();
    $("share").hidden = true;
    return;
  }
  if (!card) {
    card = document.createElement("antell-lounas-card");
    card.setConfig(cardConfig());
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

// Pidempi kuin sw.js:n raja, jotta puhelimen muistissa oleva lista ehtii tulla ensin.
const TIMEOUT = 15_000;

async function getJson(url, cache = "no-store") {
  const resp = await fetch(url, { cache, signal: AbortSignal.timeout(TIMEOUT) });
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

// retry: käyttäjä pyysi uutta hakua tai yhteys palasi, joten sw.js odottaa verkkoa pidempään.
async function loadMenu(retry = false) {
  if (!restaurant) return;
  if (!data || retry) message(T.loading);
  try {
    const { json, cached } = await getJson(`data/${restaurant}.json`, retry ? "reload" : undefined);
    data = json;
    // Muistista tullut lista yritetään päivittää jo minuutin päästä.
    loadedAt = Date.now() - (cached ? REFRESH - 60_000 : 0);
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

$("retry").addEventListener("click", () => (index ? loadMenu(true) : start()));
addEventListener("online", () => (index ? loadMenu(true) : start()));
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
