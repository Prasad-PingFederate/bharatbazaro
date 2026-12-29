/**
 * utils/multi_affiliate.js
 * BharatBazaro Multi-Merchant Affiliate & Cuelinks-Class Monetization Engine
 *
 * Strategy:
 * - Amazon India: ALWAYS 100% Direct via Amazon Associates (dammaiprasad-21 / amazonoffers0ca-21)
 *   so we never lose a 5%–25% aggregator cut on Amazon sales.
 * - Flipkart: Direct FLIPKART_AFFILIATE_ID first; automatic Cuelinks / EarnKaro / Admitad fallback.
 * - Myntra, Ajio, Nykaa, Croma, Tata CLiQ, Reliance Digital, Meesho, boAt, Mamaearth, MakeMyTrip, etc.:
 *   Automatic Cuelinks (linksredirect.com) -> EarnKaro -> Admitad -> Custom template waterfall.
 * - Multi-SubID tracking (up to 5 SubIDs, matching Cuelinks attribution).
 * - Strict allowlist URL validation to prevent open redirects or XSS schemes.
 */

import {
  buildAmazonAffiliateUrl,
  getAffiliateTagForAsin,
  PRIMARY_AFFILIATE_TAG,
} from './affiliate_tags.js';

export const SUPPORTED_MERCHANTS = [
  {
    id: 'amazon',
    name: 'Amazon India',
    shortName: 'Amazon',
    icon: '🛒',
    domains: ['amazon.in', 'amzn.to', 'amzn.in'],
    commissionRange: '1%–9% (100% Direct)',
    categories: ['all', 'electronics', 'home', 'fashion', 'beauty', 'grocery'],
    directSupported: true,
    searchUrl: (q) => `https://www.amazon.in/s?k=${encodeURIComponent(q)}`,
    storeHomeUrl: 'https://www.amazon.in/gp/goldbox',
  },
  {
    id: 'flipkart',
    name: 'Flipkart',
    shortName: 'Flipkart',
    icon: '⚡',
    domains: ['flipkart.com', 'fkrt.it', 'dl.flipkart.com'],
    commissionRange: '1%–12%',
    categories: ['all', 'electronics', 'home', 'fashion', 'beauty', 'grocery'],
    directSupported: true,
    searchUrl: (q) => `https://www.flipkart.com/search?q=${encodeURIComponent(q)}`,
    storeHomeUrl: 'https://www.flipkart.com/offers-store',
  },
  {
    id: 'myntra',
    name: 'Myntra',
    shortName: 'Myntra',
    icon: '👗',
    domains: ['myntra.com', 'myntr.it'],
    commissionRange: '6%–10%',
    categories: ['fashion', 'beauty'],
    directSupported: false,
    searchUrl: (q) => `https://www.myntra.com/${encodeURIComponent(String(q || '').trim().replace(/\s+/g, '-'))}`,
    storeHomeUrl: 'https://www.myntra.com/shop/offers',
  },
  {
    id: 'ajio',
    name: 'AJIO',
    shortName: 'AJIO',
    icon: '👟',
    domains: ['ajio.com', 'ajiio.in'],
    commissionRange: '6%–9%',
    categories: ['fashion'],
    directSupported: false,
    searchUrl: (q) => `https://www.ajio.com/search/?text=${encodeURIComponent(q)}`,
    storeHomeUrl: 'https://www.ajio.com/shop/sale',
  },
  {
    id: 'nykaa',
    name: 'Nykaa',
    shortName: 'Nykaa',
    icon: '💄',
    domains: ['nykaa.com', 'nykaafashion.com', 'nykaaman.com'],
    commissionRange: '5%–10%',
    categories: ['beauty', 'fashion'],
    directSupported: false,
    searchUrl: (q) => `https://www.nykaa.com/search/result/?q=${encodeURIComponent(q)}`,
    storeHomeUrl: 'https://www.nykaa.com/offers.html',
  },
  {
    id: 'croma',
    name: 'Croma',
    shortName: 'Croma',
    icon: '💻',
    domains: ['croma.com'],
    commissionRange: '2%–5%',
    categories: ['electronics', 'home'],
    directSupported: false,
    searchUrl: (q) => `https://www.croma.com/searchB?q=${encodeURIComponent(q)}%3Arelevance`,
    storeHomeUrl: 'https://www.croma.com/lp-deals',
  },
  {
    id: 'tatacliq',
    name: 'Tata CLiQ',
    shortName: 'Tata CLiQ',
    icon: '🏷️',
    domains: ['tatacliq.com'],
    commissionRange: '4%–8%',
    categories: ['electronics', 'fashion', 'home', 'beauty'],
    directSupported: false,
    searchUrl: (q) => `https://www.tatacliq.com/search/?searchCategory=all&text=${encodeURIComponent(q)}`,
    storeHomeUrl: 'https://www.tatacliq.com/offers',
  },
  {
    id: 'reliancedigital',
    name: 'Reliance Digital',
    shortName: 'Reliance',
    icon: '📺',
    domains: ['reliancedigital.in'],
    commissionRange: '2%–5%',
    categories: ['electronics', 'home'],
    directSupported: false,
    searchUrl: (q) => `https://www.reliancedigital.in/search?q=${encodeURIComponent(q)}:relevance`,
    storeHomeUrl: 'https://www.reliancedigital.in/',
  },
  {
    id: 'meesho',
    name: 'Meesho',
    shortName: 'Meesho',
    icon: '🛍️',
    domains: ['meesho.com'],
    commissionRange: '3%–7%',
    categories: ['fashion', 'home', 'beauty'],
    directSupported: false,
    searchUrl: (q) => `https://www.meesho.com/search?q=${encodeURIComponent(q)}`,
    storeHomeUrl: 'https://www.meesho.com/',
  },
  {
    id: 'boat',
    name: 'boAt Direct',
    shortName: 'boAt',
    icon: '🎧',
    domains: ['boat-lifestyle.com'],
    commissionRange: '6%–10%',
    categories: ['electronics'],
    directSupported: false,
    searchUrl: (q) => `https://www.boat-lifestyle.com/search?q=${encodeURIComponent(q)}`,
    storeHomeUrl: 'https://www.boat-lifestyle.com/collections/daily-deals',
  },
  {
    id: 'mamaearth',
    name: 'Mamaearth',
    shortName: 'Mamaearth',
    icon: '🌿',
    domains: ['mamaearth.in'],
    commissionRange: '10%–18%',
    categories: ['beauty'],
    directSupported: false,
    searchUrl: (q) => `https://mamaearth.in/search?q=${encodeURIComponent(q)}`,
    storeHomeUrl: 'https://mamaearth.in/offers',
  },
  {
    id: 'makemytrip',
    name: 'MakeMyTrip',
    shortName: 'MakeMyTrip',
    icon: '✈️',
    domains: ['makemytrip.com'],
    commissionRange: '₹150–₹800/booking',
    categories: ['travel'],
    directSupported: false,
    searchUrl: () => 'https://www.makemytrip.com/daily-deals/',
    storeHomeUrl: 'https://www.makemytrip.com/daily-deals/',
  },
];

const TRACKING_PARAMS_TO_STRIP = new Set([
  'tag',
  'ascsubtag',
  'linkcode',
  'linkid',
  'ref',
  'ref_',
  'affid',
  'affextparam1',
  'affextparam2',
  'cid',
  'subid',
  'subid2',
  'subid3',
  'subid4',
  'subid5',
  'utm_source',
  'utm_medium',
  'utm_campaign',
  'utm_term',
  'utm_content',
  'fbclid',
  'gclid',
  'igshid',
]);

const PLACEHOLDER_ID_RE = /^(your|placeholder|example|test|demo|none|null|xxx|changeme)/i;

export function cleanPublisherId(val) {
  const s = String(val || '').trim();
  if (!s || PLACEHOLDER_ID_RE.test(s)) return '';
  return s.replace(/[^a-zA-Z0-9_\-:.]/g, '').slice(0, 64);
}

export function sanitizeSubId(val, fallback = '') {
  const cleaned = String(val || '')
    .trim()
    .replace(/[^a-zA-Z0-9_\-]/g, '')
    .slice(0, 48);
  return cleaned || fallback;
}

export function extractAsinFromUrl(rawUrl) {
  const str = String(rawUrl || '').trim();
  if (/^[A-Z0-9]{10}$/i.test(str)) return str.toUpperCase();
  const match = str.match(/(?:\/dp\/|\/gp\/product\/|\/gp\/aw\/d\/|\/product\/|\/asin\/)([A-Z0-9]{10})(?:[/?#]|$)/i);
  return match ? match[1].toUpperCase() : null;
}

export function matchDomain(hostname, domain) {
  const h = String(hostname || '').toLowerCase().replace(/^www\./, '');
  const d = String(domain || '').toLowerCase().replace(/^www\./, '');
  return h === d || h.endsWith(`.${d}`);
}

export function detectMerchantFromUrl(rawUrl) {
  let parsed;
  try {
    parsed = new URL(String(rawUrl || '').trim());
  } catch {
    return null;
  }
  if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
    return null;
  }
  const host = parsed.hostname.toLowerCase();
  for (const merchant of SUPPORTED_MERCHANTS) {
    if (merchant.domains.some((d) => matchDomain(host, d))) {
      return merchant;
    }
  }
  return null;
}

/**
 * Validates that a candidate outbound URL is a safe http/https URL pointing to
 * one of our allowlisted Indian merchant domains (prevents open-redirect abuse).
 */
export function validateOutboundMerchantUrl(rawUrl) {
  const trimmed = String(rawUrl || '').trim();
  if (!trimmed || trimmed.length > 2048) {
    return { valid: false, error: 'Missing or oversized URL' };
  }
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    return { valid: false, error: 'Invalid URL format' };
  }
  if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
    return { valid: false, error: 'Only http/https URLs are allowed' };
  }
  if (parsed.username || parsed.password) {
    return { valid: false, error: 'Credentials in URL are not allowed' };
  }
  const host = parsed.hostname.toLowerCase();
  if (
    host === 'localhost' ||
    host.endsWith('.local') ||
    /^(127\.|10\.|192\.168\.|169\.254\.|0\.)/.test(host)
  ) {
    return { valid: false, error: 'Private or local hosts are not allowed' };
  }
  const merchant = detectMerchantFromUrl(trimmed);
  if (!merchant) {
    return {
      valid: false,
      error: `Unsupported store domain (${host}). Supported stores: ${SUPPORTED_MERCHANTS.map((m) => m.name).join(', ')}.`,
    };
  }
  return { valid: true, url: parsed.toString(), merchant };
}

export function stripCompetitorTrackingParams(rawUrl) {
  const parsed = new URL(rawUrl);
  const toDelete = [];
  for (const key of parsed.searchParams.keys()) {
    if (TRACKING_PARAMS_TO_STRIP.has(key.toLowerCase())) {
      toDelete.push(key);
    }
  }
  for (const key of toDelete) {
    parsed.searchParams.delete(key);
  }
  return parsed.toString();
}

export function resolveAffiliateConfig(overrides = {}, env = process.env) {
  return {
    amazonTag: cleanPublisherId(overrides.amazonTag) || PRIMARY_AFFILIATE_TAG,
    cuelinksPubId: cleanPublisherId(overrides.cuelinksPubId || env.CUELINKS_PUB_ID),
    earnkaroId: cleanPublisherId(overrides.earnkaroId || env.EARNKARO_ID),
    flipkartAffId: cleanPublisherId(
      overrides.flipkartAffId || env.FLIPKART_AFFILIATE_ID || env.FLIPKART_AFFID
    ),
    admitadId: cleanPublisherId(overrides.admitadId || env.ADMITAD_ID),
    redirectTemplate: String(overrides.redirectTemplate || env.AFFILIATE_REDIRECT_TEMPLATE || '').trim(),
  };
}

export function getPublicNetworkStatus(config) {
  const cfg = resolveAffiliateConfig(config || {});
  return {
    amazon_direct: { active: true, label: `Amazon Direct (${cfg.amazonTag})`, keepPct: '100%' },
    cuelinks: { active: Boolean(cfg.cuelinksPubId), label: cfg.cuelinksPubId ? 'Cuelinks Active (1,000+ Stores)' : 'Cuelinks Not Set', keepPct: '75%–95%' },
    flipkart_direct: { active: Boolean(cfg.flipkartAffId), label: cfg.flipkartAffId ? 'Flipkart Direct Active' : 'Flipkart via Cuelinks/EarnKaro', keepPct: '100%' },
    earnkaro: { active: Boolean(cfg.earnkaroId), label: cfg.earnkaroId ? 'EarnKaro Active' : 'EarnKaro Not Set', keepPct: '80%–95%' },
    admitad: { active: Boolean(cfg.admitadId), label: cfg.admitadId ? 'Admitad Active' : 'Admitad Not Set', keepPct: '85%–100%' },
    any_multi_store_active: Boolean(
      cfg.cuelinksPubId || cfg.earnkaroId || cfg.flipkartAffId || cfg.admitadId || cfg.redirectTemplate
    ),
  };
}

/**
 * Core Universal Link Monetizer (Amazon Direct + Flipkart Direct + Cuelinks / EarnKaro / Admitad Waterfall)
 */
export function monetizeMerchantUrl(rawUrl, options = {}) {
  const check = validateOutboundMerchantUrl(rawUrl);
  if (!check.valid) {
    return {
      ok: false,
      monetized: false,
      error: check.error,
      merchant: null,
      network: 'invalid',
      monetizedUrl: '',
      cleanUrl: '',
    };
  }

  const merchant = check.merchant;
  const cleanUrl = stripCompetitorTrackingParams(check.url);
  const cfg = resolveAffiliateConfig(options.config || {}, options.env || process.env);

  const channel = sanitizeSubId(options.channel || 'web', 'web').toLowerCase();
  const subid1 = sanitizeSubId(options.subid || `bb-${channel}-${merchant.id}`, `bb-${merchant.id}`);
  const subid2 = sanitizeSubId(options.subid2 || '');
  const subid3 = sanitizeSubId(options.subid3 || '');
  const subid4 = sanitizeSubId(options.subid4 || '');
  const subid5 = sanitizeSubId(options.subid5 || '');
  const subids = { subid: subid1, subid2, subid3, subid4, subid5 };

  // 1. Amazon India -> ALWAYS 100% Direct Associates (never pay aggregator revenue share on Amazon)
  if (merchant.id === 'amazon') {
    const asin = extractAsinFromUrl(cleanUrl);
    if (asin) {
      const activeTag = getAffiliateTagForAsin(asin, options.amazonTagOverride || null);
      const monetizedUrl = buildAmazonAffiliateUrl(asin, subid1, activeTag);
      return {
        ok: true,
        monetized: true,
        merchant,
        asin,
        network: 'amazon_direct',
        networkLabel: `Amazon Direct (${activeTag})`,
        commissionRetention: '100%',
        cleanUrl,
        monetizedUrl,
        subids,
      };
    }
    const parsed = new URL(cleanUrl);
    // Do not blindly append ?tag= to Amazon shortlinks (does not override embedded tag)
    if (/(^|\.)(amzn\.(to|in|eu)|a\.co)$/i.test(parsed.hostname)) {
      return {
        ok: true,
        monetized: false,
        merchant,
        asin: null,
        network: 'amazon_shortlink_unresolved',
        networkLabel: 'Unresolved Amazon shortlink (expand before tagging)',
        commissionRetention: '0% (resolve shortlink)',
        cleanUrl,
        monetizedUrl: cleanUrl,
        subids,
      };
    }
    parsed.searchParams.set('tag', cfg.amazonTag);
    parsed.searchParams.set('linkCode', 'll2');
    parsed.searchParams.set('ascsubtag', subid1);
    return {
      ok: true,
      monetized: true,
      merchant,
      asin: null,
      network: 'amazon_direct',
      networkLabel: `Amazon Direct (${cfg.amazonTag})`,
      commissionRetention: '100%',
      cleanUrl,
      monetizedUrl: parsed.toString(),
      subids,
    };
  }

  // 2. Flipkart Direct (if FLIPKART_AFFILIATE_ID is set)
  if (merchant.id === 'flipkart' && cfg.flipkartAffId) {
    const parsed = new URL(cleanUrl);
    parsed.searchParams.set('affid', cfg.flipkartAffId);
    parsed.searchParams.set('affExtParam1', subid1.slice(0, 32));
    if (subid2) parsed.searchParams.set('affExtParam2', subid2.slice(0, 32));
    return {
      ok: true,
      monetized: true,
      merchant,
      asin: null,
      network: 'flipkart_direct',
      networkLabel: 'Flipkart Direct',
      commissionRetention: '100%',
      cleanUrl,
      monetizedUrl: parsed.toString(),
      subids,
    };
  }

  // 3. Cuelinks Universal Redirect (supports 1,000+ Indian merchants + up to 5 SubIDs)
  if (cfg.cuelinksPubId) {
    const cueParams = new URLSearchParams();
    cueParams.set('cid', cfg.cuelinksPubId);
    cueParams.set('source', 'linkkit');
    cueParams.set('subid', subid1);
    if (subid2) cueParams.set('subid2', subid2);
    if (subid3) cueParams.set('subid3', subid3);
    if (subid4) cueParams.set('subid4', subid4);
    if (subid5) cueParams.set('subid5', subid5);
    cueParams.set('url', cleanUrl);
    return {
      ok: true,
      monetized: true,
      merchant,
      asin: null,
      network: 'cuelinks',
      networkLabel: 'Cuelinks Auto-Affiliate',
      commissionRetention: '75%–95%',
      cleanUrl,
      monetizedUrl: `https://linksredirect.com/?${cueParams.toString()}`,
      subids,
    };
  }

  // 4. EarnKaro Fallback
  if (cfg.earnkaroId) {
    const ekParams = new URLSearchParams();
    ekParams.set('url', cleanUrl);
    ekParams.set('subid', subid1);
    ekParams.set('pid', cfg.earnkaroId);
    return {
      ok: true,
      monetized: true,
      merchant,
      asin: null,
      network: 'earnkaro',
      networkLabel: 'EarnKaro',
      commissionRetention: '80%–95%',
      cleanUrl,
      monetizedUrl: `https://topdeal.app.link/?${ekParams.toString()}`,
      subids,
    };
  }

  // 5. Admitad Fallback
  if (cfg.admitadId) {
    const admParams = new URLSearchParams();
    admParams.set('ulp', cleanUrl);
    admParams.set('subid', subid1);
    if (subid2) admParams.set('subid1', subid2);
    return {
      ok: true,
      monetized: true,
      merchant,
      asin: null,
      network: 'admitad',
      networkLabel: 'Admitad',
      commissionRetention: '85%–100%',
      cleanUrl,
      monetizedUrl: `https://ad.admitad.com/g/${encodeURIComponent(cfg.admitadId)}/?${admParams.toString()}`,
      subids,
    };
  }

  // 6. Custom Redirect Template Fallback
  if (cfg.redirectTemplate && cfg.redirectTemplate.includes('{url}')) {
    const monetizedUrl = cfg.redirectTemplate
      .replaceAll('{url}', encodeURIComponent(cleanUrl))
      .replaceAll('{subid}', encodeURIComponent(subid1));
    return {
      ok: true,
      monetized: true,
      merchant,
      asin: null,
      network: 'custom_template',
      networkLabel: 'Custom Affiliate Network',
      commissionRetention: 'Custom',
      cleanUrl,
      monetizedUrl,
      subids,
    };
  }

  // 6b. Keyless Cuelinks fallback (cid=343988) strictly for verified approved stores
  // (keeps unapproved Rs.0 stores unwrapped and preserves Amazon 100% direct above).
  const KEYLESS_CUELINKS_CID = '343988';
  const VERIFIED_KEYLESS_CUELINKS_DOMAINS = [
    'tatacliq.com',
    'plumgoodness.com',
    'oppo.com',
    'realme.com',
    'ajiogram.ajio.com',
    'bigrock.in',
    'boat-lifestyle.com',
    'pepperfry.com',
    'firstcry.com',
    'nykaa.com',
  ];
  const parsedClean = new URL(cleanUrl);
  const cleanHost = parsedClean.hostname.toLowerCase().replace(/^www\./, '');
  const isVerifiedKeyless = VERIFIED_KEYLESS_CUELINKS_DOMAINS.some(
    (d) => cleanHost === d || cleanHost.endsWith(`.${d}`)
  );
  const isBlockedDeeplink =
    cleanHost === 'ajiogram.ajio.com' &&
    parsedClean.pathname &&
    parsedClean.pathname !== '/';
  if (isVerifiedKeyless && !isBlockedDeeplink) {
    const cueParams = new URLSearchParams();
    cueParams.set('cid', KEYLESS_CUELINKS_CID);
    cueParams.set('source', 'linkkit');
    cueParams.set('subid', subid1);
    if (subid2) cueParams.set('subid2', subid2);
    if (subid3) cueParams.set('subid3', subid3);
    if (subid4) cueParams.set('subid4', subid4);
    if (subid5) cueParams.set('subid5', subid5);
    cueParams.set('url', cleanUrl);
    return {
      ok: true,
      monetized: true,
      merchant,
      asin: null,
      network: 'cuelinks',
      networkLabel: 'Cuelinks Auto-Affiliate (keyless cid=343988)',
      commissionRetention: '75%–95%',
      cleanUrl,
      monetizedUrl: `https://linksredirect.com/?${cueParams.toString()}`,
      subids,
    };
  }

  // 7. Clean non-monetized fallback (transparently flagged so admin knows to add CUELINKS_PUB_ID)
  return {
    ok: true,
    monetized: false,
    merchant,
    asin: null,
    network: 'unconfigured',
    networkLabel: 'Add CUELINKS_PUB_ID or EARNKARO_ID to earn on this store',
    commissionRetention: '0% (configure Cuelinks ID)',
    cleanUrl,
    monetizedUrl: cleanUrl,
    subids,
  };
}

/**
 * Builds BharatBazaro's short trackable `/out` or `/go/:asin` URL so every click
 * is logged in our own telemetry DB before redirecting to Amazon or Cuelinks/Flipkart/Myntra.
 */
export function buildTrackedShortUrl(rawUrl, options = {}) {
  // bharatbazaro.com is static (GitHub Pages): /go and /out 404 there, so return the direct
  // monetized URL (Amazon tag / Cuelinks cid) unless server routes are explicitly allowed.
  if (!options.allowServerRoutes) {
    const direct = monetizeMerchantUrl(rawUrl, { channel: options.channel || 'web', subid: options.subid || '' });
    if (direct && direct.ok && direct.monetizedUrl) return direct.monetizedUrl;
  }
  const baseUrl = String(options.baseUrl || 'https://bharatbazaro.com').replace(/\/+$/, '');
  const merchant = detectMerchantFromUrl(rawUrl);
  const channel = sanitizeSubId(options.channel || 'web', 'web').toLowerCase();
  const subid = sanitizeSubId(options.subid || `bb-${channel}`, `bb-${channel}`);

  if (merchant && merchant.id === 'amazon') {
    const asin = extractAsinFromUrl(rawUrl);
    if (asin) {
      const qs = new URLSearchParams();
      qs.set('channel', channel);
      qs.set('subtag', subid);
      return `${baseUrl}/go/${asin}?${qs.toString()}`;
    }
  }

  const qs = new URLSearchParams();
  qs.set('u', stripCompetitorTrackingParams(rawUrl));
  qs.set('ch', channel);
  qs.set('subid', subid);
  if (options.subid2) qs.set('subid2', sanitizeSubId(options.subid2));
  if (options.subid3) qs.set('subid3', sanitizeSubId(options.subid3));
  return `${baseUrl}/out?${qs.toString()}`;
}

/**
 * Category-aware Cross-Store Comparison Links (CueWidgets-inspired)
 * Helps shoppers compare prices on Flipkart / Myntra / Ajio / Nykaa / Croma / Tata CLiQ
 * so outbound comparison traffic stays monetized.
 */
export function buildCrossStoreCompareLinks(query, category = 'all', options = {}) {
  const cleanQuery = String(query || '')
    .replace(/[|•\[\]()]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .split(' ')
    .slice(0, 6)
    .join(' ');
  if (!cleanQuery) return [];

  const cat = String(category || 'all').toLowerCase();
  let preferredIds;
  if (cat.includes('fashion') || cat.includes('shoe') || cat.includes('watch') || cat.includes('apparel')) {
    preferredIds = ['myntra', 'ajio', 'flipkart', 'tatacliq'];
  } else if (cat.includes('beauty') || cat.includes('groom') || cat.includes('skin') || cat.includes('personal')) {
    preferredIds = ['nykaa', 'myntra', 'mamaearth', 'flipkart'];
  } else if (cat.includes('electronic') || cat.includes('tech') || cat.includes('laptop') || cat.includes('audio') || cat.includes('tv')) {
    preferredIds = ['flipkart', 'croma', 'reliancedigital', 'tatacliq'];
  } else {
    preferredIds = ['flipkart', 'myntra', 'tatacliq', 'croma'];
  }

  const limit = Number(options.limit) || 3;
  const results = [];
  for (const id of preferredIds.slice(0, limit)) {
    const m = SUPPORTED_MERCHANTS.find((item) => item.id === id);
    if (!m) continue;
    const rawTarget = m.searchUrl(cleanQuery);
    results.push({
      id: m.id,
      name: m.name,
      shortName: m.shortName,
      icon: m.icon,
      commissionRange: m.commissionRange,
      rawUrl: rawTarget,
      trackUrl: (monetizeMerchantUrl(rawTarget, { channel: options.channel || 'compare_widget', subid: options.subid || `cmp-${m.id}` }) || {}).monetizedUrl || rawTarget,
    });
  }
  return results;
}

export function formatBroadcastSnippets({ merchant, title, price, mrp, shortTrackUrl, monetizedUrl }) {
  const storeName = merchant?.name || 'Partner Store';
  const headline = String(title || `${storeName} Verified Deal`).trim();
  const numPrice = Number(price) || 0;
  const numMrp = Number(mrp) || 0;
  const discPct = numPrice > 0 && numMrp > numPrice ? Math.round(((numMrp - numPrice) / numMrp) * 100) : 0;

  const priceLine =
    numPrice > 0
      ? numMrp > numPrice
        ? `💰 Deal Price: ₹${numPrice.toLocaleString('en-IN')} (MRP ₹${numMrp.toLocaleString('en-IN')} · ${discPct}% OFF)`
        : `💰 Deal Price: ₹${numPrice.toLocaleString('en-IN')}`
      : `👉 Check today's price on ${storeName}`;

  const linkToShare = shortTrackUrl || monetizedUrl;

  const whatsapp = [
    numPrice > 0 ? `🔥 *${storeName} Deal*` : `🛍️ *On ${storeName}*`,
    `*${headline}*`,
    priceLine,
    `👉 Grab Offer: ${linkToShare}`,
    `#ad · BharatBazaro.com`,
  ].join('\n');

  const telegram = [
    numPrice > 0 && numMrp > numPrice ? `⚡ ${storeName.toUpperCase()} PRICE DROP` : `🛍️ ON ${storeName.toUpperCase()}`,
    ``,
    `${headline}`,
    priceLine,
    ``,
    `🛒 Direct Link: ${linkToShare}`,
    `📊 More deals: https://bharatbazaro.com`,
    `#ad`,
  ].join('\n');

  return { whatsapp, telegram };
}
