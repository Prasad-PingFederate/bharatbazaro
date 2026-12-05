/**
 * utils/affiliate_tags.js
 * Unified Amazon Associates India Tracking ID router:
 * - All Amazon India links across storefront, /go/:asin, /a/:asin, /out, /promote,
 *   and /db strictly use dammaiprasad-21.
 */

export const PRIMARY_AFFILIATE_TAG = (
  process.env.AMAZON_TAG ||
  process.env.AMAZON_AFFILIATE_TAG ||
  'dammaiprasad-21'
).trim();

export const AMAZON_OFFERS_TAG = PRIMARY_AFFILIATE_TAG;

export const ALLOWED_AFFILIATE_TAGS = new Set([
  PRIMARY_AFFILIATE_TAG,
  'dammaiprasad-21',
]);

export const DEFAULT_AMAZON_OFFERS_ASINS = [];

export function getAmazonOffersAsinSet() {
  return new Set();
}

export function normalizeAllowedTag(candidate) {
  const clean = String(candidate || '').trim();
  if (clean && ALLOWED_AFFILIATE_TAGS.has(clean)) {
    return clean;
  }
  return null;
}

export function getAffiliateTagForAsin(_asin, _overrideTag = null) {
  return PRIMARY_AFFILIATE_TAG;
}

export function buildAmazonAffiliateUrl(asin, subtag = 'bb-go', _overrideTag = null) {
  const cleanAsin = String(asin || '').trim().toUpperCase();
  const tag = PRIMARY_AFFILIATE_TAG;
  const safeSubtag = String(subtag || 'bb-go').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 50) || 'bb-go';
  if (!/^[A-Z0-9]{10}$/.test(cleanAsin)) {
    return `https://www.amazon.in/gp/goldbox?tag=${encodeURIComponent(tag)}&linkCode=ll2&ascsubtag=${encodeURIComponent(safeSubtag)}`;
  }
  return `https://www.amazon.in/dp/${cleanAsin}?tag=${encodeURIComponent(tag)}&linkCode=ll1&ascsubtag=${encodeURIComponent(safeSubtag)}`;
}
