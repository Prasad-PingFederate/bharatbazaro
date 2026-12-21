/**
 * api/a.js
 * Vercel Serverless Function: HTTP 302 Shortlink Redirect (/a/[asin])
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const AFFILIATE_TAG = 'dammaiprasad-21';
const ASIN_REGEX = /^(?=.*\d)[A-Z0-9]{10}$/i;

function lookupBrokenDealFallback(asin) {
  try {
    const dir = path.dirname(fileURLToPath(import.meta.url));
    const livePath = path.resolve(dir, '..', 'data', 'live_deals.json');
    if (!fs.existsSync(livePath)) return null;
    const deals = JSON.parse(fs.readFileSync(livePath, 'utf8'));
    if (!Array.isArray(deals)) return null;
    for (const d of deals) {
      if (String(d?.asin || '').toUpperCase() === asin) {
        if (d.link_status === 'fallback_search' || d.asin_verified === false) {
          return String(d.title || 'Amazon India Deals').trim() || 'Amazon India Deals';
        }
        return null;
      }
    }
  } catch (_) {}
  return null;
}

export default async function handler(req, res) {
  const url = new URL(req.url, `https://${req.headers.host || 'bharatbazaro.com'}`);
  let asin = (url.searchParams.get('asin') || '').trim().toUpperCase();

  if (!asin) {
    const m = url.pathname.match(/\/(?:a|go)\/([A-Za-z0-9]{10})(?:[/?#]|$)/i);
    if (m) asin = m[1].toUpperCase();
  }

  if (!asin || !ASIN_REGEX.test(asin)) {
    const qTitle = (url.searchParams.get('k') || url.searchParams.get('q') || url.searchParams.get('title') || 'Amazon India Deals').trim();
    return res.redirect(302, `https://www.amazon.in/s?k=${encodeURIComponent(qTitle)}&tag=${AFFILIATE_TAG}&linkCode=ll1&ascsubtag=bb-invalid`);
  }

  const rawChannel = (url.searchParams.get('channel') || url.searchParams.get('utm_source') || 'web').toLowerCase();
  const rawSubtag = (url.searchParams.get('subtag') || url.searchParams.get('ascsubtag') || `bb-${rawChannel}`).replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 50) || 'bb-short';

  // Server-side click log
  try {
    const referer = req.headers['referer'] || '';
    const userAgent = req.headers['user-agent'] || '';
    console.log(JSON.stringify({
      event: 'affiliate_shortlink_click',
      asin,
      subtag: rawSubtag,
      referer,
      userAgent,
      timestamp: new Date().toISOString()
    }));
  } catch (_) {}

  const brokenTitle = lookupBrokenDealFallback(asin);
  let destUrl;
  if (brokenTitle !== null) {
    const qOverride = (url.searchParams.get('k') || url.searchParams.get('q') || url.searchParams.get('title') || brokenTitle).trim() || 'Amazon India Deals';
    destUrl = `https://www.amazon.in/s?k=${encodeURIComponent(qOverride)}&tag=${AFFILIATE_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(rawSubtag)}`;
  } else {
    destUrl = `https://www.amazon.in/dp/${asin}?tag=${AFFILIATE_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(rawSubtag)}`;
  }

  res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
  return res.redirect(302, destUrl);
}
