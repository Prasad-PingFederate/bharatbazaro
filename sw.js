/* BharatBazaro Service Worker (v1)
 * - STRICT BYPASS for affiliate redirects, API/admin/DB routes, and tracking/external hosts
 * - Network-first for HTML navigations and /data/*.json (prices are never stale)
 * - Stale-while-revalidate for /style.css, /src/assets/images/*.webp, /icon-*.png, /favicon.*
 */
'use strict';

const CACHE_VERSION = 'v1';
const STATIC_CACHE = `bb-static-${CACHE_VERSION}`;
const RUNTIME_CACHE = `bb-runtime-${CACHE_VERSION}`;
const ACTIVE_CACHES = [STATIC_CACHE, RUNTIME_CACHE];

const SHELL_ASSETS = [
  '/style.css',
  '/favicon.svg',
  '/icon-192.png',
];

const BYPASS_HOSTS = [
  'linksredirect.com',
  'clnk.in',
  'amazon.in',
  'googletagmanager.com',
  'clarity.ms',
];

const BYPASS_PATH_RE = /^\/(?:go(?:\/|$)|a(?:\/|$)|out(?:\/|$)|api(?:\/|$)|admin|db|sw\.js$)/i;
const SWR_ASSET_RE = /^(?:\/style\.css|\/src\/assets\/images\/[^/]+\.webp|\/icon-[^/]+\.png|\/favicon\.[^/]+)$/i;

function isBypassHost(hostname) {
  const host = hostname.toLowerCase();
  return BYPASS_HOSTS.some((d) => host === d || host.endsWith(`.${d}`));
}

function isCacheableResponse(response) {
  if (!response || !response.ok || response.type !== 'basic') return false;
  const cc = response.headers.get('cache-control') || '';
  return !/\bno-store\b/i.test(cc);
}

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(STATIC_CACHE)
      .then((cache) => Promise.allSettled(SHELL_ASSETS.map((url) => cache.add(url))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key.startsWith('bb-') && !ACTIVE_CACHES.includes(key))
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

async function networkFirst(request, isNavigation) {
  const cache = await caches.open(RUNTIME_CACHE);
  try {
    const response = await fetch(request);
    if (isCacheableResponse(response)) {
      cache.put(request, response.clone()).catch(() => {});
    }
    return response;
  } catch {
    const cached = await cache.match(request);
    if (cached) return cached;
    if (isNavigation) {
      const shell = (await cache.match('/')) || (await caches.match('/'));
      if (shell) return shell;
      return new Response(
        '<!doctype html><html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Offline — BharatBazaro</title></head><body style="font-family:system-ui,sans-serif;background:#0b1120;color:#f1f5f9;padding:2rem;text-align:center"><h1>You are offline</h1><p>Check your connection and reload to see live verified prices on BharatBazaro.</p></body></html>',
        { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
      );
    }
    return new Response('Offline', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  }
}

async function staleWhileRevalidate(event, request) {
  const cache = await caches.open(STATIC_CACHE);
  const cached = await cache.match(request);

  const networkUpdate = fetch(request)
    .then((response) => {
      if (isCacheableResponse(response)) {
        cache.put(request, response.clone()).catch(() => {});
      }
      return response;
    })
    .catch(() => null);

  if (cached) {
    event.waitUntil(networkUpdate);
    return cached;
  }

  const fresh = await networkUpdate;
  return fresh || new Response('Offline', { status: 504, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;

  let url;
  try {
    url = new URL(request.url);
  } catch {
    return;
  }

  if (url.protocol !== 'http:' && url.protocol !== 'https:') return;

  // Strict bypass: explicit affiliate/tracking hosts & all cross-origin requests
  if (isBypassHost(url.hostname) || url.origin !== self.location.origin) return;

  // Strict bypass: affiliate redirects, API, admin, DB, and SW script
  if (BYPASS_PATH_RE.test(url.pathname)) return;

  const isNavigation = request.mode === 'navigate';
  const accept = request.headers.get('accept') || '';
  const isHtml = isNavigation || url.pathname === '/' || /\.html$/i.test(url.pathname) || accept.includes('text/html');
  const isDataJson = /^\/data\/.*\.json$/i.test(url.pathname);

  if (isHtml || isDataJson) {
    event.respondWith(networkFirst(request, isNavigation));
    return;
  }

  if (SWR_ASSET_RE.test(url.pathname)) {
    event.respondWith(staleWhileRevalidate(event, request));
  }
});
