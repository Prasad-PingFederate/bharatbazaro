/**
 * api_handlers/chat.js
 * World-class BazarAI Autonomous Shopping Agent (/api/chat) for BharatBazaro.com.
 *
 * 100% Zero-API-Cost Capable + Optional Gemini 4 Hydrogen Multi-Tool Upgrade:
 * - Strict relevance search over verified radar + live Amazon.in discovery waterfall
 * - Smart Gift & Bundle Builder ("gift for mom under 1500", "winter essentials", "kitchen combo")
 * - Instant India Bank Offer & No-Cost EMI Calculator ("emi for 18000", auto-attached on ₹3000+ items)
 * - Cross-Store Monetized Compare Links (Flipkart / Croma / Myntra / Nykaa / Tata CLiQ)
 * - 1-Tap Affiliate Link & Viral WhatsApp/Telegram Post Converter for any pasted Amazon URL/ASIN
 * - Conversational Price Drop Alert Builder ("alert me when B0... drops below 5000")
 * - Side-by-Side Comparison Table & Interactive 90-Day Price History Inspection
 */

import { Type, ThinkingLevel } from '@google/genai';
import { BAZARAI_MODEL, getGeminiClient, isGeminiConfigured } from '../utils/gemini_client.js';
import { buildAmazonAffiliateUrl } from '../utils/affiliate_tags.js';
import {
  buildAmazonSearchAffiliateUrl,
  extractQueryTokens,
  inspectAsinOrUrl,
  isValidAsin,
  parseBudgetConstraints,
  readActiveDeals,
  searchAmazonIndiaLive,
  searchVerifiedRadar,
} from '../utils/amazon_live_search.js';
import { buildCrossStoreCompareLinks, formatBroadcastSnippets } from '../utils/multi_affiliate.js';
import { priceIsFresh } from '../utils/price_freshness.js';

const DISCLOSURE = 'As an Amazon Associate I earn from qualifying purchases.';

const AGENT_TOOLS = [
  {
    name: 'search_verified_deals',
    description:
      'Search BharatBazaro verified live Amazon India deals radar with strict relevance matching. Always call this first for any product, brand, category, or budget query.',
    parameters: {
      type: Type.OBJECT,
      properties: {
        query: {
          type: Type.STRING,
          description: 'Clean product keyword or brand (e.g., "philips air fryer", "havells geyser", "tws earbuds"). Leave empty for generic top deals.',
        },
        max_price: { type: Type.NUMBER, description: 'Maximum budget in INR.' },
        min_price: { type: Type.NUMBER, description: 'Minimum budget in INR.' },
        only_coupons: { type: Type.BOOLEAN, description: 'True only if user asks for coupon deals.' },
      },
      required: ['query'],
    },
  },
  {
    name: 'search_amazon_india_live',
    description:
      'Fetch real, live non-sponsored products directly from Amazon India for ANY user keyword and automatically generate verified dammaiprasad-21 affiliate links. Call immediately whenever search_verified_deals returns fewer than 3 relevant matches.',
    parameters: {
      type: Type.OBJECT,
      properties: {
        query: { type: Type.STRING, description: 'Clean product search phrase for Amazon India.' },
        max_price: { type: Type.NUMBER, description: 'Optional max INR price.' },
        min_price: { type: Type.NUMBER, description: 'Optional min INR price.' },
      },
      required: ['query'],
    },
  },
  {
    name: 'inspect_amazon_product',
    description:
      'Resolve any pasted Amazon.in link, amzn.in/amzn.to shortlink, or 10-character ASIN. Returns tracked 90-day price history, Buy Now vs Wait verdict, ICICI 5% net effective price, and direct affiliate link.',
    parameters: {
      type: Type.OBJECT,
      properties: {
        asin_or_url: { type: Type.STRING, description: 'Amazon URL, shortlink, or 10-character ASIN.' },
      },
      required: ['asin_or_url'],
    },
  },
  {
    name: 'compare_products',
    description:
      'Build a structured side-by-side comparison table for 2 to 4 Amazon India products (Price, MRP, Discount %, Amazon Pay ICICI 5% Net Price, Verdict, Direct Affiliate Links).',
    parameters: {
      type: Type.OBJECT,
      properties: {
        asins: {
          type: Type.ARRAY,
          items: { type: Type.STRING },
          description: 'Array of 2 to 4 valid 10-character Amazon ASINs.',
        },
      },
      required: ['asins'],
    },
  },
];

const SYSTEM_INSTRUCTION = `You are BazarAI, a world-class autonomous Amazon India shopping agent built into BharatBazaro.com.

CORE RULES:
1. ZERO HALLUCINATION: Never invent ASINs, titles, prices, discounts, or URLs. Every product you mention MUST come strictly from your tool outputs.
2. STRICT RELEVANCE + LIVE FETCHING: For any product, brand, or category query (English or Hinglish):
   - First call search_verified_deals with the clean keyword and budget constraints.
   - If fewer than 3 relevant items return, IMMEDIATELY call search_amazon_india_live for the exact keyword.
3. LINK / ASIN INSPECTION: If the user pastes an Amazon URL, shortlink (amzn.in/amzn.to), or ASIN, call inspect_amazon_product right away.
4. SIDE-BY-SIDE COMPARISON: If the user asks to compare items ("compare top 2", "vs", "which is better"), call compare_products using ASINs from the message or prior conversation context.
5. CONCISE HIGH-CONVERSION REPLIES: Keep text crisp (2–4 short lines in clean Markdown) because interactive product cards, comparison tables, EMI breakdowns, and 90-day price charts render directly below your message.`;

const BUNDLE_THEMES = [
  {
    id: 'mom_gift',
    label: 'Gift Bundle for Mom',
    match: /\b(gift\s+for\s+mom|mother|mom|mummy|wife|sister|women\s+gift|ladies\s+gift)\b/i,
    patterns: [/cookware|kettle|mixer|pan|dinner|fryer|iron/i, /perfume|serum|cream|lotion|lipstick|beauty|face/i, /sling|handbag|watch|kurta|sandal|slipper/i],
  },
  {
    id: 'men_gift',
    label: 'Gift Bundle for Him',
    match: /\b(gift\s+for\s+(?:dad|father|brother|husband|boyfriend|him|men)|men\s+gift)\b/i,
    patterns: [/trimmer|shaver|perfume|beardo|deodorant/i, /watch|sneaker|shoe|shirt|t-shirt|kurta|trouser/i, /backpack|headphone|speaker|power\s*bank|mouse|keyboard/i],
  },
  {
    id: 'winter_kit',
    label: 'Winter Essentials Bundle',
    match: /\b(winter|cold|geyser\s+combo|heater\s+combo|cozy|december|january\s+essentials)\b/i,
    patterns: [/geyser|water\s*heater/i, /kettle|blanket|underblanket|humidifier/i, /moisturis|lotion|cream|sweatshirt|coffee/i],
  },
  {
    id: 'kitchen_combo',
    label: 'Smart Kitchen Upgrade Bundle',
    match: /\b(kitchen\s+(?:combo|bundle|kit|set|essentials)|cooking\s+(?:combo|kit)|new\s+home\s+kitchen)\b/i,
    patterns: [/cookware|kadhai|pan|tawa|knife|dinner/i, /kettle|mixer|blender|fryer|cooktop|chimney/i, /bottle|lunch\s*box|casserole|dispenser|scale/i],
  },
  {
    id: 'hostel_wfh',
    label: 'Hostel & WFH Starter Kit',
    match: /\b(hostel|college|student|wfh|desk\s+setup|office\s+kit|work\s+from\s+home)\b/i,
    patterns: [/backpack|laptop\s*stand|keyboard|mouse|monitor|chair|desk/i, /kettle|bottle|lamp|bulb|power\s*bank/i, /headphone|speaker|board|hdmi/i],
  },
  {
    id: 'fitness_kit',
    label: 'Gym & Fitness Starter Bundle',
    match: /\b(gym|fitness|workout|yoga|health\s+kit|fitness\s+bundle)\b/i,
    patterns: [/shaker|bottle|sipper/i, /yoga\s*mat|scale|massage\s*gun|cycle|running\s*shoe|sneaker/i, /smart\s*watch|headphone|deodorant/i],
  },
  {
    id: 'generic_gift',
    label: 'Curated Value Gift Bundle',
    match: /\b(gift\s+(?:bundle|combo|ideas?|pack)|combo\s+under|bundle\s+under|starter\s+(?:kit|pack)|essentials\s+under)\b/i,
    patterns: [/perfume|watch|backpack|sling/i, /kettle|cookware|speaker|headphone|lamp/i, /bottle|trimmer|serum|coffee|shaker/i],
  },
];

function parseBody(req) {
  if (typeof req.body === 'string') {
    try {
      return JSON.parse(req.body || '{}');
    } catch {
      return {};
    }
  }
  return req.body && typeof req.body === 'object' ? req.body : {};
}

function enrichDealForCro(deal) {
  const asin = String(deal.asin || '').trim().toUpperCase();
  // No price, discount or coupon without a price check on Amazon in the last 24 hours
  const fresh = priceIsFresh(deal.price_verified_at_epoch);
  const price = fresh ? Math.round(Number(deal.price || deal.effective_price || deal.list_price || 0)) : 0;
  const mrp = fresh ? Math.round(Number(deal.mrp || 0)) : 0;
  const savings = mrp > price && price > 0 ? mrp - price : 0;
  const emiMonthly = price >= 3000 ? Math.round(price / 6) : 0;
  return {
    ...deal,
    asin,
    price,
    effective_price: price,
    price_verified_at_epoch: fresh ? Number(deal.price_verified_at_epoch) : 0,
    mrp,
    discount_pct: savings > 0 ? Math.round(Number(deal.discount_pct || deal.effective_discount_pct || 0)) : 0,
    effective_discount_pct: savings > 0 ? Math.round(Number(deal.effective_discount_pct || deal.discount_pct || 0)) : 0,
    coupon_text: fresh ? deal.coupon_text || '' : '',
    price_context: fresh ? deal.price_context || '' : '',
    savings_inr: savings,
    icici_net_price: price > 0 ? Math.round(price * 0.95) : 0,
    emi_monthly_6m: emiMonthly,
    affiliate_url: deal.affiliate_url || buildAmazonAffiliateUrl(asin, 'bb-bazarai'),
  };
}

function dedupeDeals(list) {
  const seen = new Set();
  const out = [];
  for (const item of list || []) {
    if (!item || !item.asin) continue;
    const key = String(item.asin).toUpperCase();
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(enrichDealForCro(item));
  }
  return out;
}

function inferCategoryForCrossStore(query, deals = []) {
  const hay = `${query || ''} ${deals.map((d) => `${d.category || ''} ${d.title || ''}`).join(' ')}`.toLowerCase();
  if (/shoe|sneaker|kurta|shirt|jeans|watch|bag|sling|slipper|sandal|fashion/.test(hay)) return 'fashion';
  if (/cream|serum|sunscreen|face|perfume|shampoo|lipstick|beauty|deodorant|soap/.test(hay)) return 'beauty';
  if (/earbud|headphone|laptop|monitor|mouse|keyboard|tv|speaker|soundbar|powerbank|watch|phone|camera|electronics/.test(hay)) return 'electronics';
  return 'home';
}

function buildComparisonTable(items) {
  const valid = dedupeDeals(items).slice(0, 4);
  if (valid.length < 2) return null;

  const minPrice = Math.min(...valid.map((d) => (d.price > 0 ? d.price : Infinity)));
  const maxDisc = Math.max(...valid.map((d) => Number(d.discount_pct || 0)));

  return {
    items: valid.map((d) => {
      const price = Number(d.price || 0);
      const mrp = Number(d.mrp || 0);
      const disc = Number(d.discount_pct || d.effective_discount_pct || 0);
      const iciciNet = price > 0 ? Math.round(price * 0.95) : 0;
      const badges = [];
      if (price > 0 && price === minPrice) badges.push('Lowest Price');
      if (disc > 0 && disc === maxDisc && disc >= 25) badges.push('Biggest % Off');
      if (d.price_context === 'all_time_low') badges.push('Lowest We Have Seen');
      if (d.coupon_text) badges.push('Coupon');

      return {
        asin: d.asin,
        title: d.title,
        shortTitle: d.title.length > 46 ? `${d.title.slice(0, 43)}...` : d.title,
        price,
        price_verified_at_epoch: d.price_verified_at_epoch,
        mrp,
        discount_pct: disc,
        icici_net_price: iciciNet,
        emi_monthly_6m: d.emi_monthly_6m || 0,
        rating: d.rating || null,
        coupon_text: d.coupon_text || '',
        source: d.source || 'verified_radar',
        badges,
        affiliate_url: d.affiliate_url || buildAmazonAffiliateUrl(d.asin, 'bb-bazarai-compare'),
        deal_page: d.deal_page || '',
      };
    }),
  };
}

export function buildEmiBreakdown(amount, productTitle = '', affiliateUrl = '') {
  const price = Math.round(Number(amount || 0));
  if (!Number.isFinite(price) || price < 300) return null;

  const iciciCashback = Math.round(price * 0.05);
  const iciciNet = price - iciciCashback;
  const saleBankOff = price >= 5000 ? Math.min(1500, Math.round(price * 0.1)) : price >= 1500 ? Math.min(750, Math.round(price * 0.1)) : 0;
  const saleBankNet = price - saleBankOff;

  return {
    amount: price,
    productTitle: productTitle || `₹${price.toLocaleString('en-IN')} Purchase`,
    affiliateUrl: affiliateUrl || '',
    plans: [
      { months: 3, monthly: Math.round(price / 3), label: '3M No-Cost' },
      { months: 6, monthly: Math.round(price / 6), label: '6M No-Cost' },
      { months: 9, monthly: Math.round(price / 9), label: '9M No-Cost' },
    ],
    icici: {
      cashback: iciciCashback,
      netPrice: iciciNet,
    },
    saleBank: {
      discount: saleBankOff,
      netPrice: saleBankNet,
      eligible: saleBankOff > 0,
    },
  };
}

export function buildSmartBundle(message) {
  const theme = BUNDLE_THEMES.find((t) => t.match.test(message));
  if (!theme) return null;

  const budget = parseBudgetConstraints(message);
  const totalBudget = budget.maxPrice || 0;
  const active = readActiveDeals();
  if (!active.length) return null;

  const picked = [];
  const usedAsins = new Set();
  let spent = 0; // from the last known prices; only confirmed prices are ever shown

  // Reserve budget proportionally across 3 slots when a total cap is given
  const maxPerSlot = totalBudget > 0 ? Math.max(250, Math.round(totalBudget * 0.55)) : Infinity;

  for (const pat of theme.patterns) {
    const remainingBudget = totalBudget > 0 ? totalBudget - spent : Infinity;
    const candidates = active
      .filter((d) => {
        const asin = String(d.asin || '').toUpperCase();
        if (usedAsins.has(asin)) return false;
        const p = Math.round(Number(d.effective_price || d.list_price || 0));
        if (p <= 0 || p > maxPerSlot || p > remainingBudget) return false;
        const hay = `${d.title || ''} ${d.brand || ''} ${d.category || ''}`;
        return pat.test(hay);
      })
      .sort((a, b) => {
        const aScore = Number(a.effective_discount_pct || a.discount_pct || 0) + (a.is_all_time_low ? 20 : 0);
        const bScore = Number(b.effective_discount_pct || b.discount_pct || 0) + (b.is_all_time_low ? 20 : 0);
        return bScore - aScore;
      });

    if (candidates[0]) {
      const c = candidates[0];
      const norm = enrichDealForCro({
        asin: c.asin,
        title: c.title,
        brand: c.brand || '',
        category: c.category || 'Amazon India',
        price: Math.round(Number(c.effective_price || c.list_price || 0)),
        price_verified_at_epoch: c.price_verified_at_epoch,
        mrp: Math.round(Number(c.mrp || 0)),
        discount_pct: Math.round(Number(c.effective_discount_pct || c.discount_pct || 0)),
        image_url: c.image_url && !String(c.image_url).includes('/images/P/') ? c.image_url : '',
        coupon_text: c.coupon_text || '',
        affiliate_url: buildAmazonAffiliateUrl(c.asin, 'bb-bazarai-bundle', c.affiliate_tag || null),
        deal_page: `/deal/${String(c.asin).toUpperCase()}.html`,
        source: 'verified_radar',
      });
      usedAsins.add(norm.asin);
      picked.push(norm);
      spent += Math.round(Number(c.effective_price || c.list_price || 0));
    }
  }

  // If fewer than 2 matched tightly inside budget, top up with high-discount budget items
  if (picked.length < 2 && totalBudget > 0) {
    const remaining = totalBudget - spent;
    const extra = active
      .filter((d) => {
        const asin = String(d.asin || '').toUpperCase();
        const p = Math.round(Number(d.effective_price || d.list_price || 0));
        return !usedAsins.has(asin) && p > 0 && p <= Math.max(200, Math.round(remaining * 0.6));
      })
      .sort((a, b) => Number(b.effective_discount_pct || b.discount_pct || 0) - Number(a.effective_discount_pct || a.discount_pct || 0));

    for (const c of extra) {
      if (picked.length >= 3) break;
      const p = Math.round(Number(c.effective_price || c.list_price || 0));
      if (spent + p > totalBudget) continue;
      const norm = enrichDealForCro({
        asin: c.asin,
        title: c.title,
        brand: c.brand || '',
        category: c.category || 'Amazon India',
        price: p,
        price_verified_at_epoch: c.price_verified_at_epoch,
        mrp: Math.round(Number(c.mrp || 0)),
        discount_pct: Math.round(Number(c.effective_discount_pct || c.discount_pct || 0)),
        image_url: c.image_url && !String(c.image_url).includes('/images/P/') ? c.image_url : '',
        affiliate_url: buildAmazonAffiliateUrl(c.asin, 'bb-bazarai-bundle', c.affiliate_tag || null),
        deal_page: `/deal/${String(c.asin).toUpperCase()}.html`,
        source: 'verified_radar',
      });
      usedAsins.add(norm.asin);
      picked.push(norm);
      spent += p;
    }
  }

  if (picked.length < 2) return null;

  const allConfirmed = picked.every((d) => d.price > 0);
  const totalPrice = allConfirmed ? picked.reduce((s, d) => s + d.price, 0) : 0;
  const totalMrp = allConfirmed ? picked.reduce((s, d) => s + Math.max(d.mrp, d.price), 0) : 0;
  const totalSavings = Math.max(0, totalMrp - totalPrice);

  return {
    themeId: theme.id,
    title: theme.label,
    budgetCap: totalBudget || null,
    totalPrice,
    totalMrp,
    totalSavings,
    iciciNetTotal: Math.round(totalPrice * 0.95),
    items: picked,
  };
}

function buildLinkKitForDeal(deal) {
  if (!deal || !deal.asin) return null;
  const directUrl = deal.affiliate_url || buildAmazonAffiliateUrl(deal.asin, 'bb-bazarai-kit');
  const snippets = formatBroadcastSnippets({
    merchant: { name: 'Amazon India' },
    title: deal.title,
    price: deal.price,
    mrp: deal.mrp,
    shortTrackUrl: directUrl,
    monetizedUrl: directUrl,
  });
  return {
    asin: deal.asin,
    title: deal.title,
    affiliateUrl: directUrl,
    whatsappPost: snippets.whatsapp,
    telegramPost: snippets.telegram,
  };
}

function detectUrlOrAsin(text) {
  const raw = String(text || '');
  if (/(?:amazon\.in|amzn\.in|amzn\.to|amzn\.eu)/i.test(raw)) return true;
  if (/(?:\/dp\/|\/gp\/product\/|\/gp\/aw\/d\/)[A-Z0-9]{10}/i.test(raw)) return true;
  if (/\bB0[A-Z0-9]{8}\b/i.test(raw)) return true;
  return false;
}

function detectCompareIntent(lower) {
  return /\b(compare|comparison|vs\.?|versus|which\s+(?:one\s+)?is\s+better|difference\s+between)\b/i.test(lower);
}

function detectAlertIntent(lower) {
  return /\b(set\s+(?:an?\s+)?alert|price\s+alert|notify\s+me|alert\s+me|track\s+price|drop\s+alert)\b/i.test(lower);
}

function detectEmiIntent(lower) {
  return /\b(emi|installment|instalment|no[\s-]*cost\s*emi|icici\s+cashback|bank\s+calculator|card\s+savings)\b/i.test(lower);
}

function detectCalendarOrStackIntent(lower) {
  return /\b(sale\s+calendar|upcoming\s+sale|great\s+indian\s+festival|republic\s+day\s+sale|sankranti|pongal|prime\s+day|freedom\s+sale|when\s+to\s+buy|wait\s+for\s+sale|card\s+discount|bank\s+offer|stack\s+coupon|triple\s+discount)\b/i.test(
    lower
  );
}

function buildCalendarReply(lower) {
  if (/stack|card|bank|triple/i.test(lower)) {
    return {
      reply:
        `💳 **Triple-Stack Amazon India Discount Formula:**\n` +
        `1. **On-Page Checkbox Coupon:** Tick the green/orange coupon box before Add to Cart.\n` +
        `2. **Subscribe & Save (5%–10%):** Works on essentials & groceries (cancel anytime after delivery).\n` +
        `3. **Bank Card Cashback:** Stack **10% Instant Bank Discount** (SBI/HDFC/ICICI/Axis during sales) or **Amazon Pay ICICI Card** for unlimited **5% cashback** year-round.`,
      followUps: ['💳 Calculate EMI for ₹15000', '🎟️ Show live coupon deals', '📅 Upcoming 2027 Amazon sales'],
    };
  }

  return {
    reply:
      `📅 **Upcoming Amazon India Mega Sales (Dec 2026 – Jan 2027):**\n` +
      `1. **[Year-End & Winter Clearance](/sales/new-year-winter-clearance-sale-2027.html)** — *Dec 25 – Jan 5*: Up to 70% off geysers, heaters, fashion & kitchen.\n` +
      `2. **[Sankranti / Pongal / Lohri Deals](/sales/sankranti-pongal-lohri-deals-2027.html)** — *Jan 10 – Jan 15*: Festive home, cookware & gifting drops.\n` +
      `3. **[Great Republic Day Sale 2027](/sales/amazon-great-republic-day-sale-2027.html)** — *Jan 15 – Jan 20*: Biggest Q1 electronics, laptops & 10% SBI card offers.\n\n` +
      `💡 Prices change during sales: compare the price on Amazon with other sellers before you pay.`,
    followUps: ['🎁 Winter essentials bundle under ₹3000', '💳 How to stack bank card offers?', '🎟️ Live coupon deals today'],
  };
}

function collectKnownDealsFromHistory(history, pageContext) {
  const map = new Map();
  if (Array.isArray(history)) {
    for (const turn of history) {
      if (Array.isArray(turn?.deals)) {
        for (const d of turn.deals) {
          if (d && isValidAsin(d.asin)) {
            map.set(String(d.asin).toUpperCase(), enrichDealForCro(d));
          }
        }
      }
    }
  }
  const active = readActiveDeals();
  for (const d of active) {
    const key = String(d.asin).toUpperCase();
    if (!map.has(key)) {
      map.set(
        key,
        enrichDealForCro({
          asin: key,
          title: d.title,
          price: Math.round(Number(d.effective_price || d.list_price || 0)),
          price_verified_at_epoch: d.price_verified_at_epoch,
          mrp: Math.round(Number(d.mrp || 0)),
          discount_pct: Math.round(Number(d.effective_discount_pct || d.discount_pct || 0)),
          rating: Number(d.rating || 0) || null,
          coupon_text: d.coupon_text || '',
          price_context: d.price_context || '',
          affiliate_url: buildAmazonAffiliateUrl(key, 'bb-bazarai'),
          deal_page: `/deal/${key}.html`,
          source: 'verified_radar',
        })
      );
    }
  }
  if (pageContext?.asin && isValidAsin(pageContext.asin)) {
    const key = String(pageContext.asin).toUpperCase();
    if (!map.has(key)) {
      map.set(
        key,
        enrichDealForCro({
          asin: key,
          title: pageContext.title || `Amazon Product (${key})`,
          price: 0,
          mrp: 0,
          discount_pct: 0,
          affiliate_url: buildAmazonAffiliateUrl(key, 'bb-bazarai'),
          source: 'page_context',
        })
      );
    }
  }
  return map;
}

function getLastUserProductQuery(history) {
  if (!Array.isArray(history)) return '';
  for (let i = history.length - 1; i >= 0; i--) {
    const turn = history[i];
    if (turn?.role === 'user' && turn?.text) {
      const { cleanQuery } = extractQueryTokens(turn.text);
      if (cleanQuery && !detectCompareIntent(turn.text.toLowerCase())) {
        return cleanQuery;
      }
    }
  }
  return '';
}

function getRecentShownAsins(history, pageContext) {
  const asins = [];
  if (Array.isArray(history)) {
    for (let i = history.length - 1; i >= 0; i--) {
      const turn = history[i];
      if (Array.isArray(turn?.deals) && turn.deals.length > 0) {
        for (const d of turn.deals) {
          if (d?.asin && isValidAsin(d.asin)) asins.push(String(d.asin).toUpperCase());
        }
        break;
      }
      if (Array.isArray(turn?.asins) && turn.asins.length > 0) {
        for (const a of turn.asins) {
          if (isValidAsin(a)) asins.push(String(a).toUpperCase());
        }
        break;
      }
    }
  }
  if (asins.length === 0 && pageContext?.asin && isValidAsin(pageContext.asin)) {
    asins.push(String(pageContext.asin).toUpperCase());
  }
  return [...new Set(asins)];
}

function buildFollowUps({ cleanQuery, maxPrice, deals, comparison, inspection, bundle, emiCard }) {
  const chips = [];
  if (bundle) {
    chips.push('🎁 Gift for mom under ₹1500');
    chips.push('🏠 Kitchen combo under ₹2500');
    chips.push('🔥 Top loots under ₹499');
    return chips.slice(0, 3);
  }
  if (emiCard) {
    chips.push('📅 Upcoming 2027 Amazon sales');
    chips.push('🔥 Top deals under ₹499');
    chips.push('🎟️ Live coupon deals');
    return chips.slice(0, 3);
  }
  if (inspection?.deal?.asin) {
    const d = inspection.deal;
    const dropTarget = d.price > 0 ? Math.max(99, Math.round((d.price * 0.9) / 10) * 10) : 999;
    chips.push(`🔔 Alert me when ${d.asin} drops below ₹${dropTarget}`);
    if (d.price >= 3000) chips.push(`💳 EMI for ₹${d.price}`);
    chips.push(`🔍 Alternatives to ${d.brand || d.title.split(' ')[0]}`);
    return chips.slice(0, 3);
  }
  if (deals.length >= 2 && !comparison) {
    chips.push('⚖️ Compare top 2');
  }
  if (deals.length >= 1) {
    const top = deals[0];
    chips.push(`📈 Price history of ${top.asin}`);
    if (top.price >= 3000) {
      chips.push(`💳 EMI for ₹${top.price}`);
    }
  }
  if (cleanQuery) {
    const prices = deals.map((d) => Number(d.price || 0)).filter((p) => p > 0);
    const median = prices.length ? prices.sort((a, b) => a - b)[Math.floor(prices.length / 2)] : 0;
    const suggestedCap = maxPrice
      ? Math.max(299, Math.round((maxPrice * 0.7) / 100) * 100)
      : median > 600
        ? Math.round((median * 0.8) / 100) * 100
        : 999;
    chips.push(`💰 ${cleanQuery} under ₹${suggestedCap}`);
  } else {
    chips.push('🎁 Gift bundle under ₹1500');
    chips.push('🎟️ Only coupon deals');
  }
  return [...new Set(chips)].slice(0, 3);
}

function buildSourceSummary(deals, toolsUsed, extras = {}) {
  if (extras.bundle) return `🎁 Curated ${extras.bundle.items.length}-Item Bundle`;
  if (extras.alertPreset) return '🔔 1-Tap Price Drop Alert';
  if (extras.emiCard) return '💳 India Bank & No-Cost EMI Calculator';
  if (toolsUsed.includes('inspect_amazon_product')) return '📈 Live ASIN, 90D Chart & Link Kit';
  if (toolsUsed.includes('compare_products')) return '⚖️ Side-by-Side Agent Comparison';
  const liveCount = deals.filter((d) => d.source === 'amazon_live' || d.source === 'amazon_catalog_discovery').length;
  const radarCount = deals.filter((d) => d.source === 'verified_radar').length;
  if (liveCount > 0 && radarCount > 0) return `⚡ ${radarCount} Verified Radar + ${liveCount} Live Amazon.in`;
  if (liveCount > 0) return `⚡ Live Amazon.in Fetch • ${liveCount} affiliate link${liveCount > 1 ? 's' : ''}`;
  if (radarCount > 0) return `✅ Verified Deal Radar • ${radarCount} exact match${radarCount > 1 ? 'es' : ''}`;
  return '🎯 Amazon 4★+ Filtered Affiliate Portal';
}

async function executeAgentTool(name, args, ctx) {
  ctx.toolsUsed.add(name);

  if (name === 'search_verified_deals') {
    const query = String(args?.query || '').trim();
    const maxPrice = Number(args?.max_price || 0) || null;
    const minPrice = Number(args?.min_price || 0) || null;
    const onlyCoupons = Boolean(args?.only_coupons);
    const results = searchVerifiedRadar(query, { maxPrice, minPrice, onlyCoupons, limit: 5 }).map(enrichDealForCro);
    for (const r of results) {
      ctx.collectedDeals.push(r);
      ctx.knownDealsMap.set(r.asin, r);
    }
    return {
      source: 'verified_radar',
      count: results.length,
      items: results.map((d) => ({
        asin: d.asin,
        title: d.title,
        price_inr: d.price,
        mrp_inr: d.mrp,
        discount_pct: d.discount_pct,
        coupon: d.coupon_text,
        price_context: d.price_context,
        affiliate_url: d.affiliate_url,
      })),
    };
  }

  if (name === 'search_amazon_india_live') {
    const query = String(args?.query || '').trim();
    const maxPrice = Number(args?.max_price || 0) || null;
    const minPrice = Number(args?.min_price || 0) || null;
    const results = (await searchAmazonIndiaLive(query, { maxPrice, minPrice, limit: 4 })).map(enrichDealForCro);
    for (const r of results) {
      ctx.collectedDeals.push(r);
      ctx.knownDealsMap.set(r.asin, r);
    }
    return {
      source: 'amazon_india_live',
      count: results.length,
      items: results.map((d) => ({
        asin: d.asin,
        title: d.title,
        price_inr: d.price,
        mrp_inr: d.mrp,
        discount_pct: d.discount_pct,
        rating: d.rating,
        coupon: d.coupon_text,
        affiliate_url: d.affiliate_url,
      })),
    };
  }

  if (name === 'inspect_amazon_product') {
    const raw = String(args?.asin_or_url || '').trim();
    const inspection = await inspectAsinOrUrl(raw);
    if (!inspection) {
      return { found: false, error: 'Could not extract a valid Amazon India ASIN from that link or code.' };
    }
    inspection.deal = enrichDealForCro(inspection.deal);
    ctx.inspection = inspection;
    ctx.linkKit = buildLinkKitForDeal(inspection.deal);
    ctx.knownDealsMap.set(inspection.deal.asin, inspection.deal);
    return {
      found: true,
      asin: inspection.deal.asin,
      title: inspection.deal.title,
      price_inr: inspection.deal.price,
      mrp_inr: inspection.deal.mrp,
      discount_pct: inspection.deal.discount_pct,
      historical_min_inr: inspection.history.historical_min,
      historical_avg_inr: inspection.history.historical_avg,
      icici_net_price_inr: inspection.history.icici_net_price,
      verdict: inspection.history.verdictTitle,
      verdict_detail: inspection.history.verdictText,
      affiliate_url: inspection.deal.affiliate_url,
    };
  }

  if (name === 'compare_products') {
    const rawAsins = Array.isArray(args?.asins) ? args.asins : [];
    const validAsins = rawAsins.map((a) => String(a || '').trim().toUpperCase()).filter(isValidAsin).slice(0, 4);
    const items = [];
    for (const asin of validAsins) {
      if (ctx.knownDealsMap.has(asin)) {
        items.push(ctx.knownDealsMap.get(asin));
      } else {
        const inspected = await inspectAsinOrUrl(asin);
        if (inspected?.deal) {
          const enriched = enrichDealForCro(inspected.deal);
          ctx.knownDealsMap.set(asin, enriched);
          items.push(enriched);
        }
      }
    }
    const comparison = buildComparisonTable(items);
    if (!comparison) {
      return { compared: false, error: 'Need at least 2 valid products to compare.' };
    }
    ctx.comparison = comparison;
    for (const item of items) ctx.collectedDeals.push(item);
    return {
      compared: true,
      products: comparison.items.map((p) => ({
        asin: p.asin,
        title: p.shortTitle,
        price_inr: p.price,
        mrp_inr: p.mrp,
        discount_pct: p.discount_pct,
        icici_net_inr: p.icici_net_price,
        badges: p.badges,
        affiliate_url: p.affiliate_url,
      })),
    };
  }

  return { error: `Unknown tool: ${name}` };
}

async function runGeminiAgent({ message, history, pageContext, ctx }) {
  const ai = getGeminiClient();
  if (!ai) return null;

  const contents = [];
  if (Array.isArray(history)) {
    const recent = history.slice(-6);
    for (const turn of recent) {
      const role = turn?.role === 'model' || turn?.role === 'bot' ? 'model' : 'user';
      let text = String(turn?.text || '').trim();
      if (!text) continue;
      if (role === 'model' && Array.isArray(turn?.deals) && turn.deals.length > 0) {
        const refList = turn.deals
          .slice(0, 4)
          .map((d, idx) => `#${idx + 1} ${d.asin} (${d.title.slice(0, 40)} - ₹${d.price || 0})`)
          .join('; ');
        text += `\n[Products shown: ${refList}]`;
      }
      contents.push({ role, parts: [{ text }] });
    }
  }

  let userTurnText = message;
  if (pageContext?.asin && isValidAsin(pageContext.asin)) {
    userTurnText += `\n[User is currently viewing product ASIN: ${pageContext.asin}]`;
  }
  contents.push({ role: 'user', parts: [{ text: userTurnText }] });

  let finalReplyText = '';

  for (let step = 0; step < 3; step++) {
    const response = await ai.models.generateContent({
      model: BAZARAI_MODEL,
      contents,
      config: {
        systemInstruction: SYSTEM_INSTRUCTION,
        thinkingConfig: { thinkingLevel: ThinkingLevel.LOW },
        tools: [{ functionDeclarations: AGENT_TOOLS }],
      },
    });

    const modelContent = response?.candidates?.[0]?.content;
    const functionCalls = response?.functionCalls || [];

    if (functionCalls.length > 0 && modelContent) {
      contents.push(modelContent);
      const responseParts = [];
      for (const call of functionCalls) {
        const result = await executeAgentTool(call.name, call.args || {}, ctx);
        responseParts.push({
          functionResponse: {
            id: call.id,
            name: call.name,
            response: { result },
          },
        });
      }
      contents.push({ role: 'user', parts: responseParts });
      continue;
    }

    finalReplyText = (response?.text || '').trim();
    break;
  }

  return finalReplyText || null;
}

async function runSmartAgent({ message, history, pageContext, ctx }) {
  const lower = message.toLowerCase();

  // 1. Conversational Price Alert Intent ("alert me when B09K7RLCPL drops below 5000")
  if (detectAlertIntent(lower)) {
    const explicitAsin = (message.match(/\b(B0[A-Z0-9]{8})\b/i) || [])[1]?.toUpperCase();
    const fallbackAsin = getRecentShownAsins(history, pageContext)[0] || '';
    const targetAsin = explicitAsin || fallbackAsin;
    const budget = parseBudgetConstraints(message);
    const numMatch = message.replace(/,/g, '').match(/(?:below|under|at|to|₹|rs\.?)\s*(\d{2,6})/i);
    const parsedTarget = budget.maxPrice || (numMatch ? Number(numMatch[1]) : 0);

    if (targetAsin && isValidAsin(targetAsin)) {
      const known = ctx.knownDealsMap.get(targetAsin);
      const curPrice = known?.price || 0;
      const suggestedTarget = parsedTarget > 0 ? parsedTarget : curPrice > 0 ? Math.max(99, Math.round((curPrice * 0.9) / 10) * 10) : 999;
      ctx.alertPreset = {
        asin: targetAsin,
        title: known?.title || `Amazon Product (${targetAsin})`,
        currentPrice: curPrice,
        targetPrice: suggestedTarget,
        affiliateUrl: known?.affiliate_url || buildAmazonAffiliateUrl(targetAsin, 'bb-bazarai-alert'),
      };
      return `🔔 **1-Tap Drop Alert Ready for \`${targetAsin}\`**\nConfirm your target price (**₹${suggestedTarget.toLocaleString('en-IN')}**) and notification channel below — we'll notify you the instant it drops!`;
    }
    return `Paste an Amazon product link/ASIN or search for any product first, then tap **🔔 Alert** on its card to lock in your target price!`;
  }

  // 2. Instant EMI & Bank Card Savings Calculator ("emi for 18000" / "calculate emi")
  if (detectEmiIntent(lower)) {
    const cleanNum = message.replace(/,/g, '');
    const kMatch = cleanNum.match(/(\d+(?:\.\d+)?)\s*k\b/i);
    const rawNum = kMatch ? Math.round(parseFloat(kMatch[1]) * 1000) : Number((cleanNum.match(/\b(\d{3,6})\b/) || [])[1] || 0);
    const recentAsin = getRecentShownAsins(history, pageContext)[0];
    const recentDeal = recentAsin ? ctx.knownDealsMap.get(recentAsin) : null;
    const amount = rawNum >= 300 ? rawNum : recentDeal?.price || 0;

    if (amount >= 300) {
      ctx.emiCard = buildEmiBreakdown(amount, recentDeal && rawNum < 300 ? recentDeal.title : '', recentDeal?.affiliate_url || '');
      return `💳 **Bank Card & No-Cost EMI Breakdown for ₹${amount.toLocaleString('en-IN')}**\nCompare 3/6/9-month No-Cost EMI, **Amazon Pay ICICI 5% unlimited cashback**, and **10% Sale Bank Card** savings below:`;
    }
  }

  // 3. Pasted Amazon URL / Shortlink / ASIN -> Inspector + 1-Tap Affiliate Link & Viral Post Kit
  if (detectUrlOrAsin(message)) {
    const res = await executeAgentTool('inspect_amazon_product', { asin_or_url: message }, ctx);
    if (res.found && ctx.inspection) {
      const d = ctx.inspection.deal;
      const h = ctx.inspection.history;
      const priceLine = d.price > 0 ? `₹${d.price.toLocaleString('en-IN')}` : 'Check on Amazon';
      const iciciLine = h.icici_net_price > 0 ? ` (₹${h.icici_net_price.toLocaleString('en-IN')} w/ ICICI 5%)` : '';
      return `🔍 **Inspected ${d.title}** (\`${d.asin}\`)\n• **Price:** ${priceLine}${iciciLine}\n• **Verdict:** ${h.verdictTitle}\n• **1-Tap Share Kit:** Clean affiliate link + WhatsApp/Telegram deal post ready below!`;
    }
    return `I couldn't resolve an Amazon India ASIN from that link. Paste the full \`amazon.in/dp/...\` link or 10-character ASIN (like \`B09K7RLCPL\`) and I'll analyze its 90-day chart & generate your shareable affiliate link.`;
  }

  // 4. Smart Gift & Bundle Builder ("gift for mom under 1500", "winter essentials", "kitchen combo")
  const bundle = buildSmartBundle(message);
  if (bundle) {
    ctx.bundle = bundle;
    for (const item of bundle.items) {
      ctx.collectedDeals.push(item);
      ctx.knownDealsMap.set(item.asin, item);
    }
    return `🎁 **Built Your ${bundle.title}** (${bundle.items.length} products)\n${bundle.totalPrice > 0 ? `Total: **₹${bundle.totalPrice.toLocaleString('en-IN')}**${bundle.totalSavings > 0 ? ` (**₹${bundle.totalSavings.toLocaleString('en-IN')}** below MRP)` : ''} · **₹${bundle.iciciNetTotal.toLocaleString('en-IN')}** with Amazon Pay ICICI 5% card.` : "Check today's price of each item on Amazon."}`;
  }

  // 5. Compare intent ("compare top 2", "vs", "which is better")
  if (detectCompareIntent(lower)) {
    const explicitAsins = (message.match(/\bB0[A-Z0-9]{8}\b/gi) || []).map((a) => a.toUpperCase());
    let targetAsins = explicitAsins.length >= 2 ? explicitAsins : getRecentShownAsins(history, pageContext).slice(0, 3);

    if (targetAsins.length < 2) {
      const { cleanQuery } = extractQueryTokens(message.replace(/\b(?:compare|comparison|versus|vs|top|better)\b/gi, ' '));
      if (cleanQuery) {
        const radar = searchVerifiedRadar(cleanQuery, { limit: 3 });
        const live = radar.length < 2 ? await searchAmazonIndiaLive(cleanQuery, { limit: 3 }) : [];
        const merged = dedupeDeals([...radar, ...live]);
        for (const m of merged) ctx.knownDealsMap.set(m.asin, m);
        targetAsins = merged.slice(0, 3).map((m) => m.asin);
      }
    }

    if (targetAsins.length >= 2) {
      await executeAgentTool('compare_products', { asins: targetAsins }, ctx);
      if (ctx.comparison) {
        const best = ctx.comparison.items[0];
        return `⚖️ **Side-by-Side Comparison Ready** (${ctx.comparison.items.length} products)\n${best.price > 0 ? `**${best.shortTitle}** is first in the list below.` : "Check today's prices on Amazon with the buttons below."}`;
      }
    }
    return `Search any product category first (e.g. *"havells geyser"* or *"water purifier"*), and I'll compare the top picks side-by-side!`;
  }

  // 6. Sales Calendar / Card Stacking FAQ
  if (detectCalendarOrStackIntent(lower)) {
    const cal = buildCalendarReply(lower);
    ctx.customFollowUps = cal.followUps;
    return cal.reply;
  }

  // 7. Keyword + Budget + Coupon Product Discovery (with conversation follow-up memory)
  const budget = parseBudgetConstraints(message);
  const onlyCoupons = /\b(coupon|coupons|promo|voucher|checkbox)\b/i.test(lower);
  let { cleanQuery, tokens } = extractQueryTokens(message);

  const isPureRefinement =
    tokens.length === 0 &&
    (budget.maxPrice || budget.minPrice || onlyCoupons) &&
    !/\b(today|best|top|loot|loots|deals|all)\b/i.test(lower);
  if (isPureRefinement) {
    const prevQuery = getLastUserProductQuery(history);
    if (prevQuery) {
      cleanQuery = prevQuery;
      tokens = prevQuery.split(/\s+/);
    }
  }

  await executeAgentTool(
    'search_verified_deals',
    {
      query: cleanQuery,
      max_price: budget.maxPrice || undefined,
      min_price: budget.minPrice || undefined,
      only_coupons: onlyCoupons,
    },
    ctx
  );

  if (tokens.length > 0 && ctx.collectedDeals.length < 3) {
    await executeAgentTool(
      'search_amazon_india_live',
      {
        query: cleanQuery,
        max_price: budget.maxPrice || undefined,
        min_price: budget.minPrice || undefined,
      },
      ctx
    );
  }

  const finalDeals = dedupeDeals(ctx.collectedDeals);
  const budgetLabel = budget.maxPrice
    ? ` under ₹${budget.maxPrice.toLocaleString('en-IN')}`
    : budget.minPrice
      ? ` above ₹${budget.minPrice.toLocaleString('en-IN')}`
      : '';

  if (finalDeals.length > 0) {
    const liveCount = finalDeals.filter((d) => d.source !== 'verified_radar').length;
    const radarCount = finalDeals.length - liveCount;
    const heading = cleanQuery
      ? `Found **${finalDeals.length} relevant "${cleanQuery}" option${finalDeals.length > 1 ? 's' : ''}**${budgetLabel}`
      : `🔥 **${finalDeals.length} Deals to Check**${budgetLabel}`;

    const sourceNote =
      liveCount > 0 && radarCount > 0
        ? ` (${radarCount} from our list + ${liveCount} from Amazon.in)`
        : liveCount > 0
          ? ` from Amazon India`
          : ` from our list`;

    return `${heading}${sourceNote}. Tap **Buy on Amazon**, **Copy**, or **🔔 Alert** on any item below!`;
  }

  return `No exact local drop cached for **"${cleanQuery || message}"**${budgetLabel} — I never pad results with unrelated random items. Use the **4★+ 25%+ Off Amazon India Portal** or **Cross-Store Compare** buttons below to check live stock immediately:`;
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  res.setHeader('Cache-Control', 'no-store');

  if (req.method === 'OPTIONS') return res.status(200).end();

  if (req.method === 'GET') {
    return res.status(200).json({
      ok: true,
      service: 'bazarai-shopping-agent',
      model: isGeminiConfigured() ? BAZARAI_MODEL : 'smart_agent_zero_api',
      zero_api_ready: true,
      live_amazon_search: true,
      active_deals: readActiveDeals().length,
    });
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const body = parseBody(req);
  const message = String(body.message || body.query || body.prompt || '').trim().slice(0, 600);
  const history = Array.isArray(body.history) ? body.history.slice(-8) : [];
  const pageContext = body.pageContext && typeof body.pageContext === 'object' ? body.pageContext : {};

  if (!message) {
    return res.status(400).json({ ok: false, error: 'Missing message' });
  }

  const ctx = {
    toolsUsed: new Set(),
    collectedDeals: [],
    comparison: null,
    inspection: null,
    bundle: null,
    emiCard: null,
    linkKit: null,
    alertPreset: null,
    customFollowUps: null,
    knownDealsMap: collectKnownDealsFromHistory(history, pageContext),
  };

  const lower = message.toLowerCase();
  const isZeroApiFastIntent =
    detectAlertIntent(lower) ||
    detectEmiIntent(lower) ||
    Boolean(BUNDLE_THEMES.find((t) => t.match.test(message)));

  let mode = 'smart_agent';
  let reply = '';

  // Route deterministic CRO intents (Bundle, EMI, Alert) directly at 0ms/0-cost; use Gemini for open-ended queries when configured
  if (!isZeroApiFastIntent && isGeminiConfigured()) {
    try {
      const geminiReply = await runGeminiAgent({ message, history, pageContext, ctx });
      if (geminiReply) {
        reply = geminiReply;
        mode = 'gemini_agent';
      }
    } catch {
      // Seamless fallback to zero-API Smart Agent
    }
  }

  const { cleanQuery, tokens } = extractQueryTokens(message);
  const budget = parseBudgetConstraints(message);

  if (!reply) {
    reply = await runSmartAgent({ message, history, pageContext, ctx });
    mode = 'smart_agent';
  } else if (
    tokens.length > 0 &&
    !detectUrlOrAsin(message) &&
    !detectCalendarOrStackIntent(lower) &&
    ctx.collectedDeals.length < 2 &&
    !ctx.toolsUsed.has('search_amazon_india_live') &&
    !ctx.inspection &&
    !ctx.comparison
  ) {
    await executeAgentTool(
      'search_amazon_india_live',
      {
        query: cleanQuery,
        max_price: budget.maxPrice || undefined,
        min_price: budget.minPrice || undefined,
      },
      ctx
    );
  }

  const deals = dedupeDeals(ctx.collectedDeals).slice(0, 5);

  let customFilter = null;
  let crossStoreLinks = [];
  if (cleanQuery && !ctx.inspection && !ctx.bundle && !ctx.emiCard && !ctx.alertPreset && !detectCalendarOrStackIntent(lower)) {
    customFilter = {
      query: cleanQuery,
      maxPrice: budget.maxPrice || null,
      minPrice: budget.minPrice || null,
      amazonUrl: buildAmazonSearchAffiliateUrl(cleanQuery, {
        maxPrice: budget.maxPrice,
        minPrice: budget.minPrice,
        minDiscountPct: 25,
        subtag: 'bb-bazarai-search',
      }),
      steepDiscountUrl: buildAmazonSearchAffiliateUrl(cleanQuery, {
        maxPrice: budget.maxPrice,
        minPrice: budget.minPrice,
        minDiscountPct: 50,
        subtag: 'bb-bazarai-50off',
      }),
    };
    const cat = inferCategoryForCrossStore(cleanQuery, deals);
    crossStoreLinks = buildCrossStoreCompareLinks(cleanQuery, cat, { channel: 'bazarai', limit: 3 });
  } else if (ctx.inspection?.deal?.title) {
    const cat = inferCategoryForCrossStore(ctx.inspection.deal.title, [ctx.inspection.deal]);
    crossStoreLinks = buildCrossStoreCompareLinks(ctx.inspection.deal.title, cat, { channel: 'bazarai', limit: 3 });
  }

  // Ported from local api/chat.js: never let the LLM emit /dp/ links for ASINs it
  // invented. Any amazon.in/dp/<ASIN> in the reply whose ASIN is not in the
  // tool results (or the user's own message) becomes a tagged search URL.
  {
    const allowedAsins = new Set(
      (
        JSON.stringify([deals, ctx.comparison, ctx.inspection, ctx.bundle, ctx.linkKit, message]).toUpperCase().match(
          /\b[A-Z0-9]{10}\b/g
        ) || []
      )
    );
    reply = String(reply || '').replace(
      /https?:\/\/(?:www\.)?amazon\.in\/(?:[^\s)\]]*\/)?(?:dp|gp\/product)\/([A-Z0-9]{10})(?:[^\s)\]]*)/gi,
      (full, asin) =>
        allowedAsins.has(String(asin).toUpperCase())
          ? full
          : buildAmazonSearchAffiliateUrl(cleanQuery || 'Amazon India Deals', { subtag: 'bb-bazarai' })
    );
  }

  const toolsUsed = [...ctx.toolsUsed];
  const followUps =
    ctx.customFollowUps ||
    buildFollowUps({
      cleanQuery,
      maxPrice: budget.maxPrice,
      deals,
      comparison: ctx.comparison,
      inspection: ctx.inspection,
      bundle: ctx.bundle,
      emiCard: ctx.emiCard,
    });

  return res.status(200).json({
    ok: true,
    mode,
    reply,
    deals,
    comparison: ctx.comparison,
    inspection: ctx.inspection,
    bundle: ctx.bundle,
    emiCard: ctx.emiCard,
    linkKit: ctx.linkKit,
    alertPreset: ctx.alertPreset,
    customFilter,
    crossStoreLinks,
    toolsUsed,
    sourceSummary: buildSourceSummary(deals, toolsUsed, {
      bundle: ctx.bundle,
      emiCard: ctx.emiCard,
      alertPreset: ctx.alertPreset,
    }),
    followUps,
    disclosure: DISCLOSURE,
  });
}
