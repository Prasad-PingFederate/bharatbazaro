/**
 * api_handlers/promote/dispatch.js
 * Automated Sales Stack Dispatcher (/api/promote/dispatch):
 * Dub short link -> Twenty CRM Opportunity -> Postiz schedule -> Telegram broadcast.
 */

import { requireAdminOrApiSecret, setRestrictedAdminHeaders } from '../../utils/admin_auth.js';
import { buildAmazonAffiliateUrl, getAffiliateTagForAsin } from '../../utils/affiliate_tags.js';
import { appendPromotionLog, getDealByAsin, upsertSalesDeal } from '../../utils/sales_db.js';
import {
  buildCompliantPromoCopy,
  createDubAttributionLink,
  getStackStatus,
  publishToPostiz,
  sendTelegramPromo,
  syncDealToTwenty,
} from '../../utils/sales_stack.js';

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
    return res.status(200).json({
      ok: true,
      stackStatus: getStackStatus(),
    });
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const body = parseBody(req);
  const asin = String(body.asin || '').trim().toUpperCase();
  if (!/^[A-Z0-9]{10}$/.test(asin)) {
    return res.status(400).json({ ok: false, error: 'Valid 10-character Amazon ASIN is required.' });
  }

  const existing = getDealByAsin(asin);
  if (!existing && !body.title) {
    return res.status(404).json({ ok: false, error: `Deal ${asin} not found in catalog or sales DB.` });
  }

  const affiliateTag = getAffiliateTagForAsin(asin, body.overrideTag || body.affiliateTag || existing?.affiliateTag);
  const affiliateUrl = buildAmazonAffiliateUrl(asin, 'bb-dispatch', affiliateTag);
  const deal = upsertSalesDeal({
    ...(existing || {}),
    asin,
    title: body.title || existing?.title || `Amazon Deal ${asin}`,
    category: body.category || existing?.category || 'General',
    originalPrice: body.originalPrice ?? existing?.originalPrice ?? 1,
    dealPrice: body.dealPrice ?? existing?.dealPrice ?? 1,
    affiliateTag,
    affiliateUrl,
  });

  const requestedChannels = Array.isArray(body.channels) && body.channels.length > 0
    ? new Set(body.channels.map((c) => String(c).toLowerCase()))
    : new Set(['dub', 'twenty', 'postiz', 'telegram']);

  const scheduleDateIso = body.scheduleDateIso || new Date(Date.now() + 2 * 60000).toISOString();

  // 1. Dub Attribution Short Link
  const dubResult = await createDubAttributionLink({
    url: affiliateUrl,
    asin,
    category: deal.category,
    affiliateTag,
    channel: 'promote',
  });
  const shortUrl = dubResult.shortUrl;
  appendPromotionLog({
    dealId: deal.id,
    asin,
    channel: 'dub',
    externalId: dubResult.dubLinkId,
    scheduledFor: new Date().toISOString(),
    status: dubResult.provider === 'dub' ? 'PUBLISHED' : 'SKIPPED',
    detail: dubResult.note || dubResult.error || '',
  });

  const copy = buildCompliantPromoCopy({ deal, shortUrl });

  // 2. Twenty CRM Opportunity Sync
  let twentyResult = { synced: false, skipped: true, reason: 'Channel not selected' };
  if (requestedChannels.has('twenty')) {
    twentyResult = await syncDealToTwenty({
      asin,
      title: deal.title,
      dealPrice: deal.dealPrice,
      discountPct: deal.discountPct,
      shortUrl,
      affiliateTag,
    });
    appendPromotionLog({
      dealId: deal.id,
      asin,
      channel: 'twenty',
      externalId: twentyResult.twentyRecordId || null,
      scheduledFor: new Date().toISOString(),
      status: twentyResult.synced ? 'PUBLISHED' : twentyResult.skipped ? 'SKIPPED' : 'FAILED',
      detail: twentyResult.reason || '',
    });
  }

  // 3. Postiz Multi-Channel Social Schedule
  let postizResult = { scheduled: false, skipped: true, reason: 'Channel not selected' };
  if (requestedChannels.has('postiz')) {
    postizResult = await publishToPostiz({
      content: copy,
      integrationIds: body.integrationIds,
      scheduleDateIso,
    });
    appendPromotionLog({
      dealId: deal.id,
      asin,
      channel: 'postiz',
      externalId: postizResult.externalId || null,
      scheduledFor: scheduleDateIso,
      status: postizResult.scheduled ? 'SCHEDULED' : postizResult.skipped ? 'SKIPPED' : 'FAILED',
      detail: postizResult.reason || '',
    });
  }

  // 4. Telegram Broadcast
  let telegramResult = { published: false, skipped: true, reason: 'Channel not selected' };
  if (requestedChannels.has('telegram')) {
    telegramResult = await sendTelegramPromo({ content: copy });
    appendPromotionLog({
      dealId: deal.id,
      asin,
      channel: 'telegram',
      externalId: telegramResult.externalId || null,
      scheduledFor: new Date().toISOString(),
      status: telegramResult.published ? 'PUBLISHED' : telegramResult.skipped ? 'SKIPPED' : 'FAILED',
      detail: telegramResult.reason || '',
    });
  }

  const updatedDeal = upsertSalesDeal({
    ...deal,
    shortUrl,
    dubLinkId: dubResult.dubLinkId ?? deal.dubLinkId,
    twentyRecordId: twentyResult.twentyRecordId ?? deal.twentyRecordId,
    affiliateTag,
  });

  return res.status(200).json({
    ok: true,
    asin,
    affiliateTag,
    shortUrl,
    copy,
    deal: updatedDeal,
    results: {
      dub: dubResult,
      twenty: twentyResult,
      postiz: postizResult,
      telegram: telegramResult,
    },
  });
}
