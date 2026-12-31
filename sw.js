// Service Worker: macht See You on the Floor installierbar und offline nutzbar.
// Daten (JSON) immer zuerst frisch aus dem Netz, sonst aus dem Speicher.
// Seite (HTML) ebenfalls frisch aus dem Netz; Icons aus dem Speicher.
const CACHE = "floor-v2.0.12";
const SHELL = ["./", "index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png", "fonts/unbounded-latin-900-normal.woff2", "fonts/space-mono-latin-700-normal.woff2", "fonts/inter-latin-400-normal.woff2", "fonts/inter-latin-700-normal.woff2"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;

  // Seite selbst (HTML) und Daten (JSON): Netz zuerst, damit Updates sofort ankommen
  if (url.pathname.endsWith(".json") || e.request.mode === "navigate" || url.pathname.endsWith(".html") || url.pathname.endsWith("/")) {
    // Netz zuerst: immer die neuesten Events/Tickets
    // Seitenaufrufe (auch mit ?e=… oder ?crew=…) unter einem Schlüssel speichern, damit der Speicher nicht vollläuft
    const schluessel = e.request.mode === "navigate" ? new Request(new URL("./", location).href) : e.request;
    e.respondWith(
      fetch(e.request).then((r) => {
        // waitUntil: fertig speichern lassen, auch wenn die App gleich wieder zugeht (sonst bleibt die alte Ausgabe im Speicher)
        if (r.ok) { const kopie = r.clone(); e.waitUntil(caches.open(CACHE).then((c) => c.put(schluessel, kopie)).catch(() => {})); }
        return r;
        // zuerst im aktuellen Speicher suchen, ein liegen gebliebener alter ist nur die Notlösung
      }).catch(() => caches.open(CACHE).then((c) => c.match(schluessel, { ignoreSearch: true })).then((t) => t || caches.match(schluessel, { ignoreSearch: true })))
    );
    return;
  }

  // App-Dateien: sofort aus dem Speicher, im Hintergrund neu laden
  e.respondWith(
    caches.match(e.request).then((cached) => {
      const netz = fetch(e.request).then((r) => {
        if (r.ok) { const kopie = r.clone(); caches.open(CACHE).then((c) => c.put(e.request, kopie)); }   // keine Fehlerseiten speichern
        return r;
      }).catch(() => cached);
      return cached || netz;
    })
  );
});

// ======================= PUSH-ERINNERUNGEN =======================
// Der Server schickt einen leeren Push; der Text wird hier abgeholt (so braucht es keine Verschlüsselung).
// iPhone: Jeder Push MUSS eine Mitteilung zeigen, sonst sperrt iOS die Erinnerungen.
const PUSH_URL = "https://howeverto.me/techno/push.php";
self.addEventListener("push", (e) => {
  e.waitUntil((async () => {
    let liste = [];
    try {
      const abo = await self.registration.pushManager.getSubscription();
      if (abo) {
        const r = await fetch(PUSH_URL, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ aktion: "abholen", endpoint: abo.endpoint }) });
        liste = ((await r.json()).meldungen) || [];
      }
    } catch (err) {}
    if (!liste.length) liste = [{ titel: "🎟 See You on the Floor", text: "Ein Vorverkauf startet gleich – tippe zum Öffnen.", url: "./", tag: "te-allg" }];
    await Promise.all(liste.map((m) => self.registration.showNotification(m.titel, {
      body: m.text || "", icon: "icon-192.png", badge: "icon-192.png", tag: m.tag || undefined, data: { url: m.url || "./" }
    })));
  })());
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const ziel = (e.notification.data && e.notification.data.url) || "./";
  e.waitUntil((async () => {
    const fenster = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const f of fenster) { if ("focus" in f) { try { await f.navigate(ziel); } catch (err) {} return f.focus(); } }
    return self.clients.openWindow(ziel);
  })());
});
