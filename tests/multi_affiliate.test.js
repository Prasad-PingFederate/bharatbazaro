import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildCrossStoreCompareLinks,
  buildTrackedShortUrl,
  detectMerchantFromUrl,
  formatBroadcastSnippets,
  monetizeMerchantUrl,
  validateOutboundMerchantUrl,
} from '../utils/multi_affiliate.js';

test('Amazon India URLs ALWAYS stay 100% direct even when CUELINKS_PUB_ID is configured', () => {
  const res = monetizeMerchantUrl('https://www.amazon.in/dp/B09K7RLCPL?ref=xyz&tag=competitor-21', {
    channel: 'whatsapp',
    subid: 'wa-airfryer',
    env: { CUELINKS_PUB_ID: '99999', EARNKARO_ID: 'ek123' },
  });
  assert.equal(res.ok, true);
  assert.equal(res.monetized, true);
  assert.equal(res.network, 'amazon_direct');
  assert.equal(res.commissionRetention, '100%');
  assert.match(res.monetizedUrl, /^https:\/\/www\.amazon\.in\/dp\/B09K7RLCPL\?/);
  assert.ok(!res.monetizedUrl.includes('linksredirect.com'), 'Must never route Amazon through Cuelinks');
  assert.ok(!res.monetizedUrl.includes('competitor-21'), 'Must strip competitor tag');
  assert.ok(res.monetizedUrl.includes('ascsubtag=wa-airfryer'));
});

test('Flipkart uses direct FLIPKART_AFFILIATE_ID first, then Cuelinks fallback with multi-SubID', () => {
  const fkUrl = 'https://www.flipkart.com/boat-airdopes/p/itm12345?affid=old&utm_source=spam';

  const directRes = monetizeMerchantUrl(fkUrl, {
    channel: 'telegram',
    subid: 'tg-fk',
    subid2: 'audio',
    env: { FLIPKART_AFFILIATE_ID: 'prasadfk', CUELINKS_PUB_ID: '55555' },
  });
  assert.equal(directRes.network, 'flipkart_direct');
  assert.equal(directRes.monetized, true);
  assert.ok(directRes.monetizedUrl.includes('affid=prasadfk'));
  assert.ok(directRes.monetizedUrl.includes('affExtParam1=tg-fk'));
  assert.ok(!directRes.monetizedUrl.includes('affid=old'));

  const cueRes = monetizeMerchantUrl(fkUrl, {
    channel: 'telegram',
    subid: 'tg-fk',
    subid2: 'audio',
    subid3: 'hero',
    env: { CUELINKS_PUB_ID: '55555' },
  });
  assert.equal(cueRes.network, 'cuelinks');
  assert.equal(cueRes.monetized, true);
  assert.ok(cueRes.monetizedUrl.startsWith('https://linksredirect.com/?'));
  assert.ok(cueRes.monetizedUrl.includes('cid=55555'));
  assert.ok(cueRes.monetizedUrl.includes('subid=tg-fk'));
  assert.ok(cueRes.monetizedUrl.includes('subid2=audio'));
  assert.ok(cueRes.monetizedUrl.includes('subid3=hero'));
});

test('Myntra, Ajio, Nykaa, and Croma route cleanly through Cuelinks or EarnKaro and report unconfigured honestly', () => {
  const myntraRes = monetizeMerchantUrl('https://www.myntra.com/shoes/puma/12345/buy?utm_medium=cpc', {
    channel: 'reels',
    subid: 'reel-42',
    env: { CUELINKS_PUB_ID: '77777' },
  });
  assert.equal(myntraRes.merchant.id, 'myntra');
  assert.equal(myntraRes.network, 'cuelinks');
  assert.equal(myntraRes.monetized, true);
  assert.ok(!myntraRes.cleanUrl.includes('utm_medium'));

  const nykaaEarnKaro = monetizeMerchantUrl('https://www.nykaa.com/lakme-serum/p/999', {
    channel: 'whatsapp',
    env: { EARNKARO_ID: 'ek789' },
  });
  assert.equal(nykaaEarnKaro.merchant.id, 'nykaa');
  assert.equal(nykaaEarnKaro.network, 'earnkaro');
  assert.equal(nykaaEarnKaro.monetized, true);
  assert.ok(nykaaEarnKaro.monetizedUrl.includes('pid=ek789'));

  const unconfigured = monetizeMerchantUrl('https://www.croma.com/sony-tv/p/101', {
    env: {},
  });
  assert.equal(unconfigured.ok, true);
  assert.equal(unconfigured.monetized, false);
  assert.equal(unconfigured.network, 'unconfigured');

  // Keyless Cuelinks cid=343988 wraps verified approved stores (e.g. Tata CLiQ) without env vars.
  const tatacliqKeyless = monetizeMerchantUrl('https://www.tatacliq.com/p-mp001', {
    channel: 'web',
    env: {},
  });
  assert.equal(tatacliqKeyless.ok, true);
  assert.equal(tatacliqKeyless.monetized, true);
  assert.equal(tatacliqKeyless.network, 'cuelinks');
  assert.ok(tatacliqKeyless.monetizedUrl.startsWith('https://linksredirect.com/?cid=343988&'));
  assert.ok(tatacliqKeyless.monetizedUrl.includes('tatacliq.com'));

  // Unapproved store (Flipkart) remains unwrapped without publisher ID.
  const flipkartKeyless = monetizeMerchantUrl('https://www.flipkart.com/p/itm1', {
    env: {},
  });
  assert.equal(flipkartKeyless.monetized, false);
  assert.equal(flipkartKeyless.network, 'unconfigured');
});

test('validateOutboundMerchantUrl blocks unsafe schemes, localhost, and non-merchant domains', () => {
  assert.equal(validateOutboundMerchantUrl('javascript:alert(1)').valid, false);
  assert.equal(validateOutboundMerchantUrl('http://127.0.0.1:3000/admin').valid, false);
  assert.equal(validateOutboundMerchantUrl('https://evil-phishing.example.com/login').valid, false);
  assert.equal(validateOutboundMerchantUrl('https://user:pass@www.flipkart.com/p/1').valid, false);
  assert.equal(validateOutboundMerchantUrl('https://www.ajio.com/puma-sneakers/p/123').valid, true);
});

test('buildCrossStoreCompareLinks returns category-relevant partner stores and broadcast copy formats prices', () => {
  const fashionLinks = buildCrossStoreCompareLinks('Puma Running Shoes Men', 'fashion', { limit: 3 });
  assert.equal(fashionLinks.length, 3);
  assert.equal(fashionLinks[0].id, 'myntra');
  assert.equal(fashionLinks[1].id, 'ajio');
  assert.ok(!fashionLinks[0].trackUrl.startsWith('/out'));

  const techLinks = buildCrossStoreCompareLinks('Sony WH-1000XM5 Headphones', 'electronics', { limit: 3 });
  assert.equal(techLinks[0].id, 'flipkart');
  assert.equal(techLinks[1].id, 'croma');

  const shortAmz = buildTrackedShortUrl('https://www.amazon.in/dp/B09K7RLCPL', { channel: 'telegram', subid: 'tg-1', allowServerRoutes: true });
  assert.equal(shortAmz, 'https://bharatbazaro.com/go/B09K7RLCPL?channel=telegram&subtag=tg-1');
  const directAmz = buildTrackedShortUrl('https://www.amazon.in/dp/B09K7RLCPL', { channel: 'telegram', subid: 'tg-1' });
  assert.ok(directAmz.startsWith('https://www.amazon.in/dp/B09K7RLCPL?tag=') && directAmz.includes('ascsubtag=tg-1'));

  const copy = formatBroadcastSnippets({
    merchant: detectMerchantFromUrl('https://www.myntra.com/test'),
    title: 'Puma Sneakers',
    price: 1499,
    mrp: 4999,
    shortTrackUrl: 'https://bharatbazaro.com/out?u=test',
  });
  assert.ok(copy.whatsapp.includes('70% OFF'));
  assert.ok(copy.telegram.includes('MYNTRA PRICE DROP'));
});
