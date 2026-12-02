/**
 * utils/sales_stack.js
 * Connectors for BharatBazaro's Top-3 Sales & Growth Stack:
 * 1. Dub (dubinc/dub.link) — Tracked short links & sale conversion attribution via official `dub` SDK
 * 2. Twenty CRM (twentyhq/twenty) — GraphQL Opportunity / Deal pipeline sync
 * 3. Postiz (gitroomhq/postiz-app) — Multi-channel social scheduling via Public API v1
 * 4. Telegram Bot API — Immediate channel broadcast
 *
 * All secrets remain strictly in server-side process.env.
 */

import { Dub } from 'dub';
import {
  AMAZON_OFFERS_TAG,
  PRIMARY_AFFILIATE_TAG,
  getAmazonOffersAsinSet,
} from './affiliate_tags.js';

let _dubClient = null;
let _dubTokenCache = null;

export function getDubClient() {
  const token = (process.env.DUB_API_KEY || '').trim();
  if (!token) return null;
  if (_dubClient && _dubTokenCache === token) return _dubClient;
  _dubClient = new Dub({ token });
  _dubTokenCache = token;
  return _dubClient;
}

function isSafeExternalUrl(rawUrl) {
  try {
    const parsed = new URL(String(rawUrl || '').trim());
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
      return { safe: false, reason: 'Only http/https endpoints are allowed' };
    }
    const host = parsed.hostname.toLowerCase();
    if (
      host === 'localhost' ||
      host === '127.0.0.1' ||
      host === '0.0.0.0' ||
      host === '::1' ||
      host === '169.254.169.254' ||
      host.endsWith('.local') ||
      host.endsWith('.internal') ||
      /^10\./.test(host) ||
      /^192\.168\./.test(host) ||
      /^172\.(1[6-9]|2\d|3[01])\./.test(host)
    ) {
      return { safe: false, reason: `Blocked private/loopback host: ${host}` };
    }
    return { safe: true, url: parsed.toString() };
  } catch {
    return { safe: false, reason: 'Invalid endpoint URL' };
  }
}

export function getPostizIntegrationIds() {
  return String(process.env.POSTIZ_INTEGRATION_IDS || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

export function getStackStatus() {
  const postizIds = getPostizIntegrationIds();
  const telegramChatId = (process.env.TELEGRAM_CHANNEL_ID || process.env.TELEGRAM_CHAT_ID || '').trim();
  return {
    dub: {
      configured: Boolean((process.env.DUB_API_KEY || '').trim()),
      domain: (process.env.DUB_DOMAIN || 'go.bharatbazaro.com').trim(),
    },
    twenty: {
      configured: Boolean(
        (process.env.TWENTY_API_URL || '').trim() && (process.env.TWENTY_API_KEY || '').trim()
      ),
      endpointHost: (() => {
        try {
          return process.env.TWENTY_API_URL ? new URL(process.env.TWENTY_API_URL).host : null;
        } catch {
          return null;
        }
      })(),
    },
    postiz: {
      configured: Boolean((process.env.POSTIZ_API_KEY || '').trim() && postizIds.length > 0),
      apiUrl: (process.env.POSTIZ_API_URL || 'https://api.postiz.com/public/v1').trim(),
      integrationCount: postizIds.length,
    },
    telegram: {
      configured: Boolean((process.env.TELEGRAM_BOT_TOKEN || '').trim() && telegramChatId),
      channelConfigured: Boolean(telegramChatId),
    },
    affiliateTags: {
      primary: PRIMARY_AFFILIATE_TAG,
      amazonOffers: AMAZON_OFFERS_TAG,
      amazonOffersCohortCount: getAmazonOffersAsinSet().size,
    },
  };
}

export function buildCompliantPromoCopy({ deal, shortUrl }) {
  const disc = Number(deal.discountPct || 0);
  const dealPrice = Math.round(Number(deal.dealPrice || 0)).toLocaleString('en-IN');
  const origPrice = Math.round(Number(deal.originalPrice || 0)).toLocaleString('en-IN');
  const mrpLine = Number(deal.originalPrice) > Number(deal.dealPrice) ? ` (MRP ₹${origPrice})` : '';
  const discPrefix = disc > 0 ? `🔥 ${disc}% OFF | ` : '🔥 DEAL ALERT | ';

  return [
    `${discPrefix}${deal.title}`,
    `💰 Deal Price: ₹${dealPrice}${mrpLine}`,
    `👉 Grab here: ${shortUrl}`,
    `#ad Affiliate link — prices subject to change on Amazon.in`,
  ].join('\n\n');
}

/**
 * 1. Dub SDK: Create tracked attribution short link (falls back to BharatBazaro /go/:asin if DUB_API_KEY unset)
 */
export async function createDubAttributionLink({
  url,
  asin,
  category = 'deals',
  affiliateTag = PRIMARY_AFFILIATE_TAG,
  channel = 'promote',
}) {
  const baseUrl = (process.env.BHARATBAZARO_BASE_URL || 'https://bharatbazaro.com').replace(/\/$/, '');
  const fallbackShortUrl = `${baseUrl}/go/${encodeURIComponent(asin)}?tag=${encodeURIComponent(affiliateTag)}&channel=${encodeURIComponent(channel)}&subtag=bb-dispatch`;

  const dub = getDubClient();
  if (!dub) {
    return {
      ok: true,
      provider: 'bharatbazaro-go',
      shortUrl: fallbackShortUrl,
      dubLinkId: null,
      note: 'DUB_API_KEY not configured; using BharatBazaro /go/:asin attribution link.',
    };
  }

  try {
    const domain = (process.env.DUB_DOMAIN || '').trim() || undefined;
    const campaign = String(category || 'deals')
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '') || 'deals';

    const link = await dub.links.create({
      url,
      ...(domain ? { domain } : {}),
      externalId: `${asin}_${affiliateTag}`,
      utmSource: 'bharatbazaro',
      utmMedium: channel || 'promote',
      utmCampaign: campaign,
    });

    return {
      ok: true,
      provider: 'dub',
      shortUrl: link?.shortLink || fallbackShortUrl,
      dubLinkId: link?.id || null,
      note: 'Created tracked attribution link via Dub SDK.',
    };
  } catch (err) {
    return {
      ok: false,
      provider: 'bharatbazaro-go',
      shortUrl: fallbackShortUrl,
      dubLinkId: null,
      error: err?.message || 'Dub SDK link creation failed; fell back to /go link.',
    };
  }
}

/**
 * Dub Conversion Attribution: Forward a verified sale to Dub (`dub.track.sale`)
 */
export async function trackDubSale({ clickId, amountInr, invoiceId, asin }) {
  const dub = getDubClient();
  if (!dub || !clickId) {
    return { ok: false, skipped: true, reason: 'DUB_API_KEY or clickId missing' };
  }
  try {
    const res = await dub.track.sale({
      clickId: String(clickId),
      amount: Math.max(1, Math.round(Number(amountInr || 0) * 100)), // paise/cents integer
      currency: 'inr',
      eventName: 'Amazon Affiliate Conversion',
      invoiceId: invoiceId ? String(invoiceId) : `bb-${asin}-${Date.now()}`,
      paymentProcessor: 'custom',
    });
    return { ok: true, response: res };
  } catch (err) {
    return { ok: false, error: err?.message || 'Dub sale tracking failed' };
  }
}

/**
 * 2. Twenty CRM: Sync deal as an Opportunity via GraphQL API
 */
export async function syncDealToTwenty({
  asin,
  title,
  dealPrice,
  discountPct,
  shortUrl,
  affiliateTag,
}) {
  const apiUrl = (process.env.TWENTY_API_URL || '').trim();
  const apiKey = (process.env.TWENTY_API_KEY || '').trim();
  if (!apiUrl || !apiKey) {
    return {
      synced: false,
      skipped: true,
      twentyRecordId: null,
      reason: 'TWENTY_API_URL or TWENTY_API_KEY not configured.',
    };
  }

  const check = isSafeExternalUrl(apiUrl);
  if (!check.safe) {
    return { synced: false, twentyRecordId: null, reason: check.reason };
  }

  const query = `
    mutation CreateOpportunity($data: OpportunityCreateInput!) {
      createOpportunity(data: $data) {
        id
        name
      }
    }
  `;

  try {
    const res = await fetch(check.url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${apiKey}`,
      },
      signal: AbortSignal.timeout(8000),
      body: JSON.stringify({
        query,
        variables: {
          data: {
            name: `[${asin}] ${String(title || '').slice(0, 90)} (${discountPct}% OFF · ₹${dealPrice} · ${affiliateTag || PRIMARY_AFFILIATE_TAG})`,
            stage: 'PROMOTING',
          },
        },
      }),
    });

    const json = await res.json().catch(() => ({}));
    if (!res.ok || json?.errors?.length) {
      return {
        synced: false,
        twentyRecordId: null,
        reason: json?.errors?.[0]?.message || `Twenty API HTTP ${res.status}`,
      };
    }

    const recordId = json?.data?.createOpportunity?.id || null;
    return {
      synced: Boolean(recordId),
      twentyRecordId: recordId,
      shortUrl,
      reason: recordId ? 'Synced Opportunity to Twenty CRM.' : 'No Opportunity ID returned.',
    };
  } catch (err) {
    return {
      synced: false,
      twentyRecordId: null,
      reason: err?.message || 'Twenty CRM request failed.',
    };
  }
}

/**
 * 3. Postiz Public API v1: Schedule promotional post across connected social integrations
 */
export async function publishToPostiz({
  content,
  integrationIds,
  scheduleDateIso,
}) {
  const apiKey = (process.env.POSTIZ_API_KEY || '').trim();
  const apiUrl = (process.env.POSTIZ_API_URL || 'https://api.postiz.com/public/v1').trim().replace(/\/$/, '');
  const ids = Array.isArray(integrationIds) && integrationIds.length > 0
    ? integrationIds
    : getPostizIntegrationIds();

  if (!apiKey || ids.length === 0) {
    return {
      scheduled: false,
      skipped: true,
      externalId: null,
      reason: !apiKey
        ? 'POSTIZ_API_KEY not configured.'
        : 'POSTIZ_INTEGRATION_IDS not configured.',
    };
  }

  const endpoint = `${apiUrl}/posts`;
  const check = isSafeExternalUrl(endpoint);
  if (!check.safe) {
    return { scheduled: false, externalId: null, reason: check.reason };
  }

  try {
    const res = await fetch(check.url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: apiKey,
      },
      signal: AbortSignal.timeout(8000),
      body: JSON.stringify({
        type: 'schedule',
        date: scheduleDateIso,
        shortLink: false,
        tags: [],
        posts: ids.map((id) => ({
          integration: { id },
          value: [{ content, image: [] }],
          settings: {},
        })),
      }),
    });

    const text = await res.text();
    let parsed = null;
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = { raw: text.slice(0, 240) };
    }

    if (!res.ok) {
      return {
        scheduled: false,
        externalId: null,
        reason: `Postiz API error ${res.status}: ${text.slice(0, 180)}`,
      };
    }

    const externalId =
      (Array.isArray(parsed) ? parsed[0]?.postId || parsed[0]?.id : parsed?.postId || parsed?.id) || null;
    return {
      scheduled: true,
      externalId,
      integrationCount: ids.length,
      reason: `Scheduled across ${ids.length} Postiz integration(s).`,
    };
  } catch (err) {
    return {
      scheduled: false,
      externalId: null,
      reason: err?.message || 'Postiz request failed.',
    };
  }
}

/**
 * 4. Telegram Bot API: Immediate deal broadcast
 */
export async function sendTelegramPromo({ content }) {
  const token = (process.env.TELEGRAM_BOT_TOKEN || '').trim();
  const chatId = (process.env.TELEGRAM_CHANNEL_ID || process.env.TELEGRAM_CHAT_ID || '').trim();

  if (!token || !chatId) {
    return {
      published: false,
      skipped: true,
      externalId: null,
      reason: 'TELEGRAM_BOT_TOKEN or TELEGRAM_CHANNEL_ID not configured.',
    };
  }

  try {
    const res = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      signal: AbortSignal.timeout(8000),
      body: JSON.stringify({
        chat_id: chatId,
        text: content,
        disable_web_page_preview: false,
      }),
    });
    const json = await res.json().catch(() => ({}));
    if (!res.ok || !json?.ok) {
      return {
        published: false,
        externalId: null,
        reason: json?.description || `Telegram HTTP ${res.status}`,
      };
    }
    return {
      published: true,
      externalId: json?.result?.message_id ? String(json.result.message_id) : null,
      reason: 'Broadcast published to Telegram channel.',
    };
  } catch (err) {
    return {
      published: false,
      externalId: null,
      reason: err?.message || 'Telegram request failed.',
    };
  }
}
