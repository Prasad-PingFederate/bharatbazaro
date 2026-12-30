import test from 'node:test';
import assert from 'node:assert/strict';
import {
    parseTimestampToEpochSec,
    formatTimeAgo,
    isPlaceholderDealTitle,
    isUnverifiedLegacyAmazonImageUrl,
    sanitizeDealPricingAndRatings,
    parseVoiceBudgetIntent,
    selectCategoryScopedTop3AndGrid
} from '../utils/deal_helpers.js';

test('parseTimestampToEpochSec & formatTimeAgo handle IST, ISO, epoch and invalid dates without NaNd ago', () => {
    const refNowMs = Date.parse('2026-11-29T12:00:00Z');

    // IST string format "YYYY-MM-DD HH:mm IST"
    const istEpoch = parseTimestampToEpochSec('2026-11-29 16:30 IST');
    assert.equal(istEpoch, Math.floor(Date.parse('2026-11-29T16:30:00+05:30') / 1000));
    assert.equal(formatTimeAgo('2026-11-29 16:30 IST', refNowMs), '1h ago');

    // ISO string format
    assert.equal(formatTimeAgo('2026-11-29T11:30:00Z', refNowMs), '30m ago');

    // Numeric epoch seconds & milliseconds
    const twoDaysAgoSec = Math.floor(refNowMs / 1000) - 2 * 86400;
    assert.equal(formatTimeAgo(twoDaysAgoSec, refNowMs), '2d ago');
    assert.equal(formatTimeAgo(twoDaysAgoSec * 1000, refNowMs), '2d ago');

    // Invalid / missing timestamps never return "NaNd ago"
    for (const bad of [null, undefined, '', 'invalid-date', 'NaN', 0, -50, {}]) {
        const res = formatTimeAgo(bad, refNowMs);
        assert.ok(!res.includes('NaN'), `Expected no NaN for ${JSON.stringify(bad)}, got ${res}`);
        assert.equal(res, 'Recently checked');
    }
});

test('isPlaceholderDealTitle blocks Amazon Deal B0XXXXXXXX and variants', () => {
    assert.equal(isPlaceholderDealTitle('Amazon Deal B00WUDU4FG'), true);
    assert.equal(isPlaceholderDealTitle('Amazon Deal B0H8P1NCMN'), true);
    assert.equal(isPlaceholderDealTitle('Trending Amazon Deal (B00WUDU4FG)'), true);
    assert.equal(isPlaceholderDealTitle('Amazon Special Deal - B0863TXGM3'), true);
    assert.equal(isPlaceholderDealTitle('B0CYQ4M4N5'), true);
    assert.equal(isPlaceholderDealTitle('short'), true);

    assert.equal(
        isPlaceholderDealTitle('Sony Bravia 55 inches 4K Ultra HD Smart LED Google TV KD-55X74L'),
        false
    );
    assert.equal(
        isPlaceholderDealTitle('boAt Airdopes 141 Bluetooth Truly Wireless in Ear Earbuds'),
        false
    );
});

test('sanitizeDealPricingAndRatings strips synthetic 1.5x MRP (33% OFF) and hardcoded 4.2 (1500) ratings', () => {
    const syntheticDeal = {
        asin: 'B00WUDU4FG',
        price: 299,
        mrp: 448,
        discount_pct: 33,
        rating: 4.2,
        review_count: 1500
    };
    const cleaned = sanitizeDealPricingAndRatings(syntheticDeal);
    assert.equal(cleaned.mrp, 0);
    assert.equal(cleaned.discount_pct, 0);
    assert.equal(cleaned.rating, 0);
    assert.equal(cleaned.review_count, 0);

    const verifiedDeal = {
        asin: 'B0CYQ4M4N5',
        price: 52990,
        mrp: 99900,
        discount_pct: 47,
        mrp_verified: true,
        rating: 4.6,
        review_count: 3420,
        rating_verified: true
    };
    const preserved = sanitizeDealPricingAndRatings(verifiedDeal);
    assert.equal(preserved.mrp, 99900);
    assert.equal(preserved.discount_pct, 47);
    assert.equal(preserved.rating, 4.6);
    assert.equal(preserved.review_count, 3420);
});

test('parseVoiceBudgetIntent parses English and Hindi spoken budget queries', () => {
    const r1 = parseVoiceBudgetIntent('earbuds under 1500');
    assert.equal(r1.query, 'earbuds');
    assert.equal(r1.maxPrice, 1500);

    const r2 = parseVoiceBudgetIntent('smartwatch below ₹2,000');
    assert.equal(r2.query, 'smartwatch');
    assert.equal(r2.maxPrice, 2000);

    const r3 = parseVoiceBudgetIntent('1000 ke neeche bluetooth speaker');
    assert.equal(r3.query, 'bluetooth speaker');
    assert.equal(r3.maxPrice, 1000);

    const r4 = parseVoiceBudgetIntent('headphones 500 से कम');
    assert.equal(r4.query, 'headphones');
    assert.equal(r4.maxPrice, 500);
    assert.equal(r4.priceBucket, 'under-499');

    const r5 = parseVoiceBudgetIntent('trimmer between 400 and 1200');
    assert.equal(r5.query, 'trimmer');
    assert.equal(r5.minPrice, 400);
    assert.equal(r5.maxPrice, 1200);
});

test('selectCategoryScopedTop3AndGrid scopes Top 3 by category and deduplicates ASINs from mainGridDeals', () => {
    const sampleDeals = [
        { asin: 'B000000001', title: 'Sony WH-1000XM5 Wireless Headphones', category: 'Audio & Headphones', price: 24990, discount_pct: 30, ai_value_score: 95 },
        { asin: 'B000000002', title: 'boAt BassHeads 100 In-Ear Wired Earphones', category: 'Audio & Headphones', price: 299, discount_pct: 60, ai_value_score: 91 },
        { asin: 'B000000003', title: 'JBL Tune 760NC Wireless Over Ear ANC Headphones', category: 'Audio & Headphones', price: 4999, discount_pct: 45, ai_value_score: 89, coupon_Estimate: 300 },
        { asin: 'B000000004', title: 'OnePlus Bullets Z2 Bluetooth Wireless Earphones', category: 'Audio & Headphones', price: 1499, discount_pct: 35, ai_value_score: 86 },
        { asin: 'B000000005', title: 'Prestige Iris Plus 750 Watt Mixer Grinder', category: 'Home & Kitchen', price: 2899, discount_pct: 48, ai_value_score: 92 },
        { asin: 'B00WUDU4FG', title: 'Amazon Deal B00WUDU4FG', category: 'Audio & Headphones', price: 199, discount_pct: 33, ai_value_score: 99 }
    ];

    const res = selectCategoryScopedTop3AndGrid(sampleDeals, 'Audio & Headphones');
    assert.equal(res.top3Picks.length, 3);
    for (const pick of res.top3Picks) {
        assert.equal(pick.category, 'Audio & Headphones');
        assert.notEqual(pick.asin, 'B00WUDU4FG');
    }
    const topAsins = new Set(res.top3Picks.map((p) => p.asin));
    assert.equal(res.mainGridDeals.length, 1);
    assert.equal(res.mainGridDeals[0].asin, 'B000000004');
    assert.equal(topAsins.has('B000000004'), false);
});

test('isUnverifiedLegacyAmazonImageUrl identifies broken /images/P/ URLs', () => {
    assert.equal(
        isUnverifiedLegacyAmazonImageUrl('https://m.media-amazon.com/images/P/B0CYQ4M4N5.jpg'),
        true
    );
    assert.equal(
        isUnverifiedLegacyAmazonImageUrl('https://m.media-amazon.com/images/I/61kl4cvwrlL._SL600_.jpg'),
        false
    );
});

test('validatePriceAlertInput & generateUnsubscribeToken validate target price, channel, and HMAC token', async () => {
    const { validatePriceAlertInput, generateUnsubscribeToken } = await import('../api_handlers/price-alerts.js');

    const validEmail = validatePriceAlertInput({
        asin: 'B0CYQ4M4N5',
        title: 'Sony Bravia 55 inches 4K Ultra HD Smart LED Google TV KD-55X74L',
        current_price: 52990,
        target_price: 48000,
        channel: 'email',
        contact: 'shopper@example.com'
    });
    assert.equal(validEmail.valid, true);
    assert.equal(validEmail.sanitized.asin, 'B0CYQ4M4N5');
    assert.equal(validEmail.sanitized.target_price, 48000);
    assert.equal(validEmail.sanitized.contact, 'shopper@example.com');

    const badAsin = validatePriceAlertInput({
        asin: 'INVALID',
        target_price: 500,
        channel: 'browser'
    });
    assert.equal(badAsin.valid, false);

    const badEmail = validatePriceAlertInput({
        asin: 'B0CYQ4M4N5',
        target_price: 48000,
        channel: 'email',
        contact: 'not-an-email'
    });
    assert.equal(badEmail.valid, false);

    const prevSecret = process.env.ALERT_TOKEN_SECRET;
    process.env.ALERT_TOKEN_SECRET = 'test-alert-secret';
    try {
        const token1 = generateUnsubscribeToken('pa_123');
        const token2 = generateUnsubscribeToken('pa_123');
        assert.equal(token1, token2);
        assert.equal(token1.length, 32);
    } finally {
        if (prevSecret !== undefined) process.env.ALERT_TOKEN_SECRET = prevSecret;
        else delete process.env.ALERT_TOKEN_SECRET;
    }
});

