/**
 * utils/amazon_live_search.js
 * World-class relevance search + live Amazon India product fetcher & affiliate link generator.
 *
 * Capabilities:
 * 1. Strict weighted relevance search over data/live_deals.json (eliminates random/unrelated deals)
 * 2. Real-time live Amazon.in search scraper (skips Sponsored ads, extracts real ASIN/title/price/MRP/image/rating)
 * 3. Resilient DuckDuckGo site:amazon.in/dp fallback if Amazon blocks cloud datacenter IPs
 * 4. Shortlink (amzn.in/amzn.to) & ASIN resolver + self-hosted 90-day price history inspector
 * 5. Guaranteed dammaiprasad-21 affiliate link generation on every returned item
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ThinkingLevel } from '@google/genai';
import { buildAmazonAffiliateUrl, PRIMARY_AFFILIATE_TAG } from './affiliate_tags.js';
import { BAZARAI_MODEL, getGeminiClient, isGeminiConfigured } from './gemini_client.js';
import { priceIsFresh } from './price_freshness.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const LIVE_DEALS_PATH = path.join(ROOT_DIR, 'data', 'live_deals.json');
const PRICE_HISTORY_PATH = path.join(ROOT_DIR, 'data', 'confirmed_price_history.json');

const LIVE_SEARCH_CACHE = new Map();
const LIVE_CACHE_TTL_MS = 5 * 60 * 1000;

const STOP_WORDS = new Set([
  'a', 'an', 'the', 'is', 'are', 'was', 'were', 'be', 'to', 'of', 'in', 'on', 'at', 'by', 'for', 'with',
  'from', 'and', 'or', 'but', 'if', 'as', 'it', 'its', 'this', 'that', 'these', 'those', 'my', 'your',
  'me', 'i', 'we', 'you', 'please', 'pls', 'plz', 'can', 'could', 'would', 'should', 'want', 'need',
  'looking', 'search', 'find', 'show', 'give', 'get', 'suggest', 'recommend', 'buy', 'purchase', 'order',
  'best', 'top', 'good', 'great', 'nice', 'cheap', 'cheapest', 'sasta', 'budget', 'affordable', 'latest',
  'new', 'real', 'genuine', 'verified', 'deal', 'deals', 'offer', 'offers', 'loot', 'loots', 'discount',
  'discounts', 'price', 'prices', 'drop', 'drops', 'sale', 'sales', 'amazon', 'india', 'indian', 'link',
  'links', 'affiliate', 'product', 'products', 'item', 'items', 'under', 'below', 'less', 'than', 'within',
  'above', 'over', 'more', 'between', 'upto', 'up', 'rs', 'inr', 'rupees', 'bucks', 'only', 'now', 'today',
  'ke', 'liye', 'ka', 'ki', 'ko', 'hai', 'chahiye', 'dikhao', 'batao', 'wala', 'wali', 'mein', 'se',
]);

const SYNONYM_GROUPS = [
  ['earbuds', 'earbud', 'earphones', 'earphone', 'tws', 'buds', 'airdopes', 'airpods'],
  ['headphones', 'headphone', 'headset', 'neckband'],
  ['speaker', 'speakers', 'soundbar'],
  ['watch', 'watches', 'smartwatch', 'smartwatches'],
  ['phone', 'phones', 'mobile', 'mobiles', 'smartphone', 'smartphones'],
  ['laptop', 'laptops', 'notebook', 'chromebook', 'ultrabook'],
  ['mouse', 'mice'],
  ['keyboard', 'keyboards'],
  ['monitor', 'monitors'],
  ['geyser', 'geysers', 'water heater'],
  ['blanket', 'blankets', 'underblanket', 'electric blanket'],
  ['mixer', 'mixie', 'grinder', 'blender', 'juicer', 'nutri-blend'],
  ['cooker', 'pressure cooker', 'cookware', 'kadhai', 'tawa', 'pan', 'nonstick', 'non-stick'],
  ['bottle', 'bottles', 'flask', 'flasks', 'thermosteel', 'sipper', 'shaker'],
  ['purifier', 'ro', 'water purifier'],
  ['fan', 'fans', 'bldc', 'ceiling fan'],
  ['iron', 'steam iron', 'dry iron'],
  ['fryer', 'air fryer', 'airfryer'],
  ['trimmer', 'trimmers', 'shaver', 'grooming', 'epilator'],
  ['shoe', 'shoes', 'sneaker', 'sneakers', 'footwear', 'loafers'],
  ['slipper', 'slippers', 'sandal', 'sandals'],
  ['bag', 'bags', 'backpack', 'backpacks', 'sling', 'handbag', 'luggage', 'trolley'],
  ['shirt', 'shirts', 'tshirt', 't-shirt', 'tshirts', 'kurta', 'kurtas', 'jeans', 'trouser', 'trousers', 'sweatshirt', 'hoodie', 'jacket'],
  ['cream', 'moisturizer', 'lotion', 'serum', 'sunscreen', 'facewash', 'face wash', 'shampoo', 'conditioner'],
  ['perfume', 'perfumes', 'deodorant', 'fragrance'],
  ['tv', 'television', 'smart tv', 'qled', 'oled'],
  ['ac', 'air conditioner', 'cooler'],
  ['powerbank', 'power bank', 'charger', 'adapter', 'cable'],
  ['ssd', 'hdd', 'hard disk', 'pendrive', 'pen drive', 'memory card'],
];

const ASIN_PATH_RE = /(?:\/dp\/|\/gp\/product\/|\/gp\/aw\/d\/|\/asin\/|\/d\/)([A-Z0-9]{10})/i;
const STANDALONE_ASIN_RE = /\b(B0[A-Z0-9]{8})\b/i;
const ALLOWED_AMAZON_HOSTS = ['amazon.in', 'amzn.in', 'amzn.to', 'amzn.eu', 'amazon.com'];

function decodeHtmlEntities(str) {
  return String(str || '')
    .replace(/&amp;/g, '&')
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&apos;|&#x27;/g, "'")
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&nbsp;/g, ' ')
    .replace(/&#(\d+);/g, (_, n) => String.fromCharCode(Number(n)))
    .replace(/\s+/g, ' ')
    .trim();
}

export function isValidAsin(asin) {
  const s = String(asin || '').trim().toUpperCase();
  return /^[A-Z0-9]{10}$/.test(s) && !/^B0{6,}/.test(s);
}

export function readActiveDeals() {
  try {
    if (!fs.existsSync(LIVE_DEALS_PATH)) return [];
    const parsed = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
    if (!Array.isArray(parsed)) return [];
    return parsed.filter(
      (d) => d && !d.expired && !d.is_expired && !d.price_spiked && isValidAsin(d.asin) && Number(d.effective_price || d.list_price) > 0
    );
  } catch {
    return [];
  }
}

export function readPriceHistoryDb() {
  try {
    if (!fs.existsSync(PRICE_HISTORY_PATH)) return {};
    const parsed = JSON.parse(fs.readFileSync(PRICE_HISTORY_PATH, 'utf8'));
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

export function parseBudgetConstraints(text) {
  const lower = String(text || '').toLowerCase().replace(/,/g, '');
  let maxPrice = null;
  let minPrice = null;

  const betweenMatch = lower.match(/(?:between|from)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*(k)?\s*(?:and|to|-)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*(k)?/i);
  if (betweenMatch) {
    minPrice = Math.round(parseFloat(betweenMatch[1]) * (betweenMatch[2] ? 1000 : 1));
    maxPrice = Math.round(parseFloat(betweenMatch[3]) * (betweenMatch[4] ? 1000 : 1));
    return { minPrice, maxPrice };
  }

  const underKMatch = lower.match(/(?:under|below|less\s+than|within|upto|up\s+to|max|around|<=?)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*k\b/i);
  if (underKMatch) {
    maxPrice = Math.round(parseFloat(underKMatch[1]) * 1000);
  }

  const aboveKMatch = lower.match(/(?:above|over|more\s+than|min|>=?)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*k\b/i);
  if (aboveKMatch) {
    minPrice = Math.round(parseFloat(aboveKMatch[1]) * 1000);
  }

  if (!maxPrice) {
    const underMatch = lower.match(/(?:under|below|less\s+than|within|upto|up\s+to|max|<=?)\s*(?:rs\.?|inr|₹)?\s*(\d{2,6})(?!\s*k\b)/i);
    if (underMatch) {
      maxPrice = Number(underMatch[1]);
    }
  }

  if (!minPrice) {
    const aboveMatch = lower.match(/(?:above|over|more\s+than|min|>=?)\s*(?:rs\.?|inr|₹)?\s*(\d{2,6})(?!\s*k\b)/i);
    if (aboveMatch) {
      minPrice = Number(aboveMatch[1]);
    }
  }

  if (!maxPrice && !minPrice) {
    const rsMatch = lower.match(/(?:₹|rs\.?\s*)(\d{2,6})\b|\b(\d{2,6})\s*(?:rs|rupees|inr|bucks)\b/i);
    if (rsMatch) {
      maxPrice = Number(rsMatch[1] || rsMatch[2]);
    }
  }

  return { minPrice, maxPrice };
}

export function extractQueryTokens(rawQuery) {
  const cleaned = String(rawQuery || '')
    .toLowerCase()
    .replace(/(?:between|from)\s*(?:rs\.?|inr|₹)?\s*\d[\d,]*\s*(?:and|to|-)\s*(?:rs\.?|inr|₹)?\s*\d[\d,]*/gi, ' ')
    .replace(/(?:under|below|less\s+than|within|upto|up\s+to|above|over|around|max|min)\s*(?:rs\.?|inr|₹)?\s*\d[\d,]*(?:\.\d+)?k?/gi, ' ')
    .replace(/(?:₹|rs\.?)\s*\d[\d,]*/gi, ' ')
    .replace(/\b\d[\d,]*\s*(?:rs|rupees|inr|bucks)\b/gi, ' ')
    .replace(/[^\w\s-]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();

  const rawTokens = cleaned
    .split(/\s+/)
    .map((t) => t.replace(/^-+|-+$/g, ''))
    .filter((t) => t.length >= 2 && !STOP_WORDS.has(t) && !/^\d+$/.test(t));

  // Deduplicate while preserving order
  const uniqueTokens = [...new Set(rawTokens)];
  return {
    cleanQuery: uniqueTokens.join(' '),
    tokens: uniqueTokens,
  };
}

function expandToken(token) {
  const t = token.toLowerCase();
  const out = new Set([t]);
  if (t.endsWith('s') && t.length > 3) out.add(t.slice(0, -1));
  if (!t.endsWith('s') && t.length > 2) out.add(`${t}s`);

  for (const group of SYNONYM_GROUPS) {
    if (group.includes(t)) {
      for (const g of group) out.add(g);
    }
  }
  return [...out];
}

function hasWordMatch(haystack, candidate) {
  if (!candidate) return false;
  if (candidate.includes(' ') || candidate.includes('-')) {
    return haystack.includes(candidate);
  }
  const escaped = candidate.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`\\b${escaped}`, 'i').test(haystack);
}

export function buildAmazonSearchAffiliateUrl(query, options = {}) {
  const cleanQuery = String(query || '').replace(/[^\w\s-]/g, ' ').replace(/\s+/g, ' ').trim() || 'amazon india deals';
  const maxPrice = Number(options.maxPrice || 0);
  const minPrice = Number(options.minPrice || 0);
  const minDiscountPct = Number(options.minDiscountPct || 25);
  const subtag = String(options.subtag || 'bb-bazarai').replace(/[^a-zA-Z0-9_-]/g, '').slice(0, 40) || 'bb-bazarai';

  const rhParts = ['p_72:1318476031']; // 4★ & Above
  if (minDiscountPct >= 50) {
    rhParts.push('p_n_pct-off-with-tax:2665401031');
  } else if (minDiscountPct >= 25) {
    rhParts.push('p_n_pct-off-with-tax:2665399031');
  }
  if (minPrice > 0 && maxPrice > 0) {
    rhParts.push(`p_36:${Math.round(minPrice * 100)}-${Math.round(maxPrice * 100)}`);
  } else if (maxPrice > 0) {
    rhParts.push(`p_36:-${Math.round(maxPrice * 100)}`);
  } else if (minPrice > 0) {
    rhParts.push(`p_36:${Math.round(minPrice * 100)}-`);
  }

  return (
    `https://www.amazon.in/s?k=${encodeURIComponent(cleanQuery)}` +
    `&rh=${encodeURIComponent(rhParts.join(','))}` +
    `&s=review-rank&tag=${encodeURIComponent(PRIMARY_AFFILIATE_TAG)}&linkCode=ll2&ascsubtag=${encodeURIComponent(subtag)}`
  );
}

function formatNormalizedDeal(d, source = 'verified_radar', subtag = 'bb-bazarai') {
  const asin = String(d.asin || '').trim().toUpperCase();
  // No price, discount or coupon without a price check on Amazon in the last 24 hours
  const fresh = priceIsFresh(d.price_verified_at_epoch);
  const price = fresh ? Math.round(Number(d.effective_price || d.price || d.list_price || 0)) : 0;
  const rawMrp = fresh ? Math.round(Number(d.mrp || d.original_price || 0)) : 0;
  const mrp = rawMrp > price ? rawMrp : 0;
  let disc = mrp > 0 ? Math.round(Number(d.effective_discount_pct || d.discount_pct || 0)) : 0;
  if (disc <= 0 && mrp > price && price > 0) {
    disc = Math.round(((mrp - price) / mrp) * 100);
  }
  const hasStaticDealPage = fs.existsSync(path.join(ROOT_DIR, 'deal', `${asin}.html`));
  const rawImg = String(d.image_url || d.image || '');
  const imageUrl = rawImg && !rawImg.includes('/images/P/') ? rawImg : '';

  return {
    asin,
    title: decodeHtmlEntities(d.title || `Amazon Product (${asin})`),
    brand: decodeHtmlEntities(d.brand || ''),
    category: d.category || 'Amazon India',
    price,
    effective_price: price,
    mrp,
    discount_pct: disc,
    effective_discount_pct: disc,
    rating: Number(d.rating || 0) || null,
    review_count: Number(d.review_count || d.reviews || 0) || null,
    coupon_text: fresh ? d.coupon_text || (d.promo_code ? `Use code ${d.promo_code}` : '') : '',
    price_verified_at_epoch: fresh ? Number(d.price_verified_at_epoch) : 0,
    image_url: imageUrl,
    affiliate_url: buildAmazonAffiliateUrl(asin, subtag, d.affiliate_tag || null),
    deal_page: hasStaticDealPage ? `/deal/${asin}.html` : '',
    price_context: fresh ? d.price_context || '' : '',
    is_loot: fresh && Boolean(d.is_loot),
    buy_confidence: Number(d.buy_confidence || (disc >= 50 ? 90 : disc >= 30 ? 82 : 76)),
    source,
    match_score: Number(d._matchScore || 0),
  };
}

/**
 * Strictly relevant search over BharatBazaro's verified live_deals.json radar.
 * Never pads unrelated products when user specifies a product keyword.
 */
export function searchVerifiedRadar(rawQuery, options = {}) {
  const deals = readActiveDeals();
  const parsedBudget = parseBudgetConstraints(rawQuery);
  const maxPrice = Number(options.maxPrice || parsedBudget.maxPrice || 0) || null;
  const minPrice = Number(options.minPrice || parsedBudget.minPrice || 0) || null;
  const onlyCoupons = Boolean(options.onlyCoupons);
  const limit = Math.max(1, Math.min(12, Number(options.limit || 5)));

  const { cleanQuery, tokens } = extractQueryTokens(rawQuery);

  let pool = deals.filter((d) => {
    const price = Number(d.effective_price || d.list_price || 0);
    if (maxPrice && price > maxPrice) return false;
    if (minPrice && price < minPrice) return false;
    if (onlyCoupons && !(d.coupon_text || d.promo_code || Number(d.coupon_discount || 0) > 0)) return false;
    return true;
  });

  // Generic browse query (no specific product keyword, e.g. "top loot deals under 499")
  if (tokens.length === 0) {
    return pool
      .sort((a, b) => {
        const aScore = Number(a.effective_discount_pct || a.discount_pct || 0) + (a.is_all_time_low ? 25 : 0) + (a.coupon_text ? 15 : 0);
        const bScore = Number(b.effective_discount_pct || b.discount_pct || 0) + (b.is_all_time_low ? 25 : 0) + (b.coupon_text ? 15 : 0);
        return bScore - aScore;
      })
      .slice(0, limit)
      .map((d) => formatNormalizedDeal(d, 'verified_radar', 'bb-bazarai'));
  }

  const scored = [];
  for (const d of pool) {
    const title = String(d.title || '').toLowerCase();
    const brand = String(d.brand || '').toLowerCase();
    const category = String(d.category || '').toLowerCase();
    const asin = String(d.asin || '').toLowerCase();

    let matchedTokens = 0;
    let titleOrBrandMatches = 0;
    let score = 0;

    if (cleanQuery.length >= 3 && title.includes(cleanQuery)) {
      score += 65;
    }

    for (const tok of tokens) {
      const variants = expandToken(tok);
      const exactTitle = hasWordMatch(title, tok);
      const exactBrand = hasWordMatch(brand, tok);
      const exactAsin = asin === tok;
      const synTitle = !exactTitle && variants.some((v) => hasWordMatch(title, v));
      const synBrand = !exactBrand && variants.some((v) => hasWordMatch(brand, v));
      const catHit = variants.some((v) => hasWordMatch(category, v));

      if (exactAsin) {
        matchedTokens += 1;
        titleOrBrandMatches += 1;
        score += 100;
      } else if (exactTitle || exactBrand) {
        matchedTokens += 1;
        titleOrBrandMatches += 1;
        score += exactBrand ? 38 : 34;
      } else if (synTitle || synBrand) {
        matchedTokens += 1;
        titleOrBrandMatches += 1;
        score += 24;
      } else if (catHit) {
        matchedTokens += 0.6;
        score += 8;
      }
    }

    // Strict relevance gate:
    // - 1 token: must match in title or brand
    // - 2 tokens: BOTH tokens must match in title/brand (or >=1.6 combined with category)
    // - 3+ tokens: >= 65% of tokens must match AND at least 2 tokens in title/brand
    const ratio = matchedTokens / tokens.length;
    const isRelevant =
      tokens.length === 1
        ? titleOrBrandMatches >= 1
        : tokens.length === 2
          ? titleOrBrandMatches >= 2 || (titleOrBrandMatches >= 1 && ratio >= 0.8)
          : ratio >= 0.65 && titleOrBrandMatches >= 2;

    if (!isRelevant) continue;

    // Bonus for verified discount quality
    const disc = Number(d.effective_discount_pct || d.discount_pct || 0);
    score += Math.min(25, disc * 0.35);
    if (d.is_all_time_low) score += 10;
    if (d.coupon_text || d.promo_code) score += 8;

    scored.push({ ...d, _matchScore: Math.round(score) });
  }

  return scored
    .sort((a, b) => b._matchScore - a._matchScore)
    .slice(0, limit)
    .map((d) => formatNormalizedDeal(d, 'verified_radar', 'bb-bazarai'));
}

function parseAmazonSearchHtml(html, maxPrice, minPrice, limit) {
  if (!html || /Type the characters you see in this image|Enter the characters you see below/i.test(html)) {
    return [];
  }
  const results = [];
  const seen = new Set();

  // Split by search result containers carrying data-asin
  const blocks = html.split(/data-component-type="s-search-result"/i);
  for (let i = 1; i < blocks.length && results.length < limit; i++) {
    const prevChunk = blocks[i - 1].slice(-260);
    const block = blocks[i].slice(0, 9000);
    const combined = prevChunk + block;

    // Skip sponsored ads
    if (/AdHolder|puis-sponsored-label-text|Sponsored\s*<\/span>/i.test(combined)) {
      continue;
    }

    const asinMatch = combined.match(/data-asin="([A-Z0-9]{10})"/i);
    if (!asinMatch) continue;
    const asin = asinMatch[1].toUpperCase();
    if (!isValidAsin(asin) || seen.has(asin)) continue;

    // Extract title from <h2> or img alt
    let title = '';
    const h2Match = block.match(/<h2[^>]*>([\s\S]*?)<\/h2>/i);
    if (h2Match) {
      title = decodeHtmlEntities(h2Match[1].replace(/<[^>]+>/g, ' '));
    }
    if (!title || title.length < 6) {
      const altMatch = block.match(/class="s-image"[^>]*alt="([^"]{6,240})"/i);
      if (altMatch) title = decodeHtmlEntities(altMatch[1]);
    }
    if (!title || title.length < 6) continue;

    // Extract live selling price
    let price = 0;
    const priceMatch =
      block.match(/class="a-price-whole"[^>]*>([\d,]+)/i) ||
      block.match(/class="a-price"[^>]*>[\s\S]{0,200}?class="a-offscreen"[^>]*>₹\s*([\d,]+)/i);
    if (priceMatch) {
      price = Number(String(priceMatch[1]).replace(/,/g, ''));
    }

    // Extract MRP
    let mrp = 0;
    const mrpMatch = block.match(/data-a-strike="true"[^>]*>[\s\S]{0,160}?class="a-offscreen"[^>]*>₹\s*([\d,]+)/i);
    if (mrpMatch) {
      mrp = Number(String(mrpMatch[1]).replace(/,/g, ''));
    }

    if (price > 0) {
      if (maxPrice && price > maxPrice) continue;
      if (minPrice && price < minPrice) continue;
    }

    // Extract product image
    const imgMatch = block.match(/src="(https:\/\/m\.media-amazon\.com\/images\/I\/[^"]+)"/i);
    const imageUrl = imgMatch ? imgMatch[1] : '';

    // Extract rating & review count
    const ratingMatch = block.match(/([\d.]+)\s+out\s+of\s+5\s+stars/i);
    const rating = ratingMatch ? Number(ratingMatch[1]) : null;

    const disc = mrp > price && price > 0 ? Math.round(((mrp - price) / mrp) * 100) : 0;

    seen.add(asin);
    results.push({
      asin,
      title,
      brand: title.split(/\s+/)[0] || 'Amazon',
      category: 'Amazon India Live',
      price,
      effective_price: price,
      price_verified_at_epoch: price > 0 ? Math.floor(Date.now() / 1000) : 0, // read on Amazon's results page just now
      mrp: mrp > price ? mrp : 0,
      discount_pct: disc,
      effective_discount_pct: disc,
      rating,
      review_count: null,
      coupon_text: /Save\s*₹?\d+[^<]*with\s*coupon/i.test(block)
        ? decodeHtmlEntities((block.match(/(Save\s*₹?\d+[^<]{0,24}with\s*coupon)/i) || ['', 'Coupon Available'])[1])
        : '',
      image_url: imageUrl,
      affiliate_url: buildAmazonAffiliateUrl(asin, 'bb-bazarai-live'),
      deal_page: fs.existsSync(path.join(ROOT_DIR, 'deal', `${asin}.html`)) ? `/deal/${asin}.html` : '',
      price_context: '',
      is_loot: disc >= 50,
      buy_confidence: rating && rating >= 4.2 ? 88 : 80,
      source: 'amazon_live',
      match_score: 90,
    });
  }
  return results;
}

async function searchViaDuckDuckGoAmazon(query, limit = 4) {
  try {
    const q = `site:amazon.in/dp ${query}`;
    const resp = await fetch(`https://html.duckduckgo.com/html/?q=${encodeURIComponent(q)}`, {
      method: 'GET',
      signal: AbortSignal.timeout(5500),
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
        Accept: 'text/html,application/xhtml+xml',
        'Accept-Language': 'en-IN,en;q=0.9',
      },
    });
    if (!resp.ok) return [];
    const html = await resp.text();
    const results = [];
    const seen = new Set();

    const anchorRe = /<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>([\s\S]*?)<\/a>/gi;
    let m;
    while ((m = anchorRe.exec(html)) !== null && results.length < limit) {
      let href = decodeHtmlEntities(m[1]);
      const uddg = href.match(/uddg=([^&]+)/);
      if (uddg) {
        try { href = decodeURIComponent(uddg[1]); } catch {}
      }
      const asinMatch = href.match(ASIN_PATH_RE);
      if (!asinMatch) continue;
      const asin = asinMatch[1].toUpperCase();
      if (!isValidAsin(asin) || seen.has(asin)) continue;

      const rawTitle = decodeHtmlEntities(m[2].replace(/<[^>]+>/g, ' '))
        .replace(/\s*[:|-]\s*Amazon\.in.*$/i, '')
        .replace(/^Amazon\.in:\s*Buy\s*/i, '')
        .trim();
      if (!rawTitle || rawTitle.length < 5) continue;

      seen.add(asin);
      results.push({
        asin,
        title: rawTitle,
        brand: rawTitle.split(/\s+/)[0] || 'Amazon',
        category: 'Amazon India Catalog',
        price: 0,
        effective_price: 0,
        mrp: 0,
        discount_pct: 0,
        effective_discount_pct: 0,
        rating: null,
        review_count: null,
        coupon_text: '',
        image_url: '',
        affiliate_url: buildAmazonAffiliateUrl(asin, 'bb-bazarai-web'),
        deal_page: fs.existsSync(path.join(ROOT_DIR, 'deal', `${asin}.html`)) ? `/deal/${asin}.html` : '',
        price_context: '',
        is_loot: false,
        buy_confidence: 80,
        source: 'amazon_catalog_discovery',
        match_score: 82,
      });
    }
    return results;
  } catch {
    return [];
  }
}

async function searchViaGeminiGoogleSearch(searchTerm, { maxPrice, minPrice, limit = 4 } = {}) {
  if (!isGeminiConfigured()) return [];
  const ai = getGeminiClient();
  if (!ai) return [];

  try {
    const budgetPart =
      minPrice && maxPrice
        ? ` priced between Rs ${minPrice} and Rs ${maxPrice}`
        : maxPrice
          ? ` priced under Rs ${maxPrice}`
          : minPrice
            ? ` priced above Rs ${minPrice}`
            : '';
    const response = await ai.models.generateContent({
      model: BAZARAI_MODEL,
      contents: `Find top real Amazon India (amazon.in/dp/...) product pages for "${searchTerm}"${budgetPart}. List the exact product names and approximate INR prices found in search results.`,
      config: {
        thinkingConfig: { thinkingLevel: ThinkingLevel.LOW },
        tools: [{ googleSearch: {} }],
      },
    });

    const chunks = response?.candidates?.[0]?.groundingMetadata?.groundingChunks || [];
    const results = [];
    const seen = new Set();

    for (const chunk of chunks) {
      if (results.length >= limit) break;
      const uri = String(chunk?.web?.uri || '');
      const rawTitle = decodeHtmlEntities(chunk?.web?.title || '')
        .replace(/\s*[:|-]\s*Amazon\.in.*$/i, '')
        .replace(/^Amazon\.in:\s*Buy\s*/i, '')
        .trim();

      const m = uri.match(ASIN_PATH_RE);
      if (!m) continue;
      const asin = m[1].toUpperCase();
      if (!isValidAsin(asin) || seen.has(asin)) continue;
      if (!rawTitle || rawTitle.length < 5) continue;

      seen.add(asin);
      results.push({
        asin,
        title: rawTitle,
        brand: rawTitle.split(/\s+/)[0] || 'Amazon',
        category: 'Amazon India Live',
        price: 0,
        effective_price: 0,
        mrp: 0,
        discount_pct: 0,
        effective_discount_pct: 0,
        rating: null,
        review_count: null,
        coupon_text: '',
        image_url: '',
        affiliate_url: buildAmazonAffiliateUrl(asin, 'bb-bazarai-live'),
        deal_page: fs.existsSync(path.join(ROOT_DIR, 'deal', `${asin}.html`)) ? `/deal/${asin}.html` : '',
        price_context: '',
        is_loot: false,
        buy_confidence: 84,
        source: 'amazon_live',
        match_score: 88,
      });
    }
    return results;
  } catch {
    return [];
  }
}

function searchTrackedLedger(rawQuery, { maxPrice, minPrice, limit = 4 } = {}) {
  const histDb = readPriceHistoryDb();
  const series = histDb && typeof histDb.series === 'object' ? histDb.series : {};
  const { cleanQuery, tokens } = extractQueryTokens(rawQuery);
  if (tokens.length === 0) return [];

  const activeSet = new Set(readActiveDeals().map((d) => String(d.asin || '').toUpperCase()));
  const scored = [];

  for (const [asinKey, entry] of Object.entries(series)) {
    const asin = String(asinKey || '').toUpperCase();
    if (!isValidAsin(asin) || activeSet.has(asin) || !entry || !entry.t) continue;
    const price = Math.round(Number(entry.last || entry.min || 0));
    if (price <= 0) continue;
    if (maxPrice && price > maxPrice) continue;
    if (minPrice && price < minPrice) continue;

    const title = String(entry.t || '').toLowerCase();
    const cat = String(entry.c || '').toLowerCase();
    let matched = 0;
    let titleHits = 0;
    let score = cleanQuery.length >= 3 && title.includes(cleanQuery) ? 50 : 0;

    for (const tok of tokens) {
      const variants = expandToken(tok);
      if (variants.some((v) => hasWordMatch(title, v))) {
        matched += 1;
        titleHits += 1;
        score += 30;
      } else if (variants.some((v) => hasWordMatch(cat, v))) {
        matched += 0.5;
        score += 6;
      }
    }

    const ratio = matched / tokens.length;
    const relevant =
      tokens.length === 1
        ? titleHits >= 1
        : tokens.length === 2
          ? titleHits >= 2
          : ratio >= 0.65 && titleHits >= 2;
    if (!relevant) continue;

    const mrp = Math.round(Number(entry.mrp || 0));
    scored.push({
      asin,
      title: entry.t,
      brand: String(entry.t).split(/\s+/)[0] || 'Amazon',
      category: entry.c || 'Amazon India',
      effective_price: price,
      mrp,
      price_verified_at_epoch: Number(entry.ts || 0),
      _matchScore: score,
    });
  }

  return scored
    .sort((a, b) => b._matchScore - a._matchScore)
    .slice(0, limit)
    .map((d) => formatNormalizedDeal(d, 'amazon_catalog_discovery', 'bb-bazarai-ledger'));
}

/**
 * Fetches REAL, relevant Amazon India items for ANY user keyword and tags every ASIN with dammaiprasad-21.
 * Multi-tier resilient waterfall:
 * 1. Direct Amazon.in live search HTML (non-sponsored)
 * 2. Gemini 4 Hydrogen Google Search Grounding (real google-indexed amazon.in/dp/{ASIN} URLs)
 * 3. DuckDuckGo site:amazon.in/dp discovery
 * 4. Self-hosted tracked ledger of confirmed prices (strict relevance)
 */
export async function searchAmazonIndiaLive(rawQuery, options = {}) {
  const parsedBudget = parseBudgetConstraints(rawQuery);
  const maxPrice = Number(options.maxPrice || parsedBudget.maxPrice || 0) || null;
  const minPrice = Number(options.minPrice || parsedBudget.minPrice || 0) || null;
  const limit = Math.max(1, Math.min(6, Number(options.limit || 4)));

  const { cleanQuery } = extractQueryTokens(rawQuery);
  const searchTerm = cleanQuery || String(rawQuery || '').trim();
  if (!searchTerm || searchTerm.length < 2) return [];

  const cacheKey = `${searchTerm.toLowerCase()}|${minPrice || 0}|${maxPrice || 0}|${limit}`;
  const cached = LIVE_SEARCH_CACHE.get(cacheKey);
  if (cached && Date.now() - cached.ts < LIVE_CACHE_TTL_MS) {
    return cached.items;
  }

  // Tier 1: Direct Amazon.in live search HTML
  let items = [];
  try {
    const url = new URL('https://www.amazon.in/s');
    url.searchParams.set('k', searchTerm);
    const rhParts = [];
    if (minPrice && maxPrice) rhParts.push(`p_36:${minPrice * 100}-${maxPrice * 100}`);
    else if (maxPrice) rhParts.push(`p_36:-${maxPrice * 100}`);
    else if (minPrice) rhParts.push(`p_36:${minPrice * 100}-`);
    if (rhParts.length) url.searchParams.set('rh', rhParts.join(','));

    const resp = await fetch(url.toString(), {
      method: 'GET',
      signal: AbortSignal.timeout(6000),
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
        Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-IN,en-GB;q=0.9,en-US;q=0.8,en;q=0.7',
        'Cache-Control': 'no-cache',
      },
    });
    if (resp.ok) {
      const html = await resp.text();
      items = parseAmazonSearchHtml(html, maxPrice, minPrice, limit);
    }
  } catch {
    items = [];
  }

  // Tier 2: Gemini 4 Hydrogen + Google Search Grounding (real amazon.in/dp/{ASIN} URLs)
  if (items.length === 0) {
    items = await searchViaGeminiGoogleSearch(searchTerm, { maxPrice, minPrice, limit });
  }

  // Tier 3: DuckDuckGo site:amazon.in/dp discovery
  if (items.length === 0) {
    const budgetHint = maxPrice ? ` under ${maxPrice}` : '';
    items = await searchViaDuckDuckGoAmazon(`${searchTerm}${budgetHint}`, limit);
  }

  // Tier 4: ledger of confirmed prices (strict relevance)
  if (items.length === 0) {
    items = searchTrackedLedger(searchTerm, { maxPrice, minPrice, limit });
  }

  if (items.length > 0) {
    LIVE_SEARCH_CACHE.set(cacheKey, { ts: Date.now(), items });
    if (LIVE_SEARCH_CACHE.size > 150) {
      const oldestKey = LIVE_SEARCH_CACHE.keys().next().value;
      LIVE_SEARCH_CACHE.delete(oldestKey);
    }
  }
  return items;
}

function isAllowedAmazonHost(hostname) {
  const host = String(hostname || '').toLowerCase();
  return ALLOWED_AMAZON_HOSTS.some((d) => host === d || host.endsWith(`.${d}`));
}

export async function resolveAsinFromInput(input) {
  const raw = String(input || '').trim();
  if (!raw) return null;

  const pathMatch = raw.match(ASIN_PATH_RE);
  if (pathMatch && isValidAsin(pathMatch[1])) return pathMatch[1].toUpperCase();

  const standalone = raw.match(STANDALONE_ASIN_RE);
  if (standalone && isValidAsin(standalone[1])) return standalone[1].toUpperCase();

  const urlMatch = raw.match(/(https?:\/\/[^\s]+)/i);
  if (!urlMatch) return null;

  let currentUrl;
  try {
    const u = new URL(urlMatch[1]);
    if (!isAllowedAmazonHost(u.hostname)) return null;
    currentUrl = u.toString();
  } catch {
    return null;
  }

  // Follow up to 5 safe Amazon redirects for amzn.in / amzn.to
  try {
    for (let hop = 0; hop < 5; hop++) {
      const resp = await fetch(currentUrl, {
        method: 'GET',
        redirect: 'manual',
        signal: AbortSignal.timeout(5000),
        headers: {
          'User-Agent': 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36',
        },
      });
      const loc = resp.headers.get('location');
      if (loc) {
        const nextUrl = new URL(loc, currentUrl).toString();
        const m = nextUrl.match(ASIN_PATH_RE);
        if (m && isValidAsin(m[1])) return m[1].toUpperCase();
        const host = new URL(nextUrl).hostname;
        if (!isAllowedAmazonHost(host)) return null;
        currentUrl = nextUrl;
        continue;
      }
      break;
    }
  } catch {
    return null;
  }
  return null;
}

export async function inspectAsinOrUrl(input) {
  const asin = await resolveAsinFromInput(input);
  if (!asin) return null;

  const deals = readActiveDeals();
  const localDeal = deals.find((d) => String(d.asin || '').toUpperCase() === asin);
  const histDb = readPriceHistoryDb();
  const histEntry = histDb.series?.[asin] || null;

  let normalized = localDeal ? formatNormalizedDeal(localDeal, 'verified_radar', 'bb-bazarai-inspect') : null;

  if (!normalized) {
    // Lightweight metadata lookup for untracked ASIN
    let title = `Amazon India Product (${asin})`;
    let imageUrl = '';
    if (histEntry?.t) {
      title = histEntry.t;
    } else {
      // Title and photo only: the first price on this page can belong to a sponsored product.
      try {
        const resp = await fetch(`https://www.amazon.in/dp/${asin}`, {
          method: 'GET',
          signal: AbortSignal.timeout(5500),
          headers: {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
            'Accept-Language': 'en-IN,en;q=0.9',
          },
        });
        const html = resp.ok ? await resp.text() : '';
        const tm = html.match(/id="productTitle"[^>]*>([\s\S]*?)<\/span>/i);
        if (tm) title = decodeHtmlEntities(tm[1]);
        const im = html.match(/"hiRes":"(https:\/\/m\.media-amazon\.com\/images\/I\/[^"]+)"/i);
        if (im) imageUrl = im[1];
      } catch {
        // Keep clean fallback
      }
    }
    normalized = formatNormalizedDeal(
      {
        asin,
        title,
        image_url: imageUrl,
        effective_price: Number(histEntry?.last || 0),
        mrp: Number(histEntry?.mrp || 0),
        price_verified_at_epoch: Number(histEntry?.ts || 0),
      },
      histEntry ? 'price_ledger' : 'amazon_direct',
      'bb-bazarai-inspect'
    );
  }

  const price = normalized.price;
  // Low and average need at least two days of confirmed prices
  const days = Number(histEntry?.days || 0);
  const histMin = days >= 2 ? Number(histEntry.min || 0) : 0;
  const histAvg = days >= 2 ? Number(histEntry.avg || 0) : 0;
  const histMax = days >= 2 ? Number(histEntry.max || 0) : 0;
  const inr = (n) => `₹${Math.round(n).toLocaleString('en-IN')}`;

  let verdictTitle = "Check today's price on Amazon";
  let verdictText = 'We have not confirmed this price on Amazon in the last 24 hours.';
  if (price > 0 && days < 2) {
    verdictTitle = 'Price checked today';
    verdictText = 'There are not enough days of confirmed prices yet to say if this is a good price.';
  } else if (price > 0 && days >= 14 && price <= histMin && histMin < histMax) {
    verdictTitle = '🟢 Lowest price we have seen';
    verdictText = `${inr(price)} is the lowest price we read on Amazon in ${days} days of checks.`;
  } else if (price > 0 && price < histAvg * 0.92) {
    verdictTitle = '🟢 Below its average';
    verdictText = `${inr(price)} is below the average of ${inr(histAvg)} over ${days} days of checks.`;
  } else if (price > 0 && price > histMin * 1.15) {
    verdictTitle = '🟠 It has been cheaper';
    verdictText = `We have seen this product for ${inr(histMin)}. You can set a price alert.`;
  } else if (price > 0) {
    verdictTitle = '🟡 Close to its usual price';
    verdictText = `The average is ${inr(histAvg)} over ${days} days of checks.`;
  }

  const iciciNet = price > 0 ? Math.round(price * 0.95) : 0;
  const pointsList = Array.isArray(histEntry?.p) ? histEntry.p : [];

  return {
    deal: normalized,
    history: {
      asin,
      price,
      mrp: normalized.mrp,
      historical_min: histMin,
      historical_avg: Math.round(histAvg),
      historical_max: histMax,
      points_count: pointsList.length,
      icici_net_price: iciciNet,
      verdictTitle,
      verdictText,
    },
  };
}
