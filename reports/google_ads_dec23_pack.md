# BharatBazaro - Google Ads launch pack, 23-24 Dec 2026

Goal: buy cheap, high-intent Christmas / winter gift traffic into pages that add value
(price history, comparisons, curated budget lists), then earn through Amazon Associates
(direct, `tag=dammaiprasad-21`) and Cuelinks (cid `343988`, non-Amazon stores).

## 0. Before you press "Enable"
- Policy, bridge pages: Google rejects "bridge pages" that only send users to another site.
  Use ONLY landing pages that show our own content (price history, comparisons, buying
  guides, curated lists). Never use `/out`, `/go`, `linksredirect.com` or Amazon URLs as
  final URLs. Do not send ads to the thin `/deal/<ASIN>.html` pages set to `noindex`.
- Trademarks: do NOT write "Amazon", "Flipkart", "Myntra" etc. in headlines or
  descriptions, and do not bid on brand+store keywords ("amazon sale", "flipkart offers").
  Add them as negatives (list below). Amazon Associates terms also forbid bidding on Amazon
  trademarks and sending ads straight to amazon.in.
- Disclosure: every landing page must keep the affiliate disclosure visible (already in
  the footer and on `/affiliate-disclosure.html`).
- Tracking: Cuelinks subid is filled from `gclid` / `utm_source=google` as `bb_gads_<campaign>`
  by `cuelinks_loader.js`; Amazon `ascsubtag` carries page attribution. Keep auto-tagging ON.
- Prices in ad text change hourly: use "from Rs 199", "under Rs 499", not exact prices.

## 1. Budget (2 days, example total Rs 2,000/day - scale linearly)
| Campaign | Share | Daily | Bidding |
|---|---|---|---|
| C1 Christmas gifts (Search) | 40% | Rs 800 | Maximize clicks, max CPC Rs 6 |
| C2 Budget deals under Rs 499/999 (Search) | 30% | Rs 600 | Maximize clicks, max CPC Rs 4 |
| C3 Winter essentials (Search) | 20% | Rs 400 | Maximize clicks, max CPC Rs 5 |
| C4 Remarketing / test reserve | 10% | Rs 200 | Hold; use only if C1-C3 CTR > 4% |

Settings: location India (presence only), language English + Hindi, Search network only
(no Display/partners), ad schedule 08:00-24:00 IST, mobile bid +20%.
Stop rule: pause any ad group with 150+ clicks and no affiliate click-out in GA4 (`outbound_click` /
`amazon_outbound_click`).

## 2. Campaigns, ad groups, keywords, landing pages
All landing pages exist in the repo root today. UTM template on every final URL:
`?utm_source=google&utm_medium=cpc&utm_campaign={campaign_short}&utm_content={adgroup}`

### C1 Christmas gifts - `utm_campaign=xmas26`
| Ad group | Keywords (phrase/exact) | Final URL |
|---|---|---|
| Secret Santa | "secret santa gift ideas", "secret santa gifts under 500", [secret santa gift under 1000], "office gift exchange ideas" | `https://bharatbazaro.com/compare/best-secret-santa-christmas-gifts-under-500-1000-india.html` |
| Christmas gifts | "christmas gift ideas india", "christmas gifts under 500", "christmas gifts for colleagues" | `https://bharatbazaro.com/sales/christmas-secret-santa-gifts-india-2026.html` |
| Gadget gifts | "gadget gifts under 1000", "best earbuds under 1000", "tech gift ideas india" | `https://bharatbazaro.com/guides/best-earbuds-headphones-deals-india.html` |

### C2 Budget deals - `utm_campaign=budget`
| Ad group | Keywords | Final URL |
|---|---|---|
| Under 99/199 | "deals under 99", "products under 199 online", [loot deals today] | `https://bharatbazaro.com/collections/under-199.html` |
| Under 499 | "best products under 499", "gifts under 499", "online deals under 500" | `https://bharatbazaro.com/collections/under-499.html` |
| Under 999 | "best gadgets under 999", "deals under 1000 india" | `https://bharatbazaro.com/under-999.html` |
| Price-drop | "price drop deals today", "lowest price today online", "price history checker india" | `https://bharatbazaro.com/deals.html` |

### C3 Winter essentials - `utm_campaign=winter`
| Ad group | Keywords | Final URL |
|---|---|---|
| Room heaters & blankets | "best room heater india", "room heater price", "electric blanket price" | `https://bharatbazaro.com/compare/best-winter-room-heaters-blankets-india-2026.html` |
| Geysers | "best geyser for home", "water heater 15 litre price" | `https://bharatbazaro.com/compare/best-water-heaters-geysers-india-2026.html` |
| Kettles & flasks | "best electric kettle", "thermosteel flask price", "lunch box for office" | `https://bharatbazaro.com/compare/best-electric-kettles-cookware-under-1500-india.html` |
| Winter clearance | "winter sale online", "year end sale deals" | `https://bharatbazaro.com/sales/winter-appliances-clearance-deals-2026.html` |

### Shared negative keyword list (apply to all campaigns)
amazon, amzn, flipkart, myntra, ajio, nykaa, meesho, croma, tata cliq, customer care,
login, app download, seller, sell on, job, jobs, careers, return, refund, track order,
order status, free, giveaway, lottery, quiz answers, apk, mod, crack, wholesale, b2b,
repair, service centre, second hand, used, olx, rent, pdf, wallpaper, meaning, drawing,
song, movie, recipe, near me, shop near me.

## 3. Responsive Search Ads (one per ad group; pin H1 only)
Headlines (max 30 chars each - pick 12-15 per ad):
1. Christmas Gifts Under Rs 499
2. Secret Santa Ideas Under 1000
3. Price History On Every Deal
4. Compare Prices Before You Buy
5. Verified Price Drops Today
6. Hand-Picked Gift Ideas 2026
7. Real Discounts, Not Fake MRP
8. Budget Gifts From Rs 199
9. Winter Essentials Compared
10. Best Room Heaters Compared
11. Updated Every Few Hours
12. Top-Rated Picks Only
13. See 90-Day Lowest Price
14. Save More This Christmas
15. Deals Under 99, 199, 499

Descriptions (max 90 chars - use 4):
1. We track prices daily, so you see if a "sale" price is really the lowest. Compare now.
2. Curated Secret Santa and Christmas gifts by budget, with ratings and 90-day price history.
3. Honest comparisons of heaters, geysers and kettles: specs, ratings and today's best price.
4. Free, independent deal checker. No sign-up. We may earn a commission at no cost to you.

Sitelinks: Under Rs 499 (`/collections/under-499.html`), Secret Santa
(`/compare/best-secret-santa-christmas-gifts-under-500-1000-india.html`), Winter Deals
(`/sales/winter-appliances-clearance-deals-2026.html`), Loot Of The Day
(`/collections/loot-of-the-day.html`).
Callouts: Price History, Verified Ratings, Updated Daily, Free To Use.
Structured snippet "Types": Gifts, Gadgets, Kitchen, Winter, Beauty.

## 4. Tracking checklist
- GA4 conversions: mark `amazon_outbound_click` and Cuelinks outbound clicks as key events;
  import them into Google Ads as secondary (not primary) conversions - real revenue is offline.
- Daily: export Amazon Associates report filtered by `ascsubtag` containing `gads`, and
  Cuelinks report filtered by subid prefix `bb_gads_`; compare with ad spend per campaign.
- After 24 Dec: keep ad groups with revenue/spend > 1.0, move budget there for New Year /
  Republic Day (`/sales/new-year-winter-clearance-sale-2027.html`,
  `/sales/amazon-great-republic-day-sale-2027.html` - rename the latter's ad copy to avoid
  "Amazon" in ads).

## 5. Open risks
- Amazon Associates generally forbids paid search that points directly to Amazon or uses
  Amazon trademarks; our setup (own content pages, trademark negatives) follows that, but
  confirm with the current Associates Operating Agreement before scaling.
- Thin product pages and redirect stubs (e.g. `mobiles.html`) must not be used as final URLs.
