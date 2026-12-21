/**
 * api_handlers/sitemap.js
 * Serves sitemap.xml (or dynamically builds one from static HTML pages & live_deals.json).
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const SITEMAP_PATH = path.join(ROOT_DIR, 'sitemap.xml');
const LIVE_DEALS_PATH = path.join(ROOT_DIR, 'data', 'live_deals.json');
const BASE_URL = (process.env.BHARATBAZARO_BASE_URL || 'https://bharatbazaro.com').replace(/\/$/, '');

function escapeXml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

function buildFallbackSitemap() {
  const today = new Date().toISOString().slice(0, 10);
  const urls = [
    `${BASE_URL}/`,
    `${BASE_URL}/deals.html`,
    `${BASE_URL}/home.html`,
    `${BASE_URL}/electronics.html`,
    `${BASE_URL}/beauty.html`,
    `${BASE_URL}/fashion.html`,
    `${BASE_URL}/grocery.html`,
    `${BASE_URL}/coupons.html`,
    `${BASE_URL}/under-99.html`,
    `${BASE_URL}/under-299.html`,
    `${BASE_URL}/under-499.html`,
    `${BASE_URL}/under-999.html`,
  ];

  for (const sub of ['brand', 'collections', 'guides', 'deal']) {
    const dir = path.join(ROOT_DIR, sub);
    if (!fs.existsSync(dir)) continue;
    try {
      for (const file of fs.readdirSync(dir)) {
        if (file.endsWith('.html')) {
          urls.push(`${BASE_URL}/${sub}/${file}`);
        }
      }
    } catch {
      // ignore directory read errors
    }
  }

  if (fs.existsSync(LIVE_DEALS_PATH)) {
    try {
      const deals = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
      if (Array.isArray(deals)) {
        for (const d of deals) {
          const asin = String(d?.asin || '').trim().toUpperCase();
          if (/^[A-Z0-9]{10}$/.test(asin) && !d.expired) {
            const loc = `${BASE_URL}/deal/${asin}.html`;
            if (!urls.includes(loc)) urls.push(loc);
          }
        }
      }
    } catch {
      // ignore parse errors
    }
  }

  const items = [...new Set(urls)]
    .map((u) => `  <url>\n    <loc>${escapeXml(u)}</loc>\n    <lastmod>${today}</lastmod>\n  </url>`)
    .join('\n');

  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${items}\n</urlset>\n`;
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Cache-Control', 'public, max-age=3600, must-revalidate');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  if (req.method !== 'GET' && req.method !== 'HEAD') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  let xml = '';
  try {
    if (fs.existsSync(SITEMAP_PATH)) {
      xml = fs.readFileSync(SITEMAP_PATH, 'utf8');
    }
  } catch {
    xml = '';
  }

  if (!xml.trim()) {
    xml = buildFallbackSitemap();
  }

  res.setHeader('Content-Type', 'application/xml; charset=utf-8');
  return res.status(200).send(xml);
}
