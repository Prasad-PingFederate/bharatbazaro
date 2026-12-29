import test from 'node:test';
import assert from 'node:assert/strict';
import chatHandler from '../api_handlers/chat.js';
import {
  buildAmazonSearchAffiliateUrl,
  extractQueryTokens,
  inspectAsinOrUrl,
  parseBudgetConstraints,
  searchVerifiedRadar,
} from '../utils/amazon_live_search.js';
import { priceIsFresh } from '../utils/price_freshness.js';

function createMockRes() {
  const headers = {};
  let statusCode = 200;
  let body = null;
  return {
    setHeader(k, v) {
      headers[k.toLowerCase()] = v;
    },
    status(code) {
      statusCode = code;
      return this;
    },
    json(payload) {
      body = payload;
      return this;
    },
    end() {
      return this;
    },
    get result() {
      return { statusCode, headers, body };
    },
  };
}

test('parseBudgetConstraints handles plain INR, k-suffix, and ranges accurately', () => {
  assert.deepEqual(parseBudgetConstraints('earbuds under 1500'), { minPrice: null, maxPrice: 1500 });
  assert.deepEqual(parseBudgetConstraints('laptop under 50k'), { minPrice: null, maxPrice: 50000 });
  assert.deepEqual(parseBudgetConstraints('air fryer under 4.5k'), { minPrice: null, maxPrice: 4500 });
  assert.deepEqual(parseBudgetConstraints('shoes between 500 and 1500'), { minPrice: 500, maxPrice: 1500 });
  assert.deepEqual(parseBudgetConstraints('phone between 10k and 20k'), { minPrice: 10000, maxPrice: 20000 });
});

test('extractQueryTokens removes Hinglish/English conversational filler while keeping 2-letter keywords', () => {
  const tv = extractQueryTokens('please suggest best smart tv under 35k for my home');
  assert.ok(tv.tokens.includes('tv'));
  assert.ok(tv.tokens.includes('smart'));
  assert.ok(!tv.tokens.includes('please'));
  assert.ok(!tv.tokens.includes('suggest'));

  const ro = extractQueryTokens('mujhe ro water purifier chahiye under 10000');
  assert.ok(ro.tokens.includes('ro'));
  assert.ok(ro.tokens.includes('purifier'));
});

test('searchVerifiedRadar returns strictly relevant matches and NEVER pads unrelated items', () => {
  const havells = searchVerifiedRadar('havells geyser', { limit: 5 });
  assert.ok(havells.length >= 1, 'Expected at least 1 Havells geyser in verified radar');
  for (const item of havells) {
    const hay = `${item.title} ${item.brand}`.toLowerCase();
    assert.ok(hay.includes('havells') || hay.includes('geyser') || hay.includes('water heater'));
    assert.ok(item.affiliate_url.includes('tag=dammaiprasad-21'));
    assert.ok(item.affiliate_url.includes('linkCode=ll1'));
  }

  // Unrelated niche keyword NOT in local radar must return 0 instead of random deals
  const nonexistent = searchVerifiedRadar('quantum telescope laser tripod', { limit: 5 });
  assert.equal(nonexistent.length, 0, 'Must never return random unrelated deals for unknown keywords');

  // Regression: searching 'logitech gaming mouse' must NOT return an unrelated gaming keyboard
  const gamingMouse = searchVerifiedRadar('logitech gaming mouse under 2000', { limit: 5 });
  for (const item of gamingMouse) {
    assert.ok(!/\bkeyboard\b/i.test(item.title), `Unexpected keyboard returned for mouse query: ${item.title}`);
  }
});

test('inspectAsinOrUrl shows a price and history only when they were confirmed on Amazon', async () => {
  const inspection = await inspectAsinOrUrl('https://www.amazon.in/dp/B09K7RLCPL');
  assert.ok(inspection, 'Expected valid inspection object');
  assert.equal(inspection.deal.asin, 'B09K7RLCPL');
  assert.ok(inspection.deal.affiliate_url.includes('tag=dammaiprasad-21'));
  const { price, historical_min, points_count, icici_net_price, verdictTitle } = inspection.history;
  assert.equal(price > 0, priceIsFresh(inspection.deal.price_verified_at_epoch));
  assert.equal(historical_min > 0, points_count >= 2);
  assert.equal(icici_net_price > 0, price > 0);
  if (!price) assert.equal(verdictTitle, "Check today's price on Amazon");
});

test('buildAmazonSearchAffiliateUrl tags 4-star+ filtered search with dammaiprasad-21 and linkCode=ll2', () => {
  const url = buildAmazonSearchAffiliateUrl('philips air fryer', { maxPrice: 6000, minDiscountPct: 25 });
  assert.ok(url.includes('www.amazon.in/s?k=philips%20air%20fryer'));
  assert.ok(url.includes('tag=dammaiprasad-21'));
  assert.ok(url.includes('linkCode=ll2'));
  assert.ok(url.includes('p_36%3A-600000'));
});

test('POST /api/chat returns relevant deals with verified affiliate links and supports side-by-side comparison', async () => {
  const res1 = createMockRes();
  await chatHandler({ method: 'POST', body: { message: 'havells water purifier' } }, res1);
  assert.equal(res1.result.statusCode, 200);
  assert.equal(res1.result.body.ok, true);
  assert.ok(Array.isArray(res1.result.body.deals));
  assert.ok(res1.result.body.deals.length >= 1);
  assert.ok(res1.result.body.deals.every((d) => d.affiliate_url.includes('tag=dammaiprasad-21')));
  assert.ok(Array.isArray(res1.result.body.followUps) && res1.result.body.followUps.length >= 1);

  // Multi-turn compare top 2 using history from previous turn
  const res2 = createMockRes();
  await chatHandler(
    {
      method: 'POST',
      body: {
        message: 'compare top 2',
        history: [
          { role: 'user', text: 'havells water purifier' },
          { role: 'model', text: res1.result.body.reply, deals: res1.result.body.deals },
        ],
      },
    },
    res2
  );
  assert.equal(res2.result.statusCode, 200);
  assert.equal(res2.result.body.ok, true);
  if (res1.result.body.deals.length >= 2) {
    assert.ok(res2.result.body.comparison, 'Expected structured comparison table for >= 2 items');
    assert.ok(res2.result.body.comparison.items.length >= 2);
    assert.ok(res2.result.body.comparison.items.every((i) => i.affiliate_url.includes('tag=dammaiprasad-21')));
  }
});

test('POST /api/chat inspects pasted ASIN and returns interactive inspection + 1-tap viral Link Kit', async () => {
  const res = createMockRes();
  await chatHandler({ method: 'POST', body: { message: 'check price history for B09K7RLCPL' } }, res);
  assert.equal(res.result.statusCode, 200);
  assert.equal(res.result.body.ok, true);
  assert.ok(res.result.body.inspection);
  assert.equal(res.result.body.inspection.deal.asin, 'B09K7RLCPL');
  assert.ok(res.result.body.inspection.deal.affiliate_url.includes('tag=dammaiprasad-21'));
  assert.ok(res.result.body.linkKit, 'Expected 1-tap affiliate link & viral post kit');
  assert.ok(res.result.body.linkKit.whatsappPost.includes('tag=dammaiprasad-21'));
  assert.ok(res.result.body.linkKit.telegramPost.includes('tag=dammaiprasad-21'));
  assert.ok(Array.isArray(res.result.body.crossStoreLinks) && res.result.body.crossStoreLinks.length >= 2);
});

test('POST /api/chat builds themed Gift/Essentials Bundles inside budget with dammaiprasad-21 links', async () => {
  const res = createMockRes();
  await chatHandler({ method: 'POST', body: { message: 'gift for mom under 2500' } }, res);
  assert.equal(res.result.statusCode, 200);
  assert.equal(res.result.body.ok, true);
  assert.ok(res.result.body.bundle, 'Expected curated smart bundle');
  assert.ok(res.result.body.bundle.items.length >= 2);
  assert.ok(res.result.body.bundle.totalPrice <= 2500, `Expected bundle <= 2500, got ${res.result.body.bundle.totalPrice}`);
  assert.ok(res.result.body.bundle.items.every((i) => i.affiliate_url.includes('tag=dammaiprasad-21')));
});

test('POST /api/chat calculates 3/6/9M No-Cost EMI and India Bank Card savings with zero API', async () => {
  const res = createMockRes();
  await chatHandler({ method: 'POST', body: { message: 'EMI for 15000' } }, res);
  assert.equal(res.result.statusCode, 200);
  assert.equal(res.result.body.ok, true);
  assert.ok(res.result.body.emiCard);
  assert.equal(res.result.body.emiCard.amount, 15000);
  assert.equal(res.result.body.emiCard.plans.length, 3);
  assert.equal(res.result.body.emiCard.icici.netPrice, 14250);
  assert.equal(res.result.body.emiCard.saleBank.netPrice, 13500);
});

test('POST /api/chat builds 1-tap conversational Price Alert preset for ASIN + target price', async () => {
  const res = createMockRes();
  await chatHandler({ method: 'POST', body: { message: 'alert me when B09K7RLCPL drops below 5500' } }, res);
  assert.equal(res.result.statusCode, 200);
  assert.equal(res.result.body.ok, true);
  assert.ok(res.result.body.alertPreset);
  assert.equal(res.result.body.alertPreset.asin, 'B09K7RLCPL');
  assert.equal(res.result.body.alertPreset.targetPrice, 5500);
});

