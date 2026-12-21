/**
 * api_handlers/resolve-url.js
 * Resolves Amazon India shortlinks (amzn.in, amzn.to, amzn.eu) or ASINs into
 * canonical BharatBazaro affiliate URLs without triggering WAF blocks.
 */

import { buildAmazonAffiliateUrl } from '../utils/affiliate_tags.js';
import { getStoredTagOverride } from '../utils/sales_db.js';

const ASIN_PATH_RE = /(?:\/dp\/|\/gp\/product\/|\/gp\/aw\/d\/|\/asin\/|\/d\/)([A-Z0-9]{10})/i;
const DIRECT_ASIN_RE = /^(?:B0[A-Z0-9]{8}|[0-9]{9}[0-9X]|B[A-Z0-9]{9})$/i;
const URL_EXTRACT_RE = /(https?:\/\/[^\s]+)/i;
const ALLOWED_AMAZON_HOSTS = ['amazon.in', 'amzn.in', 'amzn.to', 'amzn.eu', 'amazon.com'];

function isAllowedAmazonHost(hostname) {
  const host = String(hostname || '').toLowerCase();
  return ALLOWED_AMAZON_HOSTS.some((domain) => host === domain || host.endsWith(`.${domain}`));
}

function buildPayload(asin, subtag, resolvedUrl = '') {
  const overrideTag = getStoredTagOverride(asin);
  const payload = {
    asin,
    affiliate_url: buildAmazonAffiliateUrl(asin, subtag, overrideTag),
  };
  if (resolvedUrl) {
    payload.resolved_url = resolvedUrl;
  }
  return payload;
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  res.setHeader('Cache-Control', 'public, max-age=3600');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  if (req.method !== 'GET') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const reqUrl = new URL(req.url || '/api/resolve', `https://${req.headers?.host || 'bharatbazaro.com'}`);
  const rawInput = String(
    req.query?.input ?? req.query?.url ?? reqUrl.searchParams.get('input') ?? reqUrl.searchParams.get('url') ?? ''
  ).trim();
  const subtag = String(req.query?.subtag ?? reqUrl.searchParams.get('subtag') ?? 'bb-analyzer').trim() || 'bb-analyzer';

  if (!rawInput) {
    return res.status(400).json({ error: 'Missing input or url parameter' });
  }

  // 1. Direct ASIN input
  if (DIRECT_ASIN_RE.test(rawInput) && /\d/.test(rawInput)) {
    return res.status(200).json(buildPayload(rawInput.toUpperCase(), subtag));
  }

  // 2. Standard Amazon URL containing ASIN
  const directPathMatch = rawInput.match(ASIN_PATH_RE);
  if (directPathMatch) {
    return res.status(200).json(buildPayload(directPathMatch[1].toUpperCase(), subtag));
  }

  // 3. Extract URL from share text
  const urlMatch = rawInput.match(URL_EXTRACT_RE);
  if (!urlMatch) {
    return res.status(400).json({ error: 'No valid Amazon link or ASIN found' });
  }

  let currentUrl;
  try {
    const parsed = new URL(urlMatch[1].trim());
    if ((parsed.protocol !== 'https:' && parsed.protocol !== 'http:') || !isAllowedAmazonHost(parsed.hostname)) {
      return res.status(400).json({ error: 'Only Amazon links are supported' });
    }
    currentUrl = parsed.toString();
  } catch {
    return res.status(400).json({ error: 'Invalid Amazon URL' });
  }

  // 4. Follow redirects manually and inspect Location headers for ASIN
  try {
    let lastLocation = currentUrl;
    for (let hop = 0; hop < 5; hop++) {
      const resp = await fetch(currentUrl, {
        method: 'GET',
        redirect: 'manual',
        signal: AbortSignal.timeout(6000),
        headers: {
          'User-Agent': 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36',
          Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
          'Accept-Language': 'en-US,en;q=0.9',
        },
      });

      const location = resp.headers.get('location');
      if (location) {
        const nextUrl = new URL(location, currentUrl).toString();
        lastLocation = nextUrl;
        const mLoc = nextUrl.match(ASIN_PATH_RE);
        if (mLoc) {
          return res.status(200).json(buildPayload(mLoc[1].toUpperCase(), subtag, nextUrl));
        }
        const nextHost = new URL(nextUrl).hostname;
        if (!isAllowedAmazonHost(nextHost)) {
          return res.status(400).json({ error: 'Redirect left allowed Amazon domains' });
        }
        currentUrl = nextUrl;
        continue;
      }

      const finalMatch = (resp.url || currentUrl).match(ASIN_PATH_RE);
      if (finalMatch) {
        return res.status(200).json(buildPayload(finalMatch[1].toUpperCase(), subtag, resp.url || currentUrl));
      }

      if (!resp.ok) {
        return res.status(502).json({ error: `Redirect resolution HTTP error: ${resp.status}` });
      }

      return res.status(422).json({
        error: 'Could not extract ASIN from redirected page',
        resolved_url: lastLocation,
      });
    }

    return res.status(422).json({
      error: 'Too many redirects without finding ASIN',
      resolved_url: lastLocation,
    });
  } catch (err) {
    return res.status(502).json({ error: `Redirect resolution failed: ${err?.message || 'network error'}` });
  }
}
