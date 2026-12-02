/**
 * utils/sales_db.js
 * Persistent Sales & Attribution Database matching prisma/schema.prisma (Deal + PromotionLog).
 * - Automatically hydrates active deals from data/live_deals.json and click telemetry from data/click_log.json
 * - Persists Deal metadata (Dub shortUrl/dubLinkId, Twenty CRM twentyRecordId, affiliateTag, clicks, conversions)
 *   and PromotionLog history to data/sales_stack_db.json (with /tmp fallback on read-only serverless FS)
 * - Mirrors writes into SQLite data/state.sqlite3 (`sales_deals` and `promotion_logs` tables) via parameterized SQL.
 */

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import {
  AMAZON_OFFERS_TAG,
  PRIMARY_AFFILIATE_TAG,
  buildAmazonAffiliateUrl,
  getAffiliateTagForAsin,
  normalizeAllowedTag,
} from './affiliate_tags.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const DATA_DIR = path.join(ROOT_DIR, 'data');
const LIVE_DEALS_PATH = path.join(DATA_DIR, 'live_deals.json');
const CLICK_LOG_PATH = path.join(DATA_DIR, 'click_log.json');
const STATE_DB_PATH = path.join(DATA_DIR, 'state.sqlite3');
const SALES_DB_FILE = path.join(DATA_DIR, 'sales_stack_db.json');
const TMP_SALES_DB_FILE = path.join('/tmp', 'bharatbazaro_sales_stack_db.json');

function makeId(prefix = 'rec') {
  return `${prefix}_${crypto.randomBytes(6).toString('hex')}`;
}

function readRawStore() {
  for (const fp of [TMP_SALES_DB_FILE, SALES_DB_FILE]) {
    try {
      if (fs.existsSync(fp)) {
        const parsed = JSON.parse(fs.readFileSync(fp, 'utf8'));
        if (parsed && typeof parsed === 'object') {
          return {
            deals: parsed.deals && typeof parsed.deals === 'object' ? parsed.deals : {},
            promotions: Array.isArray(parsed.promotions) ? parsed.promotions : [],
          };
        }
      }
    } catch (_) {
      // try next path
    }
  }
  return { deals: {}, promotions: [] };
}

function writeRawStore(store) {
  const payload = JSON.stringify(store, null, 2);
  try {
    if (!fs.existsSync(DATA_DIR)) {
      fs.mkdirSync(DATA_DIR, { recursive: true });
    }
    const tmp = `${SALES_DB_FILE}.${process.pid}.${Date.now()}.tmp`;
    fs.writeFileSync(tmp, payload, { encoding: 'utf8', mode: 0o600 });
    fs.renameSync(tmp, SALES_DB_FILE);
    return;
  } catch (err) {
    if (err?.code !== 'EROFS' && err?.code !== 'EACCES' && err?.code !== 'EPERM') {
      throw err;
    }
  }
  const tmpFallback = `${TMP_SALES_DB_FILE}.${process.pid}.${Date.now()}.tmp`;
  fs.writeFileSync(tmpFallback, payload, { encoding: 'utf8', mode: 0o600 });
  fs.renameSync(tmpFallback, TMP_SALES_DB_FILE);
}

function mirrorDealToSqlite(deal) {
  if (!fs.existsSync(STATE_DB_PATH)) return;
  const py = `
import json, sqlite3, sys
db_path = sys.argv[1]
d = json.loads(sys.argv[2])
conn = sqlite3.connect(db_path, timeout=4)
conn.execute("""
CREATE TABLE IF NOT EXISTS sales_deals (
  id TEXT PRIMARY KEY,
  asin TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL,
  category TEXT DEFAULT '',
  original_price INTEGER DEFAULT 0,
  deal_price INTEGER DEFAULT 0,
  discount_pct INTEGER DEFAULT 0,
  affiliate_url TEXT DEFAULT '',
  affiliate_tag TEXT DEFAULT 'dammaiprasad-21',
  short_url TEXT,
  dub_link_id TEXT,
  twenty_record_id TEXT,
  clicks INTEGER DEFAULT 0,
  conversions INTEGER DEFAULT 0,
  status TEXT DEFAULT 'ACTIVE',
  created_at TEXT,
  updated_at TEXT
)
""")
conn.execute("""
INSERT INTO sales_deals (
  id, asin, title, category, original_price, deal_price, discount_pct,
  affiliate_url, affiliate_tag, short_url, dub_link_id, twenty_record_id,
  clicks, conversions, status, created_at, updated_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(asin) DO UPDATE SET
  title=excluded.title,
  category=excluded.category,
  original_price=excluded.original_price,
  deal_price=excluded.deal_price,
  discount_pct=excluded.discount_pct,
  affiliate_url=excluded.affiliate_url,
  affiliate_tag=excluded.affiliate_tag,
  short_url=excluded.short_url,
  dub_link_id=excluded.dub_link_id,
  twenty_record_id=excluded.twenty_record_id,
  clicks=excluded.clicks,
  conversions=excluded.conversions,
  status=excluded.status,
  updated_at=excluded.updated_at
""", (
  d["id"], d["asin"], d["title"], d["category"],
  int(d["originalPrice"]), int(d["dealPrice"]), int(d["discountPct"]),
  d["affiliateUrl"], d["affiliateTag"], d.get("shortUrl"), d.get("dubLinkId"),
  d.get("twentyRecordId"), int(d.get("clicks", 0)), int(d.get("conversions", 0)),
  d.get("status", "ACTIVE"), d["createdAt"], d["updatedAt"]
))
conn.commit()
conn.close()
`.trim();
  execFile('python3', ['-c', py, STATE_DB_PATH, JSON.stringify(deal)], { timeout: 3000 }, () => {});
}

function mirrorPromotionLogToSqlite(log) {
  if (!fs.existsSync(STATE_DB_PATH)) return;
  const py = `
import json, sqlite3, sys
db_path = sys.argv[1]
l = json.loads(sys.argv[2])
conn = sqlite3.connect(db_path, timeout=4)
conn.execute("""
CREATE TABLE IF NOT EXISTS promotion_logs (
  id TEXT PRIMARY KEY,
  deal_id TEXT NOT NULL,
  asin TEXT NOT NULL,
  channel TEXT NOT NULL,
  external_id TEXT,
  scheduled_for TEXT,
  status TEXT NOT NULL,
  detail TEXT DEFAULT '',
  created_at TEXT
)
""")
conn.execute("""
INSERT OR REPLACE INTO promotion_logs (
  id, deal_id, asin, channel, external_id, scheduled_for, status, detail, created_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
""", (
  l["id"], l["dealId"], l["asin"], l["channel"], l.get("externalId"),
  l.get("scheduledFor"), l["status"], l.get("detail", ""), l["createdAt"]
))
conn.commit()
conn.close()
`.trim();
  execFile('python3', ['-c', py, STATE_DB_PATH, JSON.stringify(log)], { timeout: 3000 }, () => {});
}

function readLiveCatalogMap() {
  const map = new Map();
  if (!fs.existsSync(LIVE_DEALS_PATH)) return map;
  try {
    const rows = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
    if (!Array.isArray(rows)) return map;
    for (const item of rows) {
      if (!item || !item.asin) continue;
      const asin = String(item.asin).trim().toUpperCase();
      if (!/^[A-Z0-9]{10}$/.test(asin)) continue;
      const dealPrice = Math.round(Number(item.effective_price || item.list_price || 0));
      const originalPrice = Math.round(Number(item.mrp || dealPrice));
      const discountPct = Math.round(
        Number(item.effective_discount_pct ?? item.discount_pct ?? (originalPrice > dealPrice ? ((originalPrice - dealPrice) / originalPrice) * 100 : 0))
      );
      const tag = getAffiliateTagForAsin(asin, item.affiliate_tag || null);
      map.set(asin, {
        id: `deal_${asin}`,
        asin,
        title: String(item.title || `Amazon Deal ${asin}`).trim(),
        category: String(item.category || 'General').trim(),
        originalPrice: Math.max(dealPrice, originalPrice),
        dealPrice,
        discountPct: Math.max(0, Math.min(99, discountPct)),
        affiliateTag: tag,
        affiliateUrl: buildAmazonAffiliateUrl(asin, 'bb-db', tag),
        shortUrl: null,
        dubLinkId: null,
        twentyRecordId: null,
        clicks: 0,
        conversions: 0,
        status: item.expired || item.price_spiked ? 'EXPIRED' : 'ACTIVE',
        createdAt: item.updated_at || new Date().toISOString(),
        updatedAt: item.updated_at || new Date().toISOString(),
      });
    }
  } catch (_) {}
  return map;
}

function readClickTelemetryByAsinAndTag() {
  const clicksByAsin = new Map();
  const clicksByTag = {
    [PRIMARY_AFFILIATE_TAG]: 0,
    [AMAZON_OFFERS_TAG]: 0,
  };
  if (!fs.existsSync(CLICK_LOG_PATH)) return { clicksByAsin, clicksByTag };
  try {
    const logs = JSON.parse(fs.readFileSync(CLICK_LOG_PATH, 'utf8'));
    if (!Array.isArray(logs)) return { clicksByAsin, clicksByTag };
    for (const row of logs) {
      const asin = String(row?.asin || '').trim().toUpperCase();
      const tag = normalizeAllowedTag(row?.affiliate_tag) || getAffiliateTagForAsin(asin);
      if (asin && /^[A-Z0-9]{10}$/.test(asin)) {
        clicksByAsin.set(asin, (clicksByAsin.get(asin) || 0) + 1);
      }
      clicksByTag[tag] = (clicksByTag[tag] || 0) + 1;
    }
  } catch (_) {}
  return { clicksByAsin, clicksByTag };
}

export function getStoredTagOverride(asin) {
  const cleanAsin = String(asin || '').trim().toUpperCase();
  if (!cleanAsin) return null;
  const store = readRawStore();
  const saved = store.deals[cleanAsin];
  return saved?.affiliateTag ? normalizeAllowedTag(saved.affiliateTag) : null;
}

export function listSalesDeals({ search = '', tag = '', status = '', limit = 100 } = {}) {
  const store = readRawStore();
  const liveMap = readLiveCatalogMap();
  const { clicksByAsin, clicksByTag } = readClickTelemetryByAsinAndTag();

  // Merge live catalog + persisted sales stack overlays
  const mergedMap = new Map();
  for (const [asin, liveDeal] of liveMap.entries()) {
    mergedMap.set(asin, liveDeal);
  }
  for (const [asin, savedDeal] of Object.entries(store.deals)) {
    const base = mergedMap.get(asin) || {};
    const mergedTag = normalizeAllowedTag(savedDeal.affiliateTag) || base.affiliateTag || getAffiliateTagForAsin(asin);
    mergedMap.set(asin, {
      ...base,
      ...savedDeal,
      asin,
      affiliateTag: mergedTag,
      affiliateUrl: savedDeal.affiliateUrl || buildAmazonAffiliateUrl(asin, 'bb-db', mergedTag),
    });
  }

  // Group promotion logs by ASIN
  const promosByAsin = new Map();
  for (const log of store.promotions) {
    const key = String(log.asin || '').toUpperCase();
    if (!promosByAsin.has(key)) promosByAsin.set(key, []);
    promosByAsin.get(key).push(log);
  }

  let allDeals = [...mergedMap.values()].map((d) => {
    const loggedClicks = clicksByAsin.get(d.asin) || 0;
    const promotions = (promosByAsin.get(d.asin) || []).slice(0, 5);
    return {
      ...d,
      clicks: Math.max(Number(d.clicks) || 0, loggedClicks),
      conversions: Number(d.conversions) || 0,
      promotions,
    };
  });

  // Compute summary across entire catalog before filtering
  const trackingSummary = {
    [PRIMARY_AFFILIATE_TAG]: { tag: PRIMARY_AFFILIATE_TAG, deals: 0, clicks: clicksByTag[PRIMARY_AFFILIATE_TAG] || 0, conversions: 0, promoted: 0 },
    [AMAZON_OFFERS_TAG]: { tag: AMAZON_OFFERS_TAG, deals: 0, clicks: clicksByTag[AMAZON_OFFERS_TAG] || 0, conversions: 0, promoted: 0 },
  };
  for (const d of allDeals) {
    const bucket = trackingSummary[d.affiliateTag] || trackingSummary[PRIMARY_AFFILIATE_TAG];
    bucket.deals += 1;
    bucket.conversions += Number(d.conversions) || 0;
    if (d.shortUrl || d.twentyRecordId || d.promotions.length > 0) bucket.promoted += 1;
  }

  // Apply filters
  const q = String(search || '').trim().toLowerCase();
  const tagFilter = normalizeAllowedTag(tag);
  const statusFilter = String(status || '').trim().toUpperCase();

  if (q) {
    allDeals = allDeals.filter(
      (d) =>
        d.asin.toLowerCase().includes(q) ||
        d.title.toLowerCase().includes(q) ||
        d.category.toLowerCase().includes(q) ||
        d.affiliateTag.toLowerCase().includes(q)
    );
  }
  if (tagFilter) {
    allDeals = allDeals.filter((d) => d.affiliateTag === tagFilter);
  }
  if (statusFilter && ['ACTIVE', 'EXPIRED', 'PAUSED'].includes(statusFilter)) {
    allDeals = allDeals.filter((d) => d.status === statusFilter);
  }

  // Sort: promoted / synced / amazonoffers0ca-21 cohort / most recently updated first
  allDeals.sort((a, b) => {
    const aBoost = (a.shortUrl || a.twentyRecordId ? 2 : 0) + (a.affiliateTag === AMAZON_OFFERS_TAG ? 1 : 0);
    const bBoost = (b.shortUrl || b.twentyRecordId ? 2 : 0) + (b.affiliateTag === AMAZON_OFFERS_TAG ? 1 : 0);
    if (bBoost !== aBoost) return bBoost - aBoost;
    return String(b.updatedAt || '').localeCompare(String(a.updatedAt || ''));
  });

  const safeLimit = Math.min(250, Math.max(1, Number(limit) || 100));
  return {
    deals: allDeals.slice(0, safeLimit),
    totalCount: allDeals.length,
    promotionLogs: store.promotions.slice(0, 60),
    trackingIdSummary: Object.values(trackingSummary),
  };
}

export function getDealByAsin(asin) {
  const cleanAsin = String(asin || '').trim().toUpperCase();
  if (!/^[A-Z0-9]{10}$/.test(cleanAsin)) return null;
  const store = readRawStore();
  const liveMap = readLiveCatalogMap();
  const base = liveMap.get(cleanAsin);
  const saved = store.deals[cleanAsin];
  if (!base && !saved) return null;

  const mergedTag =
    normalizeAllowedTag(saved?.affiliateTag) ||
    base?.affiliateTag ||
    getAffiliateTagForAsin(cleanAsin);

  return {
    ...(base || {}),
    ...(saved || {}),
    id: saved?.id || base?.id || `deal_${cleanAsin}`,
    asin: cleanAsin,
    affiliateTag: mergedTag,
    affiliateUrl: saved?.affiliateUrl || buildAmazonAffiliateUrl(cleanAsin, 'bb-dispatch', mergedTag),
  };
}

export function upsertSalesDeal(input) {
  const cleanAsin = String(input.asin || '').trim().toUpperCase();
  if (!/^[A-Z0-9]{10}$/.test(cleanAsin)) {
    throw new Error('Valid 10-character Amazon ASIN is required.');
  }

  const store = readRawStore();
  const existing = store.deals[cleanAsin] || readLiveCatalogMap().get(cleanAsin) || null;
  const now = new Date().toISOString();

  const affiliateTag =
    normalizeAllowedTag(input.affiliateTag) ||
    existing?.affiliateTag ||
    getAffiliateTagForAsin(cleanAsin);

  const dealPrice = Math.max(1, Math.round(Number(input.dealPrice ?? existing?.dealPrice ?? 0)));
  const originalPrice = Math.max(
    dealPrice,
    Math.round(Number(input.originalPrice ?? existing?.originalPrice ?? dealPrice))
  );
  const discountPct =
    input.discountPct !== undefined
      ? Math.max(0, Math.min(99, Math.round(Number(input.discountPct))))
      : originalPrice > dealPrice
        ? Math.round(((originalPrice - dealPrice) / originalPrice) * 100)
        : Number(existing?.discountPct || 0);

  const affiliateUrl =
    input.affiliateUrl && /^https?:\/\//i.test(input.affiliateUrl)
      ? input.affiliateUrl
      : buildAmazonAffiliateUrl(cleanAsin, 'bb-db', affiliateTag);

  const record = {
    id: existing?.id || makeId('deal'),
    asin: cleanAsin,
    title: String(input.title || existing?.title || `Amazon Deal ${cleanAsin}`).trim().slice(0, 220),
    category: String(input.category || existing?.category || 'General').trim().slice(0, 80),
    originalPrice,
    dealPrice,
    discountPct,
    affiliateUrl,
    affiliateTag,
    shortUrl: input.shortUrl !== undefined ? input.shortUrl : (existing?.shortUrl ?? null),
    dubLinkId: input.dubLinkId !== undefined ? input.dubLinkId : (existing?.dubLinkId ?? null),
    twentyRecordId: input.twentyRecordId !== undefined ? input.twentyRecordId : (existing?.twentyRecordId ?? null),
    clicks: input.clicks !== undefined ? Math.max(0, Math.round(Number(input.clicks))) : Number(existing?.clicks || 0),
    conversions:
      input.conversions !== undefined
        ? Math.max(0, Math.round(Number(input.conversions)))
        : Number(existing?.conversions || 0),
    status: ['ACTIVE', 'EXPIRED', 'PAUSED'].includes(String(input.status || '').toUpperCase())
      ? String(input.status).toUpperCase()
      : (existing?.status || 'ACTIVE'),
    createdAt: existing?.createdAt || now,
    updatedAt: now,
  };

  store.deals[cleanAsin] = record;
  writeRawStore(store);
  mirrorDealToSqlite(record);
  return record;
}

export function appendPromotionLog({
  dealId,
  asin,
  channel,
  externalId = null,
  scheduledFor = new Date().toISOString(),
  status = 'PUBLISHED',
  detail = '',
}) {
  const store = readRawStore();
  const log = {
    id: makeId('promo'),
    dealId: String(dealId || `deal_${asin}`),
    asin: String(asin || '').trim().toUpperCase(),
    channel: String(channel || 'postiz').trim().toLowerCase(),
    externalId: externalId ? String(externalId) : null,
    scheduledFor: String(scheduledFor),
    status: String(status || 'PUBLISHED').toUpperCase(),
    detail: String(detail || '').slice(0, 240),
    createdAt: new Date().toISOString(),
  };
  store.promotions.unshift(log);
  if (store.promotions.length > 300) {
    store.promotions.length = 300;
  }
  writeRawStore(store);
  mirrorPromotionLogToSqlite(log);
  return log;
}

export function incrementDealMetric(asin, field = 'clicks', delta = 1) {
  const cleanAsin = String(asin || '').trim().toUpperCase();
  if (!/^[A-Z0-9]{10}$/.test(cleanAsin)) return null;
  if (field !== 'clicks' && field !== 'conversions') return null;

  const existing = getDealByAsin(cleanAsin);
  if (!existing) return null;

  const nextVal = Math.max(0, Number(existing[field] || 0) + Math.max(1, Number(delta) || 1));
  return upsertSalesDeal({
    ...existing,
    [field]: nextVal,
  });
}
