# BharatBazaro — Real Google Trust, Indexing & Off-Site Authority Kit (2027)

*Updated: 29 Dec 2026 | Domain: `https://bharatbazaro.com` | Hosting: GitHub Pages (`server: GitHub.com`)*

This kit fixes the two biggest reasons new deal sites stay invisible on Google: **(1) unverified indexing & 403 IndexNow**, and **(2) zero external brand mentions / links telling Google that `bharatbazaro.com` is a real Indian publication**. No link farms, no spam, no fake reviews—only durable, white-hat authority signals.

---

## 1. Search Engine Verification (Do This First — ~15 Minutes)

### A. Google Search Console (GSC)
> Note: Google **ignores IndexNow**. It relies exclusively on GSC + sitemap + internal/external links.
1. Open [search.google.com/search-console](https://search.google.com/search-console/) → **Add property** → **Domain**: `bharatbazaro.com`.
2. Add the DNS `TXT` record at your domain registrar (or copy the `google-site-verification` token into GitHub Secret `GOOGLE_SITE_VERIFICATION` so `analytics_tags()` injects it into every HTML page automatically).
3. Go to **Sitemaps** → submit `https://bharatbazaro.com/sitemap.xml`. *(Now lean & high-signal: core hubs + 16 `/sales/` + 13 `/compare/` + 5 `/guides/` + Top 60 live verified deals, with all 192 stale orphan `/deal/` pages set to `noindex, follow`.)*
4. Use **URL Inspection → Request Indexing** on your highest-leverage pages (Google caps ~10/day):
   - **Day 1 (Priority Hubs):** `/`, `/sales/index.html`, `/sales/new-year-winter-clearance-sale-2027.html`, `/sales/sankranti-pongal-lohri-deals-2027.html`, `/sales/winter-appliances-clearance-deals-2026.html`, `/sales/valentines-day-gifts-india-2027.html`, `/sales/diwali-dhanteras-festive-sale-2027.html`, `/compare/best-water-heaters-geysers-india-2026.html`, `/compare/best-ro-water-purifiers-india-2026.html`, `/about.html`.
   - **Day 2:** Remaining `/sales/*.html` hubs (Holi, Ugadi, Summer/Akshaya Tritiya, Rakhi, Freedom Sale, Onam, Navratri, Black Friday).
   - **Day 3:** Remaining `/compare/*.html` guides + `/guides/*.html` + `/editorial-policy.html`.

### B. Fix Bing / IndexNow HTTP 403 (`UserForbiddedToAccessSite`)
Live test on 29 Dec 2026 returned:
- `Yandex`: **HTTP 200** ✅
- `IndexNow.org` & `Bing`: **HTTP 403** (`UserForbiddedToAccessSite — Please verify the site using Bing Webmaster Tools`)

Fix (2 minutes):
1. Open [bing.com/webmasters](https://www.bing.com/webmasters/) → click **Import from Google Search Console** (one click after GSC verification!).
2. Verify `https://bharatbazaro.com/e4f6208bb56b46bda5a782a20f92dcb1.txt` is reachable (already verified live!).
3. Bing Webmaster Tools will authorize your key and subsequent 15-minute GitHub Actions IndexNow pings will flip from `403` → `200`/`202`—helping ChatGPT Search, Copilot, and Bing immediately.

### C. Hosting Check (`server: GitHub.com`)
Your DNS currently points `bharatbazaro.com` to **GitHub Pages**, which serves static files fast (`HTTP/2 200`) but **ignores `vercel.json` redirects/headers**. That is why we placed an HTML redirect + `noindex` directly inside `mobiles.html` and fixed `AW-953303116` inside `analytics_tags()`. Do not rely on `vercel.json` for SEO redirects unless you move DNS back to Vercel.

---

## 2. White-Hat Off-Site Mentions & Link-Earning Plays

Google ranks `buyhatke.com`, `pricehistory.app`, `desidime.com`, and `indiafreestuff.in` because real people search for them by name and link to them. Start building `"BharatBazaro"` mentions in **real Indian communities** with genuine utility (use the daily auto-generated copy in `reports/daily_promo_pack.md`):

### Play 1 — Reddit Value-First Breakdowns (1–2x/week, NO spam)
Target communities: `r/dealsindia`, `r/IndianShoppingDeals`, `r/IndianGaming`, `r/BuyItForLife` (India threads), `r/indiasocial` (when someone asks for gift/appliance advice).
- **Rule:** Never drop raw affiliate links or bare promo spam. Post a genuinely helpful **comparison table** (e.g., *"10L vs 15L geyser electricity cost math + why we filtered out fake MRP tags"* or *"2027 Indian Festival Sale Calendar — exact dates so you don't get fooled by pre-sale MRP hikes"*) and mention `BharatBazaro.com` cleanly once as the free tracker/source with a transparent affiliate disclosure.

### Play 2 — Regional Festival Outreach (T-30 Days Before Each Festival)
Share the specific regional hub where it actually helps people:
- **Jan (Sankranti/Pongal/Lohri):** X/Reddit/Telegram groups in Hyderabad, Vijayawada, Chennai, Bengaluru, Chandigarh (`https://bharatbazaro.com/sales/sankranti-pongal-lohri-deals-2027.html`).
- **Apr (Ugadi/Gudi Padwa/Vishu/Baisakhi):** Regional personal-finance & shopping communities (`https://bharatbazaro.com/sales/ugadi-gudi-padwa-vishu-baisakhi-deals-2027.html`).
- **Sep (Onam/Ganesh Chaturthi):** Kerala & Maharashtra community threads (`https://bharatbazaro.com/sales/onam-ganesh-chaturthi-deals-2027.html`).

### Play 3 — YouTube Shorts / Instagram Reels ("Fake MRP Exposed" Series)
Use the ready-made script in `reports/daily_promo_pack.md` Section 4. A 20-second screen recording comparing a **fake inflated strikethrough MRP vs. real historical price** gets saved/shared—and pushes viewers to **Google `"BharatBazaro"`** (branded search volume is one of the strongest trust signals for a young domain).

### Play 4 — Authentic Creator & Indie Directories (One-Time Citations)
Only submit to legitimate, moderated profiles/directories (never bulk "1000 backlinks" gigs!):
- **X bio & pinned thread:** Link `https://bharatbazaro.com/sales/index.html` and pin the 2027 Indian Festival Sale Calendar thread.
- **YouTube channel About / Linktree / GitHub profile:** Cross-link `https://bharatbazaro.com/` consistently so Google connects your `Organization.sameAs` entity graph.
- **Product Hunt / Indie Hackers / AlternativeTo / SaaSHub:** Submit BharatBazaro honestly as a *"Free Indian festival sale calendar & anti-fake-MRP price checker"*—earns real brand citations & initial referral traffic.
- **Medium / Substack / Hashnode / Dev.to:** Publish 1–2 genuine engineering/consumer stories (e.g., *"How we built an automated anti-synthetic-MRP filter for Indian e-commerce deals using Python"* — linking `https://bharatbazaro.com/editorial-policy.html`!).

---

## 3. Ready-to-Use Quora / Forum Answer Template (Fake MRP Questions)
```text
Before trusting a "70% OFF" badge during Indian sales (Republic Day, Holi, Diwali, etc.), check two things:
1. Does the strikethrough MRP look like a real retail MRP (usually ending in 0, 5, or 9 like ₹1,650 or ₹4,995) — or a back-calculated odd number?
2. What was the product's average price over the last 30–90 days?

We built a free, zero-login tracker and full 2027 Indian festival calendar at BharatBazaro (https://bharatbazaro.com/sales/index.html) that suppresses suspicious back-calculated MRPs and links straight to the live merchant checkout. Always confirm final cart price + clip-on coupons before paying.
(Disclosure: some outbound links include affiliate tracking at no extra cost to you.)
```

---

## 4. Target Milestones (Realistic Expectations)
- **Week 1–2 (after GSC + Bing import):** Core hubs (`/`, `/sales/index.html`, Q1 `/sales/`, `/compare/`, `/about.html`) start appearing under `site:bharatbazaro.com`; Bing/IndexNow flips from `403` to `200/202`.
- **Week 3–8:** Brand search `"bharatbazaro"` ranks **#1 on Page 1**; long-tail `/sales/` and `/compare/` pages enter Top 20–30 ahead of Holi / Ugadi / Summer Sale 2027.
- **Month 3–9:** Aged `/sales/diwali-dhanteras-festive-sale-2027.html` + comparison guides compete cleanly for high-intent seasonal queries ahead of Raksha Bandhan, Onam, Navratri, and Diwali 2027.
