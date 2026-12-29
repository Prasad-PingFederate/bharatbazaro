import test from 'node:test';
import assert from 'node:assert/strict';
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

test('share text without a confirmed price makes no price claim', () => {
  const copy = formatBroadcastSnippets({ merchant: { name: 'Amazon India' }, title: 'Milton Set', price: 0, mrp: 0, shortTrackUrl: 'https://x.in/a' });
  for (const text of [copy.whatsapp, copy.telegram]) {
    assert.ok(text.includes("Check today's price on Amazon India"));
    assert.ok(!/₹|PRICE DROP|Loot|Verified/i.test(text), text);
  }
});
