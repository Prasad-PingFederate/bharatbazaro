/**
 * api_handlers/chat.js
 * Server-side BazarAI deal finder endpoint (/api/chat) backed by data/live_deals.json
 * and optional GROQ_API_KEY conversational synthesis.
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildAmazonAffiliateUrl } from '../utils/affiliate_tags.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const LIVE_DEALS_PATH = path.join(ROOT_DIR, 'data', 'live_deals.json');

function readActiveDeals() {
  try {
    if (!fs.existsSync(LIVE_DEALS_PATH)) return [];
    const parsed = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((d) => d && !d.expired && !d.price_spiked && d.asin && Number(d.effective_price || d.list_price) > 0);
  } catch {
    return [];
  }
}

function parseMaxBudget(text) {
  const m = String(text || '').match(/(?:under|below|less\s+than|within|<=?)\s*(?:rs\.?|inr|₹)?\s*(\d+)/i);
  return m ? Number(m[1]) : null;
}

function findMatchingDeals(query, limit = 5) {
  const deals = readActiveDeals();
  const maxBudget = parseMaxBudget(query);
  const stopWords = new Set(['under', 'below', 'best', 'top', 'deals', 'deal', 'loot', 'offer', 'offers', 'india', 'amazon', 'find', 'show', 'me', 'for', 'with']);
  const tokens = String(query || '')
    .toLowerCase()
    .replace(/[^\w\s]/g, ' ')
    .split(/\s+/)
    .filter((w) => w.length >= 2 && !stopWords.has(w) && !/^\d+$/.test(w));

  let pool = deals;
  if (maxBudget && maxBudget > 0) {
    pool = pool.filter((d) => Number(d.effective_price || d.list_price) <= maxBudget);
  }

  if (tokens.length > 0) {
    const matched = pool.filter((d) => {
      const hay = `${d.title || ''} ${d.brand || ''} ${d.category || ''} ${d.asin || ''}`.toLowerCase();
      return tokens.some((t) => hay.includes(t));
    });
    pool = matched;
  }

  return pool
    .sort((a, b) => Number(b.effective_discount_pct || b.discount_pct || 0) - Number(a.effective_discount_pct || a.discount_pct || 0))
    .slice(0, limit)
    .map((d) => ({
      asin: d.asin,
      title: d.title,
      category: d.category || 'General',
      price: Math.round(Number(d.effective_price || d.list_price || 0)),
      mrp: Math.round(Number(d.mrp || 0)),
      discount_pct: Math.round(Number(d.effective_discount_pct || d.discount_pct || 0)),
      affiliate_url: buildAmazonAffiliateUrl(d.asin, 'bb-bazarai', d.affiliate_tag || null),
      deal_page: `/deal/${d.asin}.html`,
    }));
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  res.setHeader('Cache-Control', 'no-store');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  if (req.method === 'GET') {
    return res.status(200).json({
      ok: true,
      service: 'bazarai-chat',
      active_deals: readActiveDeals().length,
    });
  }

  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const body = typeof req.body === 'string'
    ? (() => { try { return JSON.parse(req.body || '{}'); } catch { return {}; } })()
    : (req.body || {});
  const message = String(body.message || body.query || body.prompt || '').trim();

  if (!message) {
    return res.status(400).json({ ok: false, error: 'Missing message' });
  }

  const deals = findMatchingDeals(message, 5);
  const summaryLines = deals.map(
    (d, i) => `${i + 1}. ${d.title} — ₹${d.price.toLocaleString('en-IN')} (${d.discount_pct}% off)`
  );

  let reply = deals.length > 0
    ? `Here are top verified Amazon India deals matching "${message}":\n${summaryLines.join('\n')}`
    : `No exact live matches for "${message}" right now. Check BharatBazaro's live grid for fresh drops.`;

  const groqKey = (process.env.GROQ_API_KEY || '').trim();
  if (groqKey && deals.length > 0) {
    try {
      const llmRes = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${groqKey}`,
        },
        signal: AbortSignal.timeout(6000),
        body: JSON.stringify({
          model: 'llama-3.1-8b-instant',
          max_tokens: 220,
          messages: [
            {
              role: 'system',
              content: 'You are BazarAI for BharatBazaro.com. Summarize the provided verified Amazon India deals concisely in INR. Never invent prices.',
            },
            {
              role: 'user',
              content: `User query: ${message}\nVerified deals:\n${summaryLines.join('\n')}`,
            },
          ],
        }),
      });
      if (llmRes.ok) {
        const llmJson = await llmRes.json();
        const text = llmJson?.choices?.[0]?.message?.content?.trim();
        if (text) reply = text;
      }
    } catch {
      // Fall back to deterministic catalog reply
    }
  }

  return res.status(200).json({
    ok: true,
    reply,
    deals,
    disclosure: 'As an Amazon Associate I earn from qualifying purchases.',
  });
}
