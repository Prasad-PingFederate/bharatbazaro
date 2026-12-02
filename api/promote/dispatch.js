/**
 * api/promote/dispatch.js
 * Protected Multi-Channel Promotion & Attribution Dispatch Engine (/api/promote/dispatch)
 *
 * Pipeline:
 * 1. Authenticate via Admin session Bearer token OR ADMIN_API_SECRET
 * 2. Look up deal in /db (auto-hydrated from live_deals.json)
 * 3. Create or reuse Dub attribution link (dub.links.create via Dub SDK, or /go/:asin fallback)
 * 4. Sync Opportunity to Twenty CRM (GraphQL)
 * 5. Build Amazon Associates-compliant copy (#ad disclosure)
 * 6. Schedule post on Postiz Public API v1 (if configured)
 * 7. Broadcast to Telegram channel (if configured)
 * 8. Persist updated Deal + PromotionLog records in /db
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
  appendPromotionLog,
  getDealByAsin,
  listSalesDeals,
  upsertSalesDeal,
} from '../../utils/sales_db.js';
import {
  buildCompliantPromoCopy,
  createDubAttributionLink,
  getPostizIntegrationIds,
  getStackStatus,
  publishToPostiz,
  sendTelegramPromo,
  syncDealToTwenty,
} from '../../utils/sales_stack.js';

const DispatchSchema = z.object({
  asin: z.string().trim().regex(/^[A-Z0-9]{10}$/i, 'ASIN must be 10 alphanumeric characters'),
  scheduleDateIso: z.string().datetime().optional(),
  overrideTag: z.string().trim().optional(),
  channels: z
    .array(z.enum(['postiz', 'telegram', 'twenty']))
    .optional(),
  forceNewLink: z.boolean().optional(),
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
    const { promotionLogs, trackingIdSummary } = listSalesDeals({ limit: 1 });
    return res.status(200).json({
      ok: true,
      stackStatus: getStackStatus(),
      trackingIdSummary,
      recentDispatches: promotionLogs.slice(0, 25),
    });
  }

  if (req.method !== 'POST') {
    res.setHeader('Allow', 'GET, POST, OPTIONS');
    return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
  }

  const parsed = DispatchSchema.safeParse(parseJsonBody(req));
  if (!parsed.success) {
    return res.status(400).json({
      ok: false,
      error: 'Invalid dispatch request.',
      issues: parsed.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`),
    });
  }

  const { asin, scheduleDateIso, overrideTag, channels, forceNewLink } = parsed.data;
  const cleanAsin = asin.toUpperCase();

  if (overrideTag && !ALLOWED_AFFILIATE_TAGS.has(overrideTag)) {
    return res.status(400).json({
      ok: false,
      error: `Unsupported overrideTag. Allowed: ${[...ALLOWED_AFFILIATE_TAGS].join(', ')}`,
    });
  }

  const deal = getDealByAsin(cleanAsin);
  if (!deal) {
    return res.status(404).json({
      ok: false,
      error: `Deal ${cleanAsin} not found in /db. Upsert it via POST /api/db/deals first.`,
    });
  }

  const activeChannels = new Set(channels && channels.length > 0 ? channels : ['postiz', 'telegram', 'twenty']);
  const affiliateTag = overrideTag || deal.affiliateTag || getAffiliateTagForAsin(cleanAsin);
  const affiliateUrl = buildAmazonAffiliateUrl(cleanAsin, 'bb-dispatch', affiliateTag);
  const tagChanged = affiliateTag !== deal.affiliateTag;

  // 1. Create or reuse Dub attribution short link
  let shortUrl = !forceNewLink && !tagChanged ? deal.shortUrl : null;
  let dubLinkId = !forceNewLink && !tagChanged ? deal.dubLinkId : null;
  let dubResult = {
    ok: true,
    reused: Boolean(shortUrl),
    provider: dubLinkId ? 'dub' : 'bharatbazaro-go',
    shortUrl,
    dubLinkId,
  };

  if (!shortUrl) {
    dubResult = await createDubAttributionLink({
      url: affiliateUrl,
      asin: cleanAsin,
      category: deal.category,
      affiliateTag,
      channel: 'promote',
    });
    shortUrl = dubResult.shortUrl;
    dubLinkId = dubResult.dubLinkId;
  }

  // 2. Sync to Twenty CRM (if requested)
  let twentyRecordId = deal.twentyRecordId || null;
  let twentyResult = {
    synced: Boolean(twentyRecordId),
    reused: Boolean(twentyRecordId),
    twentyRecordId,
  };
  if (activeChannels.has('twenty') && !twentyRecordId) {
    twentyResult = await syncDealToTwenty({
      asin: cleanAsin,
      title: deal.title,
      dealPrice: deal.dealPrice,
      discountPct: deal.discountPct,
      shortUrl,
      affiliateTag,
    });
    if (twentyResult.twentyRecordId) {
      twentyRecordId = twentyResult.twentyRecordId;
    }
  }

  // Persist deal attribution state in /db
  const updatedDeal = upsertSalesDeal({
    ...deal,
    affiliateTag,
    affiliateUrl,
    shortUrl,
    dubLinkId,
    twentyRecordId,
  });

  // 3. Build Amazon Associates-compliant promotional copy
  const copy = buildCompliantPromoCopy({ deal: updatedDeal, shortUrl });
  const scheduledFor = scheduleDateIso
    ? new Date(scheduleDateIso).toISOString()
    : new Date(Date.now() + 60_000).toISOString();

  const createdLogs = [];

  // Log Dub/Attribution link generation
  createdLogs.push(
    appendPromotionLog({
      dealId: updatedDeal.id,
      asin: cleanAsin,
      channel: dubResult.provider === 'dub' ? 'dub' : 'go-link',
      externalId: dubLinkId,
      scheduledFor: new Date().toISOString(),
      status: 'PUBLISHED',
      detail: `Tag: ${affiliateTag} · ${shortUrl}`,
    })
  );

  // 4. Schedule on Postiz Public API v1
  let postizResult = { scheduled: false, skipped: true, reason: 'Channel not selected' };
  if (activeChannels.has('postiz')) {
    const integrationIds = getPostizIntegrationIds();
    postizResult = await publishToPostiz({
      content: copy,
      integrationIds,
      scheduleDateIso: scheduledFor,
    });
    createdLogs.push(
      appendPromotionLog({
        dealId: updatedDeal.id,
        asin: cleanAsin,
        channel: 'postiz',
        externalId: postizResult.externalId || null,
        scheduledFor,
        status: postizResult.scheduled ? 'SCHEDULED' : postizResult.skipped ? 'SKIPPED' : 'FAILED',
        detail: postizResult.reason || '',
      })
    );
  }

  // 5. Immediate Telegram broadcast
  let telegramResult = { published: false, skipped: true, reason: 'Channel not selected' };
  if (activeChannels.has('telegram')) {
    telegramResult = await sendTelegramPromo({ content: copy });
    createdLogs.push(
      appendPromotionLog({
        dealId: updatedDeal.id,
        asin: cleanAsin,
        channel: 'telegram',
        externalId: telegramResult.externalId || null,
        scheduledFor: new Date().toISOString(),
        status: telegramResult.published ? 'PUBLISHED' : telegramResult.skipped ? 'SKIPPED' : 'FAILED',
        detail: telegramResult.reason || '',
      })
    );
  }

  // Log Twenty CRM sync result if attempted
  if (activeChannels.has('twenty') && !twentyResult.reused) {
    createdLogs.push(
      appendPromotionLog({
        dealId: updatedDeal.id,
        asin: cleanAsin,
        channel: 'twenty',
        externalId: twentyRecordId,
        scheduledFor: new Date().toISOString(),
        status: twentyResult.synced ? 'PUBLISHED' : twentyResult.skipped ? 'SKIPPED' : 'FAILED',
        detail: twentyResult.reason || '',
      })
    );
  }

  return res.status(200).json({
    ok: true,
    asin: cleanAsin,
    affiliateTag,
    shortUrl,
    dubLinkId,
    twentyRecordId,
    scheduledFor,
    copy,
    results: {
      dub: dubResult,
      twenty: twentyResult,
      postiz: postizResult,
      telegram: telegramResult,
    },
    logs: createdLogs,
  });
}
