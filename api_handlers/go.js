/**
 * api/go.js
 * Node.js Serverless Fallback Click Redirector (/go/[asin])
 * Verifies ASIN against verified catalog to prevent Amazon 404 dog pages on legacy links,
 * and logs click telemetry to SQLite (data/state.sqlite3).
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { recordAffiliateClick } from '../utils/click_logger.js';
import { getAffiliateTagForAsin, PRIMARY_AFFILIATE_TAG } from '../utils/affiliate_tags.js';
import { getStoredTagOverride } from '../utils/sales_db.js';
import { sendSmartAmazonRedirect } from '../utils/amazon_deeplink.js';

const ASIN_REGEX = /^(?:B0[A-Z0-9]{8}|[0-9]{9}[0-9X]|B[A-Z0-9]{9})$/i;

// Ported from local api/a.js: deals whose ASIN failed verification go to a tagged
// Amazon search for the deal title instead of a dead /dp/ page (keeps commission).
function lookupBrokenDealTitle(asin) {
  try {
    const candidates = [
      path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'data', 'live_deals.json'),
      path.resolve(process.cwd(), 'data', 'live_deals.json'),
    ];
    const livePath = candidates.find((p) => fs.existsSync(p));
    if (!livePath) return null;
    const deals = JSON.parse(fs.readFileSync(livePath, 'utf8'));
    if (!Array.isArray(deals)) return null;
    const d = deals.find((x) => String(x?.asin || '').toUpperCase() === asin);
    if (d && (d.link_status === 'fallback_search' || d.asin_verified === false)) {
      return String(d.title || '').trim() || 'Amazon India Deals';
    }
  } catch (_) {}
  return null;
}

function searchUrl(query, tag, subtag) {
  return `https://www.amazon.in/s?k=${encodeURIComponent(query)}&tag=${encodeURIComponent(tag)}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag)}`;
}

export default async function handler(req, res) {
  const url = new URL(req.url, `https://${req.headers.host || 'bharatbazaro.com'}`);
  let asin = (url.searchParams.get('asin') || '').trim().toUpperCase();

  if (!asin) {
    const m = url.pathname.match(/\/(?:go|a)\/([A-Za-z0-9]{10})/i);
    if (m) asin = m[1].toUpperCase();
  }

  const rawChannel = (url.searchParams.get('channel') || url.searchParams.get('utm_source') || 'web').toLowerCase();
  const rawSubtag = (url.searchParams.get('subtag') || `bb-${rawChannel}`).replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 50) || 'bb-go';
  const requestedTag = url.searchParams.get('tag') || getStoredTagOverride(asin);
  const activeTag = getAffiliateTagForAsin(asin, requestedTag);

  if (!asin || !ASIN_REGEX.test(asin) || !/\d/.test(asin) || /^B0{5,}\d*$|UNKNOWN/.test(asin)) {
    res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
    const qTitle = (url.searchParams.get('k') || url.searchParams.get('q') || url.searchParams.get('title') || '').trim();
    if (qTitle) return res.redirect(302, searchUrl(qTitle, PRIMARY_AFFILIATE_TAG, 'bb-invalid'));
    return res.redirect(302, `https://www.amazon.in/gp/goldbox?tag=${encodeURIComponent(PRIMARY_AFFILIATE_TAG)}&linkCode=ll2&ascsubtag=bb-invalid`);
  }

  recordAffiliateClick({
    asin,
    subtag: rawSubtag,
    channel: rawChannel,
    action: 'redirect_go',
    affiliateTag: activeTag,
    referrer: req.headers['referer'] || '',
    userAgent: req.headers['user-agent'] || '',
  });

  const brokenTitle = lookupBrokenDealTitle(asin);
  if (brokenTitle !== null) {
    const q = (url.searchParams.get('k') || url.searchParams.get('q') || url.searchParams.get('title') || brokenTitle).trim() || 'Amazon India Deals';
    res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
    return res.redirect(302, searchUrl(q, activeTag, rawSubtag));
  }

  return sendSmartAmazonRedirect({ req, res, asin, activeTag, subtag: rawSubtag, url });
}
