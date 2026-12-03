/**
 * utils/amazon_deeplink.js
 * Smart Amazon India App Deep-Link redirector for /go/:asin and /a/:asin.
 * - Mobile (Android): Uses Android Intent URI targeting `in.amazon.mShop.android.shopping`
 *   with automatic `S.browser_fallback_url` to the affiliate web URL.
 * - Mobile (iOS): Triggers `com.amazon.mobile.shopping://` with instant fallback to the
 *   HTTPS Universal Link so Safari/in-app browsers hand off to the Amazon app or web cleanly.
 * - Desktop / Bots / `?web=1`: Instant HTTP 302 redirect to Amazon web with affiliate tag.
 */

const AMAZON_INDIA_ANDROID_PKG = 'in.amazon.mShop.android.shopping';
const BOT_UA_RE = /bot|crawl|spider|slurp|facebookexternalhit|whatsapp|telegrambot|twitterbot|discordbot|linkedinbot|preview|curl|wget|python-requests|headless/i;
const ANDROID_UA_RE = /android/i;
const IOS_UA_RE = /iphone|ipad|ipod/i;

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

export function buildAmazonWebUrl(asin, activeTag, subtag) {
  return `https://www.amazon.in/dp/${encodeURIComponent(asin)}?tag=${encodeURIComponent(activeTag)}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag)}`;
}

export function buildAmazonAndroidIntentUrl(asin, activeTag, subtag, webUrl) {
  const pathAndQuery = `www.amazon.in/dp/${encodeURIComponent(asin)}?tag=${encodeURIComponent(activeTag)}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag)}`;
  return `intent://${pathAndQuery}#Intent;scheme=https;package=${AMAZON_INDIA_ANDROID_PKG};S.browser_fallback_url=${encodeURIComponent(webUrl)};end`;
}

export function buildAmazonIosAppUrl(asin, activeTag, subtag) {
  return `com.amazon.mobile.shopping://www.amazon.in/dp/${encodeURIComponent(asin)}?tag=${encodeURIComponent(activeTag)}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag)}`;
}

export function detectDevicePlatform(userAgent = '') {
  const ua = String(userAgent || '');
  if (!ua || BOT_UA_RE.test(ua)) return 'bot';
  if (ANDROID_UA_RE.test(ua)) return 'android';
  if (IOS_UA_RE.test(ua)) return 'ios';
  return 'desktop';
}

export function renderAppDeepLinkHtml({ asin, platform, webUrl, androidIntentUrl, iosAppUrl }) {
  const safeAsin = escapeHtml(asin);
  const safeWebUrl = escapeHtml(webUrl);
  const primaryAppUrl = platform === 'ios' ? iosAppUrl : androidIntentUrl;
  const safePrimaryAppUrl = escapeHtml(primaryAppUrl);
  const jsPayload = JSON.stringify({
    platform,
    webUrl,
    androidIntentUrl,
    iosAppUrl,
  });

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="noindex, nofollow">
  <title>Opening Amazon Shopping App…</title>
  <style>
    :root { color-scheme: dark; }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 20px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0b1120;
      color: #f8fafc;
    }
    .card {
      width: 100%;
      max-width: 400px;
      background: #111827;
      border: 1px solid rgba(148, 163, 184, 0.22);
      border-radius: 16px;
      padding: 24px;
      text-align: center;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45);
    }
    .spinner {
      width: 34px;
      height: 34px;
      margin: 0 auto 14px;
      border: 3px solid rgba(249, 115, 22, 0.25);
      border-top-color: #f97316;
      border-radius: 50%;
      animation: spin 0.75s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    h1 { font-size: 1.08rem; margin: 0 0 6px; font-weight: 700; }
    p { font-size: 0.86rem; color: #94a3b8; margin: 0 0 18px; line-height: 1.45; }
    .btn {
      display: block;
      width: 100%;
      padding: 12px 16px;
      border-radius: 10px;
      font-weight: 700;
      font-size: 0.92rem;
      text-decoration: none;
      margin-bottom: 10px;
    }
    .btn-primary { background: #f97316; color: #fff; }
    .btn-secondary {
      background: rgba(148, 163, 184, 0.12);
      color: #e2e8f0;
      border: 1px solid rgba(148, 163, 184, 0.25);
    }
    .meta { font-size: 0.74rem; color: #64748b; margin-top: 8px; }
  </style>
</head>
<body>
  <main class="card">
    <div class="spinner" aria-hidden="true"></div>
    <h1>Opening in Amazon App…</h1>
    <p>Taking you straight to product <strong>${safeAsin}</strong> in the Amazon India app.</p>
    <a id="openAppBtn" class="btn btn-primary" href="${safePrimaryAppUrl}" rel="sponsored noopener">Open in Amazon App</a>
    <a id="openWebBtn" class="btn btn-secondary" href="${safeWebUrl}" rel="sponsored noopener">Continue in Browser</a>
    <div class="meta">As an Amazon Associate I earn from qualifying purchases.</div>
  </main>
  <script>
    (function () {
      var cfg = ${jsPayload};
      var appOpened = false;
      var fallbackTimer = null;

      function markOpened() {
        appOpened = true;
        if (fallbackTimer) clearTimeout(fallbackTimer);
      }

      document.addEventListener('visibilitychange', function () {
        if (document.hidden) markOpened();
      });
      window.addEventListener('pagehide', markOpened);
      window.addEventListener('blur', markOpened);

      if (cfg.platform === 'android') {
        window.location.replace(cfg.androidIntentUrl);
        fallbackTimer = setTimeout(function () {
          if (!appOpened) window.location.replace(cfg.webUrl);
        }, 1200);
      } else if (cfg.platform === 'ios') {
        window.location.href = cfg.iosAppUrl;
        fallbackTimer = setTimeout(function () {
          if (!appOpened) window.location.replace(cfg.webUrl);
        }, 900);
      } else {
        window.location.replace(cfg.webUrl);
      }
    })();
  </script>
</body>
</html>`;
}

export function sendSmartAmazonRedirect({ req, res, asin, activeTag, subtag, url }) {
  const webUrl = buildAmazonWebUrl(asin, activeTag, subtag);
  const forceWeb = url.searchParams.get('web') === '1' || url.searchParams.get('app') === '0';
  const forceApp = url.searchParams.get('app') === '1';
  const platform = detectDevicePlatform(req.headers?.['user-agent'] || '');

  res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
  res.setHeader('X-Robots-Tag', 'noindex, nofollow');

  if (forceWeb || (!forceApp && (platform === 'desktop' || platform === 'bot'))) {
    return res.redirect(302, webUrl);
  }

  const targetPlatform = platform === 'ios' ? 'ios' : 'android';
  const androidIntentUrl = buildAmazonAndroidIntentUrl(asin, activeTag, subtag, webUrl);
  const iosAppUrl = buildAmazonIosAppUrl(asin, activeTag, subtag);
  const html = renderAppDeepLinkHtml({
    asin,
    platform: targetPlatform,
    webUrl,
    androidIntentUrl,
    iosAppUrl,
  });

  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  return res.status(200).send(html);
}
