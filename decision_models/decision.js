/**
 * BharatBazaro Profit-First & 90-Day ₹10 Lakh Decision Engine
 * Combines Amazon India Associates category commission schedules (1.5% - 8% + category caps)
 * with conversion rate (CVR) elasticity, Keepa historical low verification, and WhatsApp/Telegram channel routing.
 *
 * Target Math: ₹10,00,000 in 90 Days = ₹11,111.11 / day in verified affiliate commission.
 */
(function (global) {
  'use strict';

  const DAILY_TARGET_INR = 11111;
  const NINETY_DAY_TARGET_INR = 1000000;

  // Official Amazon India Associates Category Commission Rates & Caps
  const CATEGORY_RULES = [
    { match: /\b(shoe|sneaker|footwear|sandal|slipper|boot|loafers|heels|crocs|puma|adidas|nike|reebok|campus|red tape|bata|impakto)\b/i, rate: 0.08, cap: 1000, label: 'Footwear (8%)' },
    { match: /\b(fashion|apparel|clothing|shirt|t-shirt|jeans|kurta|saree|dress|jacket|hoodie|sweatshirt|trouser|handbag|sling bag|wallet|backpack|luggage|caprese|lavie|casio|titan|timex|fastrack)\b/i, rate: 0.08, cap: 1000, label: 'Fashion & Bags (8%)' },
    { match: /\b(beauty|skincare|skin care|grooming|personal care|perfume|fragrance|serum|sunscreen|face wash|facewash|moisturizer|shampoo|conditioner|hair oil|body wash|soap|cleansing|cetaphil|minimalist|derma co|beardo|bombay shaving|plum|lakme|nivea|dove|l'oreal|tresemme|vaseline|maybelline|biotique|mamaearth)\b/i, rate: 0.08, cap: 1000, label: 'Beauty & Personal Care (8%)' },
    { match: /\b(chimney|geyser|water heater|air fryer|water purifier|ro purifier|washing machine|dishwasher|refrigerator|microwave|oven|induction|mixer|grinder|juicer|air purifier|vacuum cleaner|iron|kettle|cooker|cookware|kadhai|tawa|pan|faber|havells|crompton|philips|prestige|milton|pigeon|bajaj|bosch|eureka forbes|kent|lifelong|beurer|solimo)\b/i, rate: 0.06, cap: 1500, label: 'Home & Kitchen Appliances (6%)' },
    { match: /\b(home|kitchen|organizer|storage|shelf|rack|container|lunch box|bottle|flask|bedsheet|blanket|comforter|pillow|mattress|curtain|towel|decor|furniture|chair|table|lamp|led|fan|switch|homemate)\b/i, rate: 0.06, cap: 1500, label: 'Home & Kitchen (6%)' },
    { match: /\b(toy|baby|diaper|kids|stroller|feeding|board game|lego)\b/i, rate: 0.06, cap: 800, label: 'Toys & Baby (6%)' },
    { match: /\b(grocery|detergent|liquid detergent|dishwash|floor cleaner|toilet cleaner|surf excel|ariel|tide|vim|harpic|lizol|comfort|dry fruit|almond|cashew|walnut|pistachio|chocolate|coffee|tea|oats|oil|ghee|honey|snack|happilo|tata|nescafe|cadbury|davidoff)\b/i, rate: 0.05, cap: 400, label: 'Grocery & Daily Essentials (5%)' },
    { match: /\b(gym|fitness|shaker|dumbbell|yoga|treadmill|cycle|protein|creatine|whey|sports|badminton|cricket)\b/i, rate: 0.04, cap: 1000, label: 'Sports & Fitness (4%)' },
    { match: /\b(earbuds|headphones|airdopes|neckband|speaker|soundbar|tws|smartwatch|watch|mouse|keyboard|SSD|pendrive|power bank|charger|cable|router|webcam|camera|boat|sony|jbl|Sennheiser|boult|noise|zebronics|ant esports|portronics|ambrane)\b/i, rate: 0.015, cap: 1500, label: 'Electronics & Audio (1.5%)' }
  ];

  const ZERO_COMMISSION_EXCLUSIONS = /\b(gift card|gift voucher|e-gift|gold coin|silver coin|bullion|gold bar|recharge|bill payment)\b/i;
  const SMARTPHONE_EXCLUSIONS = /\b(smartphone|5g phone|mobile phone|iphone 1[1-9]|galaxy s2[0-9]|redmi note|oneplus 1[0-9]|iqoo|poco [fxmc][0-9])\b/i;
  const PHONE_ACCESSORY_ALLOW = /\b(case|cover|tempered|glass|screen protector|charger|adapter|cable|power bank|holder|stand|earphone|headphone|buds)\b/i;

  function estimateCommission(deal) {
    if (!deal || typeof deal !== 'object') {
      return { rate: 0.03, cap: 1000, payout_inr: 0, category_label: 'General (3%)' };
    }
    const price = Math.max(0, Number(deal.effective_price || deal.price || deal.list_price || 0));
    const title = String(deal.title || '');
    const cat = String(deal.category || '');
    const combined = `${title} ${cat} ${deal.brand || ''}`;

    if (price <= 0 || ZERO_COMMISSION_EXCLUSIONS.test(combined)) {
      return { rate: 0, cap: 0, payout_inr: 0, category_label: '0% Excluded' };
    }

    if (!PHONE_ACCESSORY_ALLOW.test(title) && (SMARTPHONE_EXCLUSIONS.test(title) || /^mobiles?$/i.test(cat.trim()))) {
      return { rate: 0.005, cap: 300, payout_inr: Math.round(Math.min(price * 0.005, 300)), category_label: 'Low-ROI Mobile' };
    }

    for (const rule of CATEGORY_RULES) {
      if (rule.match.test(combined)) {
        const rawPayout = price * rule.rate;
        const capped = Math.min(rawPayout, rule.cap);
        return {
          rate: rule.rate,
          cap: rule.cap,
          payout_inr: Math.max(1, Math.round(capped)),
          category_label: rule.label
        };
      }
    }

    // Fallback category check
    const cLow = cat.toLowerCase();
    let rate = 0.04;
    let cap = 1000;
    let label = 'General (4%)';
    if (cLow.includes('home') || cLow.includes('kitchen')) {
      rate = 0.06; cap = 1500; label = 'Home & Kitchen (6%)';
    } else if (cLow.includes('beauty') || cLow.includes('personal') || cLow.includes('fashion')) {
      rate = 0.08; cap = 1000; label = 'Fashion & Beauty (8%)';
    } else if (cLow.includes('grocery')) {
      rate = 0.05; cap = 400; label = 'Grocery (5%)';
    } else if (cLow.includes('electronic') || cLow.includes('audio')) {
      rate = 0.015; cap = 1500; label = 'Electronics (1.5%)';
    }

    return {
      rate,
      cap,
      payout_inr: Math.max(1, Math.round(Math.min(price * rate, cap))),
      category_label: label
    };
  }

  function estimateCvr(deal) {
    const price = Number(deal.effective_price || deal.price || deal.list_price || 0);
    const disc = Number(deal.effective_discount_pct || deal.discount_pct || 0);
    const isAtl = deal.price_context === 'all_time_low' || (deal.historical_min && price <= deal.historical_min * 1.03);
    const hasCoupon = Boolean(deal.coupon_discount || deal.coupon_text || deal.promo_code);

    // Base conversion rate by price tier on high-intent Indian deal channels
    let cvr = 0.045; // 4.5% baseline
    if (price > 0 && price <= 199) cvr = 0.14;       // 14% impulse CVR (Cookie Magnet)
    else if (price <= 499) cvr = 0.105;              // 10.5% impulse CVR
    else if (price <= 999) cvr = 0.075;              // 7.5% sweet-spot CVR
    else if (price <= 2999) cvr = 0.052;             // 5.2% mid-ticket CVR
    else if (price <= 10000) cvr = 0.036;            // 3.6% appliance/geyser/chimney CVR
    else cvr = 0.024;                                // 2.4% heavy appliance CVR

    if (disc >= 60) cvr *= 1.35;
    else if (disc >= 45) cvr *= 1.2;
    else if (disc < 15) cvr *= 0.75;

    if (isAtl) cvr *= 1.25;
    if (hasCoupon) cvr *= 1.15;

    return Math.min(0.25, Math.max(0.008, Number(cvr.toFixed(4))));
  }

  function classifyStrategyRole(deal, commInfo) {
    const price = Number(deal.effective_price || deal.price || deal.list_price || 0);
    const disc = Number(deal.effective_discount_pct || deal.discount_pct || 0);
    const payout = commInfo.payout_inr;

    if (payout >= 150) {
      return {
        role: 'high_payout_anchor',
        badge: '💰 High-Payout Anchor',
        description: `Earns ~₹${payout}/sale (${Math.round(commInfo.rate * 100)}%). Only ${Math.ceil(DAILY_TARGET_INR / payout)} orders needed for ₹11,111/day target.`
      };
    }
    if (price > 0 && price <= 499 && disc >= 30) {
      return {
        role: 'cookie_magnet',
        badge: '🧲 24h Cookie Magnet',
        description: `High-CVR impulse buy under ₹499. Plants 24h Amazon cart cookie + earns ~₹${payout} direct.`
      };
    }
    return {
      role: 'volume_mover',
      badge: '⚡ Volume Mover',
      description: `Balanced ₹${price} deal earning ~₹${payout}/sale (${Math.round(commInfo.rate * 100)}%).`
    };
  }

  function heuristic(deal) {
    if (!deal || typeof deal !== 'object') {
      return {
        verdict: 'hold',
        score: 0,
        confidence: 0,
        promote: false,
        best_channel: 'hold',
        est_payout_inr: 0,
        commission_rate: 0,
        epc_inr: 0,
        strategy_role: 'hold'
      };
    }

    const price = Number(deal.effective_price || deal.price || deal.list_price || 0);
    const discount = Number(deal.effective_discount_pct || deal.discount_pct || 0);
    const aiScore = Number(deal.ai_value_score || deal.epc_score || deal.score || 70);
    const hasRealImage = Boolean(deal.image_url && !String(deal.image_url).includes('/images/P/'));
    const isAtl = deal.price_context === 'all_time_low' || (deal.historical_min && price <= deal.historical_min * 1.03);
    const hasCoupon = Boolean(deal.coupon_discount || deal.coupon_text || deal.promo_code);

    const comm = estimateCommission(deal);
    const cvr = estimateCvr(deal);
    const HaloCookieBonusInr = (price > 0 && price <= 499 && discount >= 35) ? 14 : 6; // 24h cart halo value per buyer
    const epcInr = Number(((comm.payout_inr + HaloCookieBonusInr) * cvr).toFixed(2));
    const roleInfo = classifyStrategyRole(deal, comm);

    if (!hasRealImage || price <= 0 || comm.payout_inr <= 0 || deal.expired || deal.price_spiked) {
      return {
        verdict: 'hold',
        score: 20,
        confidence: 0.25,
        promote: false,
        best_channel: 'hold',
        est_payout_inr: comm.payout_inr,
        commission_rate: comm.rate,
        category_label: comm.category_label,
        cvr_estimate: cvr,
        epc_inr: epcInr,
        strategy_role: roleInfo.role,
        strategy_badge: roleInfo.badge,
        strategy_note: roleInfo.description,
        orders_for_daily_goal: comm.payout_inr > 0 ? Math.ceil(DAILY_TARGET_INR / comm.payout_inr) : 9999
      };
    }

    // Profit-weighted composite score (0 - 100)
    let composite = 0;
    // 1. Expected EPC & Direct Payout (up to 40 pts)
    composite += Math.min(25, epcInr * 2.8);
    composite += Math.min(15, comm.payout_inr / 25);

    // 2. Discount Depth & All-Time Low (up to 35 pts)
    composite += Math.min(22, (discount / 60) * 22);
    if (isAtl) composite += 13;
    else if (deal.is_loot) composite += 8;

    // 3. Conversion Boosters: Coupons, Tier-1 Brand, Cookie Magnet (up to 25 pts)
    if (hasCoupon) composite += 8;
    if (deal.brand_tier === 'tier1') composite += 9;
    if (roleInfo.role === 'cookie_magnet' || roleInfo.role === 'high_payout_anchor') composite += 8;

    const finalScore = Math.max(15, Math.min(99, Math.round(composite)));
    const confidence = Number(Math.min(0.98, Math.max(0.35, finalScore / 100)).toFixed(2));

    let verdict = 'hold';
    if (finalScore >= 76 || (comm.payout_inr >= 250 && (isAtl || discount >= 25)) || (deal.is_loot && discount >= 45)) {
      verdict = 'frontpage';
    } else if (finalScore >= 58 || discount >= 25 || aiScore >= 75) {
      verdict = 'test';
    }

    const promote = verdict === 'frontpage' || verdict === 'test';
    let bestChannel = 'telegram';
    if (!promote) {
      bestChannel = 'hold';
    } else if (
      roleInfo.role === 'high_payout_anchor' ||
      roleInfo.role === 'cookie_magnet' ||
      isAtl ||
      hasCoupon ||
      discount >= 40
    ) {
      bestChannel = 'whatsapp';
    }

    return {
      verdict,
      score: finalScore,
      confidence,
      promote,
      best_channel: bestChannel,
      est_payout_inr: comm.payout_inr,
      commission_rate: comm.rate,
      category_label: comm.category_label,
      cvr_estimate: cvr,
      epc_inr: epcInr,
      strategy_role: roleInfo.role,
      strategy_badge: roleInfo.badge,
      strategy_note: roleInfo.description,
      orders_for_daily_goal: Math.ceil(DAILY_TARGET_INR / Math.max(comm.payout_inr, 1)),
      reasons: {
        score: confidence,
        epc_inr: epcInr,
        payout_inr: comm.payout_inr,
        discount_pct: discount
      }
    };
  }

  function summarizeCatalogFor10Lakh(deals) {
    const valid = (deals || []).filter(d => d && !d.expired && !d.price_spiked && (d.effective_price || d.list_price || 0) > 0);
    let anchors = 0;
    let magnets = 0;
    let totalAnchorPayout = 0;
    let totalEpc = 0;

    const scored = valid.map(d => {
      const dec = heuristic(d);
      if (dec.strategy_role === 'high_payout_anchor') {
        anchors++;
        totalAnchorPayout += dec.est_payout_inr;
      } else if (dec.strategy_role === 'cookie_magnet') {
        magnets++;
      }
      totalEpc += dec.epc_inr;
      return { deal: d, decision: dec };
    });

    const avgAnchorPayout = anchors > 0 ? Math.round(totalAnchorPayout / anchors) : 350;
    const avgEpc = valid.length > 0 ? Number((totalEpc / valid.length).toFixed(2)) : 8.5;
    const clicksNeededPerDay = Math.ceil(DAILY_TARGET_INR / Math.max(avgEpc, 4));
    const anchorOrdersNeededPerDay = Math.ceil((DAILY_TARGET_INR * 0.75) / Math.max(avgAnchorPayout, 150));

    return {
      ninety_day_target_inr: NINETY_DAY_TARGET_INR,
      daily_target_inr: DAILY_TARGET_INR,
      total_live_deals: valid.length,
      high_payout_anchors_count: anchors,
      cookie_magnets_count: magnets,
      avg_anchor_payout_inr: avgAnchorPayout,
      avg_catalog_epc_inr: avgEpc,
      est_daily_clicks_needed: clicksNeededPerDay,
      est_daily_anchor_orders_needed: anchorOrdersNeededPerDay,
      scored
    };
  }

  global.BBDecision = {
    DAILY_TARGET_INR,
    NINETY_DAY_TARGET_INR,
    heuristic,
    estimateCommission,
    estimateCvr,
    summarizeCatalogFor10Lakh
  };
})(typeof window !== 'undefined' ? window : globalThis);
