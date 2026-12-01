/**
 * api/db-explorer.js
 * Read-only SQLite Database & Conversion Telemetry Inspector API
 * Supports:
 * - GET /api/db-explorer?action=summary
 * - GET /api/db-explorer?action=table&db=deals.db|state.sqlite3&table=posted_deals&search=...&limit=100
 * - GET /api/db-explorer?action=download&db=deals.db|state.sqlite3
 * - GET /api/db-explorer?action=export_csv&db=deals.db|state.sqlite3&table=posted_deals
 */

import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';
import { fileURLToPath } from 'url';
import { requireAdmin, setRestrictedAdminHeaders } from '../utils/admin_auth.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const DATA_DIR = path.join(ROOT_DIR, 'data');

const ALLOWED_DBS = {
  'deals.db': path.join(DATA_DIR, 'deals.db'),
  'state.sqlite3': path.join(DATA_DIR, 'state.sqlite3'),
};

export default async function handler(req, res) {
  setRestrictedAdminHeaders(req, res);

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const session = requireAdmin(req, res);
  if (!session) return;

  if (req.method !== 'GET') {
    return res.status(405).json({ error: 'Method Not Allowed' });
  }

  const url = new URL(req.url, `http://${req.headers.host || 'localhost:3000'}`);
  const action = (url.searchParams.get('action') || 'summary').trim();
  const dbName = (url.searchParams.get('db') || 'state.sqlite3').trim();
  const tableName = (url.searchParams.get('table') || 'posted_deals').trim();
  const search = (url.searchParams.get('search') || '').trim().slice(0, 120);
  const limit = Math.min(500, Math.max(10, Number(url.searchParams.get('limit')) || 100));

  // 1. Direct Binary SQLite File Download
  if (action === 'download') {
    const dbPath = ALLOWED_DBS[dbName];
    if (!dbPath || !fs.existsSync(dbPath)) {
      return res.status(404).json({ error: 'Requested SQLite database file not found' });
    }
    res.setHeader('Content-Type', 'application/vnd.sqlite3');
    res.setHeader('Content-Disposition', `attachment; filename="bharatbazaro-${dbName}"`);
    return fs.createReadStream(dbPath).pipe(res);
  }

  // 2. Summary Overview across SQLite DBs + JSON feeds + Click Telemetry
  if (action === 'summary') {
    const out = {
      databases: {},
      json_feeds: {},
      clicks_summary: { total_clicks: 0, by_subtag: [], top_asins: [], recent_clicks: [] },
      revenue_10l_plan: {
        target_90d_inr: 1000000,
        target_daily_inr: 11111,
        high_payout_anchors: 0,
        cookie_magnets: 0,
        avg_anchor_payout_inr: 0,
        daily_anchor_orders_needed: 25,
        top_payout_deals: [],
      },
    };

    // Optional SQLite inspection when local DB files and python3 are available
    const hasAnyDb = Object.values(ALLOWED_DBS).some((p) => fs.existsSync(p));
    if (hasAnyDb) {
      try {
        const pySummary = `
import json, os, sqlite3, sys
data_dir = sys.argv[1]
out = {"databases": {}, "clicks_summary": None}
for db_name in ["state.sqlite3", "deals.db"]:
    p = os.path.join(data_dir, db_name)
    if not os.path.exists(p):
        continue
    size_kb = round(os.path.getsize(p) / 1024.0, 1)
    conn = sqlite3.connect(p)
    cur = conn.cursor()
    tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()]
    t_info = []
    for t in tables:
        cnt = cur.execute(f"SELECT COUNT(*) FROM [{t}]").fetchone()[0]
        cols = [c[1] for c in cur.execute(f"PRAGMA table_info([{t}])").fetchall()]
        t_info.append({"name": t, "row_count": cnt, "columns": cols})
    out["databases"][db_name] = {"size_kb": size_kb, "tables": t_info}
    if db_name == "state.sqlite3" and "click_telemetry" in tables:
        total = cur.execute("SELECT COUNT(*) FROM click_telemetry").fetchone()[0]
        by_sub = cur.execute("SELECT subtag, COUNT(*) as c FROM click_telemetry GROUP BY subtag ORDER BY c DESC LIMIT 12").fetchall()
        top_a = cur.execute("SELECT asin, COUNT(*) as c FROM click_telemetry WHERE asin != '' GROUP BY asin ORDER BY c DESC LIMIT 12").fetchall()
        rec = cur.execute("SELECT id, asin, channel, subtag, device, referrer, created_at FROM click_telemetry ORDER BY id DESC LIMIT 30").fetchall()
        out["clicks_summary"] = {
            "total_clicks": total,
            "by_subtag": [{"subtag": r[0] or "bb-general", "count": r[1]} for r in by_sub],
            "top_asins": [{"asin": r[0], "count": r[1]} for r in top_a],
            "recent_clicks": [
                {"id": r[0], "asin": r[1], "channel": r[2], "subtag": r[3], "device": r[4], "referrer": r[5], "created_at": r[6]}
                for r in rec
            ]
        }
    conn.close()
print(json.dumps(out))
`.trim();
        const stdout = execFileSync('python3', ['-c', pySummary, DATA_DIR], {
          encoding: 'utf-8',
          timeout: 6000,
        });
        const parsedPy = JSON.parse(stdout);
        out.databases = parsedPy.databases || {};
        if (parsedPy.clicks_summary) {
          out.clicks_summary = parsedPy.clicks_summary;
        }
      } catch (_) {
        // Gracefully skip SQLite when python3 or DB binary is unavailable in serverless
      }
    }

    // Pure Node.js JSON feed & 10-Lakh catalog payout audit
    for (const jf of ['live_deals.json', 'image_cache.json', 'deals.json', 'stats.json', 'health.json']) {
      const jp = path.join(DATA_DIR, jf);
      if (!fs.existsSync(jp)) continue;
      try {
        const stat = fs.statSync(jp);
        const d = JSON.parse(fs.readFileSync(jp, 'utf8'));
        const cnt = Array.isArray(d) ? d.length : (d && typeof d === 'object' ? Object.keys(d).length : 1);
        out.json_feeds[jf] = { count: cnt, size_kb: Math.round((stat.size / 1024) * 10) / 10 };

        if (jf === 'live_deals.json' && Array.isArray(d)) {
          const anchors = [];
          let magnets = 0;
          for (const item of d) {
            if (!item || typeof item !== 'object' || item.expired || item.price_spiked) continue;
            const price = Number(item.effective_price || item.list_price || 0);
            if (!Number.isFinite(price) || price <= 0) continue;
            const cat = String(item.category || '').toLowerCase();
            const title = String(item.title || '').toLowerCase();
            const combined = `${cat} ${title}`;
            let rate = 0.06;
            let cap = 1500;
            if (/(fashion|shoe|sneaker|footwear|bag|beauty|skincare|perfume|grooming|personal care)/.test(combined)) {
              rate = 0.08;
              cap = 1000;
            } else if (/(earbuds|headphone|speaker|smartwatch|mouse|keyboard)/.test(combined)) {
              rate = 0.015;
              cap = 1500;
            } else if (cat.includes('grocery')) {
              rate = 0.05;
              cap = 400;
            }
            const payout = Math.round(Math.min(price * rate, cap));
            if (payout >= 150) {
              anchors.push({
                asin: item.asin,
                title: String(item.title || '').slice(0, 68),
                price: Math.round(price),
                rate_pct: Math.round(rate * 1000) / 10,
                payout_inr: payout,
              });
            } else if (price <= 499) {
              magnets++;
            }
          }
          anchors.sort((a, b) => b.payout_inr - a.payout_inr);
          const avgAnchor = anchors.length
            ? Math.round(anchors.reduce((s, x) => s + x.payout_inr, 0) / anchors.length)
            : 380;
          out.revenue_10l_plan = {
            target_90d_inr: 1000000,
            target_daily_inr: 11111,
            high_payout_anchors: anchors.length,
            cookie_magnets: magnets,
            avg_anchor_payout_inr: avgAnchor,
            daily_anchor_orders_needed: Math.max(1, Math.round(11111 / Math.max(avgAnchor, 150))),
            top_payout_deals: anchors.slice(0, 8),
          };
        }
      } catch (_) {}
    }

    // Fallback to click_log.json when SQLite click_telemetry is unavailable
    const clickLogPath = path.join(DATA_DIR, 'click_log.json');
    if (out.clicks_summary.total_clicks === 0 && fs.existsSync(clickLogPath)) {
      try {
        const logs = JSON.parse(fs.readFileSync(clickLogPath, 'utf8'));
        if (Array.isArray(logs) && logs.length > 0) {
          const subMap = new Map();
          const asinMap = new Map();
          for (const row of logs) {
            const sub = String(row.subtag || 'bb-general');
            const asin = String(row.asin || '');
            subMap.set(sub, (subMap.get(sub) || 0) + 1);
            if (asin) asinMap.set(asin, (asinMap.get(asin) || 0) + 1);
          }
          out.clicks_summary = {
            total_clicks: logs.length,
            by_subtag: [...subMap.entries()].map(([subtag, count]) => ({ subtag, count })).sort((a, b) => b.count - a.count).slice(0, 12),
            top_asins: [...asinMap.entries()].map(([asin, count]) => ({ asin, count })).sort((a, b) => b.count - a.count).slice(0, 12),
            recent_clicks: logs.slice(-30).reverse(),
          };
        }
      } catch (_) {}
    }

    return res.status(200).json(out);
  }

  // 3. Query Specific SQLite Table or Export CSV
  if (action === 'table' || action === 'export_csv') {
    const dbPath = ALLOWED_DBS[dbName];
    if (!dbPath || !fs.existsSync(dbPath)) {
      return res.status(404).json({ error: 'Database not found' });
    }
    if (!/^[a-zA-Z0-9_]+$/.test(tableName)) {
      return res.status(400).json({ error: 'Invalid table name' });
    }

    try {
      const pyTable = `
import csv, io, json, sqlite3, sys
db_path, table_name, search_q, limit_str, mode = sys.argv[1:6]
limit_val = int(limit_str)
conn = sqlite3.connect(db_path)
cur = conn.cursor()

tables = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
if table_name not in tables:
    print(json.dumps({"error": f"Table {table_name} not found"}))
    sys.exit(0)

cols = [c[1] for c in cur.execute(f"PRAGMA table_info([{table_name}])").fetchall()]
total_rows = cur.execute(f"SELECT COUNT(*) FROM [{table_name}]").fetchone()[0]

params = []
where_sql = ""
if search_q:
    like_clauses = [f"CAST([{c}] AS TEXT) LIKE ?" for c in cols]
    where_sql = "WHERE " + " OR ".join(like_clauses)
    params = [f"%{search_q}%"] * len(cols)

order_col = cols[0] if cols else "rowid"
for pref in ["last_verified_at", "posted_at", "created_at", "seen_at", "id"]:
    if pref in cols:
        order_col = pref
        break

sql = f"SELECT * FROM [{table_name}] {where_sql} ORDER BY [{order_col}] DESC LIMIT ?"
rows = cur.execute(sql, params + [limit_val]).fetchall()
conn.close()

if mode == "export_csv":
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(cols)
    for r in rows:
        writer.writerow(r)
    print(buf.getvalue())
else:
    dict_rows = [dict(zip(cols, r)) for r in rows]
    print(json.dumps({
        "db": db_path.split("/")[-1],
        "table": table_name,
        "columns": cols,
        "total_rows": total_rows,
        "returned_rows": len(dict_rows),
        "rows": dict_rows
    }))
`.trim();

      const stdout = execFileSync(
        'python3',
        ['-c', pyTable, dbPath, tableName, search, String(limit), action],
        { encoding: 'utf-8', timeout: 6000, maxBuffer: 10 * 1024 * 1024 }
      );

      if (action === 'export_csv') {
        res.setHeader('Content-Type', 'text/csv; charset=utf-8');
        res.setHeader('Content-Disposition', `attachment; filename="${dbName}-${tableName}.csv"`);
        return res.status(200).send(stdout);
      }

      return res.status(200).json(JSON.parse(stdout));
    } catch (err) {
      return res.status(500).json({ error: 'Failed to query SQLite table', detail: err?.message });
    }
  }

  return res.status(400).json({ error: 'Unsupported action' });
}
