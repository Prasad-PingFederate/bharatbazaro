/**
 * api/seo/growth.js
 * Protected OpenSEO & EveryApp Growth API Endpoint (/api/seo/growth)
 * Auth: Admin session Bearer token OR Authorization: Bearer <ADMIN_API_SECRET>
 *
 * GET  /api/seo/growth?action=overview|report
 * POST /api/seo/growth?action=audit|indexnow|keyword|dataforseo|pagespeed|ai_prompt
 * DELETE /api/seo/growth?action=keyword|ai_prompt&id=...
 */

import { z } from 'zod';
import {
  requireAdminOrApiSecret,
  setRestrictedAdminHeaders,
} from '../../utils/admin_auth.js';
import {
  buildSeoMarkdownReport,
  deleteAiPrompt,
  deleteTrackedKeyword,
  getSeoOverview,
  lookupDataForSeoKeywords,
  pingIndexNow,
  runPageSpeedCheck,
  runTechnicalSiteAudit,
  upsertAiPrompt,
  upsertTrackedKeyword,
} from '../../utils/seo_growth.js';

const KeywordSchema = z.object({
  id: z.string().trim().max(64).optional(),
  keyword: z.string().trim().min(2).max(120),
  targetPath: z.string().trim().max(180).optional(),
  intent: z.enum(['Transactional', 'Commercial', 'Informational', 'Navigational']).optional(),
  currentRank: z.union([z.coerce.number().int().min(1).max(100), z.null(), z.literal('')]).optional(),
  searchVolume: z.union([z.coerce.number().int().min(0).max(50000000), z.null()]).optional(),
  difficulty: z.union([z.coerce.number().int().min(0).max(100), z.null()]).optional(),
  notes: z.string().trim().max(180).optional(),
});

const AiPromptSchema = z.object({
  id: z.string().trim().max(64).optional(),
  prompt: z.string().trim().min(5).max(220),
  engine: z.enum(['ChatGPT', 'Perplexity', 'Gemini', 'Claude']).default('ChatGPT'),
  targetPath: z.string().trim().max(180).optional(),
  status: z.enum(['Not Checked', 'Cited', 'Mentioned', 'Not Cited']).default('Not Checked'),
  citedUrl: z.string().trim().max(240).optional(),
  notes: z.string().trim().max(180).optional(),
});

const IndexNowSchema = z.object({
  paths: z.array(z.string().trim().max(200)).max(50).optional(),
});

const DataForSeoSchema = z.object({
  keywords: z.array(z.string().trim().min(2).max(120)).min(1).max(20),
});

const PageSpeedSchema = z.object({
  path: z.string().trim().max(180).default('/'),
});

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

  const session = requireAdminOrApiSecret(req, res);
  if (!session) return;

  const url = new URL(req.url, `http://${req.headers.host || 'localhost:3000'}`);
  const action = (url.searchParams.get('action') || 'overview').trim();

  if (req.method === 'GET') {
    if (action === 'report') {
      const md = buildSeoMarkdownReport();
      res.setHeader('Content-Type', 'text/markdown; charset=utf-8');
      res.setHeader('Content-Disposition', 'attachment; filename="bharatbazaro-openseo-report.md"');
      return res.status(200).send(md);
    }

    const overview = getSeoOverview();
    return res.status(200).json({ ok: true, ...overview });
  }

  if (req.method === 'POST') {
    const body = parseBody(req);

    if (action === 'audit') {
      const audit = runTechnicalSiteAudit({ persist: true });
      return res.status(200).json({ ok: true, audit });
    }

    if (action === 'indexnow') {
      const parsed = IndexNowSchema.safeParse(body);
      if (!parsed.success) {
        return res.status(400).json({ ok: false, error: 'Invalid URL paths for IndexNow.' });
      }
      const log = await pingIndexNow(parsed.data.paths || []);
      return res.status(200).json({ ok: true, log });
    }

    if (action === 'keyword') {
      const parsed = KeywordSchema.safeParse(body);
      if (!parsed.success) {
        return res.status(400).json({
          ok: false,
          error: 'Invalid keyword payload.',
          issues: parsed.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`),
        });
      }
      const keyword = upsertTrackedKeyword(parsed.data);
      return res.status(200).json({ ok: true, keyword });
    }

    if (action === 'dataforseo') {
      const parsed = DataForSeoSchema.safeParse(body);
      if (!parsed.success) {
        return res.status(400).json({ ok: false, error: 'Provide 1 to 20 keywords for DataForSEO lookup.' });
      }
      const result = await lookupDataForSeoKeywords(parsed.data.keywords);
      return res.status(result.ok ? 200 : 400).json(result);
    }

    if (action === 'pagespeed') {
      const parsed = PageSpeedSchema.safeParse(body);
      if (!parsed.success) {
        return res.status(400).json({ ok: false, error: 'Invalid path for PageSpeed check.' });
      }
      const result = await runPageSpeedCheck(parsed.data.path);
      return res.status(result.ok ? 200 : 400).json(result);
    }

    if (action === 'ai_prompt') {
      const parsed = AiPromptSchema.safeParse(body);
      if (!parsed.success) {
        return res.status(400).json({
          ok: false,
          error: 'Invalid AI visibility prompt payload.',
          issues: parsed.error.issues.map((i) => `${i.path.join('.')}: ${i.message}`),
        });
      }
      const prompt = upsertAiPrompt(parsed.data);
      return res.status(200).json({ ok: true, prompt });
    }

    return res.status(400).json({ ok: false, error: 'Unsupported SEO growth action.' });
  }

  if (req.method === 'DELETE') {
    const id = String(url.searchParams.get('id') || '').trim();
    if (!id) {
      return res.status(400).json({ ok: false, error: 'Missing id parameter.' });
    }
    if (action === 'keyword') {
      const removed = deleteTrackedKeyword(id);
      return res.status(removed ? 200 : 404).json({ ok: removed, error: removed ? undefined : 'Keyword not found.' });
    }
    if (action === 'ai_prompt') {
      const removed = deleteAiPrompt(id);
      return res.status(removed ? 200 : 404).json({ ok: removed, error: removed ? undefined : 'Prompt not found.' });
    }
    return res.status(400).json({ ok: false, error: 'Unsupported delete action.' });
  }

  res.setHeader('Allow', 'GET, POST, DELETE, OPTIONS');
  return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
}
