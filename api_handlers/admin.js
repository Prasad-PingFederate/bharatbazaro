/**
 * api_handlers/admin.js
 * Admin authentication, 90-day goal tracker, earnings log, and telemetry metrics (/api/admin).
 */

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import {
  checkLoginRateLimit,
  clearFailedLogins,
  computeGoalProgress,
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
  writeAdminState,
} from '../utils/admin_auth.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const LIVE_DEALS_PATH = path.join(ROOT_DIR, 'data', 'live_deals.json');
const CLICK_LOG_PATH = path.join(ROOT_DIR, 'data', 'click_log.json');
const STATE_DB_PATH = path.join(ROOT_DIR, 'data', 'state.sqlite3');
const COMMISSION_CFG_PATH = path.join(ROOT_DIR, 'dealbot', 'commission_config.json');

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

function loadCommissionConfig() {
  try {
    if (fs.existsSync(COMMISSION_CFG_PATH)) {
      return JSON.parse(fs.readFileSync(COMMISSION_CFG_PATH, 'utf8'));
    }
  } catch {
    // ignore
  }
  return { categories: { default: { rate: 0.03, cap_inr: 1000 } } };
}

function estimateDealPayout(deal, cfg) {
  const price = Number(deal?.effective_price || deal?.list_price || 0);
  if (!price || price <= 0) return { rate: 0, payout: 0 };
  const catText = `${deal?.category || ''} ${deal?.title || ''}`.toLowerCase();
  const categories = cfg?.categories || {};
  let best = categories.default || { rate: 0.03, cap_inr: 1000 };
  for (const [key, spec] of Object.entries(categories)) {
    if (key !== 'default' && catText.includes(key.replace(/_/g, ' '))) {
      best = spec;
      break;
    }
  }
  const rate = Number(best.rate || 0.03);
  const cap = Number(best.cap_inr || 1000);
  const payout = Math.min(cap, Math.round(price * rate));
  return { rate, payout };
}

function computeCatalogMetrics(goal) {
  const cfg = loadCommissionConfig();
  let deals = [];
  try {
    if (fs.existsSync(LIVE_DEALS_PATH)) {
      const parsed = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
      if (Array.isArray(parsed)) deals = parsed;
    }
  } catch {
    deals = [];
  }

  const active = deals.filter((d) => d && !d.expired && !d.price_spiked && Number(d.effective_price || d.list_price) > 0);
  const anchors = [];
  let cookieMagnets = 0;

  for (const d of active) {
    const price = Number(d.effective_price || d.list_price || 0);
    if (price <= 499) cookieMagnets += 1;
    const { payout } = estimateDealPayout(d, cfg);
    if (payout >= 150) anchors.push(payout);
  }

  const avgAnchor = anchors.length > 0
    ? Math.round(anchors.reduce((a, b) => a + b, 0) / anchors.length)
    : 250;
  const dailyTarget = Math.max(100, Number(goal?.daily_target_inr) || 11111);
  const dailyOrdersNeeded = Math.max(1, Math.ceil(dailyTarget / Math.max(1, avgAnchor)));

  return {
    high_payout_anchors: anchors.length,
    avg_anchor_payout_inr: avgAnchor,
    cookie_magnets: cookieMagnets,
    daily_anchor_orders_needed: dailyOrdersNeeded,
  };
}

function readSqliteCounts() {
  return new Promise((resolve) => {
    if (!fs.existsSync(STATE_DB_PATH)) {
      return resolve({ postedDealsCount: 0, clickRows: [] });
    }
    const py = `
import json, sqlite3, sys
conn = sqlite3.connect(sys.argv[1], timeout=3)
posted = 0
try:
    posted = conn.execute("SELECT COUNT(*) FROM posted_deals").fetchone()[0]
except Exception:
    pass
clicks = []
try:
    for r in conn.execute("SELECT asin, channel, subtag, created_at FROM click_telemetry ORDER BY id DESC LIMIT 1000"):
        clicks.append({"asin": r[0], "channel": r[1], "subtag": r[2], "created_at": r[3]})
except Exception:
    pass
conn.close()
print(json.dumps({"postedDealsCount": posted, "clickRows": clicks}))
`.trim();

    execFile('python3', ['-c', py, STATE_DB_PATH], { timeout: 3000 }, (err, stdout) => {
      if (err) return resolve({ postedDealsCount: 0, clickRows: [] });
      try {
        resolve(JSON.parse(stdout.trim()));
      } catch {
        resolve({ postedDealsCount: 0, clickRows: [] });
      }
    });
  });
}

async function computeTelemetry() {
  const { postedDealsCount, clickRows } = await readSqliteCounts();
  let jsonClicks = [];
  try {
    if (fs.existsSync(CLICK_LOG_PATH)) {
      const parsed = JSON.parse(fs.readFileSync(CLICK_LOG_PATH, 'utf8'));
      if (Array.isArray(parsed)) jsonClicks = parsed;
    }
  } catch {
    jsonClicks = [];
  }

  const allEvents = jsonClicks.length >= clickRows.length ? jsonClicks : clickRows;
  const cutoffSec = Math.floor(Date.now() / 1000) - 86400;
  let clicks24h = 0;
  const channelMap = new Map();
  const subtagMap = new Map();

  for (const ev of allEvents) {
    const ts = Number(ev.created_at) || (ev.timestamp ? Math.floor(Date.parse(ev.timestamp) / 1000) : 0);
    if (ts >= cutoffSec) clicks24h += 1;
    const ch = String(ev.channel || 'web').trim() || 'web';
    const st = String(ev.subtag || 'bb-general').trim() || 'bb-general';
    channelMap.set(ch, (channelMap.get(ch) || 0) + 1);
    subtagMap.set(st, (subtagMap.get(st) || 0) + 1);
  }

  const byChannel = [...channelMap.entries()]
    .map(([channel, count]) => ({ channel, count }))
    .sort((a, b) => b.count - a.count);
  const bySubtag = [...subtagMap.entries()]
    .map(([subtag, count]) => ({ subtag, count }))
    .sort((a, b) => b.count - a.count);

  return {
    total_clicks: allEvents.length,
    clicks_24h: clicks24h,
    posted_deals_count: postedDealsCount,
    by_channel: byChannel,
    by_subtag: bySubtag,
  };
}

export default async function handler(req, res) {
  setRestrictedAdminHeaders(req, res);

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const action = String(req.query?.action || 'status').trim().toLowerCase();
  const state = readAdminState();

  if (action === 'status' && req.method === 'GET') {
    return res.status(200).json({
      ok: true,
      envPasscodeConfigured: hasEnvPasscode(),
      adminClaimed: Boolean(state.admin.passwordHash),
      adminEmail: state.admin.email || 'prasadpc2512@gmail.com',
    });
  }

  if (action === 'claim' && req.method === 'POST') {
    if (hasEnvPasscode() || state.admin.passwordHash) {
      return res.status(409).json({ ok: false, error: 'Admin access is already configured. Please sign in.' });
    }
    const body = parseBody(req);
    const email = String(body.email || state.admin.email || '').trim();
    const password = String(body.password || '');
    if (password.length < 8) {
      return res.status(400).json({ ok: false, error: 'Password must be at least 8 characters.' });
    }
    if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
      return res.status(400).json({ ok: false, error: 'Enter a valid admin email address.' });
    }

    state.admin.email = email || state.admin.email;
    state.admin.passwordHash = hashPassword(password);
    state.admin.claimedAt = new Date().toISOString();
    writeAdminState(state);

    const token = issueSessionToken(state);
    return res.status(200).json({ ok: true, token, adminEmail: state.admin.email });
  }

  if (action === 'login' && req.method === 'POST') {
    const ip = getClientIp(req);
    const rate = checkLoginRateLimit(ip);
    if (!rate.allowed) {
      return res.status(429).json({
        ok: false,
        error: `Too many login attempts. Retry in ${rate.retrySec}s.`,
      });
    }

    const body = parseBody(req);
    const password = String(body.password || '');
    let valid = false;

    if (hasEnvPasscode()) {
      valid = verifyEnvPasscode(password);
    }
    if (!valid && state.admin.passwordHash) {
      valid = verifyPasswordHash(password, state.admin.passwordHash);
    }

    if (!valid) {
      recordFailedLogin(ip);
      return res.status(401).json({ ok: false, error: 'Invalid admin passcode.' });
    }

    clearFailedLogins(ip);
    const token = issueSessionToken(state);
    return res.status(200).json({ ok: true, token, adminEmail: state.admin.email });
  }

  // All remaining actions require a valid admin session token
  const session = requireAdmin(req, res);
  if (!session) return undefined;

  if (action === 'metrics' && req.method === 'GET') {
    const goal = computeGoalProgress(state.goal);
    const catalog = computeCatalogMetrics(goal);
    const telemetry = await computeTelemetry();
    return res.status(200).json({
      ok: true,
      adminEmail: session.email || state.admin.email,
      goal,
      catalog,
      telemetry,
    });
  }

  if (action === 'log_earnings' && req.method === 'POST') {
    const body = parseBody(req);
    const amount = Number(body.amount_inr);
    if (!Number.isFinite(amount) || amount <= 0 || amount > 100000000) {
      return res.status(400).json({ ok: false, error: 'Amount must be a positive INR number.' });
    }
    const source = String(body.source || 'Amazon Associates').trim().slice(0, 60);
    const date = /^\d{4}-\d{2}-\d{2}$/.test(String(body.date || ''))
      ? String(body.date)
      : getIstDateString();
    const note = String(body.note || '').trim().slice(0, 180);

    const entry = {
      id: `earn_${crypto.randomBytes(6).toString('hex')}`,
      amount_inr: Math.round(amount),
      source,
      date,
      note,
      created_at: new Date().toISOString(),
    };

    state.goal.entries = [entry, ...(Array.isArray(state.goal.entries) ? state.goal.entries : [])].slice(0, 200);
    state.goal.earned_inr = state.goal.entries.reduce((s, e) => s + (Number(e.amount_inr) || 0), 0);
    writeAdminState(state);

    return res.status(200).json({ ok: true, entry, goal: computeGoalProgress(state.goal) });
  }

  if (action === 'update_goal' && req.method === 'POST') {
    const body = parseBody(req);
    const targetInr = Number(body.target_inr);
    const durationDays = Number(body.duration_days);
    const startDate = String(body.start_date || '').trim();

    if (!Number.isFinite(targetInr) || targetInr < 1000 || targetInr > 1000000000) {
      return res.status(400).json({ ok: false, error: 'Target must be at least ₹1,000.' });
    }
    if (!Number.isFinite(durationDays) || durationDays < 7 || durationDays > 365) {
      return res.status(400).json({ ok: false, error: 'Duration must be between 7 and 365 days.' });
    }
    if (startDate && !/^\d{4}-\d{2}-\d{2}$/.test(startDate)) {
      return res.status(400).json({ ok: false, error: 'Start date must be YYYY-MM-DD.' });
    }

    state.goal.target_inr = Math.round(targetInr);
    state.goal.duration_days = Math.round(durationDays);
    if (startDate) state.goal.start_date = startDate;
    writeAdminState(state);

    return res.status(200).json({ ok: true, goal: computeGoalProgress(state.goal) });
  }

  if (action === 'delete_entry' && req.method === 'DELETE') {
    const id = String(req.query?.id || '').trim();
    if (!id) {
      return res.status(400).json({ ok: false, error: 'Missing entry id.' });
    }
    const prev = Array.isArray(state.goal.entries) ? state.goal.entries : [];
    const next = prev.filter((e) => e.id !== id);
    if (next.length === prev.length) {
      return res.status(404).json({ ok: false, error: 'Earnings entry not found.' });
    }
    state.goal.entries = next;
    state.goal.earned_inr = next.reduce((s, e) => s + (Number(e.amount_inr) || 0), 0);
    writeAdminState(state);

    return res.status(200).json({ ok: true, goal: computeGoalProgress(state.goal) });
  }

  return res.status(400).json({ ok: false, error: `Unsupported action or method: ${req.method} ${action}` });
}
