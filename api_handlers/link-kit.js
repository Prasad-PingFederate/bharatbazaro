/**
 * api_handlers/link-kit.js
 * Cuelinks-Class Universal Link Kit & Multi-Affiliate Network Manager (/api/link-kit)
 *
 * - GET /api/link-kit:
 *     Public safe metadata: active network status (booleans/labels only, no secrets),
 *     supported Indian merchants catalog, and optional cross-store compare links (?compare=<query>&cat=<cat>).
 * - POST /api/link-kit:
 *     1. Default action ("generate"): Monetizes any supported Indian store URL (Amazon, Flipkart, Myntra,
 *        Ajio, Nykaa, Croma, Tata CLiQ, Reliance Digital, Meesho, boAt, Mamaearth, MakeMyTrip),
 *        generates short tracked /out or /go/:asin URL + multi-SubID tags + WhatsApp/Telegram copy.
 *     2. action="save_networks" (Admin-authenticated): Saves runtime CUELINKS_PUB_ID, EARNKARO_ID,
 *        FLIPKART_AFFILIATE_ID, ADMITAD_ID overrides so non-Amazon stores monetize immediately.
 *     3. action="get_admin_networks" (Admin-authenticated): Returns masked/configured publisher IDs for Promote Desk.
 */

import { requireAdmin, setRestrictedAdminHeaders } from '../utils/admin_auth.js';
import {
  getEffectiveAffiliateConfig,
  readStoredNetworkOverrides,
  saveNetworkOverrides,
} from '../utils/affiliate_networks_store.js';
import {
  buildCrossStoreCompareLinks,
  buildTrackedShortUrl,
  formatBroadcastSnippets,
  getPublicNetworkStatus,
  monetizeMerchantUrl,
  SUPPORTED_MERCHANTS,
} from '../utils/multi_affiliate.js';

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

function setCorsHeaders(req, res) {
  const origin = req.headers?.origin || '';
  if (
    origin &&
    /^https?:\/\/(localhost(:\d+)?|127\.0\.0\.1(:\d+)?|([a-z0-9-]+\.)*bharatbazaro\.com|([a-z0-9-]+\.)*vercel\.app|([a-z0-9-]+\.)*run\.app)$/i.test(
      origin
    )
  ) {
    res.setHeader('Access-Control-Allow-Origin', origin);
    res.setHeader('Vary', 'Origin');
  } else {
    res.setHeader('Access-Control-Allow-Origin', '*');
  }
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
}

function serializeMerchantPublic(m) {
  return {
    id: m.id,
    name: m.name,
    shortName: m.shortName,
    icon: m.icon,
    domains: m.domains,
    commissionRange: m.commissionRange,
    categories: m.categories,
    directSupported: m.directSupported,
    storeHomeUrl: m.storeHomeUrl,
    trackHomeUrl: `/out?u=${encodeURIComponent(m.storeHomeUrl)}&ch=partner_bar&subid=store-${m.id}`,
  };
}

export default async function handler(req, res) {
  setCorsHeaders(req, res);
  if (req.method === 'OPTIONS') {
    return res.status(204).end();
  }

  const host = req.headers?.host || 'bharatbazaro.com';
  const parsedUrl = new URL(req.url || '/api/link-kit', `https://${host}`);
  const effectiveCfg = getEffectiveAffiliateConfig();

  if (req.method === 'GET') {
    const compareQuery = (parsedUrl.searchParams.get('compare') || '').trim();
    const compareCat = (parsedUrl.searchParams.get('cat') || 'all').trim();
    const action = (parsedUrl.searchParams.get('action') || '').trim();

    if (action === 'admin_networks') {
      setRestrictedAdminHeaders(res);
      const auth = requireAdmin(req, res);
      if (!auth) return;
      const stored = readStoredNetworkOverrides();
      return res.status(200).json({
        ok: true,
        networks: getPublicNetworkStatus(effectiveCfg),
        configured: {
          cuelinksPubId: stored.cuelinksPubId || (process.env.CUELINKS_PUB_ID ? '(from Vercel Env)' : ''),
          earnkaroId: stored.earnkaroId || (process.env.EARNKARO_ID ? '(from Vercel Env)' : ''),
          flipkartAffId:
            stored.flipkartAffId || (process.env.FLIPKART_AFFILIATE_ID ? '(from Vercel Env)' : ''),
          admitadId: stored.admitadId || (process.env.ADMITAD_ID ? '(from Vercel Env)' : ''),
          updatedAt: stored.updatedAt,
        },
        envActive: {
          cuelinks: Boolean(process.env.CUELINKS_PUB_ID),
          earnkaro: Boolean(process.env.EARNKARO_ID),
          flipkart: Boolean(process.env.FLIPKART_AFFILIATE_ID || process.env.FLIPKART_AFFID),
          admitad: Boolean(process.env.ADMITAD_ID),
        },
      });
    }

    res.setHeader('Cache-Control', 'public, max-age=30, must-revalidate');
    return res.status(200).json({
      ok: true,
      networks: getPublicNetworkStatus(effectiveCfg),
      merchants: SUPPORTED_MERCHANTS.map(serializeMerchantPublic),
      compareLinks: compareQuery ? buildCrossStoreCompareLinks(compareQuery, compareCat, { limit: 4 }) : undefined,
    });
  }

  if (req.method === 'POST') {
    const body = parseBody(req);
    const action = String(body.action || 'generate').trim().toLowerCase();

    if (action === 'save_networks') {
      setRestrictedAdminHeaders(res);
      const auth = requireAdmin(req, res);
      if (!auth) return;

      const saved = saveNetworkOverrides({
        cuelinksPubId: body.cuelinksPubId,
        earnkaroId: body.earnkaroId,
        flipkartAffId: body.flipkartAffId,
        admitadId: body.admitadId,
        redirectTemplate: body.redirectTemplate,
      });

      const refreshed = getEffectiveAffiliateConfig();
      return res.status(200).json({
        ok: true,
        saved,
        networks: getPublicNetworkStatus(refreshed),
        message:
          saved.storage === 'tmp_fallback'
            ? 'Saved for active serverless instance. For permanent persistence across deploys, also add CUELINKS_PUB_ID in Vercel Environment Variables.'
            : 'Multi-affiliate network IDs saved and active across BharatBazaro.',
      });
    }

    // Default: Universal Link Kit generator
    const rawUrl = String(body.url || '').trim();
    if (!rawUrl) {
      return res.status(400).json({
        ok: false,
        error: 'Paste any Amazon, Flipkart, Myntra, Ajio, Nykaa, Croma, or Tata CLiQ product URL.',
      });
    }

    const channel = String(body.channel || 'whatsapp').trim().toLowerCase();
    const subid = String(body.subid || '').trim();
    const subid2 = String(body.subid2 || '').trim();
    const subid3 = String(body.subid3 || '').trim();

    const result = monetizeMerchantUrl(rawUrl, {
      channel,
      subid,
      subid2,
      subid3,
      config: effectiveCfg,
    });

    if (!result.ok) {
      return res.status(400).json({
        ok: false,
        error: result.error,
      });
    }

    const publicBase =
      process.env.BHARATBAZARO_BASE_URL ||
      (host.includes('localhost') || host.includes('127.0.0.1') ? `http://${host}` : 'https://bharatbazaro.com');

    const shortTrackUrl = buildTrackedShortUrl(result.cleanUrl, {
      baseUrl: publicBase,
      channel,
      subid: result.subids.subid,
      subid2: result.subids.subid2,
      subid3: result.subids.subid3,
    });

    const snippets = formatBroadcastSnippets({
      merchant: result.merchant,
      title: body.title,
      price: body.price,
      mrp: body.mrp,
      shortTrackUrl,
      monetizedUrl: result.monetizedUrl,
    });

    res.setHeader('Cache-Control', 'no-store');
    return res.status(200).json({
      ok: true,
      monetized: result.monetized,
      network: result.network,
      networkLabel: result.networkLabel,
      commissionRetention: result.commissionRetention,
      merchant: serializeMerchantPublic(result.merchant),
      asin: result.asin || null,
      cleanUrl: result.cleanUrl,
      monetizedUrl: result.monetizedUrl,
      shortTrackUrl,
      subids: result.subids,
      snippets,
      networks: getPublicNetworkStatus(effectiveCfg),
    });
  }

  return res.status(405).json({ ok: false, error: 'Method not allowed' });
}
