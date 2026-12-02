/**
 * api/db/deals.js
 * Protected Sales & Attribution DB API Endpoint (/api/db/deals)
 * Auth: Admin session Bearer token OR Authorization: Bearer <ADMIN_API_SECRET>
 *
 * - GET   /api/db/deals?search=&tag=&status=&limit=100
 * - POST  /api/db/deals  (Upsert deal)
 * - PATCH /api/db/deals  (Switch affiliateTag, update status, or record conversion)
 */

import { z } from 'zod';
import {
  requireAdminOrApiSecret,
  setRestrictedAdminHeaders,
} from '../../utils/admin_auth.js';
import {
  ALLOWED_AFFILIATE_TAGS,
  buildAmazonAffiliateUrl,
  getAffiliateTagForAsin,
} from '../../utils/affiliate_tags.js';
import {
  getDealByAsin,
  incrementDealMetric,
  listSalesDeals,
  upsertSalesDeal,
} from '../../utils/sales_db.js';
import { getStackStatus, trackDubSale } from '../../utils/sales_stack.js';

const ASIN_RE = /^[A-Z0-9]{10}$/i;

const UpsertDealSchema = z.object({
  asin: z.string().trim().regex(ASIN_RE, 'ASIN must be 10 alphanumeric characters'),
  title: z.string().trim().min(3).max(220),
  category: z.string().trim().min(1).max(80).default('General'),
  originalPrice: z.coerce.number().int().min(1).max(5000000),
  dealPrice: z.coerce.number().int().min(1).max(5000000),
  discountPct: z.coerce.number().int().min(0).max(99).optional(),
  affiliateUrl: z.string().trim().url().optional(),
  affiliateTag: z.string().trim().optional(),
  status: z.enum(['ACTIVE', 'EXPIRED', 'PAUSED']).optional(),
});

const PatchDealSchema = z.object({
  asin: z.string().trim().regex(ASIN_RE, 'ASIN must be 10 alphanumeric characters'),
  affiliateTag: z.string().trim().optional(),
  status: z.enum(['ACTIVE', 'EXPIRED', 'PAUSED']).optional(),
  recordConversion: z.boolean().optional(),
  clickId: z.string().trim().max(120).optional(),
  saleAmountInr: z.coerce.number().min(0).max(5000000).optional(),
});

function parseJsonBody(req) {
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
  setRestrictedAdminHeaders(req, res);

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const session = requireAdminOrApiSecret(req, res);
  if (!session) return;

  if (req.method === 'GET') {
    const url = new URL(req.url, `http://${req.headers.host || 'localhost:3000'}`);
    const search = (url.searchParams.get('search') || '').trim().slice(0, 120);
    const tag = (url.searchParams.get('tag') || '').trim();
    const status = (url.searchParams.get('status') || '').trim();
    const limit = Math.min(250, Math.max(1, Number(url.searchParams.get('limit')) || 100));

    const { deals, totalCount, promotionLogs, trackingIdSummary } = listSalesDeals({
      search,
      tag,
      status,
      limit,
    });

    return res.status(200).json({
      ok: true,
      totalCount,
      deals,
      promotionLogs,
      trackingIdSummary,
      stackStatus: getStackStatus(),
    });
  }

  if (req.method === 'POST') {
    const parsed = UpsertDealSchema.safeParse(parseJsonBody(req));
    if (!parsed.success) {
      return res.status(400).json({
        ok: false,
        error: 'Invalid deal payload.',
        issues: parsed.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`),
      });
    }

    const data = parsed.data;
    const cleanAsin = data.asin.toUpperCase();
    if (data.affiliateTag && !ALLOWED_AFFILIATE_TAGS.has(data.affiliateTag)) {
      return res.status(400).json({
        ok: false,
        error: `Unsupported affiliateTag. Allowed: ${[...ALLOWED_AFFILIATE_TAGS].join(', ')}`,
      });
    }

    const activeTag = getAffiliateTagForAsin(cleanAsin, data.affiliateTag || null);
    const affiliateUrl = data.affiliateUrl || buildAmazonAffiliateUrl(cleanAsin, 'bb-db', activeTag);

    const deal = upsertSalesDeal({
      ...data,
      asin: cleanAsin,
      affiliateTag: activeTag,
      affiliateUrl,
      status: data.status || 'ACTIVE',
    });

    return res.status(201).json({ ok: true, deal });
  }

  if (req.method === 'PATCH') {
    const parsed = PatchDealSchema.safeParse(parseJsonBody(req));
    if (!parsed.success) {
      return res.status(400).json({
        ok: false,
        error: 'Invalid patch payload.',
        issues: parsed.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`),
      });
    }

    const data = parsed.data;
    const cleanAsin = data.asin.toUpperCase();
    const existing = getDealByAsin(cleanAsin);
    if (!existing) {
      return res.status(404).json({ ok: false, error: `Deal ${cleanAsin} not found in /db.` });
    }

    let nextTag = existing.affiliateTag;
    let nextShortUrl = existing.shortUrl;
    let nextDubLinkId = existing.dubLinkId;

    if (data.affiliateTag) {
      if (!ALLOWED_AFFILIATE_TAGS.has(data.affiliateTag)) {
        return res.status(400).json({
          ok: false,
          error: `Unsupported affiliateTag. Allowed: ${[...ALLOWED_AFFILIATE_TAGS].join(', ')}`,
        });
      }
      if (data.affiliateTag !== existing.affiliateTag) {
        nextTag = data.affiliateTag;
        // Reset shortUrl so next dispatch creates a fresh link bound to the new tracking ID
        nextShortUrl = null;
        nextDubLinkId = null;
      }
    }

    let updated = upsertSalesDeal({
      ...existing,
      affiliateTag: nextTag,
      affiliateUrl: buildAmazonAffiliateUrl(cleanAsin, 'bb-db', nextTag),
      shortUrl: nextShortUrl,
      dubLinkId: nextDubLinkId,
      status: data.status || existing.status,
    });

    let dubSaleResult = null;
    if (data.recordConversion) {
      updated = incrementDealMetric(cleanAsin, 'conversions', 1) || updated;
      if (data.clickId) {
        dubSaleResult = await trackDubSale({
          clickId: data.clickId,
          amountInr: data.saleAmountInr || updated.dealPrice,
          asin: cleanAsin,
        });
      }
    }

    return res.status(200).json({ ok: true, deal: updated, dubSaleResult });
  }

  res.setHeader('Allow', 'GET, POST, PATCH, OPTIONS');
  return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
}
