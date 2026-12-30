import aHandler from '../api_handlers/a.js';
import adminHandler from '../api_handlers/admin.js';
import chatHandler from '../api_handlers/chat.js';
import dbExplorerHandler from '../api_handlers/db-explorer.js';
import dbDealsHandler from '../api_handlers/db/deals.js';
import goHandler from '../api_handlers/go.js';
import upsertDealHandler from '../api_handlers/internal/deals/upsert.js';
import priceAlertsHandler from '../api_handlers/price-alerts.js';
import promoteDispatchHandler from '../api_handlers/promote/dispatch.js';
import resolveUrlHandler from '../api_handlers/resolve-url.js';
import seoGrowthHandler from '../api_handlers/seo/growth.js';
import sitemapHandler from '../api_handlers/sitemap.js';
import trackClickHandler from '../api_handlers/track-click.js';
import linkKitHandler from '../api_handlers/link-kit.js';
import outHandler from '../api_handlers/out.js';
import priceHistoryHandler from '../api_handlers/price-history.js';
import imgProxyHandler from '../api_handlers/img-proxy.js';

const EXACT_ROUTES = new Map([
  ['/api/admin', adminHandler],
  ['/api/db-explorer', dbExplorerHandler],
  ['/api/db/deals', dbDealsHandler],
  ['/api/promote/dispatch', promoteDispatchHandler],
  ['/api/seo/growth', seoGrowthHandler],
  ['/api/chat', chatHandler],
  ['/api/resolve-url', resolveUrlHandler],
  ['/api/resolve', resolveUrlHandler],
  ['/api/track-click', trackClickHandler],
  ['/api/sitemap', sitemapHandler],
  ['/api/price-alerts', priceAlertsHandler],
  ['/api/internal/deals/upsert', upsertDealHandler],
  ['/api/link-kit', linkKitHandler],
  ['/api/out', outHandler],
  ['/out', outHandler],
  ['/api/price-history', priceHistoryHandler],
  ['/api/img-proxy', imgProxyHandler],
]);

const AVAILABLE_ROUTES = [
  '/api/health',
  '/api/admin',
  '/api/db-explorer',
  '/api/db/deals',
  '/api/promote/dispatch',
  '/api/seo/growth',
  '/api/chat',
  '/api/resolve-url',
  '/api/resolve',
  '/api/track-click',
  '/api/sitemap',
  '/api/price-alerts',
  '/api/internal/deals/upsert',
  '/api/link-kit',
  '/api/price-history',
  '/api/img-proxy',
  '/out',
  '/go/:asin',
  '/a/:asin',
];

function ensureResponseHelpers(res) {
  if (typeof res.status !== 'function') {
    res.status = function status(code) {
      res.statusCode = code;
      return res;
    };
  }
  if (typeof res.json !== 'function') {
    res.json = function json(payload) {
      if (!res.headersSent) {
        res.setHeader('Content-Type', 'application/json; charset=utf-8');
      }
      res.end(JSON.stringify(payload));
      return res;
    };
  }
  if (typeof res.send !== 'function') {
    res.send = function send(body) {
      if (body === undefined || body === null) {
        res.end();
        return res;
      }
      if (typeof body === 'object' && !Buffer.isBuffer(body)) {
        return res.json(body);
      }
      res.end(body);
      return res;
    };
  }
  if (typeof res.redirect !== 'function') {
    res.redirect = function redirect(statusOrUrl, maybeUrl) {
      const statusCode = typeof statusOrUrl === 'number' ? statusOrUrl : 302;
      const location = typeof statusOrUrl === 'number' ? maybeUrl : statusOrUrl;
      res.statusCode = statusCode;
      res.setHeader('Location', String(location || '/'));
      res.end();
      return res;
    };
  }
  return res;
}

function normalizeRoutePath(rawPath) {
  let clean = String(rawPath || '/').trim();
  if (!clean.startsWith('/')) clean = `/${clean}`;
  clean = clean.replace(/\/{2,}/g, '/');
  if (clean.length > 1 && clean.endsWith('/')) {
    clean = clean.slice(0, -1);
  }
  return clean;
}

function extractRequestContext(req) {
  const host = req.headers?.host || 'bharatbazaro.com';
  const parsed = new URL(req.url || '/api/health', `https://${host}`);
  const rewrittenPath = parsed.searchParams.get('__path') || req.query?.__path || '';
  const routePath = normalizeRoutePath(rewrittenPath || parsed.pathname);

  // Remove internal rewrite helper param before forwarding to route handlers
  parsed.searchParams.delete('__path');

  const queryObj = {};
  for (const [k, v] of parsed.searchParams.entries()) {
    if (Object.prototype.hasOwnProperty.call(queryObj, k)) {
      if (Array.isArray(queryObj[k])) {
        queryObj[k].push(v);
      } else {
        queryObj[k] = [queryObj[k], v];
      }
    } else {
      queryObj[k] = v;
    }
  }

  // Merge any pre-parsed req.query fields (excluding __path)
  if (req.query && typeof req.query === 'object') {
    for (const [k, v] of Object.entries(req.query)) {
      if (k === '__path') continue;
      if (!Object.prototype.hasOwnProperty.call(queryObj, k)) {
        queryObj[k] = v;
      }
    }
  }

  const search = parsed.searchParams.toString();
  req.url = search ? `${routePath}?${search}` : routePath;
  req.query = queryObj;

  return { routePath, queryObj };
}

async function ensureRequestBody(req) {
  if (req.body !== undefined) return;
  const method = String(req.method || 'GET').toUpperCase();
  if (!['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) return;
  if (typeof req.on !== 'function' || req.readableEnded) return;
  const chunks = [];
  await new Promise((resolve) => {
    req.on('data', (c) => chunks.push(Buffer.isBuffer(c) ? c : Buffer.from(c)));
    req.on('end', resolve);
    req.on('error', resolve);
  });
  if (!chunks.length) return;
  const raw = Buffer.concat(chunks).toString('utf8').trim();
  if (!raw) return;
  try {
    req.body = JSON.parse(raw);
  } catch {
    req.body = raw;
  }
}

export default async function handler(req, res) {
  ensureResponseHelpers(res);

  try {
    await ensureRequestBody(req);
    const { routePath, queryObj } = extractRequestContext(req);
    const lowerPath = routePath.toLowerCase();

    if (
      lowerPath === '/api' ||
      lowerPath === '/api/health' ||
      lowerPath === '/api/index' ||
      lowerPath === '/api/index.js'
    ) {
      res.setHeader('Cache-Control', 'no-store');
      return res.status(200).json({
        ok: true,
        service: 'bharatbazaro-api',
        runtime: 'vercel-unified',
        serverless_functions: 1,
        routes: AVAILABLE_ROUTES,
        timestamp: new Date().toISOString(),
      });
    }

    const exactHandler = EXACT_ROUTES.get(lowerPath);
    if (exactHandler) {
      return await exactHandler(req, res);
    }

    if (lowerPath === '/api/__blocked') {
      res.setHeader('Cache-Control', 'no-store');
      res.setHeader('X-Robots-Tag', 'noindex, nofollow');
      return res.status(403).json({
        ok: false,
        error: 'Access forbidden.',
      });
    }

    if (lowerPath === '/go' || lowerPath.startsWith('/go/')) {
      const asinSegment = routePath.slice(4).split('/')[0] || '';
      if (asinSegment) {
        req.params = { ...(req.params || {}), asin: asinSegment };
        if (!queryObj.asin) {
          queryObj.asin = asinSegment;
        }
      }
      return await goHandler(req, res);
    }

    if (lowerPath === '/a' || lowerPath.startsWith('/a/')) {
      const asinSegment = routePath.slice(3).split('/')[0] || '';
      if (asinSegment) {
        req.params = { ...(req.params || {}), asin: asinSegment };
        if (!queryObj.asin) {
          queryObj.asin = asinSegment;
        }
      }
      return await aHandler(req, res);
    }

    return res.status(404).json({
      ok: false,
      error: 'API route not found',
      path: routePath,
    });
  } catch (err) {
    console.error('[Vercel Unified API Error]', err);
    if (!res.headersSent) {
      return res.status(500).json({
        ok: false,
        error: 'Internal Server Error',
      });
    }
    return undefined;
  }
}
