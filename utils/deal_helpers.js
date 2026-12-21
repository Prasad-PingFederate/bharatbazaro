/**
 * Pure helper functions for BharatBazaro deal parsing, timestamp formatting,
 * placeholder title filtering, synthetic MRP/rating stripping, voice budget
 * intent parsing, and category-scoped Top 3 + main grid deduplication.
 *
 * ESM module that also attaches `globalThis.BBDealHelpers` for browser usage.
 */

export function parseTimestampToEpochSec(raw) {
    if (raw === null || raw === undefined || raw === '') return 0;

    if (typeof raw === 'number') {
        if (!Number.isFinite(raw) || raw <= 0) return 0;
        return raw > 1e11 ? Math.floor(raw / 1000) : Math.floor(raw);
    }

    if (raw instanceof Date) {
        const ms = raw.getTime();
        return Number.isFinite(ms) && ms > 0 ? Math.floor(ms / 1000) : 0;
    }

    const str = String(raw).trim();
    if (!str) return 0;

    if (/^\d+(\.\d+)?$/.test(str)) {
        const num = parseFloat(str);
        if (!Number.isFinite(num) || num <= 0) return 0;
        return num > 1e11 ? Math.floor(num / 1000) : Math.floor(num);
    }

    // Handle "YYYY-MM-DD HH:mm IST" or "YYYY-MM-DD HH:mm:ss IST"
    const istMatch = str.match(
        /^(\d{4}-\d{2}-\d{2})[T\s]+(\d{2}:\d{2}(?::\d{2})?)\s*IST$/i
    );
    if (istMatch) {
        const datePart = istMatch[1];
        const timePart = istMatch[2].length === 5 ? `${istMatch[2]}:00` : istMatch[2];
        const isoIst = `${datePart}T${timePart}+05:30`;
        const ms = Date.parse(isoIst);
        return Number.isFinite(ms) && ms > 0 ? Math.floor(ms / 1000) : 0;
    }

    // Handle SQLite UTC format "YYYY-MM-DD HH:mm:ss" or "YYYY-MM-DD HH:mm" without timezone
    const sqliteMatch = str.match(
        /^(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2}(?::\d{2})?)$/
    );
    if (sqliteMatch) {
        const datePart = sqliteMatch[1];
        const timePart = sqliteMatch[2].length === 5 ? `${sqliteMatch[2]}:00` : sqliteMatch[2];
        const ms = Date.parse(`${datePart}T${timePart}Z`);
        return Number.isFinite(ms) && ms > 0 ? Math.floor(ms / 1000) : 0;
    }

    const parsedMs = Date.parse(str);
    if (Number.isFinite(parsedMs) && parsedMs > 0) {
        return Math.floor(parsedMs / 1000);
    }

    return 0;
}

export function formatTimeAgo(raw, nowMs) {
    const epochSec = parseTimestampToEpochSec(raw);
    if (!epochSec || epochSec <= 0) return 'Recently checked';

    const currentSec = Math.floor(
        (typeof nowMs === 'number' && Number.isFinite(nowMs) ? nowMs : Date.now()) / 1000
    );
    const elapsed = currentSec - epochSec;
    if (!Number.isFinite(elapsed) || elapsed < 0) return 'Just now';
    if (elapsed < 60) return 'Just now';
    if (elapsed < 3600) return `${Math.floor(elapsed / 60)}m ago`;
    if (elapsed < 86400) return `${Math.floor(elapsed / 3600)}h ago`;
    const days = Math.floor(elapsed / 86400);
    if (days > 365) return 'Recently checked';
    return `${days}d ago`;
}

export function isPlaceholderDealTitle(title) {
    if (!title || typeof title !== 'string') return true;
    const clean = title.trim();
    if (clean.length < 8) return true;
    if (/^Amazon\s+Deal\s+B0[A-Z0-9]{8}$/i.test(clean)) return true;
    if (
        /^(?:Amazon\s+Deal|Trending\s+Amazon\s+Deal|Amazon\s+Special\s+Deal|Amazon\s+Verified\s+Deal|Deal\s+on\s+Amazon)[\s\-:]*\(?B0[A-Z0-9]{8}\)?$/i.test(
            clean
        )
    ) {
        return true;
    }
    if (/^B0[A-Z0-9]{8}$/i.test(clean)) return true;
    return false;
}

export function isUnverifiedLegacyAmazonImageUrl(url) {
    if (!url || typeof url !== 'string') return true;
    const clean = url.trim();
    if (!clean.startsWith('http')) return true;
    if (/\/images\/P\/B[0-9A-Z]{9}\./i.test(clean)) return true;
    return false;
}

export function sanitizeDealPricingAndRatings(deal) {
    if (!deal || typeof deal !== 'object') return deal;
    const copy = { ...deal };
    const price = Number(copy.price) || 0;
    let mrp = Number(copy.mrp) || 0;
    let discount = Number(copy.discount_pct ?? copy.discount) || 0;

    const synthetic15xMrp = price > 0 ? Math.round(price * 1.5) : 0;
    const isSyntheticMrp =
        copy.mrp_verified === false ||
        (!copy.mrp_verified &&
            price > 0 &&
            mrp > price &&
            Math.abs(mrp - synthetic15xMrp) <= 2 &&
            (discount === 33 || Math.round(((mrp - price) / mrp) * 100) === 33));

    if (isSyntheticMrp || mrp <= price) {
        copy.mrp = 0;
        copy.discount_pct = 0;
        copy.discount = 0;
        copy.mrp_verified = false;
    } else {
        copy.mrp = mrp;
        copy.discount_pct =
            discount > 0 ? discount : Math.round(((mrp - price) / mrp) * 100);
        copy.discount = copy.discount_pct;
    }

    const rating = Number(copy.rating) || 0;
    const reviews = Number(copy.review_count ?? copy.reviews) || 0;

    const isSyntheticRating =
        copy.rating_verified === false ||
        (!copy.rating_verified &&
            Math.abs(rating - 4.2) < 0.01 &&
            (reviews === 1500 || reviews === 0));

    if (isSyntheticRating || rating <= 0 || reviews <= 0) {
        copy.rating = 0;
        copy.review_count = 0;
        copy.reviews = 0;
        copy.rating_verified = false;
    } else {
        copy.rating = rating;
        copy.review_count = reviews;
        copy.reviews = reviews;
    }

    return copy;
}

export function parseVoiceBudgetIntent(transcript) {
    if (!transcript || typeof transcript !== 'string') {
        return { raw: '', query: '', maxPrice: null, minPrice: null, priceBucket: null };
    }

    const text = transcript.trim();
    let maxPrice = null;
    let minPrice = null;

    let normalized = text
        .replace(/(\d),(\d{3})\b/g, '$1$2')
        .replace(/(?:₹|rs\.?|inr|rupees?|रुपये|रुपए)\s*(\d+)/gi, '$1')
        .replace(/(\d+)\s*(?:₹|rs\.?|inr|rupees?|रुपये|रुपए)/gi, '$1');

    const rangeEn = normalized.match(/\bbetween\s+(\d{2,6})\s+(?:and|to|-)\s+(\d{2,6})\b/i);
    const rangeHi = normalized.match(/(?:^|\s)(\d{2,6})\s*(?:से|se|to|-)\s*(\d{2,6})\s*(?:के\s*बीच|ke\s*beech|तक|tak)?(?=\s|$|[.,!?])/i);

    if (rangeEn) {
        minPrice = Math.min(parseInt(rangeEn[1], 10), parseInt(rangeEn[2], 10));
        maxPrice = Math.max(parseInt(rangeEn[1], 10), parseInt(rangeEn[2], 10));
        normalized = normalized.replace(rangeEn[0], ' ');
    } else if (rangeHi) {
        minPrice = Math.min(parseInt(rangeHi[1], 10), parseInt(rangeHi[2], 10));
        maxPrice = Math.max(parseInt(rangeHi[1], 10), parseInt(rangeHi[2], 10));
        normalized = normalized.replace(rangeHi[0], ' ');
    } else {
        const underEn = normalized.match(
            /\b(?:under|below|less\s+than|within|up\s*to|upto|max|budget)\s+(\d{2,6})\b/i
        );
        const underHi = normalized.match(
            /(?:^|\s)(\d{2,6})\s*(?:ke\s*neeche|ke\s*andar|se\s*kam|se\s*neeche|के\s*नीचे|के\s*अंदर|से\s*कम|तक|tak)(?=\s|$|[.,!?])/i
        );
        const underHiPrefix = normalized.match(
            /(?:^|\s)(?:नीचे|अंडर|कम\s*में)\s*(\d{2,6})(?=\s|$|[.,!?])/i
        );

        if (underEn) {
            maxPrice = parseInt(underEn[1], 10);
            normalized = normalized.replace(underEn[0], ' ');
        } else if (underHi) {
            maxPrice = parseInt(underHi[1], 10);
            normalized = normalized.replace(underHi[0], ' ');
        } else if (underHiPrefix) {
            maxPrice = parseInt(underHiPrefix[1], 10);
            normalized = normalized.replace(underHiPrefix[0], ' ');
        }

        const overEn = normalized.match(/\b(?:above|over|more\s+than|min)\s+(\d{2,6})\b/i);
        const overHi = normalized.match(/(?:^|\s)(\d{2,6})\s*(?:se\s*zyada|se\s*upar|से\s*ज्यादा|से\s*ऊपर)(?=\s|$|[.,!?])/i);
        if (overEn) {
            minPrice = parseInt(overEn[1], 10);
            normalized = normalized.replace(overEn[0], ' ');
        } else if (overHi) {
            minPrice = parseInt(overHi[1], 10);
            normalized = normalized.replace(overHi[0], ' ');
        }
    }

    const query = normalized
        .replace(/(?:^|\s)(?:show\s+me|find|search\s+for|deals\s+on|best|dikhao|दिखाओ|चाहिए|chahiye)(?=\s|$|[.,!?])/gi, ' ')
        .replace(/[.,!?]+/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();

    let priceBucket = null;
    if (maxPrice !== null) {
        if (maxPrice <= 200) priceBucket = 'under-199';
        else if (maxPrice <= 500) priceBucket = 'under-499';
        else if (maxPrice <= 1000) priceBucket = 'under-999';
    }

    return {
        raw: text,
        query,
        maxPrice,
        minPrice,
        priceBucket
    };
}

export function selectCategoryScopedTop3AndGrid(deals, activeCategory, categoryMatcher) {
    if (!Array.isArray(deals) || deals.length === 0) {
        return { top3Picks: [], mainGridDeals: [], pickedAsins: [] };
    }

    const cat = (activeCategory || 'all').trim();
    const matchesCat =
        typeof categoryMatcher === 'function'
            ? (d) => (cat === 'all' ? true : categoryMatcher(d, cat))
            : (d) =>
                  cat === 'all'
                      ? true
                      : String(d.category || '').toLowerCase() === cat.toLowerCase();

    const eligible = deals.filter(
        (d) => d && d.asin && !isPlaceholderDealTitle(d.title) && matchesCat(d)
    );

    const top3Picks = [];
    const pickedAsins = new Set();

    const byValue = [...eligible]
        .filter((d) => Number(d.price) > 0)
        .sort((a, b) => {
            const scoreDiff =
                (Number(b.ai_value_score) || 0) - (Number(a.ai_value_score) || 0);
            if (scoreDiff !== 0) return scoreDiff;
            return (
                (Number(b.discount_pct ?? b.discount) || 0) -
                (Number(a.discount_pct ?? a.discount) || 0)
            );
        });

    if (byValue.length > 0) {
        const p1 = byValue[0];
        pickedAsins.add(p1.asin);
        top3Picks.push({
            ...p1,
            _spotlightBadge: '🏆 #1 TOP VALUE DEAL',
            _spotlightTone: 'gold'
        });
    }

    const budgetCandidates = eligible
        .filter((d) => !pickedAsins.has(d.asin) && Number(d.price) > 0 && Number(d.price) <= 499)
        .sort(
            (a, b) =>
                (Number(b.discount_pct ?? b.discount) || 0) -
                (Number(a.discount_pct ?? a.discount) || 0)
        );
    const p2 =
        budgetCandidates[0] ||
        byValue.find((d) => !pickedAsins.has(d.asin));

    if (p2) {
        pickedAsins.add(p2.asin);
        const p2Price = Number(p2.price) || 0;
        const badgeLabel =
            p2Price <= 199
                ? '🪙 #1 STEAL UNDER ₹199'
                : p2Price <= 499
                ? '🪙 #1 STEAL UNDER ₹499'
                : '🔥 #2 TRENDING VALUE PICK';
        top3Picks.push({
            ...p2,
            _spotlightBadge: badgeLabel,
            _spotlightTone: 'amber'
        });
    }

    const couponCandidates = eligible
        .filter(
            (d) =>
                !pickedAsins.has(d.asin) &&
                (Number(d.coupon_Estimate) > 0 ||
                    d.is_all_time_low ||
                    (Number(d.discount_pct ?? d.discount) || 0) >= 35)
        )
        .sort(
            (a, b) =>
                (Number(b.discount_pct ?? b.discount) || 0) -
                (Number(a.discount_pct ?? a.discount) || 0)
        );
    const p3 =
        couponCandidates[0] ||
        byValue.find((d) => !pickedAsins.has(d.asin));

    if (p3) {
        pickedAsins.add(p3.asin);
        top3Picks.push({
            ...p3,
            _spotlightBadge:
                Number(p3.coupon_Estimate) > 0
                    ? '🎟️ #1 HIDDEN COUPON PICK'
                    : '⚡ #3 LOWEST PRICE DROP',
            _spotlightTone: 'rose'
        });
    }

    const remaining = eligible.filter((d) => !pickedAsins.has(d.asin));
    const mainGridDeals = remaining.length > 0 ? remaining : eligible;

    return {
        top3Picks,
        mainGridDeals,
        pickedAsins: Array.from(pickedAsins)
    };
}

const BBDealHelpers = {
    parseTimestampToEpochSec,
    formatTimeAgo,
    isPlaceholderDealTitle,
    isUnverifiedLegacyAmazonImageUrl,
    sanitizeDealPricingAndRatings,
    parseVoiceBudgetIntent,
    selectCategoryScopedTop3AndGrid
};

if (typeof globalThis !== 'undefined') {
    globalThis.BBDealHelpers = BBDealHelpers;
}

export default BBDealHelpers;
