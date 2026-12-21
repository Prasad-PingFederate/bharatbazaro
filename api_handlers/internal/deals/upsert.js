/**
 * api_handlers/internal/deals/upsert.js
 * Internal webhook endpoint (/api/internal/deals/upsert) authenticated via INTERNAL_SYNC_SECRET.
 * Delegates validation, price-history tracking, and SQLite/JSON persistence to dealbot.deal_ingestion.
 */

import crypto from 'node:crypto';
import { execFile } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { extractBearerToken } from '../../../utils/admin_auth.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '../../..');

function verifyInternalSecret(req) {
  const configured = (process.env.INTERNAL_SYNC_SECRET || '').trim();
  if (!configured) return false;
  const candidate = (
    extractBearerToken(req) ||
    String(req.headers?.['x-internal-sync-secret'] || '').trim() ||
    String(req.headers?.['x-internal-secret'] || '').trim()
  );
  if (!candidate) return false;
  const a = crypto.createHash('sha256').update(candidate).digest();
  const b = crypto.createHash('sha256').update(configured).digest();
  return crypto.timingSafeEqual(a, b);
}

function runPythonIngestion(payload) {
  return new Promise((resolve, reject) => {
    const py = `
import json, sys
from dealbot.deal_ingestion import DealIngestionEngine, validate_deal_payload

raw = json.loads(sys.argv[1])
valid, msg, _ = validate_deal_payload(raw)
if not valid:
    print(json.dumps({"ok": False, "status": 400, "error": msg}))
    sys.exit(0)

engine = DealIngestionEngine()
res = engine.upsert_deal(raw)
print(json.dumps({"ok": True, "status": 200, "result": res}))
`.trim();

    execFile(
      'python3',
      ['-c', py, JSON.stringify(payload)],
      { cwd: ROOT_DIR, timeout: 10000 },
      (err, stdout, stderr) => {
        if (err) {
          return reject(new Error(stderr || err.message));
        }
        try {
          resolve(JSON.parse(stdout.trim()));
        } catch {
          reject(new Error('Invalid JSON response from DealIngestionEngine'));
        }
      }
    );
  });
}

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  if (!verifyInternalSecret(req)) {
    return res.status(401).json({ ok: false, error: 'Unauthorized: invalid or missing INTERNAL_SYNC_SECRET.' });
  }

  const body = typeof req.body === 'string'
    ? (() => { try { return JSON.parse(req.body || '{}'); } catch { return null; } })()
    : req.body;

  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return res.status(400).json({ ok: false, error: 'Payload must be a JSON object.' });
  }

  try {
    const out = await runPythonIngestion(body);
    if (!out.ok) {
      return res.status(out.status || 400).json({ ok: false, error: out.error });
    }
    return res.status(200).json({ ok: true, ...out.result });
  } catch (err) {
    return res.status(500).json({ ok: false, error: err?.message || 'Deal ingestion failed.' });
  }
}
