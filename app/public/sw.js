// Verkko ensin, muisti varalla: sovellus aukeaa ilman yhteyttäkin, mutta päivitykset näkyvät heti.
// Nosta CACHE-nimen numeroa, kun app/public-kansio muuttuu, ja lisää uudet tiedostot listaan SHELL.
const CACHE = "antell-v9";
const SHELL = ["./", "style.css", "app.js", "users.js", "antell-lounas-card.js", "manifest.webmanifest", "icon-192.png", "made-by-pilcq.svg", "made-by-pilcq-dark.svg", "buy-me-a-coffee.png", "kulppa-labs.svg", "data/restaurants.json"];
const TIMEOUT = 8000;
// Kun tiedosto on muistissa, verkkoa odotetaan vain hetki. Yhden hitaan haun jälkeen muut eivät enää
// odota samaa aikaa, koska sivu hakee tiedostonsa peräkkäin ja odotukset kertyisivät.
const PATIENCE = 2500;
const PATIENCE_SLOW = 200;
const SLOW_FOR = 30000;
let slowUntil = 0;

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE)
      .then((c) => c.addAll(SHELL.map((url) => new Request(url, { cache: "reload" }))))
      .then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("antell-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  e.respondWith(networkFirst(e.request, (work) => e.waitUntil(work)));
});

async function networkFirst(request, keepAlive) {
  const cache = await caches.open(CACHE);
  const cached = await fromCache(cache, request);
  const network = fromNetwork(cache, request);
  if (!cached) return network;
  // Myöhässä tuleva vastaus tallentuu silti muistiin seuraavaa kertaa varten.
  keepAlive(network.catch(() => {}));
  let timer;
  const late = new Promise((resolve) => {
    // "Yritä uudelleen": käyttäjä haluaa tuoreen listan ja odottaa sitä.
    if (request.cache === "reload") return;
    timer = setTimeout(() => {
      slowUntil = Date.now() + SLOW_FOR;
      resolve(cached);
    }, Date.now() < slowUntil ? PATIENCE_SLOW : PATIENCE);
  });
  try {
    const resp = await Promise.race([network, late]);
    return resp.status < 500 ? resp : cached;
  } catch {
    return cached;
  } finally {
    clearTimeout(timer);
  }
}

async function fromNetwork(cache, request) {
  // Selaimen oma välimuisti ohitetaan, jotta uusi sivu ei saa rinnalleen vanhaa tyyliä tai koodia.
  const resp = await fetch(request, { cache: "no-cache", signal: AbortSignal.timeout(TIMEOUT) });
  slowUntil = 0;
  if (resp.ok) await cache.put(request, resp.clone());
  return resp;
}

async function fromCache(cache, request) {
  const cached = await cache.match(request, { ignoreSearch: request.mode === "navigate" });
  if (!cached) return undefined;
  const headers = new Headers(cached.headers);
  headers.set("X-From-Cache", "1");
  return new Response(cached.body, { status: cached.status, headers });
}
