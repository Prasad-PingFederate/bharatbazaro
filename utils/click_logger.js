/**
 * utils/click_logger.js
 * Shared helper for:
 * 1. Validating whether an ASIN is verified in data/image_cache.json (preventing Amazon 404 dog pages on legacy links)
 * 2. Persisting affiliate click events to SQLite (data/state.sqlite3 -> click_telemetry) and data/click_log.json
 */

import fs from 'fs';
import path from 'path';
import { execFile } from 'child_process';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const IMAGE_CACHE_PATH = path.join(ROOT_DIR, 'data', 'image_cache.json');
const CLICK_LOG_PATH = path.join(ROOT_DIR, 'data', 'click_log.json');
const STATE_DB_PATH = path.join(ROOT_DIR, 'data', 'state.sqlite3');

let cachedVerifiedAsins = null;
let cacheLoadedAt = 0;

export function getVerifiedAsinSet() {
  const now = Date.now();
  if (cachedVerifiedAsins && now - cacheLoadedAt < 60000) {
    return cachedVerifiedAsins;
  }
  try {
    if (fs.existsSync(IMAGE_CACHE_PATH)) {
      const raw = JSON.parse(fs.readFileSync(IMAGE_CACHE_PATH, 'utf-8'));
      cachedVerifiedAsins = new Set(Object.keys(raw).map((k) => k.trim().toUpperCase()));
      cacheLoadedAt = now;
      return cachedVerifiedAsins;
    }
  } catch (_) {}
  return cachedVerifiedAsins || new Set();
}

export function isVerifiedLiveAsin(asin) {
  if (!asin) return false;
  const clean = String(asin).trim().toUpperCase();
  const set = getVerifiedAsinSet();
  if (set.size === 0) return /^[A-Z0-9]{10}$/.test(clean);
  return set.has(clean);
}

const TMP_CLICK_LOG_PATH = '/tmp/bharatbazaro_click_log.json';
const IS_SERVERLESS = Boolean(process.env.VERCEL || process.env.AWS_LAMBDA_FUNCTION_NAME);

function isWritablePath(filePath) {
  try {
    if (fs.existsSync(filePath)) {
      fs.accessSync(filePath, fs.constants.W_OK);
      return true;
    }
    fs.accessSync(path.dirname(filePath), fs.constants.W_OK);
    return true;
  } catch (_) {
    return false;
  }
}

export function classifyPriceTier(price) {
  const p = Number(price) || 0;
  if (p <= 0) return 'unknown';
  if (p <= 499) return 'under_499';
  if (p <= 1499) return '500_to_1499';
  if (p <= 4999) return '1500_to_4999';
  return '5000_plus';
}

export function recordAffiliateClick({
  asin = '',
  subtag = 'bb-general',
  channel = 'web',
  action = 'click_deal',
  price = 0,
  category = '',
  referrer = '',
  userAgent = '',
  affiliateTag = '',
}) {
  const cleanAsin = String(asin || '').trim().toUpperCase().slice(0, 20);
  const cleanSubtag = String(subtag || 'bb-general').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 60);
  const cleanChannel = String(channel || 'web').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 32);
  const cleanAction = String(action || 'click_deal').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 40);
  const cleanTag = String(affiliateTag || '').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 40);
  const cleanCat = String(category || '').trim().slice(0, 50);
  const numPrice = Number(price) || 0;
  const priceTier = classifyPriceTier(numPrice);
  const device = /mobile|android|iphone|ipad/i.test(userAgent) ? 'mobile' : 'desktop';
  const createdAt = Math.floor(Date.now() / 1000);
  const isoTs = new Date().toISOString();

  // 1. Append to data/click_log.json (or /tmp fallback on read-only serverless fs)
  const targetLogPath = !IS_SERVERLESS && isWritablePath(CLICK_LOG_PATH) ? CLICK_LOG_PATH : TMP_CLICK_LOG_PATH;
  try {
    let entries = [];
    if (fs.existsSync(targetLogPath)) {
      try {
        entries = JSON.parse(fs.readFileSync(targetLogPath, 'utf-8'));
        if (!Array.isArray(entries)) entries = [];
      } catch (_) {
        entries = [];
      }
    }
    entries.unshift({
      asin: cleanAsin,
      subtag: cleanSubtag,
      channel: cleanChannel,
      action: cleanAction,
      category: cleanCat || undefined,
      price_tier: priceTier,
      affiliate_tag: cleanTag || undefined,
      price: numPrice,
      device,
      referrer: String(referrer || '').slice(0, 200),
      timestamp: isoTs,
      created_at: createdAt,
    });
    if (entries.length > 500) entries.length = 500;
    fs.writeFileSync(targetLogPath, JSON.stringify(entries, null, 2), 'utf-8');
  } catch (_) {}

  // 2. Async insert into SQLite data/state.sqlite3 -> click_telemetry (local/serverful only)
  if (!IS_SERVERLESS && fs.existsSync(STATE_DB_PATH) && isWritablePath(STATE_DB_PATH)) {
    const pyScript = `
import sqlite3, sys
db_path, asin, channel, subtag, device, referrer, ts, tag = sys.argv[1:9]
conn = sqlite3.connect(db_path, timeout=5)
cols = {r[1] for r in conn.execute("PRAGMA table_info(click_telemetry)").fetchall()}
if "affiliate_tag" not in cols:
    try:
        conn.execute("ALTER TABLE click_telemetry ADD COLUMN affiliate_tag TEXT DEFAULT ''")
    except Exception:
        pass
    cols.add("affiliate_tag")
if "affiliate_tag" in cols:
    conn.execute(
        "INSERT INTO click_telemetry (asin, channel, utm_source, utm_campaign, subtag, device, referrer, ip_hash, created_at, affiliate_tag) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (asin, channel, channel, subtag, subtag, device, referrer, "", float(ts), tag)
    )
else:
    conn.execute(
        "INSERT INTO click_telemetry (asin, channel, utm_source, utm_campaign, subtag, device, referrer, ip_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (asin, channel, channel, subtag, subtag, device, referrer, "", float(ts))
    )
conn.commit()
conn.close()
`.trim();
    execFile(
      'python3',
      ['-c', pyScript, STATE_DB_PATH, cleanAsin, cleanChannel, cleanSubtag, device, String(referrer || '').slice(0, 200), String(createdAt), cleanTag],
      { timeout: 3000 },
      () => {}
    );
  }
}

export function getWeeklyClickSummary(days = 7) {
  const windowDays = Math.max(1, Math.min(90, Number(days) || 7));
  const cutoffEpoch = Math.floor(Date.now() / 1000) - windowDays * 86400;
  const candidates = [TMP_CLICK_LOG_PATH, CLICK_LOG_PATH];
  const entries = [];
  const seenKeys = new Set();

  for (const filePath of candidates) {
    try {
      if (!fs.existsSync(filePath)) continue;
      const parsed = JSON.parse(fs.readFileSync(filePath, 'utf-8'));
      if (!Array.isArray(parsed)) continue;
      for (const row of parsed) {
        const ts = Number(row?.created_at) || Math.floor(Date.parse(row?.timestamp || '') / 1000) || 0;
        if (ts < cutoffEpoch) continue;
        const dedupe = `${row.asin || ''}:${ts}:${row.action || ''}:${row.subtag || ''}`;
        if (seenKeys.has(dedupe)) continue;
        seenKeys.add(dedupe);
        entries.push(row);
      }
    } catch (_) {}
  }

  const byCategory = {};
  const byPriceTier = { under_499: 0, '500_to_1499': 0, '1500_to_4999': 0, '5000_plus': 0, unknown: 0 };
  const byChannel = {};
  const byDevice = { mobile: 0, desktop: 0 };
  const byAsin = {};

  for (const e of entries) {
    const cat = e.category || 'Uncategorized';
    byCategory[cat] = (byCategory[cat] || 0) + 1;
    const tier = e.price_tier || classifyPriceTier(e.price);
    byPriceTier[tier] = (byPriceTier[tier] || 0) + 1;
    const ch = e.channel || 'web';
    byChannel[ch] = (byChannel[ch] || 0) + 1;
    const dev = e.device === 'mobile' ? 'mobile' : 'desktop';
    byDevice[dev] = (byDevice[dev] || 0) + 1;
    if (e.asin) {
      byAsin[e.asin] = (byAsin[e.asin] || 0) + 1;
    }
  }

  const sortCounts = (obj) =>
    Object.entries(obj)
      .sort((a, b) => b[1] - a[1])
      .map(([name, clicks]) => ({ name, clicks }));

  const topCategories = sortCounts(byCategory);
  const topAsins = sortCounts(byAsin).slice(0, 10).map((x) => ({ asin: x.name, clicks: x.clicks }));
  const topTier = Object.entries(byPriceTier)
    .filter(([k]) => k !== 'unknown')
    .sort((a, b) => b[1] - a[1])[0];

  return {
    window_days: windowDays,
    total_clicks: entries.length,
    by_category: topCategories,
    by_price_tier: byPriceTier,
    by_channel: sortCounts(byChannel),
    by_device: byDevice,
    top_asins: topAsins,
    recommendation:
      entries.length === 0
        ? 'No outbound clicks logged in this window yet — focus on daily Telegram, WhatsApp, and Shorts distribution.'
        : `Top tier is ${topTier?.[0] || 'under_499'} (${topTier?.[1] || 0} clicks)${topCategories[0] ? ` and top category is ${topCategories[0].name} (${topCategories[0].clicks} clicks)` : ''}. Boost similar impulse steals in your Top 12.`,
    generated_at: new Date().toISOString(),
  };
}
