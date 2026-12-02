/**
 * api/go.js
 * Node.js Serverless Fallback Click Redirector (/go/[asin])
 * Verifies ASIN against verified catalog to prevent Amazon 404 dog pages on legacy links,
 * and logs click telemetry to SQLite (data/state.sqlite3).
 */

import { isVerifiedLiveAsin, recordAffiliateClick } from '../utils/click_logger.js';
import { getAffiliateTagForAsin, PRIMARY_AFFILIATE_TAG } from '../utils/affiliate_tags.js';
import { getStoredTagOverride } from '../utils/sales_db.js';

const ASIN_REGEX = /^[A-Z0-9]{10}$/i;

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

  if (!asin || !ASIN_REGEX.test(asin)) {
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

  // Prevent Amazon 404 dog page if an old external link references an unverified/purged ASIN
  if (!isVerifiedLiveAsin(asin)) {
    res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
    return res.redirect(302, `https://www.amazon.in/gp/goldbox?tag=${encodeURIComponent(activeTag)}&linkCode=ll2&ascsubtag=bb-recovered-${encodeURIComponent(rawSubtag)}`);
  }

  const destUrl = `https://www.amazon.in/dp/${asin}?tag=${encodeURIComponent(activeTag)}&linkCode=ll1&ascsubtag=${encodeURIComponent(rawSubtag)}`;

  res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
  return res.redirect(302, destUrl);
}
