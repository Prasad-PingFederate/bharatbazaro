import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const ADMIN_STATE_FILE = path.join(ROOT_DIR, 'data', 'admin_state.json');
const TMP_ADMIN_STATE_FILE = path.join('/tmp', 'bharatbazaro_admin_state.json');

// Ephemeral fallback signing key in memory only if no env secret is set
const RUNTIME_SIGNING_SECRET = crypto.randomBytes(32).toString('hex');
const TOKEN_TTL_SECONDS = 12 * 60 * 60; // 12 hours

// In-memory brute-force protection for login attempts
const loginAttempts = new Map();

function getSigningSecret() {
  if (process.env.ADMIN_SESSION_SECRET) return process.env.ADMIN_SESSION_SECRET;
  if (process.env.ALERT_TOKEN_SECRET) return process.env.ALERT_TOKEN_SECRET;
  if (process.env.INTERNAL_SYNC_SECRET) return process.env.INTERNAL_SYNC_SECRET;
  if (process.env.ADMIN_PASSCODE && process.env.ADMIN_PASSCODE.trim()) {
    return crypto
      .createHmac('sha256', 'bharatbazaro-admin-session-v1')
      .update(process.env.ADMIN_PASSCODE.trim())
      .digest('hex');
  }
  return RUNTIME_SIGNING_SECRET;
}

export function getIstDateString(dateObj = new Date()) {
  const utcMs = dateObj.getTime() + dateObj.getTimezoneOffset() * 60000;
  const ist = new Date(utcMs + 5.5 * 3600000);
  const y = ist.getFullYear();
  const m = String(ist.getMonth() + 1).padStart(2, '0');
  const d = String(ist.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function defaultAdminState() {
  return {
    admin: {
      email: 'prasadpc2512@gmail.com',
      passwordHash: null,
      claimedAt: null,
      tokenVersion: 1,
    },
    goal: {
      target_inr: 1000000,
      duration_days: 90,
      start_date: getIstDateString(),
      earned_inr: 0,
      entries: [],
    },
  };
}

export function readAdminState() {
  const candidates = [TMP_ADMIN_STATE_FILE, ADMIN_STATE_FILE];
  for (const filePath of candidates) {
    try {
      if (fs.existsSync(filePath)) {
        const parsed = JSON.parse(fs.readFileSync(filePath, 'utf8'));
        const def = defaultAdminState();
        return {
          admin: { ...def.admin, ...(parsed.admin || {}) },
          goal: {
            ...def.goal,
            ...(parsed.goal || {}),
            entries: Array.isArray(parsed?.goal?.entries) ? parsed.goal.entries : [],
          },
        };
      }
    } catch (_) {
      // try next candidate
    }
  }
  return defaultAdminState();
}

export function writeAdminState(state) {
  const payload = JSON.stringify(state, null, 2);
  try {
    const dir = path.dirname(ADMIN_STATE_FILE);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }
    const tmpFile = `${ADMIN_STATE_FILE}.${process.pid}.${Date.now()}.tmp`;
    fs.writeFileSync(tmpFile, payload, { encoding: 'utf8', mode: 0o600 });
    fs.renameSync(tmpFile, ADMIN_STATE_FILE);
    return;
  } catch (err) {
    if (err?.code !== 'EROFS' && err?.code !== 'EACCES' && err?.code !== 'EPERM') {
      throw err;
    }
  }
  const tmpFallback = `${TMP_ADMIN_STATE_FILE}.${process.pid}.${Date.now()}.tmp`;
  fs.writeFileSync(tmpFallback, payload, { encoding: 'utf8', mode: 0o600 });
  fs.renameSync(tmpFallback, TMP_ADMIN_STATE_FILE);
}

export function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString('hex');
  const derived = crypto.scryptSync(String(password), salt, 64).toString('hex');
  return `${salt}:${derived}`;
}

export function verifyPasswordHash(password, storedHash) {
  if (!storedHash || typeof storedHash !== 'string' || !storedHash.includes(':')) {
    return false;
  }
  const [salt, keyHex] = storedHash.split(':');
  if (!salt || !keyHex) return false;
  const keyBuf = Buffer.from(keyHex, 'hex');
  const derivedBuf = crypto.scryptSync(String(password), salt, 64);
  if (keyBuf.length !== derivedBuf.length) return false;
  return crypto.timingSafeEqual(keyBuf, derivedBuf);
}

export function verifyEnvPasscode(candidate) {
  const envPass = process.env.ADMIN_PASSCODE;
  if (!envPass || !envPass.trim()) return false;
  const a = crypto.createHash('sha256').update(String(candidate || '')).digest();
  const b = crypto.createHash('sha256').update(String(envPass.trim())).digest();
  return crypto.timingSafeEqual(a, b);
}

export function hasEnvPasscode() {
  return Boolean(process.env.ADMIN_PASSCODE && process.env.ADMIN_PASSCODE.trim().length > 0);
}

export function checkLoginRateLimit(ip) {
  const key = String(ip || 'unknown');
  const now = Date.now();
  const entry = loginAttempts.get(key);
  if (!entry || now - entry.windowStart > 15 * 60 * 1000) {
    return { allowed: true, remaining: 10 };
  }
  if (entry.count >= 10) {
    const retrySec = Math.ceil((entry.windowStart + 15 * 60 * 1000 - now) / 1000);
    return { allowed: false, retrySec };
  }
  return { allowed: true, remaining: 10 - entry.count };
}

export function recordFailedLogin(ip) {
  const key = String(ip || 'unknown');
  const now = Date.now();
  const entry = loginAttempts.get(key);
  if (!entry || now - entry.windowStart > 15 * 60 * 1000) {
    loginAttempts.set(key, { count: 1, windowStart: now });
  } else {
    entry.count += 1;
  }
}

export function clearFailedLogins(ip) {
  loginAttempts.delete(String(ip || 'unknown'));
}

export function issueSessionToken(adminState) {
  const nowSec = Math.floor(Date.now() / 1000);
  const payload = {
    role: 'admin',
    email: adminState.admin.email || 'prasadpc2512@gmail.com',
    ver: adminState.admin.tokenVersion || 1,
    iat: nowSec,
    exp: nowSec + TOKEN_TTL_SECONDS,
  };
  const encodedPayload = Buffer.from(JSON.stringify(payload), 'utf8').toString('base64url');
  const sig = crypto
    .createHmac('sha256', getSigningSecret())
    .update(encodedPayload)
    .digest('base64url');
  return `${encodedPayload}.${sig}`;
}

export function verifySessionToken(token) {
  if (!token || typeof token !== 'string' || !token.includes('.')) {
    return null;
  }
  const parts = token.split('.');
  if (parts.length !== 2) return null;
  const [encodedPayload, providedSig] = parts;
  if (!encodedPayload || !providedSig) return null;

  const expectedSig = crypto
    .createHmac('sha256', getSigningSecret())
    .update(encodedPayload)
    .digest('base64url');

  const a = Buffer.from(providedSig, 'utf8');
  const b = Buffer.from(expectedSig, 'utf8');
  if (a.length !== b.length || !crypto.timingSafeEqual(a, b)) {
    return null;
  }

  try {
    const payload = JSON.parse(Buffer.from(encodedPayload, 'base64url').toString('utf8'));
    const nowSec = Math.floor(Date.now() / 1000);
    if (payload.role !== 'admin' || !payload.exp || payload.exp < nowSec) {
      return null;
    }
    const state = readAdminState();
    if ((payload.ver || 1) !== (state.admin.tokenVersion || 1)) {
      return null;
    }
    return payload;
  } catch (_) {
    return null;
  }
}

export function extractBearerToken(req) {
  const authHeader = req.headers?.authorization || req.headers?.Authorization || '';
  if (typeof authHeader === 'string' && authHeader.toLowerCase().startsWith('bearer ')) {
    return authHeader.slice(7).trim();
  }
  return '';
}

const TRUSTED_ADMIN_ORIGINS = new Set([
  'https://bharatbazaro.com',
  'https://www.bharatbazaro.com',
  'https://admin.bharatbazaro.com',
]);

export function setRestrictedAdminHeaders(req, res) {
  const origin = req.headers?.origin;
  const host = req.headers?.['x-forwarded-host'] || req.headers?.host;
  if (origin) {
    try {
      const originUrl = new URL(origin);
      if ((host && originUrl.host === host) || TRUSTED_ADMIN_ORIGINS.has(originUrl.origin)) {
        res.setHeader('Access-Control-Allow-Origin', originUrl.origin);
      }
    } catch (_) {}
  }
  res.setHeader('Vary', 'Origin, Authorization');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  res.setHeader('Cache-Control', 'no-store, max-age=0');
}

export function verifyAdminApiSecret(candidate) {
  const configured = (process.env.ADMIN_API_SECRET || '').trim();
  if (!configured || !candidate) return false;
  const a = crypto.createHash('sha256').update(String(candidate).trim()).digest();
  const b = crypto.createHash('sha256').update(configured).digest();
  return crypto.timingSafeEqual(a, b);
}

export function requireAdmin(req, res) {
  const token = extractBearerToken(req);
  const session = verifySessionToken(token);
  if (!session) {
    res.status(401).json({ ok: false, error: 'Admin authentication required.' });
    return null;
  }
  return session;
}

export function requireAdminOrApiSecret(req, res) {
  const token = extractBearerToken(req);
  if (verifyAdminApiSecret(token)) {
    return { role: 'api_secret', email: 'automation@bharatbazaro.com' };
  }
  const session = verifySessionToken(token);
  if (session) {
    return session;
  }
  res.status(401).json({ ok: false, error: 'Unauthorized: valid admin session or ADMIN_API_SECRET required.' });
  return null;
}

export function computeGoalProgress(goal) {
  const targetInr = Math.max(1000, Number(goal.target_inr) || 1000000);
  const durationDays = Math.min(365, Math.max(7, Math.round(Number(goal.duration_days) || 90)));
  const startStr = /^\d{4}-\d{2}-\d{2}$/.test(String(goal.start_date || ''))
    ? String(goal.start_date)
    : getIstDateString();
  const todayStr = getIstDateString();

  const [sy, sm, sd] = startStr.split('-').map(Number);
  const [ty, tm, td] = todayStr.split('-').map(Number);
  const startUtc = Date.UTC(sy, sm - 1, sd);
  const todayUtc = Date.UTC(ty, tm - 1, td);
  const endUtc = startUtc + (durationDays - 1) * 86400000;
  const endDateStr = new Date(endUtc).toISOString().slice(0, 10);

  const rawDaysSinceStart = Math.floor((todayUtc - startUtc) / 86400000);
  const currentDay = rawDaysSinceStart < 0 ? 0 : Math.min(durationDays, rawDaysSinceStart + 1);
  const daysRemaining = rawDaysSinceStart < 0
    ? durationDays
    : Math.max(0, durationDays - rawDaysSinceStart);

  const entries = Array.isArray(goal.entries) ? goal.entries : [];
  const entriesSum = entries.reduce((sum, e) => sum + (Number(e.amount_inr) || 0), 0);
  const earnedInr = Math.max(0, Math.round(entries.length > 0 ? entriesSum : (Number(goal.earned_inr) || 0)));

  const progressPct = Number(Math.min(100, (earnedInr / targetInr) * 100).toFixed(2));
  const dailyTargetInr = Math.round(targetInr / durationDays);
  const expectedByTodayInr = Math.round(dailyTargetInr * Math.max(1, currentDay));
  const expectedPct = Number(Math.min(100, (Math.max(1, currentDay) / durationDays) * 100).toFixed(2));
  const remainingInr = Math.max(0, targetInr - earnedInr);
  const requiredDailyInr = daysRemaining > 0 ? Math.ceil(remainingInr / daysRemaining) : remainingInr;
  const elapsedForAvg = Math.max(1, currentDay);
  const actualDailyAvgInr = Math.round(earnedInr / elapsedForAvg);
  const projectedTotalInr = Math.round(actualDailyAvgInr * durationDays);

  let status = 'day_one';
  let statusLabel = 'Day 1 · Ready to Launch';
  if (earnedInr >= targetInr) {
    status = 'completed';
    statusLabel = 'Goal Achieved';
  } else if (currentDay <= 1 && earnedInr === 0) {
    status = 'day_one';
    statusLabel = `Day 1 of ${durationDays} · Launch`;
  } else if (earnedInr >= expectedByTodayInr * 1.05) {
    status = 'ahead';
    statusLabel = 'Ahead of Pace';
  } else if (earnedInr >= expectedByTodayInr * 0.85) {
    status = 'on_track';
    statusLabel = 'On Track';
  } else {
    status = 'behind';
    statusLabel = 'Needs Acceleration';
  }

  return {
    target_inr: targetInr,
    duration_days: durationDays,
    start_date: startStr,
    end_date: endDateStr,
    today_ist: todayStr,
    current_day: currentDay,
    days_remaining: daysRemaining,
    earned_inr: earnedInr,
    remaining_inr: remainingInr,
    progress_pct: progressPct,
    expected_pct: expectedPct,
    expected_by_today_inr: expectedByTodayInr,
    daily_target_inr: dailyTargetInr,
    required_daily_inr: requiredDailyInr,
    actual_daily_avg_inr: actualDailyAvgInr,
    projected_total_inr: projectedTotalInr,
    status,
    status_label: statusLabel,
    entries: entries.slice(0, 50),
  };
}
