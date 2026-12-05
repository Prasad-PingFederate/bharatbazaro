/**
 * api_handlers/track-click.js
 * Logs outbound affiliate & share clicks to data/click_log.json, SQLite click_telemetry,
 * and increments click counts in utils/sales_db.js.
 */

import { recordAffiliateClick, getWeeklyClickSummary } from '../utils/click_logger.js';
import { getAffiliateTagForAsin } from '../utils/affiliate_tags.js';
import { getStoredTagOverride, incrementDealMetric } from '../utils/sales_db.js';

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

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  res.setHeader('Cache-Control', 'no-store');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  if (req.method === 'GET') {
    const days = Number(req.query?.days || 7) || 7;
    return res.status(200).json({ ok: true, summary: getWeeklyClickSummary(days) });
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed.' });
  }

  const body = parseBody(req);
  const rawAsin = String(body.asin || '').trim().toUpperCase();
  const validAsin = /^[A-Z0-9]{10}$/.test(rawAsin) ? rawAsin : '';
  const requestedTag = body.affiliate_tag || body.affiliateTag || (validAsin ? getStoredTagOverride(validAsin) : null);
  const activeTag = validAsin ? getAffiliateTagForAsin(validAsin, requestedTag) : '';

  recordAffiliateClick({
    asin: validAsin || rawAsin,
    subtag: body.subtag || 'bb-general',
    channel: body.channel || 'web',
    action: body.action || 'click_deal',
    price: Number(body.price) || 0,
    category: body.category || '',
    referrer: req.headers?.referer || body.source || '',
    userAgent: req.headers?.['user-agent'] || '',
    affiliateTag: activeTag,
  });

  if (validAsin) {
    try {
      incrementDealMetric(validAsin, 'clicks', 1);
    } catch {
      // Non-fatal telemetry update
    }
  }

  return res.status(200).json({ ok: true });
}
