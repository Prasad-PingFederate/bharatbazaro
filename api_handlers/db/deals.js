/**
 * api_handlers/db/deals.js
 * Sales & Attribution Database API (/api/db/deals) backed by utils/sales_db.js.
 */

import { z } from 'zod';
import { requireAdminOrApiSecret, setRestrictedAdminHeaders } from '../../utils/admin_auth.js';
import { normalizeAllowedTag } from '../../utils/affiliate_tags.js';
import { listSalesDeals, upsertSalesDeal } from '../../utils/sales_db.js';
import { getStackStatus } from '../../utils/sales_stack.js';

const UpsertSchema = z.object({
  asin: z.string().trim().regex(/^[A-Za-z0-9]{10}$/, 'Valid 10-character Amazon ASIN is required.'),
  title: z.string().trim().min(1).max(240).optional(),
  category: z.string().trim().max(80).optional(),
  originalPrice: z.coerce.number().nonnegative().optional(),
  dealPrice: z.coerce.number().positive().optional(),
  discountPct: z.coerce.number().min(0).max(99).optional(),
  affiliateTag: z.string().trim().optional(),
  affiliateUrl: z.string().trim().optional(),
  status: z.enum(['ACTIVE', 'EXPIRED', 'PAUSED']).optional(),
  clicks: z.coerce.number().int().nonnegative().optional(),
  conversions: z.coerce.number().int().nonnegative().optional(),
});

const PatchSchema = z.object({
  asin: z.string().trim().regex(/^[A-Za-z0-9]{10}$/, 'Valid 10-character Amazon ASIN is required.'),
  affiliateTag: z.string().trim().optional(),
  status: z.enum(['ACTIVE', 'EXPIRED', 'PAUSED']).optional(),
  clicks: z.coerce.number().int().nonnegative().optional(),
  conversions: z.coerce.number().int().nonnegative().optional(),
});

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
  setRestrictedAdminHeaders(req, res);

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const auth = requireAdminOrApiSecret(req, res);
  if (!auth) return undefined;

  if (req.method === 'GET') {
    const search = String(req.query?.search || '').trim();
    const tag = String(req.query?.tag || '').trim();
    const status = String(req.query?.status || '').trim();
    const limit = Number(req.query?.limit || 100);

    const listing = listSalesDeals({ search, tag, status, limit });
    return res.status(200).json({
      ok: true,
      ...listing,
      stackStatus: getStackStatus(),
    });
  }

  if (req.method === 'POST') {
    const raw = parseBody(req);
    const parsed = UpsertSchema.safeParse(raw);
    if (!parsed.success) {
      return res.status(400).json({
        ok: false,
        error: parsed.error.issues[0]?.message || 'Invalid deal payload.',
      });
    }

    const input = { ...parsed.data };
    if (input.affiliateTag && !normalizeAllowedTag(input.affiliateTag)) {
      return res.status(400).json({ ok: false, error: 'Affiliate tag is not in the allowlist.' });
    }

    try {
      const deal = upsertSalesDeal(input);
      return res.status(200).json({ ok: true, deal });
    } catch (err) {
      return res.status(400).json({ ok: false, error: err?.message || 'Failed to save deal.' });
    }
  }

  if (req.method === 'PATCH') {
    const raw = parseBody(req);
    const parsed = PatchSchema.safeParse(raw);
    if (!parsed.success) {
      return res.status(400).json({
        ok: false,
        error: parsed.error.issues[0]?.message || 'Invalid update payload.',
      });
    }

    const input = { ...parsed.data };
    if (input.affiliateTag && !normalizeAllowedTag(input.affiliateTag)) {
      return res.status(400).json({ ok: false, error: 'Affiliate tag is not in the allowlist.' });
    }

    try {
      const deal = upsertSalesDeal(input);
      return res.status(200).json({ ok: true, deal });
    } catch (err) {
      return res.status(400).json({ ok: false, error: err?.message || 'Failed to update deal.' });
    }
  }

  return res.status(405).json({ ok: false, error: 'Method not allowed' });
}
