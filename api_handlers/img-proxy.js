/**
 * api_handlers/img-proxy.js
 * SSRF-safe Amazon product image proxy for BharatBazaro's Deal Poster Studio.
 * Allows HTML5 Canvas to render crisp 2x HD deal posters from Amazon CDN thumbnails
 * without cross-origin canvas tainting.
 */

const ALLOWED_IMAGE_HOSTS = new Set([
  'm.media-amazon.com',
  'images-eu.ssl-images-amazon.com',
  'images-na.ssl-images-amazon.com',
  'images-amazon.com',
]);

const MAX_BYTES = 5 * 1024 * 1024; // 5 MB safety cap
const FETCH_TIMEOUT_MS = 6500;

function validateAmazonImageUrl(rawUrl) {
  if (!rawUrl || typeof rawUrl !== 'string') return null;
  let parsed;
  try {
    parsed = new URL(rawUrl.trim());
  } catch {
    return null;
  }
  if (parsed.protocol !== 'https:') return null;
  if (parsed.username || parsed.password) return null;
  if (parsed.port && parsed.port !== '443') return null;
  const host = parsed.hostname.toLowerCase();
  if (!ALLOWED_IMAGE_HOSTS.has(host)) return null;
  return parsed.toString();
}

export default async function imgProxyHandler(req, res) {
  if (req.method === 'OPTIONS') {
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS');
    return res.status(204).end();
  }

  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const rawUrl = req.query?.url;
  const safeUrl = validateAmazonImageUrl(rawUrl);
  if (!safeUrl) {
    return res.status(400).json({ ok: false, error: 'Only verified Amazon HTTPS image URLs are allowed.' });
  }

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);

  try {
    const upstream = await fetch(safeUrl, {
      method: 'GET',
      redirect: 'error',
      signal: controller.signal,
      headers: {
        'User-Agent': 'Mozilla/5.0 (compatible; BharatBazaroPosterStudio/1.0)',
        Accept: 'image/webp,image/png,image/jpeg,image/*;q=0.8',
      },
    });

    if (!upstream.ok) {
      return res.status(502).json({ ok: false, error: `Upstream image error (${upstream.status})` });
    }

    const contentType = String(upstream.headers.get('content-type') || '').split(';')[0].trim().toLowerCase();
    if (!contentType.startsWith('image/') || contentType === 'image/svg+xml') {
      return res.status(415).json({ ok: false, error: 'Upstream response is not a supported raster image.' });
    }

    const contentLen = Number(upstream.headers.get('content-length') || 0);
    if (contentLen > MAX_BYTES) {
      return res.status(413).json({ ok: false, error: 'Image exceeds 5MB limit.' });
    }

    const arrayBuf = await upstream.arrayBuffer();
    if (arrayBuf.byteLength > MAX_BYTES) {
      return res.status(413).json({ ok: false, error: 'Image exceeds 5MB limit.' });
    }

    res.setHeader('Content-Type', contentType);
    res.setHeader('Cache-Control', 'public, max-age=86400, immutable');
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('X-Content-Type-Options', 'nosniff');
    return res.status(200).send(Buffer.from(arrayBuf));
  } catch (err) {
    const isAbort = err && err.name === 'AbortError';
    return res.status(isAbort ? 504 : 502).json({
      ok: false,
      error: isAbort ? 'Image fetch timed out.' : 'Failed to fetch product image.',
    });
  } finally {
    clearTimeout(timeout);
  }
}
