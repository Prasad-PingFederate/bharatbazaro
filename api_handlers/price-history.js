/**
 * api_handlers/price-history.js
 * Price history of one product (/api/price-history?asin=...&days=...).
 * Returns only prices that were read on Amazon (data/confirmed_price_history.json).
 * Days without a check are left out; nothing is estimated.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildAmazonAffiliateUrl, PRIMARY_AFFILIATE_TAG } from '../utils/affiliate_tags.js';
import { priceIsFresh } from '../utils/price_freshness.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const DATA_DIR = path.join(ROOT_DIR, 'data');
const LIVE_DEALS_PATH = path.join(DATA_DIR, 'live_deals.json');
const LEDGER_PATH = path.join(DATA_DIR, 'confirmed_price_history.json');
const WATCHLIST_PATH = path.join(DATA_DIR, 'tracked_asins.json');

const ASIN_RE = /^[A-Z0-9]{10}$/i;
const ALLOWED_RANGES = new Set([30, 90, 180, 365]);

let liveDealsCache = { mtimeMs: 0, byAsin: new Map() };
let ledgerCache = { mtimeMs: 0, series: {} };

function getLedgerEntry(asin) {
  try {
    if (!fs.existsSync(LEDGER_PATH)) return null;
    const stat = fs.statSync(LEDGER_PATH);
    if (stat.mtimeMs !== ledgerCache.mtimeMs || Object.keys(ledgerCache.series).length === 0) {
      const parsed = JSON.parse(fs.readFileSync(LEDGER_PATH, 'utf8'));
      ledgerCache = {
        mtimeMs: stat.mtimeMs,
        series: parsed && typeof parsed.series === 'object' ? parsed.series : {},
      };
    }
    return ledgerCache.series[asin.toUpperCase()] || null;
  } catch {
    return null;
  }
}

function queueAsinForSelfHostedTracking(asin) {
  try {
    let list = [];
    if (fs.existsSync(WATCHLIST_PATH)) {
      const parsed = JSON.parse(fs.readFileSync(WATCHLIST_PATH, 'utf8'));
      list = Array.isArray(parsed) ? parsed : Array.isArray(parsed?.asins) ? parsed.asins : [];
    }
    const clean = asin.toUpperCase();
    const exists = list.some((item) => (typeof item === 'string' ? item : item?.asin)?.toUpperCase() === clean);
    if (!exists) {
      list.unshift({ asin: clean, added_at: new Date().toISOString() });
      fs.writeFileSync(WATCHLIST_PATH, JSON.stringify(list.slice(0, 200), null, 2), 'utf8');
    }
    return true;
  } catch {
    return false;
  }
}

function getDealFromFeed(asin) {
  try {
    if (!fs.existsSync(LIVE_DEALS_PATH)) return null;
    const stat = fs.statSync(LIVE_DEALS_PATH);
    if (stat.mtimeMs !== liveDealsCache.mtimeMs || liveDealsCache.byAsin.size === 0) {
      const raw = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
      const list = Array.isArray(raw) ? raw : Array.isArray(raw?.deals) ? raw.deals : [];
      const map = new Map();
      for (const item of list) {
        if (item?.asin) map.set(String(item.asin).toUpperCase(), item);
      }
      liveDealsCache = { mtimeMs: stat.mtimeMs, byAsin: map };
    }
    return liveDealsCache.byAsin.get(asin.toUpperCase()) || null;
  } catch {
    return null;
  }
}

export function buildPriceHistory({ asin, days = 90, entry = null, title = '', category = '', now = Date.now() }) {
  const firstDay = new Date(now - (days - 1) * 86400000).toISOString().slice(0, 10);
  const points = (Array.isArray(entry?.p) ? entry.p : [])
    .map(([day, price]) => ({ date: String(day).slice(0, 10), price: Math.round(Number(price)) }))
    .filter((pt) => pt.price > 0 && pt.date >= firstDay)
    .sort((a, b) => a.date.localeCompare(b.date));
  const prices = points.map((pt) => pt.price);
  const isFresh = priceIsFresh(entry?.ts, now / 1000);
  const current = isFresh ? Math.round(Number(entry.last || 0)) : 0;
  const mrp = current > 0 && Number(entry.mrp) > current ? Math.round(Number(entry.mrp)) : 0;

  return {
    ok: true,
    asin,
    days,
    title: title || entry?.t || `Amazon India Product (${asin})`,
    category: category || entry?.c || 'Amazon India',
    affiliateTag: PRIMARY_AFFILIATE_TAG,
    affiliateUrl: buildAmazonAffiliateUrl(asin, 'bb-price-chart'),
    dataSource: points.length >= 2 ? 'observed' : 'insufficient_history',
    observedCount: points.length,
    stats: {
      current: current || null,
      checkedAtEpoch: Number(entry?.ts) || null,
      lowest: prices.length ? Math.min(...prices) : null,
      average: prices.length ? Math.round(prices.reduce((a, b) => a + b, 0) / prices.length) : null,
      highest: prices.length ? Math.max(...prices) : null,
      mrp: mrp || null,
    },
    points,
  };
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }
  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const rawAsin = String(req.query?.asin || '').trim().toUpperCase();
  if (!ASIN_RE.test(rawAsin)) {
    return res.status(400).json({ ok: false, error: 'Valid 10-character Amazon ASIN is required.' });
  }

  const reqDays = parseInt(String(req.query?.days || '90'), 10);
  const days = ALLOWED_RANGES.has(reqDays) ? reqDays : 90;

  const deal = getDealFromFeed(rawAsin);
  const ledgerEntry = getLedgerEntry(rawAsin);

  if (String(req.query?.track || '') === '1' || (!deal && !ledgerEntry)) {
    queueAsinForSelfHostedTracking(rawAsin);
  }

  const payload = buildPriceHistory({
    asin: rawAsin,
    days,
    entry: ledgerEntry,
    title: deal?.title,
    category: deal?.category,
  });

  res.setHeader('Cache-Control', 'public, max-age=300, stale-while-revalidate=600');
  return res.status(200).json(payload);
}
