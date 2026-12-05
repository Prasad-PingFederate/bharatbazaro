/**
 * utils/amazon_deeplink.js
 * High-conversion Amazon India redirector for /go/:asin and /a/:asin.
 *
 * Default behavior (Mobile Android, iOS, Desktop, In-App WebViews, Bots):
 * - Instant HTTP 302 redirect directly to the canonical HTTPS Universal Link / App Link:
 *   https://www.amazon.in/dp/{ASIN}?tag={TAG}&linkCode=ll1&ascsubtag={SUBTAG}
 * - Why: Modern Android App Links and Apple Universal Links natively open the Amazon India
 *   Shopping App directly from an HTTPS 302 with full affiliate tag + ascsubtag preservation,
 *   zero interstitial spinner delay, zero Chrome intent:// gesture blocks, and zero iOS
 *   "address invalid" prompts inside WhatsApp/Telegram/Safari/Instagram browsers.
 *
 * Opt-in interstitial (`?interstitial=1` or `?app=1`):
 * - Renders a clean user-gesture app launcher card where tapping the button invokes
 *   the native intent/scheme while auto-continuing via the HTTPS Universal Link.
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
  });

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="noindex, nofollow">
  <title>Opening Amazon India…</title>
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
    <h1>Opening Amazon India…</h1>
    <p>Taking you straight to product <strong>${safeAsin}</strong> with verified affiliate tracking.</p>
    <a id="openAppBtn" class="btn btn-primary" href="${safePrimaryAppUrl}" rel="sponsored noopener">Open in Amazon App</a>
    <a id="openWebBtn" class="btn btn-secondary" href="${safeWebUrl}" rel="sponsored noopener">Continue on Amazon.in</a>
    <div class="meta">As an Amazon Associate I earn from qualifying purchases.</div>
  </main>
  <script>
    (function () {
      var cfg = ${jsPayload};
      // Automatically continue via clean HTTPS Universal Link (avoids blocked auto-intents)
      setTimeout(function () {
        window.location.replace(cfg.webUrl);
      }, 350);
    })();
  </script>
</body>
</html>`;
}

export function sendSmartAmazonRedirect({ req, res, asin, activeTag, subtag, url }) {
  const webUrl = buildAmazonWebUrl(asin, activeTag, subtag);
  const wantInterstitial =
    url.searchParams.get('interstitial') === '1' ||
    url.searchParams.get('app') === '1';
  const forceWeb = url.searchParams.get('web') === '1' || url.searchParams.get('app') === '0';
  const platform = detectDevicePlatform(req.headers?.['user-agent'] || '');

  res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
  res.setHeader('X-Robots-Tag', 'noindex, nofollow');

  // Default to instant HTTP 302 HTTPS redirect across all devices so Android App Links &
  // Apple Universal Links open the Amazon Shopping App cleanly with zero interstitial drop-off.
  if (forceWeb || !wantInterstitial || platform === 'desktop' || platform === 'bot') {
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
