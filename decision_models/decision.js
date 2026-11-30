// BharatBazaro Sales-First Deal Decision Heuristic Engine
(function (global) {
  function heuristic(deal) {
    if (!deal || typeof deal !== 'object') {
      return { verdict: 'hold', score: 0 };
    }
    const price = Number(deal.effective_price || deal.price || deal.list_price || 0);
    const discount = Number(deal.discount_pct || 0);
    const score = Number(deal.ai_value_score || deal.score || 70);
    const hasRealImage = Boolean(deal.image_url && !deal.image_url.includes('/images/P/'));

    if (!hasRealImage || price <= 0) {
      return { verdict: 'hold', score: 20 };
    }
    if (deal.is_loot || (discount >= 40 && score >= 82)) {
      return { verdict: 'frontpage', score: 95 };
    }
    if (discount >= 20 || score >= 75) {
      return { verdict: 'test', score: 80 };
    }
    return { verdict: 'hold', score: 60 };
  }

  global.BBDecision = { heuristic };
})(typeof window !== 'undefined' ? window : globalThis);
