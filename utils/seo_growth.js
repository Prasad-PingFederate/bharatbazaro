/**
 * utils/seo_growth.js
 * OpenSEO & EveryApp-inspired SEO Growth Engine for BharatBazaro.com
 *
 * Capabilities:
 * 1. Technical Site Audit — crawls real local HTML pages, sitemap.xml, robots.txt, llms.txt
 * 2. Keyword Research & Rank Tracker — mines live catalog keywords + optional DataForSEO India API
 * 3. Content Gap Detector — finds active brands/categories in live_deals.json missing landing pages
 * 4. AI Visibility (GEO/AEO) Prompt Tracker — tracks ChatGPT/Perplexity/Gemini/Claude citations + llms.txt readiness
 * 5. IndexNow Instant Ping — submits BharatBazaro URLs to IndexNow, Bing, and Yandex + logs history
 * 6. Google PageSpeed Insights — optional live Core Web Vitals & Lighthouse SEO check for bharatbazaro.com
 * 7. EveryApp / OpenSEO Gateway Bridge & Markdown Report Export
 *
 * Persists to data/seo_growth_db.json (with /tmp fallback) and mirrors into data/state.sqlite3
 * via parameterized SQLite queries (`seo_keywords`, `seo_audits`, `seo_index_logs`, `seo_ai_prompts`).
 */

import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFile } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT_DIR = path.resolve(__dirname, '..');
const DATA_DIR = path.join(ROOT_DIR, 'data');
const LIVE_DEALS_PATH = path.join(DATA_DIR, 'live_deals.json');
const STATE_DB_PATH = path.join(DATA_DIR, 'state.sqlite3');
const SEO_DB_FILE = path.join(DATA_DIR, 'seo_growth_db.json');
const TMP_SEO_DB_FILE = path.join('/tmp', 'bharatbazaro_seo_growth_db.json');

const SITE_HOST = 'bharatbazaro.com';
const SITE_ORIGIN = `https://${SITE_HOST}`;
const INDEXNOW_KEY = 'e4f6208bb56b46bda5a782a20f92dcb1';
const INDEXNOW_ENDPOINTS = [
  { name: 'IndexNow.org', url: 'https://api.indexnow.org/indexnow' },
  { name: 'Bing IndexNow', url: 'https://www.bing.com/indexnow' },
  { name: 'Yandex IndexNow', url: 'https://yandex.com/indexnow' },
];

const CORE_HTML_PAGES = [
  'index.html',
  'deals.html',
  'home.html',
  'electronics.html',
  'beauty.html',
  'fashion.html',
  'grocery.html',
  'coupons.html',
  'under-99.html',
  'under-299.html',
  'under-499.html',
  'under-999.html',
];

const AI_CRAWLER_AGENTS = [
  'Googlebot',
  'Google-Extended',
  'OAI-SearchBot',
  'ChatGPT-User',
  'PerplexityBot',
  'ClaudeBot',
  'Bingbot',
];

function makeId(prefix = 'seo') {
  return `${prefix}_${crypto.randomBytes(6).toString('hex')}`;
}

export function isSafeExternalUrl(rawUrl) {
  try {
    const parsed = new URL(String(rawUrl || '').trim());
    if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
      return { safe: false, reason: 'Only http/https endpoints are allowed.' };
    }
    const host = parsed.hostname.toLowerCase();
    if (
      host === 'localhost' ||
      host === '127.0.0.1' ||
      host === '0.0.0.0' ||
      host === '::1' ||
      host === '169.254.169.254' ||
      host.endsWith('.local') ||
      host.endsWith('.internal') ||
      /^10\./.test(host) ||
      /^192\.168\./.test(host) ||
      /^172\.(1[6-9]|2\d|3[01])\./.test(host)
    ) {
      return { safe: false, reason: `Blocked private/loopback host: ${host}` };
    }
    return { safe: true, url: parsed.toString() };
  } catch {
    return { safe: false, reason: 'Invalid URL' };
  }
}

function normalizeSitePath(rawPath) {
  const s = String(rawPath || '/').trim();
  if (!s) return '/';
  if (s.startsWith(SITE_ORIGIN)) {
    try {
      const u = new URL(s);
      return u.pathname || '/';
    } catch {
      return '/';
    }
  }
  const clean = s.startsWith('/') ? s : `/${s}`;
  // Strip dangerous characters or protocol tricks
  if (/[\s<>"'`\\]/.test(clean) || clean.includes('..')) {
    return '/';
  }
  return clean.slice(0, 180);
}

function defaultSeedKeywords() {
  const now = new Date().toISOString();
  return [
    {
      id: 'kw_seed_loot_today',
      keyword: 'amazon india loot deals today',
      targetPath: '/collections/loot-of-the-day.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'catalog-seed',
      notes: 'Primary daily discovery term for storefront & loot collection',
      updatedAt: now,
    },
    {
      id: 'kw_seed_under_99',
      keyword: 'amazon deals under 99 india',
      targetPath: '/under-99.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'catalog-seed',
      notes: 'High-CVR impulse cookie-magnet landing page',
      updatedAt: now,
    },
    {
      id: 'kw_seed_under_499',
      keyword: 'best amazon deals under 499',
      targetPath: '/under-499.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'catalog-seed',
      notes: 'Core budget shopping store page',
      updatedAt: now,
    },
    {
      id: 'kw_seed_hidden_coupons',
      keyword: 'amazon india hidden checkbox coupons',
      targetPath: '/coupons.html',
      intent: 'Commercial',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'catalog-seed',
      notes: 'Pairs /coupons.html with evergreen coupon guide',
      updatedAt: now,
    },
    {
      id: 'kw_seed_philips_airfryer',
      keyword: 'philips air fryer lowest price amazon india',
      targetPath: '/brand/philips.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'catalog-seed',
      notes: 'High-commission home appliance anchor term',
      updatedAt: now,
    },
    {
      id: 'kw_seed_earbuds_deals',
      keyword: 'best earbuds deals amazon india today',
      targetPath: '/guides/best-earbuds-headphones-deals-india.html',
      intent: 'Commercial',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'catalog-seed',
      notes: 'Evergreen audio buying guide + boAt / Sony / OnePlus brand links',
      updatedAt: now,
    },
    {
      id: 'kw_seed_kitchen_appliances',
      keyword: 'home kitchen appliances price drop india',
      targetPath: '/home.html',
      intent: 'Commercial',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'catalog-seed',
      notes: 'Highest Amazon Associates commission category (6%-8%)',
      updatedAt: now,
    },
    {
      id: 'kw_seed_havells_deals',
      keyword: 'havells geyser purifier deals amazon india',
      targetPath: '/brand/havells.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'catalog-seed',
      notes: 'Matches active Havells anchor deals in catalog [Organic-Only]',
      updatedAt: now,
    },
    // ── Full 2027 Indian Festival & Sale Season Seeds (Ads-Safe & Organic) ──
    {
      id: 'kw_fest_calendar_2027',
      keyword: 'upcoming online sales india 2027',
      targetPath: '/sales/index.html',
      intent: 'Commercial',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Pillar calendar hub linking all 15 Indian festival sale pages',
      updatedAt: now,
    },
    {
      id: 'kw_fest_ny27_sale',
      keyword: 'new year sale 2027 india',
      targetPath: '/sales/new-year-winter-clearance-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Live now Dec 26, 2026 - Jan 7, 2027',
      updatedAt: now,
    },
    {
      id: 'kw_fest_winter_geyser',
      keyword: 'geyser price drop india',
      targetPath: '/sales/winter-appliances-clearance-deals-2026.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Peak winter Dec 2026 - Jan 2027; pairs with /compare/best-water-heaters-geysers-india-2026.html',
      updatedAt: now,
    },
    {
      id: 'kw_fest_electric_blanket',
      keyword: 'electric blanket price india',
      targetPath: '/compare/best-winter-room-heaters-blankets-india-2026.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Peak cold-wave comparison term (Beurer vs Lifelong)',
      updatedAt: now,
    },
    {
      id: 'kw_fest_sankranti_2027',
      keyword: 'makar sankranti offers 2027',
      targetPath: '/sales/sankranti-pongal-lohri-deals-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Lohri Jan 13, Bhogi Jan 14, Sankranti Jan 15, 2027',
      updatedAt: now,
    },
    {
      id: 'kw_fest_pongal_2027',
      keyword: 'pongal sale 2027 india',
      targetPath: '/sales/sankranti-pongal-lohri-deals-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Thai Pongal Fri Jan 15, 2027 — cookware, mixer & ethnic focus',
      updatedAt: now,
    },
    {
      id: 'kw_fest_rep_day_core',
      keyword: 'republic day sale',
      targetPath: '/sales/amazon-great-republic-day-sale-2027.html',
      intent: 'Transactional',
      searchVolume: 14800,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe query; pair with brand-neutral landing copy] ~14,800/mo IN vol (Google Keyword Planner, Dec 2026 via Global Info Edge)',
      updatedAt: now,
    },
    {
      id: 'kw_fest_rep_day_2027',
      keyword: 'republic day sale 2027 india',
      targetPath: '/sales/amazon-great-republic-day-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Organic-Only if landing H1 includes marketplace trademark] Expected mid-Jan through Jan 26, 2027',
      updatedAt: now,
    },
    {
      id: 'kw_fest_valentine_500',
      keyword: 'valentine gifts under 500 india',
      targetPath: '/sales/valentines-day-gifts-india-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Valentine Week Feb 7-14, 2027; perfume, Plum skincare & Beardo',
      updatedAt: now,
    },
    {
      id: 'kw_fest_valentine_1000',
      keyword: 'valentines day gifts under 1000 india',
      targetPath: '/sales/valentines-day-gifts-india-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Launch paid campaign ~Jan 28, 2027 (T-17 days)',
      updatedAt: now,
    },
    {
      id: 'kw_fest_holi_2027',
      keyword: 'holi sale 2027 india',
      targetPath: '/sales/holi-sale-offers-india-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Holika Dahan Mar 21, Holi Mon Mar 22, 2027; push T-21 days',
      updatedAt: now,
    },
    {
      id: 'kw_fest_holi_skincare',
      keyword: 'holi skincare sunscreen deals india',
      targetPath: '/sales/holi-sale-offers-india-2027.html',
      intent: 'Commercial',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] High-commission beauty & Plum Goodness 15% Cuelinks play',
      updatedAt: now,
    },
    {
      id: 'kw_fest_ugadi_2027',
      keyword: 'ugadi offers 2027',
      targetPath: '/sales/ugadi-gudi-padwa-vishu-baisakhi-deals-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] AP/TS/KA regional New Year Wed Apr 7, 2027',
      updatedAt: now,
    },
    {
      id: 'kw_fest_gudi_padwa_2027',
      keyword: 'gudi padwa sale deals 2027',
      targetPath: '/sales/ugadi-gudi-padwa-vishu-baisakhi-deals-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Maharashtra New Year Wed Apr 7, 2027; cookware & appliances',
      updatedAt: now,
    },
    {
      id: 'kw_fest_vishu_baisakhi_2027',
      keyword: 'vishu baisakhi offers 2027 india',
      targetPath: '/sales/ugadi-gudi-padwa-vishu-baisakhi-deals-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Wed Apr 14, 2027 (Kerala, Punjab, Assam)',
      updatedAt: now,
    },
    {
      id: 'kw_fest_summer_2027',
      keyword: 'summer sale 2027 india',
      targetPath: '/sales/summer-cooling-akshaya-tritiya-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Expected early-mid May 2027; BLDC fans & RO purifiers',
      updatedAt: now,
    },
    {
      id: 'kw_fest_akshaya_2027',
      keyword: 'akshaya tritiya offers 2027',
      targetPath: '/sales/summer-cooling-akshaya-tritiya-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Sun May 9, 2027 — auspicious kitchen/home upgrades',
      updatedAt: now,
    },
    {
      id: 'kw_fest_freedom_2027',
      keyword: 'independence day sale 2027 india',
      targetPath: '/sales/independence-day-freedom-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Expected Aug 7-15, 2027 (Sun Aug 15)',
      updatedAt: now,
    },
    {
      id: 'kw_fest_rakhi_sister',
      keyword: 'rakhi gift for sister under 500',
      targetPath: '/sales/raksha-bandhan-rakhi-gifts-india-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Raksha Bandhan Tue Aug 17, 2027 — overlaps Freedom Sale!',
      updatedAt: now,
    },
    {
      id: 'kw_fest_rakhi_brother',
      keyword: 'rakhi gift for brother under 1000',
      targetPath: '/sales/raksha-bandhan-rakhi-gifts-india-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Grooming, perfumes, earbuds & watches under ₹1,000',
      updatedAt: now,
    },
    {
      id: 'kw_fest_onam_2027',
      keyword: 'onam offers 2027 kerala',
      targetPath: '/sales/onam-ganesh-chaturthi-deals-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Thiruvonam Sun Sep 12, 2027 — kitchenware & appliances',
      updatedAt: now,
    },
    {
      id: 'kw_fest_ganesh_2027',
      keyword: 'ganesh chaturthi sale 2027 india',
      targetPath: '/sales/onam-ganesh-chaturthi-deals-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Sat Sep 4, 2027 — smart LED lights, decor & cookware',
      updatedAt: now,
    },
    {
      id: 'kw_fest_navratri_2027',
      keyword: 'navratri sale 2027 india',
      targetPath: '/sales/navratri-durga-puja-dussehra-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Wave 1 mega sale: Navratri Sep 30, Durga Puja Oct 5-9, Dussehra Oct 9, 2027',
      updatedAt: now,
    },
    {
      id: 'kw_fest_diwali_offers_2027',
      keyword: 'diwali offers 2027 india',
      targetPath: '/sales/diwali-dhanteras-festive-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Flagship 2027 term: Dhanteras Oct 27, Diwali Fri Oct 29, Bhai Dooj Oct 31, 2027',
      updatedAt: now,
    },
    {
      id: 'kw_fest_diwali_corp_500',
      keyword: 'corporate diwali gifts under 500 india',
      targetPath: '/sales/diwali-dhanteras-festive-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] High-intent bulk gifting term (Milton flasks, smart bulbs, tiffins)',
      updatedAt: now,
    },
    {
      id: 'kw_fest_dhanteras_2027',
      keyword: 'dhanteras 2027 appliance kitchen deals',
      targetPath: '/sales/diwali-dhanteras-festive-sale-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Wed Oct 27, 2027 — steel cookware, purifiers & appliances',
      updatedAt: now,
    },
    {
      id: 'kw_fest_black_friday_2027',
      keyword: 'black friday sale india 2027',
      targetPath: '/sales/wedding-season-black-friday-year-end-2027.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'festival-2027-seed',
      notes: '[Ads-Safe] Fri Nov 26, 2027 — beauty, luggage & electronics',
      updatedAt: now,
    },
    // ── Evergreen Ads-Safe High-Commission Synergy Terms ──
    {
      id: 'kw_evergreen_gifts_499',
      keyword: 'best products under 499 india',
      targetPath: '/under-499.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'ads-synergy-seed',
      notes: '[Ads-Safe] Year-round paid + organic budget anchor page',
      updatedAt: now,
    },
    {
      id: 'kw_evergreen_ro_purifier',
      keyword: 'best ro water purifier india 2026',
      targetPath: '/compare/best-ro-water-purifiers-india-2026.html',
      intent: 'Commercial',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'ads-synergy-seed',
      notes: '[Ads-Safe] High-ticket 6%-8% commission comparison hub',
      updatedAt: now,
    },
    {
      id: 'kw_evergreen_price_tracker',
      keyword: 'price drop deals today india',
      targetPath: '/deals.html',
      intent: 'Transactional',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'ads-synergy-seed',
      notes: '[Ads-Safe] Non-trademark alternative to store-branded loot terms',
      updatedAt: now,
    },
    {
      id: 'kw_evergreen_plum_beauty',
      keyword: 'plum skincare offers combo india',
      targetPath: '/compare/best-plum-skincare-beauty-india-2026.html',
      intent: 'Commercial',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'ads-synergy-seed',
      notes: '[Ads-Safe] Highest Cuelinks payout (15% Plum Goodness)',
      updatedAt: now,
    },
    {
      id: 'kw_evergreen_mixer_grinder',
      keyword: 'best mixer grinder under 3000 india',
      targetPath: '/compare/best-mixer-grinders-kitchen-appliances-india.html',
      intent: 'Commercial',
      searchVolume: null,
      difficulty: null,
      currentRank: null,
      previousRank: null,
      source: 'ads-synergy-seed',
      notes: '[Ads-Safe] Top Indian festive wedding & Dhanteras kitchen query',
      updatedAt: now,
    },
  ];
}

function defaultSeedAiPrompts() {
  const now = new Date().toISOString();
  return [
    {
      id: 'aip_seed_1',
      prompt: 'Where can I find verified Amazon India price drops and loot deals today?',
      engine: 'ChatGPT',
      targetPath: '/',
      status: 'Not Checked',
      citedUrl: '',
      notes: 'Check citation of bharatbazaro.com via llms.txt & OAI-SearchBot',
      checkedAt: now,
    },
    {
      id: 'aip_seed_2',
      prompt: 'Best websites to track Amazon India hidden checkbox coupons and 90-day price history',
      engine: 'Perplexity',
      targetPath: '/coupons.html',
      status: 'Not Checked',
      citedUrl: '',
      notes: 'Target PerplexityBot citation for hidden coupon guide',
      checkedAt: now,
    },
    {
      id: 'aip_seed_3',
      prompt: 'Best Amazon India deals under 99, 299, and 499 rupees right now',
      engine: 'Gemini',
      targetPath: '/guides/best-amazon-deals-under-99-299-499-india.html',
      status: 'Not Checked',
      citedUrl: '',
      notes: 'Supports Google-Extended & AI Overviews snippet capture',
      checkedAt: now,
    },
    {
      id: 'aip_seed_4',
      prompt: 'Best home and kitchen appliance loot deals on Amazon India (Philips, Havells, Prestige)',
      engine: 'Claude',
      targetPath: '/guides/best-home-kitchen-appliances-loot-deals.html',
      status: 'Not Checked',
      citedUrl: '',
      notes: 'High-payout appliance recommendation query',
      checkedAt: now,
    },
  ];
}

function readSeoStore() {
  for (const fp of [TMP_SEO_DB_FILE, SEO_DB_FILE]) {
    try {
      if (fs.existsSync(fp)) {
        const parsed = JSON.parse(fs.readFileSync(fp, 'utf8'));
        if (parsed && typeof parsed === 'object') {
          return {
            keywords: Array.isArray(parsed.keywords) ? parsed.keywords : defaultSeedKeywords(),
            aiPrompts: Array.isArray(parsed.aiPrompts) ? parsed.aiPrompts : defaultSeedAiPrompts(),
            indexLogs: Array.isArray(parsed.indexLogs) ? parsed.indexLogs : [],
            audits: Array.isArray(parsed.audits) ? parsed.audits : [],
            pageSpeedRuns: Array.isArray(parsed.pageSpeedRuns) ? parsed.pageSpeedRuns : [],
          };
        }
      }
    } catch (_) {
      // try next path
    }
  }
  return {
    keywords: defaultSeedKeywords(),
    aiPrompts: defaultSeedAiPrompts(),
    indexLogs: [],
    audits: [],
    pageSpeedRuns: [],
  };
}

function writeSeoStore(store) {
  const payload = JSON.stringify(store, null, 2);
  try {
    if (!fs.existsSync(DATA_DIR)) {
      fs.mkdirSync(DATA_DIR, { recursive: true });
    }
    const tmp = `${SEO_DB_FILE}.${process.pid}.${Date.now()}.tmp`;
    fs.writeFileSync(tmp, payload, { encoding: 'utf8', mode: 0o600 });
    fs.renameSync(tmp, SEO_DB_FILE);
    return;
  } catch (err) {
    if (err?.code !== 'EROFS' && err?.code !== 'EACCES' && err?.code !== 'EPERM') {
      throw err;
    }
  }
  const tmpFallback = `${TMP_SEO_DB_FILE}.${process.pid}.${Date.now()}.tmp`;
  fs.writeFileSync(tmpFallback, payload, { encoding: 'utf8', mode: 0o600 });
  fs.renameSync(tmpFallback, TMP_SEO_DB_FILE);
}

function mirrorSeoTablesToSqlite(store) {
  if (!fs.existsSync(STATE_DB_PATH)) return;
  const py = `
import json, sqlite3, sys
db_path = sys.argv[1]
payload = json.loads(sys.argv[2])
conn = sqlite3.connect(db_path, timeout=4)
conn.execute("""
CREATE TABLE IF NOT EXISTS seo_keywords (
  id TEXT PRIMARY KEY,
  keyword TEXT UNIQUE NOT NULL,
  target_path TEXT DEFAULT '/',
  intent TEXT DEFAULT 'Transactional',
  search_volume INTEGER,
  difficulty INTEGER,
  current_rank INTEGER,
  previous_rank INTEGER,
  source TEXT DEFAULT 'manual',
  notes TEXT DEFAULT '',
  updated_at TEXT
)
""")
conn.execute("""
CREATE TABLE IF NOT EXISTS seo_ai_prompts (
  id TEXT PRIMARY KEY,
  prompt TEXT NOT NULL,
  engine TEXT NOT NULL,
  target_path TEXT DEFAULT '/',
  status TEXT DEFAULT 'Not Checked',
  cited_url TEXT DEFAULT '',
  notes TEXT DEFAULT '',
  checked_at TEXT
)
""")
conn.execute("""
CREATE TABLE IF NOT EXISTS seo_index_logs (
  id TEXT PRIMARY KEY,
  submitted_count INTEGER DEFAULT 0,
  sample_urls TEXT DEFAULT '',
  endpoints_ok INTEGER DEFAULT 0,
  detail TEXT DEFAULT '',
  created_at TEXT
)
""")
conn.execute("""
CREATE TABLE IF NOT EXISTS seo_audits (
  id TEXT PRIMARY KEY,
  pages_audited INTEGER DEFAULT 0,
  pages_passing INTEGER DEFAULT 0,
  total_issues INTEGER DEFAULT 0,
  sitemap_urls INTEGER DEFAULT 0,
  llms_txt_ok INTEGER DEFAULT 0,
  ai_bots_allowed INTEGER DEFAULT 0,
  created_at TEXT
)
""")
for k in payload.get("keywords", [])[:250]:
    conn.execute("""
    INSERT INTO seo_keywords (id, keyword, target_path, intent, search_volume, difficulty, current_rank, previous_rank, source, notes, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(id) DO UPDATE SET
      keyword=excluded.keyword, target_path=excluded.target_path, intent=excluded.intent,
      search_volume=excluded.search_volume, difficulty=excluded.difficulty,
      current_rank=excluded.current_rank, previous_rank=excluded.previous_rank,
      source=excluded.source, notes=excluded.notes, updated_at=excluded.updated_at
    """, (
      k.get("id"), k.get("keyword"), k.get("targetPath", "/"), k.get("intent", "Transactional"),
      k.get("searchVolume"), k.get("difficulty"), k.get("currentRank"), k.get("previousRank"),
      k.get("source", "manual"), k.get("notes", ""), k.get("updatedAt", "")
    ))
for p in payload.get("aiPrompts", [])[:150]:
    conn.execute("""
    INSERT OR REPLACE INTO seo_ai_prompts (id, prompt, engine, target_path, status, cited_url, notes, checked_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
      p.get("id"), p.get("prompt"), p.get("engine"), p.get("targetPath", "/"),
      p.get("status", "Not Checked"), p.get("citedUrl", ""), p.get("notes", ""), p.get("checkedAt", "")
    ))
for l in payload.get("indexLogs", [])[:100]:
    conn.execute("""
    INSERT OR REPLACE INTO seo_index_logs (id, submitted_count, sample_urls, endpoints_ok, detail, created_at)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (
      l.get("id"), int(l.get("submittedCount", 0)), ", ".join(l.get("urls", [])[:3]),
      int(l.get("endpointsOk", 0)), l.get("detail", ""), l.get("createdAt", "")
    ))
for a in payload.get("audits", [])[:30]:
    conn.execute("""
    INSERT OR REPLACE INTO seo_audits (id, pages_audited, pages_passing, total_issues, sitemap_urls, llms_txt_ok, ai_bots_allowed, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
      a.get("id"), int(a.get("pagesAudited", 0)), int(a.get("pagesPassing", 0)),
      int(a.get("totalIssues", 0)), int(a.get("sitemapUrlCount", 0)),
      1 if a.get("llmsTxtOk") else 0, int(a.get("aiBotsAllowedCount", 0)), a.get("createdAt", "")
    ))
conn.commit()
conn.close()
`.trim();

  const compact = {
    keywords: store.keywords,
    aiPrompts: store.aiPrompts,
    indexLogs: store.indexLogs.slice(0, 60),
    audits: store.audits.slice(0, 20).map((a) => ({
      id: a.id,
      pagesAudited: a.pagesAudited,
      pagesPassing: a.pagesPassing,
      totalIssues: a.totalIssues,
      sitemapUrlCount: a.sitemapUrlCount,
      llmsTxtOk: a.llmsTxtOk,
      aiBotsAllowedCount: a.aiBotsAllowedCount,
      createdAt: a.createdAt,
    })),
  };

  execFile('python3', ['-c', py, STATE_DB_PATH, JSON.stringify(compact)], { timeout: 4000 }, () => {});
}

export function getSeoStackStatus() {
  const dfLogin = (process.env.DATAFORSEO_LOGIN || '').trim();
  const dfPass = (process.env.DATAFORSEO_PASSWORD || '').trim();
  const openSeoUrl = (process.env.OPENSEO_API_URL || '').trim();
  const openSeoKey = (process.env.OPENSEO_API_KEY || '').trim();
  const everyAppUrl = (process.env.EVERYAPP_GATEWAY_URL || '').trim();
  const everyAppKey = (process.env.EVERYAPP_API_KEY || '').trim();
  const psiKey = (process.env.PAGESPEED_API_KEY || '').trim();

  return {
    dataForSeo: {
      configured: Boolean(dfLogin && dfPass),
      location: 'India (2356)',
    },
    openSeo: {
      configured: Boolean(openSeoUrl && openSeoKey),
      endpointHost: (() => {
        try {
          return openSeoUrl ? new URL(openSeoUrl).host : null;
        } catch {
          return null;
        }
      })(),
    },
    everyApp: {
      configured: Boolean(everyAppUrl && everyAppKey),
      gatewayHost: (() => {
        try {
          return everyAppUrl ? new URL(everyAppUrl).host : null;
        } catch {
          return null;
        }
      })(),
    },
    pageSpeed: {
      apiKeyConfigured: Boolean(psiKey),
      available: true,
    },
    indexNow: {
      configured: fs.existsSync(path.join(ROOT_DIR, `${INDEXNOW_KEY}.txt`)),
      keyFile: `/${INDEXNOW_KEY}.txt`,
      endpoints: INDEXNOW_ENDPOINTS.map((e) => e.name),
    },
  };
}

function readSafeLocalFile(relPath) {
  const resolved = path.resolve(ROOT_DIR, relPath);
  if (resolved !== ROOT_DIR && !resolved.startsWith(ROOT_DIR + path.sep)) {
    return null;
  }
  if (!fs.existsSync(resolved)) return null;
  try {
    return fs.readFileSync(resolved, 'utf8');
  } catch {
    return null;
  }
}

function extractSitemapSet() {
  const xml = readSafeLocalFile('sitemap.xml') || '';
  const urls = [];
  const locRe = /<loc>([^<]+)<\/loc>/gi;
  let m;
  while ((m = locRe.exec(xml)) !== null) {
    urls.push(m[1].trim());
  }
  const pathSet = new Set();
  for (const u of urls) {
    try {
      const parsed = new URL(u);
      pathSet.add(parsed.pathname);
      if (parsed.pathname.endsWith('.html')) {
        pathSet.add(parsed.pathname.replace(/\.html$/i, ''));
      }
    } catch {
      // ignore malformed loc
    }
  }
  return { urls, pathSet };
}

function decodeBasicEntities(str) {
  return String(str || '')
    .replace(/&amp;/gi, '&')
    .replace(/&quot;/gi, '"')
    .replace(/&#x27;|&#39;|&apos;/gi, "'")
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/\s+/g, ' ')
    .trim();
}

function auditHtmlString(relPath, html, sitemapPaths) {
  const urlPath = relPath === 'index.html' ? '/' : `/${relPath.replace(/\\/g, '/')}`;
  const titleMatch = html.match(/<title[^>]*>([\s\S]*?)<\/title>/i);
  const title = titleMatch ? decodeBasicEntities(titleMatch[1]) : '';

  const descMatch =
    html.match(/<meta[^>]+name=(["'])description\1[^>]+content=(["'])([\s\S]*?)\2/i) ||
    html.match(/<meta[^>]+content=(["'])([\s\S]*?)\1[^>]+name=(["'])description\3/i);
  const metaDescription = descMatch
    ? decodeBasicEntities(descMatch[3] !== undefined && descMatch[1] !== descMatch[3] ? descMatch[3] : descMatch[2] || descMatch[3] || '')
    : '';

  const canonicalMatch =
    html.match(/<link[^>]+rel=(["'])canonical\1[^>]+href=(["'])([\s\S]*?)\2/i) ||
    html.match(/<link[^>]+href=(["'])([\s\S]*?)\1[^>]+rel=(["'])canonical\3/i);
  const canonical = canonicalMatch
    ? (canonicalMatch[3] !== undefined && canonicalMatch[1] !== canonicalMatch[3] ? canonicalMatch[3] : canonicalMatch[2] || canonicalMatch[3] || '').trim()
    : '';

  const hasOgTitle = /property=["']og:title["']/i.test(html);
  const hasOgImage = /property=["']og:image["']/i.test(html);
  const hasTwitterCard = /name=["']twitter:card["']/i.test(html);
  const hasNoindex = /name=["']robots["'][^>]+noindex/i.test(html);

  const jsonLdBlocks = html.match(/<script[^>]+type=["']application\/ld\+json["'][^>]*>([\s\S]*?)<\/script>/gi) || [];
  const schemaTypes = [];
  for (const block of jsonLdBlocks) {
    const typeMatches = block.match(/"@type"\s*:\s*"([^"]+)"/g) || [];
    for (const tm of typeMatches) {
      const val = tm.replace(/.*"@type"\s*:\s*"([^"]+)".*/, '$1');
      if (val && !schemaTypes.includes(val)) schemaTypes.push(val);
    }
  }

  const h1Matches = html.match(/<h1\b[^>]*>[\s\S]*?<\/h1>/gi) || [];
  const imgTags = html.match(/<img\b[^>]*>/gi) || [];
  let missingAltCount = 0;
  for (const img of imgTags) {
    if (!/\balt\s*=\s*(?:"[^"]*\S[^"]*"|'[^']*\S[^']*')/i.test(img)) {
      missingAltCount++;
    }
  }

  // Approximate visible text word count
  const bodyOnly = html
    .replace(/<script[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
  const wordCount = bodyOnly ? bodyOnly.split(' ').length : 0;

  const inSitemap =
    sitemapPaths.has(urlPath) ||
    sitemapPaths.has(urlPath.replace(/\.html$/i, '')) ||
    (urlPath === '/' && sitemapPaths.has('/index.html'));

  const issues = [];
  if (!title) issues.push('Missing <title>');
  else if (title.length < 25) issues.push(`Title short (${title.length} chars)`);
  else if (title.length > 68) issues.push(`Title long (${title.length} chars, target ≤65)`);

  if (!metaDescription) issues.push('Missing meta description');
  else if (metaDescription.length < 80) issues.push(`Meta description short (${metaDescription.length} chars)`);
  else if (metaDescription.length > 170) issues.push(`Meta description long (${metaDescription.length} chars, target ≤160)`);

  if (!canonical) issues.push('Missing canonical URL');
  if (!hasOgTitle || !hasOgImage) issues.push('Incomplete OpenGraph tags');
  if (!hasTwitterCard) issues.push('Missing Twitter card');
  if (schemaTypes.length === 0) issues.push('Missing JSON-LD Schema.org');
  if (h1Matches.length === 0) issues.push('Missing <h1> heading');
  if (h1Matches.length > 1) issues.push(`Multiple <h1> tags (${h1Matches.length})`);
  if (missingAltCount > 0) issues.push(`${missingAltCount} image(s) missing alt text`);
  if (!inSitemap && !hasNoindex) issues.push('Not listed in sitemap.xml');

  const section = relPath.startsWith('brand/')
    ? 'Brand'
    : relPath.startsWith('guides/')
      ? 'Guide'
      : relPath.startsWith('collections/')
        ? 'Collection'
        : relPath.startsWith('deal/')
          ? 'Deal'
          : 'Core';

  return {
    path: urlPath,
    section,
    title: title.slice(0, 110),
    titleLength: title.length,
    metaDescLength: metaDescription.length,
    hasCanonical: Boolean(canonical),
    hasOg: hasOgTitle && hasOgImage,
    hasJsonLd: schemaTypes.length > 0,
    schemaTypes: schemaTypes.slice(0, 5),
    h1Count: h1Matches.length,
    wordCount,
    imageCount: imgTags.length,
    missingAltCount,
    inSitemap,
    issueCount: issues.length,
    issues,
  };
}

function listHtmlFilesInSubdir(subDir, maxFiles = 25) {
  const abs = path.resolve(ROOT_DIR, subDir);
  if (!abs.startsWith(ROOT_DIR + path.sep) || !fs.existsSync(abs)) return [];
  try {
    return fs
      .readdirSync(abs)
      .filter((f) => f.endsWith('.html'))
      .sort()
      .slice(0, maxFiles)
      .map((f) => `${subDir}/${f}`);
  } catch {
    return [];
  }
}

export function detectCatalogContentGaps() {
  const existingBrands = new Set(
    listHtmlFilesInSubdir('brand', 100).map((f) =>
      f.replace(/^brand\//, '').replace(/\.html$/i, '').toLowerCase()
    )
  );
  const existingGuides = listHtmlFilesInSubdir('guides', 100).map((f) => f.toLowerCase());
  const existingDeals = new Set(
    listHtmlFilesInSubdir('deal', 500).map((f) =>
      f.replace(/^deal\//, '').replace(/\.html$/i, '').toUpperCase()
    )
  );

  const brandCounts = new Map();
  const categoryCounts = new Map();
  let dealsMissingStaticPage = 0;

  if (fs.existsSync(LIVE_DEALS_PATH)) {
    try {
      const deals = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
      if (Array.isArray(deals)) {
        for (const d of deals) {
          if (!d || d.expired || d.price_spiked) continue;
          const asin = String(d.asin || '').trim().toUpperCase();
          if (asin && !existingDeals.has(asin)) dealsMissingStaticPage++;

          const rawBrand = String(d.brand || '').trim();
          const slug = rawBrand.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
          if (slug && slug.length >= 2 && slug !== 'generic' && slug !== 'amazon') {
            const cur = brandCounts.get(slug) || { brand: rawBrand, slug, deals: 0, maxDisc: 0 };
            cur.deals += 1;
            cur.maxDisc = Math.max(cur.maxDisc, Number(d.effective_discount_pct || d.discount_pct || 0));
            brandCounts.set(slug, cur);
          }

          const cat = String(d.category || '').trim();
          if (cat) {
            categoryCounts.set(cat, (categoryCounts.get(cat) || 0) + 1);
          }
        }
      }
    } catch (_) {}
  }

  const missingBrandPages = [...brandCounts.values()]
    .filter((b) => !existingBrands.has(b.slug))
    .sort((a, b) => b.deals - a.deals || b.maxDisc - a.maxDisc)
    .slice(0, 12)
    .map((b) => ({
      type: 'Missing Brand Hub',
      brand: b.brand,
      suggestedPath: `/brand/${b.slug}.html`,
      suggestedKeyword: `${b.brand.toLowerCase()} amazon india deals today`,
      activeDeals: b.deals,
      maxDiscountPct: b.maxDisc,
    }));

  const guideOpportunities = [];
  for (const [cat, count] of [...categoryCounts.entries()].sort((a, b) => b[1] - a[1])) {
    const slugWord = cat.toLowerCase().split(/[^a-z0-9]+/).find((w) => w.length >= 4);
    if (slugWord && !existingGuides.some((g) => g.includes(slugWord))) {
      guideOpportunities.push({
        type: 'Missing Buying Guide',
        category: cat,
        suggestedPath: `/guides/best-${slugWord}-deals-amazon-india.html`,
        suggestedKeyword: `best ${cat.toLowerCase()} deals amazon india`,
        activeDeals: count,
      });
    }
  }

  return {
    existingBrandPageCount: existingBrands.size,
    existingGuideCount: existingGuides.length,
    existingDealPageCount: existingDeals.size,
    dealsMissingStaticPage,
    missingBrandPages,
    guideOpportunities: guideOpportunities.slice(0, 6),
  };
}

export function checkAiCrawlerReadiness() {
  const robotsTxt = readSafeLocalFile('robots.txt') || '';
  const llmsTxt = readSafeLocalFile('llms.txt') || '';
  const feedXml = readSafeLocalFile('feed.xml') || '';

  const bots = AI_CRAWLER_AGENTS.map((agent) => {
    const re = new RegExp(`User-agent:\\s*${agent.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}[\\s\\S]{0,120}?Allow:\\s*/`, 'i');
    return { agent, allowed: re.test(robotsTxt) };
  });

  const llmsLines = llmsTxt ? llmsTxt.split('\n').length : 0;
  const llmsLinks = (llmsTxt.match(/https:\/\/bharatbazaro\.com\/[^\s)]+/g) || []).length;
  const llmsDateMatch = llmsTxt.match(/\((\d{4}-\d{2}-\d{2})\)/);

  return {
    robotsPresent: Boolean(robotsTxt),
    sitemapDeclaredInRobots: /Sitemap:\s*https:\/\/bharatbazaro\.com\/sitemap\.xml/i.test(robotsTxt),
    llmsTxtPresent: Boolean(llmsTxt),
    llmsTxtLines: llmsLines,
    llmsTxtLinks: llmsLinks,
    llmsTxtDate: llmsDateMatch ? llmsDateMatch[1] : null,
    rssFeedPresent: Boolean(feedXml),
    aiBots: bots,
    aiBotsAllowedCount: bots.filter((b) => b.allowed).length,
  };
}

export function runTechnicalSiteAudit({ persist = true } = {}) {
  const { urls: sitemapUrls, pathSet: sitemapPaths } = extractSitemapSet();

  const targets = [
    ...CORE_HTML_PAGES,
    ...listHtmlFilesInSubdir('brand', 20),
    ...listHtmlFilesInSubdir('collections', 10),
    ...listHtmlFilesInSubdir('guides', 15),
    ...listHtmlFilesInSubdir('deal', 12),
  ];

  const pages = [];
  for (const rel of targets) {
    const html = readSafeLocalFile(rel);
    if (!html) continue;
    pages.push(auditHtmlString(rel, html, sitemapPaths));
  }

  const pagesPassing = pages.filter((p) => p.issueCount === 0).length;
  const totalIssues = pages.reduce((sum, p) => sum + p.issueCount, 0);
  const aiReadiness = checkAiCrawlerReadiness();
  const contentGaps = detectCatalogContentGaps();

  // Sort pages with issues first so operator sees quick fixes immediately
  pages.sort((a, b) => b.issueCount - a.issueCount || a.path.localeCompare(b.path));

  const audit = {
    id: makeId('audit'),
    createdAt: new Date().toISOString(),
    pagesAudited: pages.length,
    pagesPassing,
    totalIssues,
    sitemapUrlCount: sitemapUrls.length,
    llmsTxtOk: aiReadiness.llmsTxtPresent && aiReadiness.llmsTxtLinks >= 10,
    aiBotsAllowedCount: aiReadiness.aiBotsAllowedCount,
    aiReadiness,
    contentGaps,
    pages,
  };

  if (persist) {
    const store = readSeoStore();
    store.audits.unshift(audit);
    if (store.audits.length > 15) store.audits.length = 15;
    writeSeoStore(store);
    mirrorSeoTablesToSqlite(store);
  }

  return audit;
}

export function mineCatalogKeywords(limit = 16) {
  const opportunities = [];
  if (!fs.existsSync(LIVE_DEALS_PATH)) return opportunities;
  try {
    const deals = JSON.parse(fs.readFileSync(LIVE_DEALS_PATH, 'utf8'));
    if (!Array.isArray(deals)) return opportunities;
    const seen = new Set();
    const active = deals
      .filter((d) => d && !d.expired && !d.price_spiked && d.asin && d.effective_price > 0)
      .sort((a, b) => (Number(b.effective_discount_pct || b.discount_pct || 0) - Number(a.effective_discount_pct || a.discount_pct || 0)));

    for (const d of active) {
      if (opportunities.length >= limit) break;
      const brand = String(d.brand || '').trim();
      const shortTitle = String(d.title || '')
        .split(/[|,(-]/)[0]
        .replace(/[^A-Za-z0-9\s]/g, ' ')
        .replace(/\s+/g, ' ')
        .trim()
        .split(' ')
        .slice(0, 4)
        .join(' ')
        .toLowerCase();
      if (!shortTitle || shortTitle.length < 5) continue;

      const kw = `${shortTitle} amazon deal india`;
      if (seen.has(kw)) continue;
      seen.add(kw);

      const price = Math.round(Number(d.effective_price) || 0);
      const disc = Math.round(Number(d.effective_discount_pct || d.discount_pct || 0));
      opportunities.push({
        keyword: kw,
        asin: String(d.asin).toUpperCase(),
        brand: brand || 'Amazon',
        price,
        discountPct: disc,
        targetPath: `/deal/${String(d.asin).toUpperCase()}.html`,
        intent: price <= 499 ? 'Transactional' : 'Commercial',
      });
    }
  } catch (_) {}
  return opportunities;
}

export function getSeoOverview() {
  const store = readSeoStore();
  let latestAudit = store.audits[0] || null;
  if (!latestAudit) {
    latestAudit = runTechnicalSiteAudit({ persist: true });
  }
  const catalogKeywords = mineCatalogKeywords(12);

  return {
    stackStatus: getSeoStackStatus(),
    latestAudit,
    keywords: store.keywords,
    aiPrompts: store.aiPrompts,
    indexLogs: store.indexLogs.slice(0, 25),
    pageSpeedRuns: store.pageSpeedRuns.slice(0, 10),
    catalogKeywords,
  };
}

export function upsertTrackedKeyword(input) {
  const store = readSeoStore();
  const cleanKw = String(input.keyword || '').trim().toLowerCase().slice(0, 120);
  if (!cleanKw || cleanKw.length < 2) {
    throw new Error('Keyword must be at least 2 characters.');
  }
  const targetPath = normalizeSitePath(input.targetPath || '/');
  const intent = ['Transactional', 'Commercial', 'Informational', 'Navigational'].includes(input.intent)
    ? input.intent
    : 'Transactional';

  const existingIdx = store.keywords.findIndex(
    (k) => (input.id && k.id === input.id) || k.keyword.toLowerCase() === cleanKw
  );
  const existing = existingIdx >= 0 ? store.keywords[existingIdx] : null;
  const now = new Date().toISOString();

  const nextRank =
    input.currentRank !== undefined && input.currentRank !== null && input.currentRank !== ''
      ? Math.max(1, Math.min(100, Math.round(Number(input.currentRank))))
      : (existing?.currentRank ?? null);
  const previousRank =
    existing && nextRank !== null && existing.currentRank !== null && nextRank !== existing.currentRank
      ? existing.currentRank
      : (existing?.previousRank ?? null);

  const rec = {
    id: existing?.id || makeId('kw'),
    keyword: cleanKw,
    targetPath,
    intent,
    searchVolume:
      input.searchVolume !== undefined && input.searchVolume !== null
        ? Math.max(0, Math.round(Number(input.searchVolume)))
        : (existing?.searchVolume ?? null),
    difficulty:
      input.difficulty !== undefined && input.difficulty !== null
        ? Math.max(0, Math.min(100, Math.round(Number(input.difficulty))))
        : (existing?.difficulty ?? null),
    currentRank: nextRank,
    previousRank,
    source: input.source || existing?.source || 'manual',
    notes: String(input.notes ?? existing?.notes ?? '').trim().slice(0, 180),
    updatedAt: now,
  };

  if (existingIdx >= 0) {
    store.keywords[existingIdx] = rec;
  } else {
    store.keywords.unshift(rec);
  }
  if (store.keywords.length > 250) store.keywords.length = 250;

  writeSeoStore(store);
  mirrorSeoTablesToSqlite(store);
  return rec;
}

export function deleteTrackedKeyword(id) {
  const store = readSeoStore();
  const idx = store.keywords.findIndex((k) => k.id === id);
  if (idx === -1) return false;
  store.keywords.splice(idx, 1);
  writeSeoStore(store);
  mirrorSeoTablesToSqlite(store);
  return true;
}

export function upsertAiPrompt(input) {
  const store = readSeoStore();
  const prompt = String(input.prompt || '').trim().slice(0, 220);
  if (!prompt || prompt.length < 5) {
    throw new Error('Prompt must be at least 5 characters.');
  }
  const engine = ['ChatGPT', 'Perplexity', 'Gemini', 'Claude'].includes(input.engine)
    ? input.engine
    : 'ChatGPT';
  const status = ['Not Checked', 'Cited', 'Mentioned', 'Not Cited'].includes(input.status)
    ? input.status
    : 'Not Checked';
  const targetPath = normalizeSitePath(input.targetPath || '/');
  const citedUrl = input.citedUrl && /^https?:\/\//i.test(String(input.citedUrl).trim())
    ? String(input.citedUrl).trim().slice(0, 240)
    : '';

  const existingIdx = input.id ? store.aiPrompts.findIndex((p) => p.id === input.id) : -1;
  const now = new Date().toISOString();

  const rec = {
    id: existingIdx >= 0 ? store.aiPrompts[existingIdx].id : makeId('aip'),
    prompt,
    engine,
    targetPath,
    status,
    citedUrl,
    notes: String(input.notes || '').trim().slice(0, 180),
    checkedAt: now,
  };

  if (existingIdx >= 0) {
    store.aiPrompts[existingIdx] = rec;
  } else {
    store.aiPrompts.unshift(rec);
  }
  if (store.aiPrompts.length > 120) store.aiPrompts.length = 120;

  writeSeoStore(store);
  mirrorSeoTablesToSqlite(store);
  return rec;
}

export function deleteAiPrompt(id) {
  const store = readSeoStore();
  const idx = store.aiPrompts.findIndex((p) => p.id === id);
  if (idx === -1) return false;
  store.aiPrompts.splice(idx, 1);
  writeSeoStore(store);
  mirrorSeoTablesToSqlite(store);
  return true;
}

/**
 * Ping IndexNow endpoints (IndexNow.org, Bing, Yandex) for validated BharatBazaro URLs
 */
export async function pingIndexNow(inputPaths = []) {
  const { urls: sitemapUrls } = extractSitemapSet();
  let candidateUrls = [];

  if (Array.isArray(inputPaths) && inputPaths.length > 0) {
    for (const raw of inputPaths.slice(0, 50)) {
      const p = normalizeSitePath(raw);
      candidateUrls.push(`${SITE_ORIGIN}${p}`);
    }
  } else {
    candidateUrls = sitemapUrls
      .filter((u) => u.startsWith(`${SITE_ORIGIN}/`))
      .slice(0, 50);
    if (!candidateUrls.length) {
      candidateUrls = [`${SITE_ORIGIN}/`, `${SITE_ORIGIN}/deals.html`, `${SITE_ORIGIN}/under-499.html`];
    }
  }

  const uniqueUrls = [...new Set(candidateUrls)];
  const payload = {
    host: SITE_HOST,
    key: INDEXNOW_KEY,
    keyLocation: `${SITE_ORIGIN}/${INDEXNOW_KEY}.txt`,
    urlList: uniqueUrls,
  };

  const results = [];
  let endpointsOk = 0;

  for (const ep of INDEXNOW_ENDPOINTS) {
    try {
      const res = await fetch(ep.url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json; charset=utf-8' },
        signal: AbortSignal.timeout(7000),
        body: JSON.stringify(payload),
      });
      const ok = res.status >= 200 && res.status < 300;
      if (ok) endpointsOk++;
      results.push({ endpoint: ep.name, status: res.status, ok });
    } catch (err) {
      results.push({ endpoint: ep.name, status: 0, ok: false, error: err?.message || 'Network timeout' });
    }
  }

  const log = {
    id: makeId('idx'),
    submittedCount: uniqueUrls.length,
    urls: uniqueUrls.slice(0, 10),
    endpointsOk,
    results,
    detail: results.map((r) => `${r.endpoint}: ${r.ok ? `HTTP ${r.status}` : (r.error || `HTTP ${r.status}`)}`).join(' · '),
    createdAt: new Date().toISOString(),
  };

  const store = readSeoStore();
  store.indexLogs.unshift(log);
  if (store.indexLogs.length > 60) store.indexLogs.length = 60;
  writeSeoStore(store);
  mirrorSeoTablesToSqlite(store);
  return log;
}

/**
 * Live DataForSEO India Keyword Volume Lookup (matches every-app/open-seo data provider)
 */
export async function lookupDataForSeoKeywords(keywords = []) {
  const login = (process.env.DATAFORSEO_LOGIN || '').trim();
  const password = (process.env.DATAFORSEO_PASSWORD || '').trim();
  const cleanList = [...new Set(keywords.map((k) => String(k || '').trim().toLowerCase()).filter(Boolean))].slice(0, 20);

  if (!cleanList.length) {
    return { ok: false, error: 'Provide at least one keyword to enrich.' };
  }

  if (!login || !password) {
    return {
      ok: false,
      configured: false,
      error: 'DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD are not set in server environment. Add them to fetch live Google India search volume & CPC.',
    };
  }

  const auth = Buffer.from(`${login}:${password}`).toString('base64');
  try {
    const res = await fetch('https://api.dataforseo.com/v3/keywords_data/google_ads/search_volume/live', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Basic ${auth}`,
      },
      signal: AbortSignal.timeout(12000),
      body: JSON.stringify([
        {
          keywords: cleanList,
          location_code: 2356, // India
          language_code: 'en',
        },
      ]),
    });

    const json = await res.json().catch(() => ({}));
    if (!res.ok || json.status_code !== 20000) {
      return {
        ok: false,
        configured: true,
        error: json?.status_message || `DataForSEO HTTP ${res.status}`,
      };
    }

    const items = json?.tasks?.[0]?.result || [];
    const updated = [];
    for (const row of items) {
      if (!row?.keyword) continue;
      const vol = typeof row.search_volume === 'number' ? Math.round(row.search_volume) : null;
      const compIdx = typeof row.competition_index === 'number' ? Math.round(row.competition_index) : null;
      const saved = upsertTrackedKeyword({
        keyword: row.keyword,
        searchVolume: vol,
        difficulty: compIdx,
        source: 'dataforseo-india',
        notes: row.cpc ? `India CPC ~₹${Math.round(Number(row.cpc) * 84)}` : undefined,
      });
      updated.push(saved);
    }

    return {
      ok: true,
      configured: true,
      enrichedCount: updated.length,
      keywords: updated,
    };
  } catch (err) {
    return {
      ok: false,
      configured: true,
      error: err?.message || 'DataForSEO request failed.',
    };
  }
}

/**
 * Live Google PageSpeed Insights check strictly scoped to https://bharatbazaro.com
 */
export async function runPageSpeedCheck(targetPath = '/') {
  const cleanPath = normalizeSitePath(targetPath);
  const fullUrl = `${SITE_ORIGIN}${cleanPath}`;
  const apiKey = (process.env.PAGESPEED_API_KEY || '').trim();

  const qs = new URLSearchParams({
    url: fullUrl,
    strategy: 'mobile',
  });
  qs.append('category', 'performance');
  qs.append('category', 'seo');
  qs.append('category', 'best-practices');
  if (apiKey) qs.set('key', apiKey);

  try {
    const res = await fetch(`https://www.googleapis.com/pagespeedonline/v5/runPagespeed?${qs.toString()}`, {
      signal: AbortSignal.timeout(20000),
    });
    const json = await res.json().catch(() => ({}));
    if (!res.ok || json.error) {
      return {
        ok: false,
        url: fullUrl,
        error: json?.error?.message || `PageSpeed API HTTP ${res.status}`,
      };
    }

    const cats = json?.lighthouseResult?.categories || {};
    const audits = json?.lighthouseResult?.audits || {};
    const run = {
      id: makeId('psi'),
      path: cleanPath,
      url: fullUrl,
      strategy: 'mobile',
      performanceScore: cats.performance?.score != null ? Math.round(cats.performance.score * 100) : null,
      seoScore: cats.seo?.score != null ? Math.round(cats.seo.score * 100) : null,
      bestPracticesScore: cats['best-practices']?.score != null ? Math.round(cats['best-practices'].score * 100) : null,
      lcp: audits['largest-contentful-paint']?.displayValue || '--',
      cls: audits['cumulative-layout-shift']?.displayValue || '--',
      tbt: audits['total-blocking-time']?.displayValue || '--',
      checkedAt: new Date().toISOString(),
    };

    const store = readSeoStore();
    store.pageSpeedRuns.unshift(run);
    if (store.pageSpeedRuns.length > 20) store.pageSpeedRuns.length = 20;
    writeSeoStore(store);

    return { ok: true, run };
  } catch (err) {
    return {
      ok: false,
      url: fullUrl,
      error: err?.message || 'PageSpeed request timed out.',
    };
  }
}

/**
 * Build OpenSEO-compatible Markdown Growth Report (for human review or EveryApp/MCP agents)
 */
export function buildSeoMarkdownReport() {
  const overview = getSeoOverview();
  const audit = overview.latestAudit;
  const gaps = audit?.contentGaps || {};
  const ai = audit?.aiReadiness || {};

  const lines = [
    `# BharatBazaro OpenSEO Growth Report`,
    `Generated: ${new Date().toISOString()}`,
    `Domain: ${SITE_ORIGIN}`,
    ``,
    `## 1. Technical Site Audit Summary`,
    `- Pages Audited: ${audit?.pagesAudited || 0}`,
    `- Pages Passing All Checks: ${audit?.pagesPassing || 0}`,
    `- Total On-Page Issues: ${audit?.totalIssues || 0}`,
    `- Sitemap URLs Indexed: ${audit?.sitemapUrlCount || 0}`,
    `- llms.txt Present: ${ai.llmsTxtPresent ? `Yes (${ai.llmsTxtLinks} links, updated ${ai.llmsTxtDate || 'n/a'})` : 'No'}`,
    `- AI Search Bots Allowed: ${ai.aiBotsAllowedCount || 0} / ${AI_CRAWLER_AGENTS.length}`,
    ``,
    `## 2. Pages Needing SEO Fixes`,
    ...(audit?.pages || [])
      .filter((p) => p.issueCount > 0)
      .slice(0, 15)
      .map((p) => `- \`${p.path}\` (${p.section}): ${p.issues.join('; ')}`),
    ``,
    `## 3. High-Impact Content Gaps (Missing Landing Pages)`,
    ...(gaps.missingBrandPages || []).map(
      (g) => `- Create \`${g.suggestedPath}\` for **${g.brand}** (${g.activeDeals} live deals, up to ${g.maxDiscountPct}% off) — target keyword: "${g.suggestedKeyword}"`
    ),
    ...(gaps.guideOpportunities || []).map(
      (g) => `- Create \`${g.suggestedPath}\` for **${g.category}** (${g.activeDeals} live deals) — target keyword: "${g.suggestedKeyword}"`
    ),
    ``,
    `## 4. Tracked Keywords (${overview.keywords.length})`,
    `| Keyword | Target Page | Intent | Volume | Rank |`,
    `| :--- | :--- | :--- | :--- | :--- |`,
    ...overview.keywords.slice(0, 30).map(
      (k) => `| ${k.keyword} | ${k.targetPath} | ${k.intent} | ${k.searchVolume ?? '—'} | ${k.currentRank ?? '—'} |`
    ),
    ``,
    `## 5. AI Visibility Prompts (${overview.aiPrompts.length})`,
    ...overview.aiPrompts.map(
      (p) => `- [${p.engine}] (${p.status}) "${p.prompt}" → \`${p.targetPath}\``
    ),
  ];

  return lines.join('\n');
}
