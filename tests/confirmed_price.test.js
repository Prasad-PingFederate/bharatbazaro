import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import { buildPriceHistory } from '../api_handlers/price-history.js';
import { formatBroadcastSnippets } from '../utils/multi_affiliate.js';
import { priceIsFresh } from '../utils/price_freshness.js';

const now = Date.parse('2026-12-29T10:00:00Z');
const sec = now / 1000;

test('a price is fresh only for 24 hours after it was read on Amazon', () => {
  assert.equal(priceIsFresh(sec - 3600, sec), true);
  for (const epoch of [sec - 25 * 3600, sec + 3600, 0, undefined, null, 'x']) {
    assert.equal(priceIsFresh(epoch, sec), false, String(epoch));
  }
});

test('price history returns only recorded prices and never fills gaps', () => {
  const empty = buildPriceHistory({ asin: 'B0CSYYQ82J', now });
  assert.deepEqual(empty.points, []);
  assert.equal(empty.stats.current, null);
  assert.equal(empty.stats.lowest, null);
  assert.equal(empty.dataSource, 'insufficient_history');

  const entry = { p: [['2026-01-01', 900], ['2026-12-20', 1435], ['2026-12-29', 1749]], last: 1749, mrp: 1767, ts: sec - 60 };
  const seen = buildPriceHistory({ asin: 'B0CSYYQ82J', days: 90, entry, now });
  assert.deepEqual(seen.points.map((p) => p.price), [1435, 1749]);
  assert.deepEqual([seen.stats.current, seen.stats.mrp, seen.stats.lowest], [1749, 1767, 1435]);

  const old = buildPriceHistory({ asin: 'B0CSYYQ82J', days: 90, entry: { ...entry, ts: sec - 25 * 3600 }, now });
  assert.deepEqual([old.stats.current, old.stats.mrp], [null, null]);
});

test('the chart script loads and shows a current price only when it is confirmed', () => {
  const document = { readyState: 'loading', addEventListener() {}, querySelectorAll: () => [] };
  const window = { document };
  const code = fs.readFileSync(new URL('../price_chart_widget.js', import.meta.url), 'utf8');
  vm.runInNewContext(code, { window, document, Date, Intl, console, URLSearchParams, setTimeout });
  const { buildPayload } = window.BharatBazaroPriceChart;
  const day = (n) => new Date(Date.now() - n * 86400000).toISOString().slice(0, 10);
  const entry = { p: [[day(3), 2000], [day(2), 1900], [day(1), 1749]], last: 1749, mrp: 1767 };

  const old = buildPayload({ asin: 'B0CSYYQ82J' }, { ...entry, ts: Date.now() / 1000 - 90000 });
  assert.equal(old.stats.current, 0);
  assert.equal(old.verdict.label, "Check today's price on Amazon");
  assert.equal(old.points.length, 3);
  assert.equal(old.bankOffers.length, 0);

  const fresh = buildPayload({ asin: 'B0CSYYQ82J' }, { ...entry, ts: Date.now() / 1000 - 60 });
  assert.deepEqual([fresh.stats.current, fresh.stats.mrp, fresh.stats.lowest], [1749, 1767, 1749]);
  assert.equal(buildPayload({ asin: 'B0CSYYQ82J' }, null).points.length, 0);
});

test('the exit popup shows a price only when it is confirmed', () => {
  const code = fs.readFileSync(new URL('../app.js', import.meta.url), 'utf8');
  const popup = code.slice(code.indexOf('function triggerExitModal'), code.indexOf('function setupExitIntentListeners'));
  assert.match(popup, /\$\{fresh \? `<div class="exit-deal-prices">/);
  assert.match(popup, /fresh && topDeal\.coupon_discount/);
  assert.match(popup, /\$\{fresh \? `View on Amazon @ /);
});

test('compare reads facts from the title and names a cheaper product only when both prices are checked', () => {
  const el = { addEventListener() {}, setAttribute() {}, classList: { add() {}, remove() {}, toggle() {} }, style: {} };
  const document = { readyState: 'loading', addEventListener() {}, querySelectorAll: () => [], querySelector: () => null, getElementById: () => null, createElement: () => el, body: { appendChild() {} } };
  const window = { document, addEventListener() {} };
  const localStorage = { getItem: () => null, setItem() {} };
  vm.runInNewContext(fs.readFileSync(new URL('../shopper_studio.js', import.meta.url), 'utf8'), { window, document, localStorage, sessionStorage: localStorage, navigator: {}, console, setTimeout, URL });
  const { productType, productFacts, compareVerdict } = window.BBShopperStudio.compare;
  const ro = { title: 'Havells Water Purifier (Black), RO+UV+pH Balance, 7 Stages, 6.5L Tank', effective_price: 0 };
  assert.equal(productType(ro), 'water purifier');
  assert.deepEqual({ ...productFacts(ro) }, { Technology: 'RO+UV+pH', Stages: '7 Stages', Capacity: '6.5L' });
  assert.equal(compareVerdict(ro, { ...ro, effective_price: 9000 }).cheaper, -1);
  assert.equal(compareVerdict({ ...ro, effective_price: 9900 }, { ...ro, effective_price: 9000 }).cheaper, 1);
  assert.match(compareVerdict(ro, { title: 'Smart Watch with 1.96 inch display' }).text, /different kinds/);
});

test('share text without a confirmed price makes no price claim', () => {
  const copy = formatBroadcastSnippets({ merchant: { name: 'Amazon India' }, title: 'Milton Set', price: 0, mrp: 0, shortTrackUrl: 'https://x.in/a' });
  for (const text of [copy.whatsapp, copy.telegram]) {
    assert.ok(text.includes("Check today's price on Amazon India"));
    assert.ok(!/₹|PRICE DROP|Loot|Verified/i.test(text), text);
  }
});
