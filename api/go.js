/**
 * api/go.js
 * Node.js Serverless Fallback Click Redirector (/go/[asin])
 */

const AFFILIATE_TAG = 'dammaiprasad-21';
const ASIN_REGEX = /^[A-Z0-9]{10}$/i;

export default async function handler(req, res) {
  const url = new URL(req.url, `https://${req.headers.host || 'bharatbazaro.com'}`);
  let asin = (url.searchParams.get('asin') || '').trim().toUpperCase();

  if (!asin) {
    const m = url.pathname.match(/\/(?:go|a)\/([A-Za-z0-9]{10})/i);
    if (m) asin = m[1].toUpperCase();
  }

  if (!asin || !ASIN_REGEX.test(asin)) {
    const qTitle = (url.searchParams.get('k') || url.searchParams.get('q') || url.searchParams.get('title') || 'Amazon India Deals').trim();
    return res.redirect(302, `https://www.amazon.in/s?k=${encodeURIComponent(qTitle)}&tag=${AFFILIATE_TAG}&linkCode=ll1&ascsubtag=bb-invalid`);
  }

  const rawChannel = (url.searchParams.get('channel') || url.searchParams.get('utm_source') || 'web').toLowerCase();
  const rawSubtag = (url.searchParams.get('subtag') || `bb-${rawChannel}`).replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 50) || 'bb-go';

  const destUrl = `https://www.amazon.in/dp/${asin}?tag=${AFFILIATE_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(rawSubtag)}`;

  res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
  return res.redirect(302, destUrl);
}
