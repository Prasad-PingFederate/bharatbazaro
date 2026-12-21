/**
 * api_handlers/out.js
 * Universal Multi-Store Affiliate Redirector (/out?u=<encoded_merchant_url>&ch=<channel>&subid=<subid>)
 *
 * Security:
 * - Strictly allowlists supported Indian merchant domains (Amazon, Flipkart, Myntra, Ajio, Nykaa,
 *   Croma, Tata CLiQ, Reliance Digital, Meesho, boAt, Mamaearth, MakeMyTrip).
 * - Blocks arbitrary domains, javascript:, data:, and private IP URLs (zero open-redirect risk).
 *
 * Monetization:
 * - Amazon India -> 100% direct Amazon Associates tag (dammaiprasad-21 / amazonoffers0ca-21)
 * - Flipkart -> Direct FLIPKART_AFFILIATE_ID first, then Cuelinks / EarnKaro / Admitad waterfall
 * - All other partner stores -> Cuelinks -> EarnKaro -> Admitad -> clean store URL
 * - Logs click telemetry (store, network, channel, subid) to click_log.json & SQLite click_telemetry.
 */

import { recordAffiliateClick } from '../utils/click_logger.js';
import { getEffectiveAffiliateConfig } from '../utils/affiliate_networks_store.js';
import { monetizeMerchantUrl, sanitizeSubId } from '../utils/multi_affiliate.js';

// amzn.to / amzn.in shortlinks carry their own tag (possibly someone else's) and ignore
// query params we add, so resolve them to the real amazon.in URL before re-tagging.
async function resolveAmazonShortlink(rawUrl) {
  let current = rawUrl;
  for (let hop = 0; hop < 4; hop += 1) {
    let host = '';
    try { host = new URL(current).hostname.toLowerCase(); } catch { return rawUrl; }
    if (!/(^|\.)amzn\.(to|in)$|(^|\.)a\.co$/.test(host)) return current;
    try {
      const r = await fetch(current, { method: 'HEAD', redirect: 'manual', signal: AbortSignal.timeout(2500) });
      const loc = r.headers.get('location');
      if (!loc) return current;
      current = new URL(loc, current).toString();
    } catch {
      return current;
    }
  }
  return current;
}

export default async function handler(req, res) {
  const host = req.headers?.host || 'bharatbazaro.com';
  const parsedReqUrl = new URL(req.url || '/out', `https://${host}`);
  const rawTargetUrl = (parsedReqUrl.searchParams.get('u') || parsedReqUrl.searchParams.get('url') || '').trim();
  const targetUrl = rawTargetUrl ? await resolveAmazonShortlink(rawTargetUrl) : rawTargetUrl;

  if (!targetUrl) {
    return res.status(400).json({
      ok: false,
      error: 'Missing target store URL (?u=...)',
    });
  }

  const channel = sanitizeSubId(
    parsedReqUrl.searchParams.get('ch') ||
      parsedReqUrl.searchParams.get('channel') ||
      parsedReqUrl.searchParams.get('utm_source') ||
      'web',
    'web'
  ).toLowerCase();

  const subid = sanitizeSubId(parsedReqUrl.searchParams.get('subid') || parsedReqUrl.searchParams.get('subtag') || '');
  const subid2 = sanitizeSubId(parsedReqUrl.searchParams.get('subid2') || '');
  const subid3 = sanitizeSubId(parsedReqUrl.searchParams.get('subid3') || '');
  const subid4 = sanitizeSubId(parsedReqUrl.searchParams.get('subid4') || '');
  const subid5 = sanitizeSubId(parsedReqUrl.searchParams.get('subid5') || '');

  const config = getEffectiveAffiliateConfig();
  const result = monetizeMerchantUrl(targetUrl, {
    channel,
    subid,
    subid2,
    subid3,
    subid4,
    subid5,
    config,
  });

  if (!result.ok) {
    res.setHeader('Cache-Control', 'no-store');
    return res.status(400).json({
      ok: false,
      error: result.error,
    });
  }

  const merchantId = result.merchant?.id || 'partner';
  recordAffiliateClick({
    asin: result.asin || `STORE_${merchantId.toUpperCase()}`,
    subtag: result.subids?.subid || `bb-${channel}-${merchantId}`,
    channel,
    action: `out_${merchantId}_${result.network}`,
    affiliateTag: result.network,
    referrer: req.headers?.referer || '',
    userAgent: req.headers?.['user-agent'] || '',
  });

  res.setHeader('Cache-Control', 'no-cache, no-store, must-revalidate');
  res.setHeader('X-Robots-Tag', 'noindex, nofollow');
  return res.redirect(302, result.monetizedUrl);
}
