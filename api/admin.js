import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import {
  checkLoginRateLimit,
  clearFailedLogins,
  computeGoalProgress,
  extractBearerToken,
  getIstDateString,
  hasEnvPasscode,
  hashPassword,
  issueSessionToken,
  readAdminState,
  recordFailedLogin,
  requireAdmin,
  setRestrictedAdminHeaders,
  verifyEnvPasscode,
  verifyPasswordHash,
  verifySessionToken,
  writeAdminState,
} from '../utils/admin_auth.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const DATA_DIR = path.join(ROOT_DIR, 'data');

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

function parseBody(req) {
  if (!req.body) return {};
  if (typeof req.body === 'string') {
    try {
      return JSON.parse(req.body || '{}');
    } catch {
      return {};
    }
  }
  return typeof req.body === 'object' ? req.body : {};
}

function getClientIp(req) {
  const fwd = req.headers?.['x-forwarded-for'];
  if (typeof fwd === 'string' && fwd.trim()) {
    return fwd.split(',')[0].trim();
  }
  return req.socket?.remoteAddress || 'unknown';
}

function loadAdminCatalogAndTelemetry() {
  const result = {
    catalog: {
      total_live_deals: 0,
      high_payout_anchors: 0,
      cookie_magnets: 0,
      avg_anchor_payout_inr: 0,
      daily_anchor_orders_needed: 25,
      top_payout_deals: [],
    },
    telemetry: {
      total_clicks: 0,
      clicks_24h: 0,
      posted_deals_count: 0,
      by_channel: [],
      by_subtag: [],
      top_asins: [],
      recent_clicks: [],
    },
  };

  // 1. Live Deals Payout Audit
  const liveDealsPath = path.join(DATA_DIR, 'live_deals.json');
  if (fs.existsSync(liveDealsPath)) {
    try {
      const deals = JSON.parse(fs.readFileSync(liveDealsPath, 'utf8'));
      if (Array.isArray(deals)) {
        const anchors = [];
        let magnets = 0;
        let activeCount = 0;
        for (const item of deals) {
          if (!item || typeof item !== 'object' || item.expired || item.price_spiked) continue;
          const price = Number(item.effective_price || item.list_price || 0);
          if (!Number.isFinite(price) || price <= 0) continue;
          activeCount++;
          const cat = String(item.category || '').toLowerCase();
          const title = String(item.title || '').toLowerCase();
          const combined = `${cat} ${title}`;

          let rate = 0.06;
          let cap = 1500;
          if (/(fashion|shoe|sneaker|footwear|bag|beauty|skincare|perfume|grooming|personal care)/.test(combined)) {
            rate = 0.08;
            cap = 1000;
          } else if (/(earbuds|headphone|speaker|smartwatch|mouse|keyboard|audio)/.test(combined)) {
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
              title: String(item.title || '').slice(0, 72),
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

        result.catalog = {
          total_live_deals: activeCount,
          high_payout_anchors: anchors.length,
          cookie_magnets: magnets,
          avg_anchor_payout_inr: avgAnchor,
          daily_anchor_orders_needed: Math.max(1, Math.ceil(11111 / Math.max(avgAnchor, 150))),
          top_payout_deals: anchors.slice(0, 8),
        };
      }
    } catch (_) {}
  }

  // 2. SQLite Telemetry & Posted Deals
  const stateDbPath = path.join(DATA_DIR, 'state.sqlite3');
  if (fs.existsSync(stateDbPath)) {
    try {
      const pyScript = `
import json, sqlite3, sys, time
db_path = sys.argv[1]
out = {"total_clicks": 0, "clicks_24h": 0, "posted_deals_count": 0, "by_channel": [], "by_subtag": [], "top_asins": [], "recent_clicks": []}
conn = sqlite3.connect(db_path, timeout=3)
cur = conn.cursor()
tables = {r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
if "posted_deals" in tables:
    out["posted_deals_count"] = cur.execute("SELECT COUNT(*) FROM posted_deals").fetchone()[0]
if "click_telemetry" in tables:
    cutoff = time.time() - 86400
    out["total_clicks"] = cur.execute("SELECT COUNT(*) FROM click_telemetry").fetchone()[0]
    out["clicks_24h"] = cur.execute("SELECT COUNT(*) FROM click_telemetry WHERE created_at >= ?", (cutoff,)).fetchone()[0]
    by_ch = cur.execute("SELECT channel, COUNT(*) as c FROM click_telemetry GROUP BY channel ORDER BY c DESC LIMIT 10").fetchall()
    by_sub = cur.execute("SELECT subtag, COUNT(*) as c FROM click_telemetry GROUP BY subtag ORDER BY c DESC LIMIT 10").fetchall()
    top_a = cur.execute("SELECT asin, COUNT(*) as c FROM click_telemetry WHERE asin != '' GROUP BY asin ORDER BY c DESC LIMIT 10").fetchall()
    rec = cur.execute("SELECT asin, channel, subtag, device, created_at FROM click_telemetry ORDER BY id DESC LIMIT 15").fetchall()
    out["by_channel"] = [{"channel": r[0] or "web", "count": r[1]} for r in by_ch]
    out["by_subtag"] = [{"subtag": r[0] or "bb-general", "count": r[1]} for r in by_sub]
    out["top_asins"] = [{"asin": r[0], "count": r[1]} for r in top_a]
    out["recent_clicks"] = [{"asin": r[0], "channel": r[1], "subtag": r[2], "device": r[3], "created_at": r[4]} for r in rec]
conn.close()
print(json.dumps(out))
`.trim();
      const stdout = execFileSync('python3', ['-c', pyScript, stateDbPath], {
        encoding: 'utf-8',
        timeout: 4000,
      });
      result.telemetry = JSON.parse(stdout);
    } catch (_) {}
  }

  // Fallback/supplement with click_log.json if SQLite clicks are empty
  const clickLogPath = path.join(DATA_DIR, 'click_log.json');
  if (result.telemetry.total_clicks === 0 && fs.existsSync(clickLogPath)) {
    try {
      const logs = JSON.parse(fs.readFileSync(clickLogPath, 'utf8'));
      if (Array.isArray(logs) && logs.length > 0) {
        const cutoff = Math.floor(Date.now() / 1000) - 86400;
        const chMap = new Map();
        const subMap = new Map();
        const asinMap = new Map();
        let last24h = 0;
        for (const row of logs) {
          if ((Number(row.created_at) || 0) >= cutoff) last24h++;
          const ch = String(row.channel || 'web');
          const sub = String(row.subtag || 'bb-general');
          const asin = String(row.asin || '');
          chMap.set(ch, (chMap.get(ch) || 0) + 1);
          subMap.set(sub, (subMap.get(sub) || 0) + 1);
          if (asin) asinMap.set(asin, (asinMap.get(asin) || 0) + 1);
        }
        result.telemetry.total_clicks = logs.length;
        result.telemetry.clicks_24h = last24h;
        result.telemetry.by_channel = [...chMap.entries()].map(([channel, count]) => ({ channel, count })).sort((a, b) => b.count - a.count).slice(0, 10);
        result.telemetry.by_subtag = [...subMap.entries()].map(([subtag, count]) => ({ subtag, count })).sort((a, b) => b.count - a.count).slice(0, 10);
        result.telemetry.top_asins = [...asinMap.entries()].map(([asin, count]) => ({ asin, count })).sort((a, b) => b.count - a.count).slice(0, 10);
      }
    } catch (_) {}
  }

  return result;
}

export default async function handler(req, res) {
  setRestrictedAdminHeaders(req, res);

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const url = new URL(req.url, `http://${req.headers.host || 'localhost:3000'}`);
  const action = (url.searchParams.get('action') || 'status').trim();

  // 1. Public Status Check (returns NO sensitive data)
  if (req.method === 'GET' && action === 'status') {
    const state = readAdminState();
    const token = extractBearerToken(req);
    const session = verifySessionToken(token);
    return res.status(200).json({
      ok: true,
      envPasscodeConfigured: hasEnvPasscode(),
      adminClaimed: Boolean(state.admin.passwordHash),
      authenticated: Boolean(session),
      adminEmail: session ? session.email : undefined,
    });
  }

  // 2. First-Run Admin Claim (only when ADMIN_PASSCODE env is unset AND no passwordHash exists yet)
  if (req.method === 'POST' && action === 'claim') {
    if (hasEnvPasscode()) {
      return res.status(403).json({ ok: false, error: 'Admin passcode is configured in server environment.' });
    }
    const state = readAdminState();
    if (state.admin.passwordHash) {
      return res.status(403).json({ ok: false, error: 'Admin access has already been claimed. Please sign in.' });
    }

    const body = parseBody(req);
    const password = String(body.password || '');
    const rawEmail = String(body.email || state.admin.email || 'prasadpc2512@gmail.com').trim();

    if (password.length < 8 || password.length > 128) {
      return res.status(400).json({ ok: false, error: 'Choose an admin password between 8 and 128 characters.' });
    }
    if (!EMAIL_RE.test(rawEmail)) {
      return res.status(400).json({ ok: false, error: 'Please enter a valid admin email address.' });
    }

    state.admin.email = rawEmail;
    state.admin.passwordHash = hashPassword(password);
    state.admin.claimedAt = new Date().toISOString();
    state.admin.tokenVersion = (state.admin.tokenVersion || 1) + 1;
    writeAdminState(state);

    const token = issueSessionToken(state);
    return res.status(200).json({
      ok: true,
      token,
      adminEmail: state.admin.email,
      expiresIn: 43200,
    });
  }

  // 3. Admin Login
  if (req.method === 'POST' && action === 'login') {
    const ip = getClientIp(req);
    const rate = checkLoginRateLimit(ip);
    if (!rate.allowed) {
      return res.status(429).json({
        ok: false,
        error: `Too many failed attempts. Try again in ${rate.retrySec}s.`,
      });
    }

    const body = parseBody(req);
    const password = String(body.password || '');
    if (!password) {
      return res.status(400).json({ ok: false, error: 'Admin passcode is required.' });
    }

    const state = readAdminState();
    let valid = false;
    if (hasEnvPasscode()) {
      valid = verifyEnvPasscode(password);
    } else if (state.admin.passwordHash) {
      valid = verifyPasswordHash(password, state.admin.passwordHash);
    } else {
      return res.status(409).json({ ok: false, error: 'Admin access not initialized yet. Claim admin access first.' });
    }

    if (!valid) {
      recordFailedLogin(ip);
      return res.status(401).json({ ok: false, error: 'Invalid admin passcode.' });
    }

    clearFailedLogins(ip);
    const token = issueSessionToken(state);
    return res.status(200).json({
      ok: true,
      token,
      adminEmail: state.admin.email,
      expiresIn: 43200,
    });
  }

  // ── ALL ROUTES BELOW REQUIRE ADMIN AUTHENTICATION ───────────────────────────
  const session = requireAdmin(req, res);
  if (!session) return;

  // 4. Fetch Admin Metrics & 90-Day ₹10 Lakh Progress
  if (req.method === 'GET' && action === 'metrics') {
    const state = readAdminState();
    const goal = computeGoalProgress(state.goal);
    const { catalog, telemetry } = loadAdminCatalogAndTelemetry();
    const dailyTarget = goal.daily_target_inr || 11111;
    const avgPayout = catalog.avg_anchor_payout_inr || 380;
    const adjustedDailyOrders = Math.max(1, Math.ceil((goal.required_daily_inr || dailyTarget) / Math.max(avgPayout, 150)));
    catalog.daily_anchor_orders_needed = adjustedDailyOrders;

    return res.status(200).json({
      ok: true,
      adminEmail: session.email,
      goal,
      catalog,
      telemetry,
    });
  }

  // 5. Log Affiliate Earnings Entry
  if (req.method === 'POST' && action === 'log_earnings') {
    const body = parseBody(req);
    const amount = Number(body.amount_inr ?? body.amount);
    if (!Number.isFinite(amount) || amount <= 0 || amount > 10000000) {
      return res.status(400).json({ ok: false, error: 'Amount must be a positive ₹ figure.' });
    }

    const source = String(body.source || 'Amazon Associates').trim().slice(0, 60) || 'Amazon Associates';
    const note = String(body.note || '').trim().slice(0, 140);
    const dateStr = DATE_RE.test(String(body.date || '')) ? String(body.date) : getIstDateString();

    const state = readAdminState();
    const entry = {
      id: `earn_${crypto.randomBytes(6).toString('hex')}`,
      amount_inr: Math.round(amount),
      source,
      note,
      date: dateStr,
      logged_at: new Date().toISOString(),
    };
    state.goal.entries.unshift(entry);
    state.goal.earned_inr = state.goal.entries.reduce((sum, e) => sum + (Number(e.amount_inr) || 0), 0);
    writeAdminState(state);

    return res.status(200).json({
      ok: true,
      entry,
      goal: computeGoalProgress(state.goal),
    });
  }

  // 6. Update Target / Duration / Start Date
  if (req.method === 'POST' && action === 'update_goal') {
    const body = parseBody(req);
    const state = readAdminState();

    if (body.target_inr !== undefined) {
      const target = Number(body.target_inr);
      if (!Number.isFinite(target) || target < 1000 || target > 100000000) {
        return res.status(400).json({ ok: false, error: 'Target must be between ₹1,000 and ₹10,00,00,000.' });
      }
      state.goal.target_inr = Math.round(target);
    }

    if (body.duration_days !== undefined) {
      const days = Number(body.duration_days);
      if (!Number.isFinite(days) || days < 7 || days > 365) {
        return res.status(400).json({ ok: false, error: 'Duration must be between 7 and 365 days.' });
      }
      state.goal.duration_days = Math.round(days);
    }

    if (body.start_date !== undefined) {
      const sd = String(body.start_date || '').trim();
      if (!DATE_RE.test(sd)) {
        return res.status(400).json({ ok: false, error: 'Start date must be YYYY-MM-DD.' });
      }
      state.goal.start_date = sd;
    }

    writeAdminState(state);
    return res.status(200).json({
      ok: true,
      goal: computeGoalProgress(state.goal),
    });
  }

  // 7. Delete Earnings Entry
  if (req.method === 'DELETE' && action === 'delete_entry') {
    const id = String(url.searchParams.get('id') || '').trim();
    if (!id) {
      return res.status(400).json({ ok: false, error: 'Missing entry id.' });
    }
    const state = readAdminState();
    const idx = state.goal.entries.findIndex((e) => e.id === id);
    if (idx === -1) {
      return res.status(404).json({ ok: false, error: 'Earnings entry not found.' });
    }
    state.goal.entries.splice(idx, 1);
    state.goal.earned_inr = state.goal.entries.reduce((sum, e) => sum + (Number(e.amount_inr) || 0), 0);
    writeAdminState(state);

    return res.status(200).json({
      ok: true,
      goal: computeGoalProgress(state.goal),
    });
  }

  return res.status(400).json({ ok: false, error: 'Unsupported admin action.' });
}
