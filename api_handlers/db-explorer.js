/**
 * api_handlers/db-explorer.js
 * Admin-authenticated SQLite & JSON catalog inspector (/api/db-explorer).
 * Uses parameterized sqlite3 queries via python3 and strict table/DB allowlisting.
 */

import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { readAdminState, requireAdmin, setRestrictedAdminHeaders } from '../utils/admin_auth.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const DATA_DIR = path.join(ROOT_DIR, 'data');
const LIVE_DEALS_PATH = path.join(DATA_DIR, 'live_deals.json');
const IMAGE_CACHE_PATH = path.join(DATA_DIR, 'image_cache.json');
const CLICK_LOG_PATH = path.join(DATA_DIR, 'click_log.json');
const COMMISSION_CFG_PATH = path.join(ROOT_DIR, 'dealbot', 'commission_config.json');

const ALLOWED_DBS = {
  'state.sqlite3': path.join(DATA_DIR, 'state.sqlite3'),
  'deals.db': path.join(DATA_DIR, 'deals.db'),
};

function runPythonSqlite(args) {
  return new Promise((resolve, reject) => {
    execFile('python3', args, { timeout: 6000, maxBuffer: 5 * 1024 * 1024 }, (err, stdout, stderr) => {
      if (err) return reject(new Error(stderr || err.message));
      try {
        resolve(JSON.parse(stdout));
      } catch {
        reject(new Error('Invalid JSON from SQLite reader'));
      }
    });
  });
}

function readJsonFeedSummary() {
  let liveCount = 0;
  let imageCount = 0;
  let liveDeals = [];

  try {
    if (fs.existsSync(LIVE_DEALS_PATH)) {
      const parsed = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
      if (Array.isArray(parsed)) {
        liveDeals = parsed;
        liveCount = parsed.length;
      }
    }
  } catch {
    liveDeals = [];
  }

  try {
    if (fs.existsSync(IMAGE_CACHE_PATH)) {
      const parsed = JSON.parse(fs.readFileSync(IMAGE_CACHE_PATH, 'utf8'));
      if (parsed && typeof parsed === 'object') {
        imageCount = Array.isArray(parsed) ? parsed.length : Object.keys(parsed).length;
      }
    }
  } catch {
    imageCount = 0;
  }

  return { liveCount, imageCount, liveDeals };
}

function computeRevenue10LPlan(liveDeals) {
  let cfg = { categories: { default: { rate: 0.03, cap_inr: 1000 } } };
  try {
    if (fs.existsSync(COMMISSION_CFG_PATH)) {
      cfg = JSON.parse(fs.readFileSync(COMMISSION_CFG_PATH, 'utf8'));
    }
  } catch {
    // default
  }

  const state = readAdminState();
  const target90d = Math.max(1000, Number(state?.goal?.target_inr) || 1000000);
  const durationDays = Math.max(7, Number(state?.goal?.duration_days) || 90);
  const targetDaily = Math.round(target90d / durationDays);

  const anchors = [];
  let cookieMagnets = 0;

  for (const d of liveDeals) {
    if (!d || d.expired || d.price_spiked) continue;
    const price = Number(d.effective_price || d.list_price || 0);
    if (!price || price <= 0) continue;
    if (price <= 499) cookieMagnets += 1;

    const catText = `${d.category || ''} ${d.title || ''}`.toLowerCase();
    let spec = cfg.categories?.default || { rate: 0.03, cap_inr: 1000 };
    for (const [k, v] of Object.entries(cfg.categories || {})) {
      if (k !== 'default' && catText.includes(k.replace(/_/g, ' '))) {
        spec = v;
        break;
      }
    }
    const rate = Number(spec.rate || 0.03);
    const cap = Number(spec.cap_inr || 1000);
    const payout = Math.min(cap, Math.round(price * rate));
    if (payout >= 150) {
      anchors.push({
        asin: d.asin,
        title: d.title,
        price: Math.round(price),
        rate_pct: Number((rate * 100).toFixed(1)),
        payout_inr: payout,
      });
    }
  }

  anchors.sort((a, b) => b.payout_inr - a.payout_inr);
  const avgAnchor = anchors.length > 0
    ? Math.round(anchors.reduce((s, x) => s + x.payout_inr, 0) / anchors.length)
    : 250;
  const dailyOrdersNeeded = Math.max(1, Math.ceil(targetDaily / Math.max(1, avgAnchor)));

  return {
    target_90d_inr: target90d,
    target_daily_inr: targetDaily,
    high_payout_anchors: anchors.length,
    avg_anchor_payout_inr: avgAnchor,
    cookie_magnets: cookieMagnets,
    daily_anchor_orders_needed: dailyOrdersNeeded,
    top_payout_deals: anchors.slice(0, 8),
  };
}

function buildClicksSummary(sqliteClickRows) {
  let jsonLogs = [];
  try {
    if (fs.existsSync(CLICK_LOG_PATH)) {
      const parsed = JSON.parse(fs.readFileSync(CLICK_LOG_PATH, 'utf8'));
      if (Array.isArray(parsed)) jsonLogs = parsed;
    }
  } catch {
    jsonLogs = [];
  }

  const rows = jsonLogs.length >= sqliteClickRows.length ? jsonLogs : sqliteClickRows;
  const bySubtag = new Map();
  const byAsin = new Map();

  for (const r of rows) {
    const subtag = String(r.subtag || 'bb-general').trim() || 'bb-general';
    bySubtag.set(subtag, (bySubtag.get(subtag) || 0) + 1);
    const asin = String(r.asin || '').trim().toUpperCase();
    if (/^[A-Z0-9]{10}$/.test(asin)) {
      byAsin.set(asin, (byAsin.get(asin) || 0) + 1);
    }
  }

  return {
    total_clicks: rows.length,
    by_subtag: [...bySubtag.entries()]
      .map(([subtag, count]) => ({ subtag, count }))
      .sort((a, b) => b.count - a.count),
    top_asins: [...byAsin.entries()]
      .map(([asin, count]) => ({ asin, count }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 12),
  };
}

async function getDatabasesSummary() {
  const py = `
import json, os, sqlite3, sys
out = {}
clicks = []
for name, fp in json.loads(sys.argv[1]).items():
    if not os.path.exists(fp):
        continue
    size_kb = round(os.path.getsize(fp) / 1024.0, 1)
    conn = sqlite3.connect(f"file:{fp}?mode=ro", uri=True, timeout=3)
    tables = []
    for (tname,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall():
        try:
            cnt = conn.execute(f'SELECT COUNT(*) FROM "{tname}"').fetchone()[0]
        except Exception:
            cnt = 0
        tables.append({"name": tname, "row_count": cnt})
    if name == "state.sqlite3":
        try:
            for r in conn.execute("SELECT asin, subtag FROM click_telemetry ORDER BY id DESC LIMIT 1000"):
                clicks.append({"asin": r[0], "subtag": r[1]})
        except Exception:
            pass
    conn.close()
    out[name] = {"size_kb": size_kb, "tables": tables}
print(json.dumps({"databases": out, "clicks": clicks}))
`.trim();

  return runPythonSqlite(['-c', py, JSON.stringify(ALLOWED_DBS)]);
}

async function queryTableData(dbPath, tableName, search, limit) {
  const py = `
import json, sqlite3, sys
db_path, table_name, search, limit = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True, timeout=4)
conn.row_factory = sqlite3.Row
valid_tables = {
    r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
}
if table_name not in valid_tables:
    print(json.dumps({"error": f"Unknown table: {table_name}"}))
    sys.exit(0)

cols = [r[1] for r in conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()]
if search and cols:
    like_val = f"%{search}%"
    where_clause = " OR ".join([f'CAST("{c}" AS TEXT) LIKE ?' for c in cols])
    params = [like_val] * len(cols)
    total_rows = conn.execute(f'SELECT COUNT(*) FROM "{table_name}" WHERE {where_clause}', params).fetchone()[0]
    rows = conn.execute(f'SELECT * FROM "{table_name}" WHERE {where_clause} ORDER BY rowid DESC LIMIT ?', params + [limit]).fetchall()
else:
    total_rows = conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0]
    rows = conn.execute(f'SELECT * FROM "{table_name}" ORDER BY rowid DESC LIMIT ?', (limit,)).fetchall()

out_rows = []
for r in rows:
    d = {}
    for c in cols:
        val = r[c]
        if isinstance(val, (bytes, bytearray)):
            val = f"<{len(val)} bytes>"
        d[c] = val
    out_rows.append(d)

conn.close()
print(json.dumps({
    "ok": True,
    "table": table_name,
    "columns": cols,
    "rows": out_rows,
    "total_rows": total_rows,
    "returned_rows": len(out_rows),
}))
`.trim();

  return runPythonSqlite(['-c', py, dbPath, tableName, search, String(limit)]);
}

function escapeCsvCell(val) {
  const str = val === null || val === undefined ? '' : String(val);
  if (/[",\n\r]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export default async function handler(req, res) {
  setRestrictedAdminHeaders(req, res);

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const session = requireAdmin(req, res);
  if (!session) return undefined;

  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const action = String(req.query?.action || 'summary').trim().toLowerCase();

  if (action === 'summary') {
    const { liveCount, imageCount, liveDeals } = readJsonFeedSummary();
    const { databases, clicks } = await getDatabasesSummary().catch(() => ({ databases: {}, clicks: [] }));
    const clicksSummary = buildClicksSummary(clicks);
    const revenue10lPlan = computeRevenue10LPlan(liveDeals);

    return res.status(200).json({
      ok: true,
      json_feeds: {
        'live_deals.json': { count: liveCount },
        'image_cache.json': { count: imageCount },
      },
      databases,
      clicks_summary: clicksSummary,
      revenue_10l_plan: revenue10lPlan,
    });
  }

  if (action === 'table' || action === 'export_csv') {
    const dbKey = String(req.query?.db || 'state.sqlite3').trim();
    const dbPath = ALLOWED_DBS[dbKey];
    if (!dbPath || !fs.existsSync(dbPath)) {
      return res.status(404).json({ ok: false, error: `Database not found: ${dbKey}` });
    }
    const tableName = String(req.query?.table || 'posted_deals').trim();
    const search = String(req.query?.search || '').trim().slice(0, 120);
    const rawLimit = Number(req.query?.limit || 50);
    const limit = Math.min(500, Math.max(1, Number.isFinite(rawLimit) ? Math.round(rawLimit) : 50));

    const result = await queryTableData(dbPath, tableName, search, limit);
    if (result.error) {
      return res.status(400).json({ ok: false, error: result.error });
    }

    if (action === 'export_csv') {
      const cols = result.columns || [];
      const lines = [
        cols.map(escapeCsvCell).join(','),
        ...(result.rows || []).map((row) => cols.map((c) => escapeCsvCell(row[c])).join(',')),
      ];
      res.setHeader('Content-Type', 'text/csv; charset=utf-8');
      res.setHeader('Content-Disposition', `attachment; filename="${dbKey}-${tableName}.csv"`);
      return res.status(200).send(lines.join('\n'));
    }

    return res.status(200).json({
      ...result,
      db: dbKey,
    });
  }

  if (action === 'download') {
    const dbKey = String(req.query?.db || '').trim();
    const dbPath = ALLOWED_DBS[dbKey];
    if (!dbPath || !fs.existsSync(dbPath)) {
      return res.status(404).json({ ok: false, error: 'Database file not found.' });
    }
    const buf = fs.readFileSync(dbPath);
    res.setHeader('Content-Type', 'application/x-sqlite3');
    res.setHeader('Content-Disposition', `attachment; filename="bharatbazaro-${dbKey}"`);
    return res.status(200).send(buf);
  }

  return res.status(400).json({ ok: false, error: `Unsupported action: ${action}` });
}
