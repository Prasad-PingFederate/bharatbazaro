import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const ALERTS_FILE = path.join(ROOT_DIR, 'data', 'price_alerts.json');
const TMP_ALERTS_FILE = '/tmp/bharatbazaro_price_alerts.json';

const ASIN_RE = /^[A-Z0-9]{10}$/i;
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const TELEGRAM_RE = /^(?:@[a-zA-Z0-9_]{4,32}|-?\d{5,15})$/;
const VALID_CHANNELS = new Set(['browser', 'email', 'telegram']);

function getSecret() {
  const secret = (process.env.ALERT_TOKEN_SECRET || process.env.CRON_SECRET || '').trim();
  return secret || null;
}

export function generateUnsubscribeToken(alertId) {
  const secret = getSecret();
  if (!secret) {
    throw new Error('Price alert token secret is not configured (set ALERT_TOKEN_SECRET or CRON_SECRET).');
  }
  return crypto
    .createHmac('sha256', secret)
    .update(String(alertId || ''))
    .digest('hex')
    .slice(0, 32);
}

export function validatePriceAlertInput(payload = {}) {
  const asin = String(payload.asin || '').trim().toUpperCase();
  if (!ASIN_RE.test(asin)) {
    return { valid: false, error: 'Invalid Amazon ASIN format (expected B0XXXXXXXX).' };
  }

  const targetPrice = Number(payload.targetPrice ?? payload.target_price);
  if (!Number.isFinite(targetPrice) || targetPrice <= 0 || targetPrice > 10000000) {
    return { valid: false, error: 'Target price must be a positive ₹ amount.' };
  }

  const currentPrice = Number(payload.currentPrice ?? payload.current_price ?? 0);
  const channel = String(payload.channel || 'browser').trim().toLowerCase();
  if (!VALID_CHANNELS.has(channel)) {
    return { valid: false, error: 'Channel must be browser, email, or telegram.' };
  }

  const contact = String(payload.contact || '').trim();
  if (channel === 'email' && !EMAIL_RE.test(contact)) {
    return { valid: false, error: 'Please enter a valid email address for email price alerts.' };
  }
  if (channel === 'telegram' && !TELEGRAM_RE.test(contact)) {
    return { valid: false, error: 'Please enter a valid Telegram @username or numeric Chat ID.' };
  }

  const title = String(payload.title || '').trim().slice(0, 180) || `Amazon Product (${asin})`;

  return {
    valid: true,
    sanitized: {
      asin,
      title,
      target_price: Math.round(targetPrice),
      current_price: Number.isFinite(currentPrice) && currentPrice > 0 ? Math.round(currentPrice) : null,
      channel,
      contact: channel === 'browser' ? 'local-browser' : contact,
    },
  };
}

function readAlertsStore(filePath = ALERTS_FILE) {
  const candidates = filePath === ALERTS_FILE ? [TMP_ALERTS_FILE, ALERTS_FILE] : [filePath];
  for (const candidate of candidates) {
    try {
      if (!fs.existsSync(candidate)) continue;
      const raw = fs.readFileSync(candidate, 'utf8');
      const parsed = JSON.parse(raw);
      if (parsed && Array.isArray(parsed.alerts)) {
        return parsed;
      }
    } catch (_err) {
      // try next candidate
    }
  }
  return { updated_at: new Date().toISOString(), alerts: [] };
}

function writeAlertsStore(store, filePath = ALERTS_FILE) {
  store.updated_at = new Date().toISOString();
  const payload = JSON.stringify(store, null, 2);
  try {
    const dir = path.dirname(filePath);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    fs.writeFileSync(filePath, payload, 'utf8');
  } catch (err) {
    if (filePath === ALERTS_FILE) {
      try {
        fs.writeFileSync(TMP_ALERTS_FILE, payload, 'utf8');
        return;
      } catch (_tmpErr) {
        return;
      }
    }
    throw err;
  }
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const store = readAlertsStore();

  if (req.method === 'GET') {
    const { action, id, token, asin, contact } = req.query || {};

    if (action === 'unsubscribe' && id) {
      if (!getSecret()) {
        return res.status(503).json({
          ok: false,
          error: 'Price alert service is unavailable: ALERT_TOKEN_SECRET or CRON_SECRET is not configured.',
        });
      }
      const expected = generateUnsubscribeToken(id);
      const tokenBuf = Buffer.from(String(token || ''), 'utf8');
      const expectedBuf = Buffer.from(expected, 'utf8');
      if (!token || tokenBuf.length !== expectedBuf.length || !crypto.timingSafeEqual(tokenBuf, expectedBuf)) {
        return res.status(403).json({ ok: false, error: 'Invalid unsubscribe token.' });
      }
      const idx = store.alerts.findIndex((a) => a.id === id);
      if (idx !== -1) {
        store.alerts[idx].status = 'unsubscribed';
        store.alerts[idx].unsubscribed_at = new Date().toISOString();
        writeAlertsStore(store);
      }
      res.setHeader('Content-Type', 'text/html; charset=utf-8');
      return res.status(200).send(`<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Unsubscribed — BharatBazaro Price Alerts</title></head>
<body style="font-family:system-ui,sans-serif;background:#0f172a;color:#f8fafc;padding:40px;text-align:center;">
  <div style="max-width:480px;margin:0 auto;background:#1e293b;padding:28px;border-radius:16px;border:1px solid rgba(255,255,255,0.1);">
    <h1 style="color:#10b981;margin-top:0;">✓ Price Alert Unsubscribed</h1>
    <p>You will no longer receive price drop notifications for this product.</p>
    <p style="font-size:12px;color:#94a3b8;margin-top:20px;">As an Amazon Associate I earn from qualifying purchases.</p>
    <a href="/" style="display:inline-block;margin-top:12px;color:#38bdf8;font-weight:700;text-decoration:none;">← Return to BharatBazaro</a>
  </div>
</body></html>`);
    }

    let results = store.alerts.filter((a) => a.status === 'active');
    if (asin) {
      const normAsin = String(asin).trim().toUpperCase();
      results = results.filter((a) => a.asin === normAsin);
    }
    if (contact) {
      const normContact = String(contact).trim().toLowerCase();
      results = results.filter((a) => String(a.contact || '').toLowerCase() === normContact);
    }

    const publicAlerts = results.slice(0, 100).map((a) => ({
      id: a.id,
      asin: a.asin,
      title: a.title,
      target_price: a.target_price,
      current_price: a.current_price,
      channel: a.channel,
      status: a.status,
      created_at: a.created_at,
    }));

    return res.status(200).json({
      ok: true,
      count: publicAlerts.length,
      alerts: publicAlerts,
      disclosure: 'As an Amazon Associate I earn from qualifying purchases.',
    });
  }

  if (req.method === 'POST') {
    if (!getSecret()) {
      return res.status(503).json({
        ok: false,
        error: 'Price alert service is unavailable: ALERT_TOKEN_SECRET or CRON_SECRET is not configured.',
      });
    }
    let body = {};
    try {
      if (Buffer.isBuffer(req.body)) {
        body = JSON.parse(req.body.toString('utf8') || '{}');
      } else if (typeof req.body === 'string') {
        body = JSON.parse(req.body || '{}');
      } else if (req.body && typeof req.body === 'object') {
        body = req.body;
      }
    } catch (_parseErr) {
      return res.status(400).json({ ok: false, error: 'Invalid JSON request payload.' });
    }
    const validation = validatePriceAlertInput(body);
    if (!validation.valid) {
      return res.status(400).json({ ok: false, error: validation.error });
    }

    const { asin, title, target_price, current_price, channel, contact } = validation.sanitized;
    const dedupeKey = `${asin}::${channel}::${contact.toLowerCase()}`;

    let existing = store.alerts.find((a) => a.dedupe_key === dedupeKey);
    const nowIso = new Date().toISOString();

    if (existing) {
      existing.target_price = target_price;
      existing.current_price = current_price ?? existing.current_price;
      existing.title = title || existing.title;
      existing.status = 'active';
      existing.updated_at = nowIso;
    } else {
      const id = `pa_${crypto.randomBytes(8).toString('hex')}`;
      existing = {
        id,
        dedupe_key: dedupeKey,
        asin,
        title,
        target_price,
        current_price,
        channel,
        contact,
        status: 'active',
        created_at: nowIso,
        updated_at: nowIso,
        last_notified_price: null,
        notified_at: null,
        unsubscribe_token: generateUnsubscribeToken(id),
      };
      store.alerts.push(existing);
    }

    writeAlertsStore(store);

    return res.status(200).json({
      ok: true,
      alert: {
        id: existing.id,
        asin: existing.asin,
        title: existing.title,
        target_price: existing.target_price,
        current_price: existing.current_price,
        channel: existing.channel,
        status: existing.status,
        unsubscribe_url: `/api/price-alerts?action=unsubscribe&id=${encodeURIComponent(existing.id)}&token=${encodeURIComponent(existing.unsubscribe_token)}`,
      },
      disclosure: 'As an Amazon Associate I earn from qualifying purchases.',
    });
  }

  if (req.method === 'DELETE') {
    const body = typeof req.body === 'string' ? JSON.parse(req.body || '{}') : (req.body || {});
    const id = req.query?.id || body.id;
    if (!id) {
      return res.status(400).json({ ok: false, error: 'Missing alert id.' });
    }
    const idx = store.alerts.findIndex((a) => a.id === id);
    if (idx === -1) {
      return res.status(404).json({ ok: false, error: 'Price alert not found.' });
    }
    store.alerts.splice(idx, 1);
    writeAlertsStore(store);
    return res.status(200).json({ ok: true, deleted: id });
  }

  return res.status(405).json({ ok: false, error: 'Method not allowed.' });
}
