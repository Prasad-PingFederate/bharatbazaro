/**
 * api_handlers/seo/growth.js
 * OpenSEO & EveryApp SEO Growth Engine API (/api/seo/growth).
 */

import { requireAdminOrApiSecret, setRestrictedAdminHeaders } from '../../utils/admin_auth.js';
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

  const auth = requireAdminOrApiSecret(req, res);
  if (!auth) return undefined;

  const action = String(req.query?.action || 'overview').trim().toLowerCase();

  if (action === 'overview' && req.method === 'GET') {
    return res.status(200).json({
      ok: true,
      ...getSeoOverview(),
    });
  }

  if (action === 'report' && req.method === 'GET') {
    const md = buildSeoMarkdownReport();
    res.setHeader('Content-Type', 'text/markdown; charset=utf-8');
    res.setHeader('Content-Disposition', 'attachment; filename="bharatbazaro-openseo-report.md"');
    return res.status(200).send(md);
  }

  if (action === 'keyword') {
    if (req.method === 'POST') {
      try {
        const keyword = upsertTrackedKeyword(parseBody(req));
        return res.status(200).json({ ok: true, keyword });
      } catch (err) {
        return res.status(400).json({ ok: false, error: err?.message || 'Invalid keyword.' });
      }
    }
    if (req.method === 'DELETE') {
      const id = String(req.query?.id || '').trim();
      if (!id) return res.status(400).json({ ok: false, error: 'Missing keyword id.' });
      const deleted = deleteTrackedKeyword(id);
      if (!deleted) return res.status(404).json({ ok: false, error: 'Keyword not found.' });
      return res.status(200).json({ ok: true, deleted: id });
    }
  }

  if (action === 'ai_prompt') {
    if (req.method === 'POST') {
      try {
        const prompt = upsertAiPrompt(parseBody(req));
        return res.status(200).json({ ok: true, prompt });
      } catch (err) {
        return res.status(400).json({ ok: false, error: err?.message || 'Invalid AI prompt.' });
      }
    }
    if (req.method === 'DELETE') {
      const id = String(req.query?.id || '').trim();
      if (!id) return res.status(400).json({ ok: false, error: 'Missing prompt id.' });
      const deleted = deleteAiPrompt(id);
      if (!deleted) return res.status(404).json({ ok: false, error: 'Prompt not found.' });
      return res.status(200).json({ ok: true, deleted: id });
    }
  }

  if (action === 'audit' && req.method === 'POST') {
    const audit = runTechnicalSiteAudit({ persist: true });
    return res.status(200).json({ ok: true, audit });
  }

  if (action === 'indexnow' && req.method === 'POST') {
    const body = parseBody(req);
    const log = await pingIndexNow(Array.isArray(body.paths) ? body.paths : []);
    return res.status(200).json({ ok: true, log });
  }

  if (action === 'dataforseo' && req.method === 'POST') {
    const body = parseBody(req);
    const result = await lookupDataForSeoKeywords(Array.isArray(body.keywords) ? body.keywords : []);
    return res.status(result.ok ? 200 : 400).json(result);
  }

  if (action === 'pagespeed' && req.method === 'POST') {
    const body = parseBody(req);
    const result = await runPageSpeedCheck(body.path || '/');
    return res.status(result.ok ? 200 : 502).json(result);
  }

  return res.status(400).json({ ok: false, error: `Unsupported action or method: ${req.method} ${action}` });
}
