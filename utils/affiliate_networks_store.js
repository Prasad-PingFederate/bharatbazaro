/**
 * utils/affiliate_networks_store.js
 * Persistent runtime store for multi-affiliate publisher IDs (Cuelinks, EarnKaro, Flipkart Direct, Admitad).
 * Env vars (CUELINKS_PUB_ID, EARNKARO_ID, FLIPKART_AFFILIATE_ID, ADMITAD_ID) are merged automatically;
 * admin-saved values in Promote Desk work immediately even before a Vercel env-var redeploy.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { cleanPublisherId, resolveAffiliateConfig } from './multi_affiliate.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const DATA_FILE = path.join(ROOT_DIR, 'data', 'affiliate_networks.json');
const TMP_FILE = path.join('/tmp', 'bharatbazaro_affiliate_networks.json');

export function readStoredNetworkOverrides() {
  for (const filePath of [TMP_FILE, DATA_FILE]) {
    try {
      if (fs.existsSync(filePath)) {
        const parsed = JSON.parse(fs.readFileSync(filePath, 'utf8'));
        if (parsed && typeof parsed === 'object') {
          return {
            cuelinksPubId: cleanPublisherId(parsed.cuelinksPubId),
            earnkaroId: cleanPublisherId(parsed.earnkaroId),
            flipkartAffId: cleanPublisherId(parsed.flipkartAffId),
            admitadId: cleanPublisherId(parsed.admitadId),
            redirectTemplate: String(parsed.redirectTemplate || '').trim().slice(0, 400),
            updatedAt: parsed.updatedAt || null,
          };
        }
      }
    } catch {
      // try next path
    }
  }
  return {
    cuelinksPubId: '',
    earnkaroId: '',
    flipkartAffId: '',
    admitadId: '',
    redirectTemplate: '',
    updatedAt: null,
  };
}

export function saveNetworkOverrides(input = {}) {
  const payload = {
    cuelinksPubId: cleanPublisherId(input.cuelinksPubId),
    earnkaroId: cleanPublisherId(input.earnkaroId),
    flipkartAffId: cleanPublisherId(input.flipkartAffId),
    admitadId: cleanPublisherId(input.admitadId),
    redirectTemplate: String(input.redirectTemplate || '').trim().slice(0, 400),
    updatedAt: new Date().toISOString(),
  };

  const json = JSON.stringify(payload, null, 2);
  try {
    const dir = path.dirname(DATA_FILE);
    if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
    const tmp = `${DATA_FILE}.${process.pid}.${Date.now()}.tmp`;
    fs.writeFileSync(tmp, json, { encoding: 'utf8', mode: 0o600 });
    fs.renameSync(tmp, DATA_FILE);
    return { ...payload, storage: 'data_file' };
  } catch (err) {
    if (err?.code !== 'EROFS' && err?.code !== 'EACCES' && err?.code !== 'EPERM') {
      throw err;
    }
  }

  const tmpFallback = `${TMP_FILE}.${process.pid}.${Date.now()}.tmp`;
  fs.writeFileSync(tmpFallback, json, { encoding: 'utf8', mode: 0o600 });
  fs.renameSync(tmpFallback, TMP_FILE);
  return { ...payload, storage: 'tmp_fallback' };
}

export function getEffectiveAffiliateConfig() {
  const stored = readStoredNetworkOverrides();
  return resolveAffiliateConfig(stored, process.env);
}
