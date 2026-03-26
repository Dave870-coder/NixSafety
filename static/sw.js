const CACHE_NAME = "nixsafety-pwa-v1";
const OFFLINE_URLS = ["/", "/manifest.json", "/static/icon-192.svg", "/static/icon-512.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(OFFLINE_URLS)).catch(() => Promise.resolve())
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") {
    return;
  }

  event.respondWith(
    caches.match(event.request).then((cached) => {
      if (cached) {
        return cached;
      }
      return fetch(event.request)
        .then((response) => {
          const clone = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, clone)).catch(() => {});
          return response;
        })
        .catch(() => caches.match("/"));
    })
  );
});

self.addEventListener("push", (event) => {
  let payload = { title: "Emergency Alert", message: "Immediate action required!" };

  if (event.data) {
    try {
      payload = event.data.json();
    } catch {
      payload.message = event.data.text();
    }
  }

  const title = payload.title || "Emergency Alert";
  const body = payload.message || "Immediate action required!";

  event.waitUntil(
    self.registration.showNotification(`🚨 ${title}`, {
      body,
      icon: "/static/icon-192.svg",
      badge: "/static/icon-192.svg",
      vibrate: [1000, 500, 1000],
      requireInteraction: true,
      data: { url: "/", alert: true }
    })
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true }).then((windowClients) => {
      for (const client of windowClients) {
        if ("focus" in client) {
          client.postMessage({ type: "ALERT" });
          return client.focus();
        }
      }
      if (clients.openWindow) {
        return clients.openWindow("/");
      }
      return Promise.resolve();
    })
  );
});
