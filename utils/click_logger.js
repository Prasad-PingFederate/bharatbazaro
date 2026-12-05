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

export function recordAffiliateClick({
  asin = '',
  subtag = 'bb-general',
  channel = 'web',
  action = 'click_deal',
  price = 0,
  referrer = '',
  userAgent = '',
  affiliateTag = '',
}) {
  const cleanAsin = String(asin || '').trim().toUpperCase().slice(0, 20);
  const cleanSubtag = String(subtag || 'bb-general').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 60);
  const cleanChannel = String(channel || 'web').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 32);
  const cleanAction = String(action || 'click_deal').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 40);
  const cleanTag = String(affiliateTag || '').replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 40);
  const numPrice = Number(price) || 0;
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
