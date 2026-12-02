/**
 * utils/affiliate_tags.js
 * Dual Amazon Associates India Tracking ID router:
 * - Primary tag: dammaiprasad-21
 * - Secondary verification cohort tag: amazonoffers0ca-21 (Amazon Offers)
 *
 * Ensures selected high-visibility deals consistently use amazonoffers0ca-21 across
 * the storefront, /go/:asin, /a/:asin, /promote, and /db while preventing arbitrary
 * third-party tag injection via strict allowlisting.
 */

export const PRIMARY_AFFILIATE_TAG = (
  process.env.AMAZON_TAG ||
  process.env.AMAZON_AFFILIATE_TAG ||
  'dammaiprasad-21'
).trim();

export const AMAZON_OFFERS_TAG = (
  process.env.AMAZON_OFFERS_TAG ||
  'amazonoffers0ca-21'
).trim();

export const ALLOWED_AFFILIATE_TAGS = new Set([
  PRIMARY_AFFILIATE_TAG,
  AMAZON_OFFERS_TAG,
  'dammaiprasad-21',
  'amazonoffers0ca-21',
]);

// Curated cohort of 12 verified high-visibility live deals routed to amazonoffers0ca-21
// spanning Home & Kitchen, Laptops, Audio, Appliances, and Under-₹499 impulse steals.
export const DEFAULT_AMAZON_OFFERS_ASINS = [
  'B0FBLWG64W', // Havells Magnatron Prime 15L Geyser
  'B0FJYJ8LVY', // HP 15 Smartchoice Ryzen 3 Laptop
  'B0CL7CMTXS', // Lenovo V15 G4 Laptop
  'B0FN4K4MPY', // Cult Walking Pad Treadmill
  'B0BRNCBF1Y', // AMATA Marino 3 Seater Sofa
  'B0FCLPQG26', // Sony WF-C710NSA ANC Earbuds
  'B0GPQKGRYC', // Kamiliant by American Tourister 3 Pc Luggage
  'B0FS17S4WK', // Standard by Havells Vertex Neo 15L Geyser
  'B0CJM2NST8', // ZEBRONICS Juke bar 9550 pro 5.2 Soundbar
  'B0G12SRPB9', // Lifelong Yoga Mat (₹299 Steal)
  'B0F93Z2PRJ', // Lifelong Mixer Grinder 3 Jar
  'B09K7RLCPL', // PHILIPS Essential Air Fryer
];

export function getAmazonOffersAsinSet() {
  const set = new Set(DEFAULT_AMAZON_OFFERS_ASINS);
  const envList = String(process.env.AMAZON_OFFERS_TEST_ASINS || '').trim();
  if (envList) {
    for (const item of envList.split(',')) {
      const clean = item.trim().toUpperCase();
      if (/^[A-Z0-9]{10}$/.test(clean)) {
        set.add(clean);
      }
    }
  }
  return set;
}

export function normalizeAllowedTag(candidate) {
  const clean = String(candidate || '').trim();
  if (clean && ALLOWED_AFFILIATE_TAGS.has(clean)) {
    return clean;
  }
  return null;
}

export function getAffiliateTagForAsin(asin, overrideTag = null) {
  const normalizedOverride = normalizeAllowedTag(overrideTag);
  if (normalizedOverride) return normalizedOverride;

  const cleanAsin = String(asin || '').trim().toUpperCase();
  if (cleanAsin && getAmazonOffersAsinSet().has(cleanAsin)) {
    return AMAZON_OFFERS_TAG;
  }
  return PRIMARY_AFFILIATE_TAG;
}

export function buildAmazonAffiliateUrl(asin, subtag = 'bb-go', overrideTag = null) {
  const cleanAsin = String(asin || '').trim().toUpperCase();
  const tag = getAffiliateTagForAsin(cleanAsin, overrideTag);
  const safeSubtag = String(subtag || 'bb-go').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 50) || 'bb-go';
  if (!/^[A-Z0-9]{10}$/.test(cleanAsin)) {
    return `https://www.amazon.in/gp/goldbox?tag=${encodeURIComponent(tag)}&linkCode=ll2&ascsubtag=${encodeURIComponent(safeSubtag)}`;
  }
  return `https://www.amazon.in/dp/${cleanAsin}?tag=${encodeURIComponent(tag)}&linkCode=ll1&ascsubtag=${encodeURIComponent(safeSubtag)}`;
}
