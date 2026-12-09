import express from 'express';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

import aHandler from './api_handlers/a.js';
import goHandler from './api_handlers/go.js';
import chatHandler from './api_handlers/chat.js';
import resolveUrlHandler from './api_handlers/resolve-url.js';
import trackClickHandler from './api_handlers/track-click.js';
import sitemapHandler from './api_handlers/sitemap.js';
import upsertDealHandler from './api_handlers/internal/deals/upsert.js';
import priceAlertsHandler from './api_handlers/price-alerts.js';
import dbExplorerHandler from './api_handlers/db-explorer.js';
import adminHandler from './api_handlers/admin.js';
import dbDealsHandler from './api_handlers/db/deals.js';
import promoteDispatchHandler from './api_handlers/promote/dispatch.js';
import seoGrowthHandler from './api_handlers/seo/growth.js';
import outHandler from './api_handlers/out.js';
import linkKitHandler from './api_handlers/link-kit.js';
import priceHistoryHandler from './api_handlers/price-history.js';
import imgProxyHandler from './api_handlers/img-proxy.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = __dirname;

const app = express();
const PORT = Number(process.env.PORT) || 3000;
const HOST = '0.0.0.0';

app.disable('x-powered-by');

// Parse JSON and text/plain bodies (navigator.sendBeacon sends text/plain)
app.use(express.json({ limit: '1mb' }));
app.use(express.text({ type: 'text/plain', limit: '1mb' }));
app.use(express.urlencoded({ extended: true }));

// Helper to wrap async Vercel-style handlers safely
function wrapHandler(handler) {
  return async (req, res, next) => {
    try {
      await handler(req, res);
    } catch (err) {
      next(err);
    }
  };
}

// ── Admin Subdomain Routing (e.g. admin.bharatbazaro.com without extra domain) ──
function isAdminHost(req) {
  const rawHost = String(req.headers['x-forwarded-host'] || req.headers.host || '').toLowerCase();
  const hostOnly = rawHost.split(':')[0];
  return hostOnly === 'admin.bharatbazaro.com' || hostOnly.startsWith('admin.');
}

app.use((req, res, next) => {
  if (isAdminHost(req)) {
    res.setHeader('X-Robots-Tag', 'noindex, nofollow');
  }
  next();
});

app.get(['/', '/index.html'], (req, res, next) => {
  if (isAdminHost(req)) {
    return res.sendFile(path.join(ROOT_DIR, 'promote.html'));
  }
  next();
});

// ── Redirects (from vercel.json) ─────────────────────────────────────────────
app.get(['/mobiles.html', '/mobiles'], (_req, res) => {
  res.redirect(301, '/home.html');
});

// ── API & Shortlink Routes (from vercel.json) ────────────────────────────────
app.get(['/api', '/api/health'], (_req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.status(200).json({
    ok: true,
    service: 'bharatbazaro-api',
    runtime: 'express',
    serverless_functions: 1,
    timestamp: new Date().toISOString(),
  });
});
app.all(['/api/resolve-url', '/api/resolve'], wrapHandler(resolveUrlHandler));
app.all('/api/chat', wrapHandler(chatHandler));
app.all('/api/track-click', wrapHandler(trackClickHandler));
app.all('/api/sitemap', wrapHandler(sitemapHandler));
app.all('/api/internal/deals/upsert', wrapHandler(upsertDealHandler));
app.all('/api/price-alerts', wrapHandler(priceAlertsHandler));
app.all('/api/db-explorer', wrapHandler(dbExplorerHandler));
app.all('/api/db/deals', wrapHandler(dbDealsHandler));
app.all('/api/promote/dispatch', wrapHandler(promoteDispatchHandler));
app.all('/api/seo/growth', wrapHandler(seoGrowthHandler));
app.all('/api/admin', wrapHandler(adminHandler));
app.all('/api/link-kit', wrapHandler(linkKitHandler));
app.all('/api/price-history', wrapHandler(priceHistoryHandler));
app.all('/api/img-proxy', wrapHandler(imgProxyHandler));
app.get(['/out', '/api/out'], wrapHandler(outHandler));
app.get(['/go/:asin', '/go'], wrapHandler(goHandler));
app.get(['/a/:asin', '/a'], wrapHandler(aHandler));

// ── Page Rewrites & Legacy Deal Recovery ─────────────────────────────────────
app.get('/admin', (_req, res) => {
  res.sendFile(path.join(ROOT_DIR, 'promote.html'));
});

app.get(['/db-explorer', '/db-explorer.html', '/admin/db', '/db'], (_req, res) => {
  res.sendFile(path.join(ROOT_DIR, 'db-explorer.html'));
});

app.get('/deals/today', (_req, res) => {
  try {
    const dealsDir = path.join(ROOT_DIR, 'deals');
    if (fs.existsSync(dealsDir)) {
      const files = fs
        .readdirSync(dealsDir)
        .filter((f) => /^\d{4}-\d{2}-\d{2}\.html$/.test(f))
        .sort()
        .reverse();
      if (files.length > 0) {
        return res.redirect(302, `/deals/${files[0]}`);
      }
    }
  } catch (_) {}
  return res.redirect(302, '/deals.html');
});

app.get(['/deal/:asin.html', '/deal/:asin'], (req, res) => {
  const rawAsin = String(req.params.asin || '').replace(/\.html$/i, '').trim().toUpperCase();
  if (!/^[A-Z0-9]{10}$/.test(rawAsin)) {
    return res.redirect(302, '/#dealsSection');
  }
  const dealDir = path.resolve(ROOT_DIR, 'deal');
  const dealFile = path.resolve(dealDir, `${rawAsin}.html`);
  if (dealFile.startsWith(dealDir + path.sep) && fs.existsSync(dealFile)) {
    return res.sendFile(dealFile);
  }
  // Recover traffic from old purged/unverified ASIN links instead of 404
  return res.redirect(302, '/#dealsSection');
});

app.get('/privacy', (_req, res) => {
  res.sendFile(path.join(ROOT_DIR, 'privacy-policy.html'));
});

app.get('/terms', (_req, res) => {
  res.sendFile(path.join(ROOT_DIR, 'terms-of-service.html'));
});

// ── Block Internal / Non-Public Paths ────────────────────────────────────────
const BLOCKED_PREFIXES = [
  '/api/',
  '/api_handlers/',
  '/dealbot/',
  '/sales-desk/',
  '/scripts/',
  '/tests/',
  '/reports/',
  '/prisma/',
  '/.github/',
  '/node_modules/',
];

const BLOCKED_FILES = new Set([
  '/server.js',
  '/package.json',
  '/package-lock.json',
  '/metadata.json',
  '/vercel.json',
  '/pyproject.toml',
  '/requirements.txt',
  '/run_once.py',
  '/.env',
  '/.env.local',
  '/.env.example',
  '/.gitignore',
  '/.gitattributes',
  '/.vercelignore',
  '/data/price_alerts.json',
  '/data/admin_state.json',
  '/data/affiliate_networks.json',
  '/data/sales_stack_db.json',
  '/data/seo_growth_db.json',
  '/utils/admin_auth.js',
  '/utils/click_logger.js',
  '/utils/sales_stack.js',
  '/utils/sales_db.js',
  '/utils/seo_growth.js',
  '/utils/affiliate_tags.js',
  '/utils/amazon_deeplink.js',
  '/utils/multi_affiliate.js',
  '/utils/affiliate_networks_store.js',
]);

app.use((req, res, next) => {
  const reqPath = req.path.toLowerCase();
  if (
    BLOCKED_FILES.has(reqPath) ||
    reqPath.startsWith('/.env') ||
    reqPath.startsWith('/.git') ||
    BLOCKED_PREFIXES.some((prefix) => reqPath.startsWith(prefix)) ||
    (reqPath.startsWith('/data/') && !reqPath.endsWith('.json'))
  ) {
    return res.status(404).sendFile(path.join(ROOT_DIR, '404.html'));
  }
  next();
});

// ── Cache & CORS Headers (from vercel.json) ──────────────────────────────────
app.use('/data', (_req, res, next) => {
  res.setHeader('Cache-Control', 'public, max-age=60, must-revalidate');
  res.setHeader('Access-Control-Allow-Origin', '*');
  next();
});

app.use((req, res, next) => {
  if (/\.(css|js)$/i.test(req.path) || req.path === '/' || req.path === '/index.html') {
    res.setHeader('Cache-Control', 'public, max-age=60, must-revalidate');
  }
  next();
});

// ── Static Files with Clean URLs (cleanUrls: true) ───────────────────────────
app.use(
  express.static(ROOT_DIR, {
    extensions: ['html'],
    index: 'index.html',
    dotfiles: 'ignore',
  })
);

// ── 404 Fallback ─────────────────────────────────────────────────────────────
app.use((_req, res) => {
  const notFoundPath = path.join(ROOT_DIR, '404.html');
  if (fs.existsSync(notFoundPath)) {
    return res.status(404).sendFile(notFoundPath);
  }
  res.status(404).send('Not Found');
});

// ── Error Handler ────────────────────────────────────────────────────────────
app.use((err, _req, res, _next) => {
  console.error('[Server Error]', err);
  if (!res.headersSent) {
    res.status(500).json({ error: 'Internal Server Error' });
  }
});

app.listen(PORT, HOST, () => {
  console.log(`BharatBazaro server running at http://${HOST}:${PORT}`);
});
