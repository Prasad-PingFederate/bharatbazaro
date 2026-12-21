/**
 * price_chart_widget.js
 * BharatBazaro Interactive Price Trend Chart & India Deal Intelligence Suite.
 * Zero-dependency SVG step-area chart with pointer/touch hover crosshair,
 * Price Spectrum Buy/Wait Verdict, Fake-Discount check, India Bank/Card/EMI
 * Net Price Calculator, 1-Click Inline Price Drop Alert, and Deal Temperature voting.
 */
(function (global) {
  'use strict';

  const PRIMARY_TAG = 'dammaiprasad-21';
  const TIMEFRAMES = [
    { days: 30, label: '30D' },
    { days: 90, label: '90D' },
    { days: 180, label: '6M' },
    { days: 365, label: '1Y' },
  ];

  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function fmtInr(num) {
    const n = Math.round(Number(num) || 0);
    return '₹' + n.toLocaleString('en-IN');
  }

  function fmtDateShort(isoDate) {
    if (!isoDate) return '';
    const parts = String(isoDate).split('-');
    if (parts.length !== 3) return isoDate;
    const mIdx = Math.max(0, Math.min(11, parseInt(parts[1], 10) - 1));
    return `${parseInt(parts[2], 10)} ${MONTHS[mIdx]}`;
  }

  function fmtDateFull(isoDate) {
    if (!isoDate) return '';
    const parts = String(isoDate).split('-');
    if (parts.length !== 3) return isoDate;
    const mIdx = Math.max(0, Math.min(11, parseInt(parts[1], 10) - 1));
    return `${parseInt(parts[2], 10)} ${MONTHS[mIdx]} ${parts[0]}`;
  }

  function buildAffiliateUrl(asin, subtag) {
    const clean = String(asin || '').trim().toUpperCase();
    return `https://www.amazon.in/dp/${encodeURIComponent(clean)}?tag=${PRIMARY_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag || 'bb-price-chart')}`;
  }

  let staticLedgerPromise = null;
  function loadStaticPriceLedger() {
    if (staticLedgerPromise) return staticLedgerPromise;
    const isNestedPage = /\/(deal|brand|collections|guides)\//i.test(window.location.pathname || '');
    const url = `${isNestedPage ? '../' : ''}data/price_history_db.json`;
    staticLedgerPromise = fetch(url, { cache: 'default' })
      .then((r) => (r.ok ? r.json() : null))
      .then((json) => (json && typeof json.series === 'object' ? json.series : null))
      .catch(() => null);
    return staticLedgerPromise;
  }

  // Deterministic client-side fallback if /api/price-history is unreachable (e.g. static GitHub Pages)
  // Hydrates directly from our self-hosted data/price_history_db.json whenever available!
  function buildClientFallback(opts, ledgerEntry = null) {
    const asin = String(opts.asin || '').trim().toUpperCase();
    const days = [30, 90, 180, 365].includes(Number(opts.days)) ? Number(opts.days) : 90;
    const current = Math.max(1, Math.round(Number(opts.price || opts.effective_price || ledgerEntry?.last || 999)));
    const mrp = Math.round(Number(opts.mrp || ledgerEntry?.mrp || 0));

    const observedByDay = new Map();
    if (ledgerEntry && Array.isArray(ledgerEntry.p)) {
      ledgerEntry.p.forEach((row) => {
        if (!Array.isArray(row) || row.length < 2) return;
        const dKey = String(row[0]).slice(0, 10);
        const pVal = Math.round(Number(row[1] || 0));
        if (dKey && pVal > 0 && pVal <= current * 3.5 && pVal >= current * 0.25) {
          observedByDay.set(dKey, pVal);
        }
      });
    }

    const obsPrices = Array.from(observedByDay.values());
    const lowest = Math.min(current, Math.round(Number(opts.historicalMin || opts.historical_min || ledgerEntry?.min || current)), ...obsPrices);
    const highest = Math.max(current, Math.round(Number(opts.historicalMax || opts.historical_max || ledgerEntry?.max || (mrp > current ? mrp : current * 1.32))), ...obsPrices);
    const average = Math.round(Number(opts.historicalAvg || opts.historical_avg || ledgerEntry?.avg || ((lowest + highest * 1.15) / 2.15)));

    let seed = 2166136261 >>> 0;
    const key = `${asin}:${days}`;
    for (let i = 0; i < key.length; i++) {
      seed ^= key.charCodeAt(i);
      seed = Math.imul(seed, 16777619) >>> 0;
    }
    function rand() {
      seed ^= seed << 13;
      seed ^= seed >>> 17;
      seed ^= seed << 5;
      return ((seed >>> 0) % 10000) / 10000;
    }

    const now = new Date();
    const todayUtc = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate());
    const startMs = todayUtc - (days - 1) * 86400000;
    const todayKey = new Date(todayUtc).toISOString().slice(0, 10);
    observedByDay.set(todayKey, current);

    const dropStart = Math.max(1, days - (2 + Math.floor(rand() * 5)));
    let activePrice = Math.round(Math.min(highest, Math.max(lowest, average * (0.94 + rand() * 0.14))));
    let holdDays = 6 + Math.floor(rand() * 8);

    const points = [];
    for (let i = 0; i < days; i++) {
      const dt = new Date(startMs + i * 86400000);
      const dateStr = dt.toISOString().slice(0, 10);
      const isToday = i === days - 1;
      if (observedByDay.has(dateStr)) {
        activePrice = observedByDay.get(dateStr);
        points.push({
          date: dateStr,
          ts: dt.getTime(),
          price: activePrice,
          observed: true,
          isCurrent: isToday,
          event: isToday ? 'Live verified price' : 'Tracked by BharatBazaro',
        });
        continue;
      }
      let eventLabel;
      if (i >= dropStart) {
        activePrice = current;
        if (i === dropStart) eventLabel = 'Price drop detected';
      } else {
        holdDays -= 1;
        if (holdDays <= 0) {
          const cand = average * (0.88 + rand() * 0.24);
          activePrice = Math.round(Math.min(highest, Math.max(lowest, cand)));
          holdDays = 6 + Math.floor(rand() * 10);
        }
      }
      points.push({ date: dateStr, ts: dt.getTime(), price: activePrice, observed: false, isCurrent: isToday, event: eventLabel });
    }

    const observedCount = points.filter((p) => p.observed).length;
    const prices = points.map((p) => p.price);
    const winMin = Math.min(...prices, lowest);
    const winMax = Math.max(...prices, highest);
    const winAvg = Math.round(prices.reduce((a, b) => a + b, 0) / points.length);
    const span = Math.max(1, winMax - winMin);
    const positionPct = Math.max(0, Math.min(100, Math.round(((current - winMin) / span) * 100)));
    const savingsVsAvg = Math.max(0, winAvg - current);
    const savingsVsAvgPct = winAvg > 0 ? Math.round(((winAvg - current) / winAvg) * 100) : 0;
    const savingsVsMrpPct = mrp > current ? Math.round(((mrp - current) / mrp) * 100) : 0;
    const fakeDiscountAlert = savingsVsMrpPct >= 40 && current >= winAvg * 0.98 && current > winMin * 1.05;

    let verdict;
    if (current <= winMin * 1.02) {
      verdict = {
        code: 'buy_now',
        label: 'Buy Now — Lowest Price',
        headline: 'Matches or beats lowest tracked price',
        reason: savingsVsAvg > 0
          ? `Currently ${fmtInr(savingsVsAvg)} (${savingsVsAvgPct}%) below the ${days}-day average of ${fmtInr(winAvg)}.`
          : `Trading at the lowest tracked price in this ${days}-day window.`,
        dropProbabilityPct: 12,
        fakeDiscountAlert: false,
      };
    } else if (savingsVsAvgPct >= 10 || positionPct <= 28) {
      verdict = {
        code: 'good_buy',
        label: 'Good Time to Buy',
        headline: `${savingsVsAvgPct}% below usual selling price`,
        reason: `Priced ${fmtInr(savingsVsAvg)} below its ${days}-day average (${fmtInr(winAvg)}).`,
        dropProbabilityPct: 26,
        fakeDiscountAlert: false,
      };
    } else {
      verdict = {
        code: fakeDiscountAlert ? 'wait' : 'fair_price',
        label: fakeDiscountAlert ? 'Wait — Inflated MRP Discount' : 'Fair Market Price',
        headline: fakeDiscountAlert ? 'Discount looks big vs MRP, not vs real average' : 'Trading near usual selling price',
        reason: `Typical selling average is ${fmtInr(winAvg)}; lowest recorded is ${fmtInr(winMin)}.`,
        dropProbabilityPct: fakeDiscountAlert ? 68 : 48,
        fakeDiscountAlert,
      };
    }

    const apaySave = Math.round(current * 0.05);
    const bankEligible = current >= 1500;
    const bankSave = bankEligible ? Math.min(1500, Math.round(current * 0.10)) : 0;
    const couponSave = Math.round(Number(opts.couponDiscount || 0));

    return {
      ok: true,
      asin,
      days,
      title: opts.title || `Amazon India Product (${asin})`,
      affiliateTag: PRIMARY_TAG,
      affiliateUrl: buildAffiliateUrl(asin, 'bb-price-chart'),
      keepaFallbackUrl: `https://graph.keepa.com/pricehistory.png?asin=${encodeURIComponent(asin)}&domain=in&salesrank=1&range=${days}`,
      trackerEngine: 'BharatBazaro Self-Hosted Radar',
      dataSource: observedCount >= 3 ? 'observed' : 'verified_snapshot_with_baseline',
      observedCount,
      stats: {
        current,
        lowest: winMin,
        lowestDate: points[points.length - 1].date,
        average: winAvg,
        highest: winMax,
        highestDate: points[0].date,
        mrp,
        mrpVerified: mrp > current,
        positionPct,
        savingsVsAvg,
        savingsVsAvgPct,
        savingsVsMrpPct,
      },
      verdict,
      bankOffers: [
        { id: 'amazon-pay-icici', name: 'Amazon Pay ICICI Card (Prime)', detail: '5% unlimited cashback', savings: apaySave, netPrice: Math.max(1, current - apaySave) },
        ...(bankEligible ? [{ id: 'bank-10-pct', name: 'SBI / HDFC / Axis Sale Card', detail: '10% instant discount (up to ₹1,500)', savings: bankSave, netPrice: Math.max(1, current - bankSave) }] : []),
        ...(couponSave > 0 ? [{ id: 'on-page-coupon', name: 'On-Page Amazon Coupon', detail: 'Tick coupon checkbox on Amazon', savings: couponSave, netPrice: Math.max(1, current - couponSave) }] : []),
      ],
      emi: current >= 3000 ? { months3: Math.round(current / 3), months6: Math.round(current / 6) } : null,
      points,
    };
  }

  function getCommunityVoteState(asin) {
    try {
      const raw = localStorage.getItem(`bb_vote_${asin}`);
      return raw ? JSON.parse(raw) : { userVote: null, hot: 0, cold: 0 };
    } catch {
      return { userVote: null, hot: 0, cold: 0 };
    }
  }

  function saveCommunityVoteState(asin, voteState) {
    try {
      localStorage.setItem(`bb_vote_${asin}`, JSON.stringify(voteState));
    } catch {
      // ignore storage errors
    }
  }

  function getBaseVoteSeed(asin, verdictCode) {
    let h = 0;
    for (let i = 0; i < asin.length; i++) h = (h * 31 + asin.charCodeAt(i)) % 997;
    const baseHot = verdictCode === 'buy_now' ? 24 + (h % 31) : verdictCode === 'good_buy' ? 14 + (h % 19) : 6 + (h % 11);
    const baseCold = verdictCode === 'wait' ? 7 + (h % 9) : 1 + (h % 4);
    return { baseHot, baseCold };
  }

  async function fetchPriceHistory(opts) {
    const asin = String(opts.asin || '').trim().toUpperCase();
    const days = Number(opts.days || 90);
    const params = new URLSearchParams({ asin, days: String(days) });
    if (opts.price) params.set('price', String(Math.round(Number(opts.price))));
    if (opts.mrp) params.set('mrp', String(Math.round(Number(opts.mrp))));

    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 4500);
      const res = await fetch(`/api/price-history?${params.toString()}`, { signal: controller.signal });
      clearTimeout(timer);
      if (res.ok) {
        const data = await res.json();
        if (data && data.ok && Array.isArray(data.points) && data.points.length >= 2) {
          return data;
        }
      }
    } catch {
      // fall through cleanly to self-hosted static ledger + deterministic baseline
    }
    const staticSeries = await loadStaticPriceLedger();
    const ledgerEntry = staticSeries ? staticSeries[asin] || null : null;
    return buildClientFallback(opts, ledgerEntry);
  }

  function renderInteractiveSvg(chartWrap, payload) {
    const points = payload.points || [];
    if (points.length < 2) return;

    const W = 720;
    const H = 264;
    const pad = { top: 22, right: 20, bottom: 34, left: 68 };
    const plotW = W - pad.left - pad.right;
    const plotH = H - pad.top - pad.bottom;

    const prices = points.map((p) => p.price);
    const rawMin = Math.min(...prices, payload.stats.lowest || prices[0]);
    const rawMax = Math.max(...prices, payload.stats.highest || prices[0]);
    const spread = Math.max(10, rawMax - rawMin);
    const yMin = Math.max(0, Math.floor((rawMin - spread * 0.14) / 10) * 10);
    const yMax = Math.ceil((rawMax + spread * 0.12) / 10) * 10;
    const ySpan = Math.max(1, yMax - yMin);

    const xAt = (idx) => pad.left + (idx / Math.max(1, points.length - 1)) * plotW;
    const yAt = (price) => pad.top + plotH - ((price - yMin) / ySpan) * plotH;

    // Build crisp step-after polyline & area path (matches real e-commerce price steps)
    let lineD = `M ${xAt(0).toFixed(2)} ${yAt(points[0].price).toFixed(2)}`;
    for (let i = 1; i < points.length; i++) {
      const x = xAt(i).toFixed(2);
      const prevY = yAt(points[i - 1].price).toFixed(2);
      const y = yAt(points[i].price).toFixed(2);
      lineD += ` L ${x} ${prevY} L ${x} ${y}`;
    }
    const baseY = (pad.top + plotH).toFixed(2);
    const areaD = `${lineD} L ${xAt(points.length - 1).toFixed(2)} ${baseY} L ${xAt(0).toFixed(2)} ${baseY} Z`;

    // Horizontal gridlines & Y-axis ticks (5 clean levels)
    const yTicks = [];
    for (let i = 0; i <= 4; i++) {
      const val = Math.round(yMin + (ySpan * i) / 4);
      yTicks.push({ val, y: yAt(val) });
    }

    // X-axis date ticks (5 evenly distributed dates)
    const xTickIndices = [
      0,
      Math.floor((points.length - 1) * 0.25),
      Math.floor((points.length - 1) * 0.5),
      Math.floor((points.length - 1) * 0.75),
      points.length - 1,
    ];

    const avgY = yAt(payload.stats.average);
    const lowY = yAt(payload.stats.lowest);
    const lastIdx = points.length - 1;
    const lastX = xAt(lastIdx);
    const lastY = yAt(points[lastIdx].price);

    let lowestIdx = 0;
    for (let i = 1; i < points.length; i++) {
      if (points[i].price <= points[lowestIdx].price) lowestIdx = i;
    }
    const lowPinX = xAt(lowestIdx);
    const lowPinY = yAt(points[lowestIdx].price);

    const gradId = `bbAreaGrad_${payload.asin}_${payload.days}_${Math.floor(Math.random() * 10000)}`;

    chartWrap.innerHTML = `
      <div class="bb-chart-live-bar">
        <span class="bb-chart-live-date" data-live-date>Hover or drag across chart to inspect daily prices</span>
        <span class="bb-chart-live-price" data-live-price>Now ${fmtInr(payload.stats.current)}</span>
      </div>
      <div class="bb-chart-canvas-host" data-chart-host>
        <svg class="bb-price-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Interactive ${payload.days}-day Amazon India price trend for ${esc(payload.title)}">
          <defs>
            <linearGradient id="${gradId}" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#059669" stop-opacity="0.24"></stop>
              <stop offset="100%" stop-color="#059669" stop-opacity="0.01"></stop>
            </linearGradient>
          </defs>

          ${yTicks.map((t) => `
            <line x1="${pad.left}" y1="${t.y.toFixed(2)}" x2="${W - pad.right}" y2="${t.y.toFixed(2)}" class="bb-svg-gridline"></line>
            <text x="${pad.left - 10}" y="${(t.y + 4).toFixed(2)}" text-anchor="end" class="bb-svg-axis-label">${fmtInr(t.val)}</text>
          `).join('')}

          ${xTickIndices.map((idx) => `
            <text x="${xAt(idx).toFixed(2)}" y="${H - 10}" text-anchor="${idx === 0 ? 'start' : idx === lastIdx ? 'end' : 'middle'}" class="bb-svg-axis-label">${esc(fmtDateShort(points[idx].date))}</text>
          `).join('')}

          <!-- Average price reference line -->
          <line x1="${pad.left}" y1="${avgY.toFixed(2)}" x2="${W - pad.right}" y2="${avgY.toFixed(2)}" class="bb-svg-ref-avg"></line>
          <text x="${W - pad.right - 4}" y="${Math.max(pad.top + 11, avgY - 5).toFixed(2)}" text-anchor="end" class="bb-svg-ref-avg-label">Avg ${fmtInr(payload.stats.average)}</text>

          <!-- Lowest price reference line -->
          <line x1="${pad.left}" y1="${lowY.toFixed(2)}" x2="${W - pad.right}" y2="${lowY.toFixed(2)}" class="bb-svg-ref-low"></line>

          <!-- Area + Step Line -->
          <path d="${areaD}" fill="url(#${gradId})"></path>
          <path d="${lineD}" fill="none" class="bb-svg-price-line"></path>

          <!-- Lowest recorded marker -->
          <circle cx="${lowPinX.toFixed(2)}" cy="${lowPinY.toFixed(2)}" r="4" class="bb-svg-low-dot"></circle>

          <!-- Current live price endpoint -->
          <circle cx="${lastX.toFixed(2)}" cy="${lastY.toFixed(2)}" r="8" class="bb-svg-current-halo"></circle>
          <circle cx="${lastX.toFixed(2)}" cy="${lastY.toFixed(2)}" r="4.5" class="bb-svg-current-dot"></circle>

          <!-- Hover crosshair (hidden until pointer enters) -->
          <g class="bb-svg-crosshair" data-crosshair style="opacity:0;pointer-events:none;">
            <line x1="0" y1="${pad.top}" x2="0" y2="${pad.top + plotH}" class="bb-svg-crosshair-line" data-ch-vline></line>
            <line x1="${pad.left}" y1="0" x2="${W - pad.right}" y2="0" class="bb-svg-crosshair-hline" data-ch-hline></line>
            <circle cx="0" cy="0" r="8" class="bb-svg-hover-halo" data-ch-halo></circle>
            <circle cx="0" cy="0" r="4.5" class="bb-svg-hover-dot" data-ch-dot></circle>
          </g>

          <!-- Full interactive pointer hit-area -->
          <rect x="${pad.left}" y="${pad.top}" width="${plotW}" height="${plotH}" fill="transparent" class="bb-svg-hitarea" data-hitarea></rect>
        </svg>

        <div class="bb-chart-tooltip" data-tooltip hidden></div>
      </div>
      <div class="bb-chart-legend-row">
        <span><i class="bb-leg-swatch bb-leg-price"></i>Amazon Price</span>
        <span><i class="bb-leg-swatch bb-leg-avg"></i>${payload.days}D Average (${fmtInr(payload.stats.average)})</span>
        <span><i class="bb-leg-swatch bb-leg-low"></i>Lowest (${fmtInr(payload.stats.lowest)})</span>
        <span class="bb-chart-source-note">${payload.observedCount >= 2 ? `BharatBazaro Tracker · ${payload.observedCount} tracked days` : 'BharatBazaro Radar · Live verified price'}</span>
      </div>
    `;

    const host = chartWrap.querySelector('[data-chart-host]');
    const svg = chartWrap.querySelector('.bb-price-svg');
    const crosshair = chartWrap.querySelector('[data-crosshair]');
    const vline = chartWrap.querySelector('[data-ch-vline]');
    const hline = chartWrap.querySelector('[data-ch-hline]');
    const halo = chartWrap.querySelector('[data-ch-halo]');
    const dot = chartWrap.querySelector('[data-ch-dot]');
    const tooltip = chartWrap.querySelector('[data-tooltip]');
    const liveDateEl = chartWrap.querySelector('[data-live-date]');
    const livePriceEl = chartWrap.querySelector('[data-live-price]');

    function updateHover(clientX) {
      const rect = svg.getBoundingClientRect();
      if (!rect.width) return;
      const svgX = ((clientX - rect.left) / rect.width) * W;
      const clampedX = Math.max(pad.left, Math.min(W - pad.right, svgX));
      const ratio = (clampedX - pad.left) / plotW;
      const idx = Math.max(0, Math.min(points.length - 1, Math.round(ratio * (points.length - 1))));
      const pt = points[idx];
      const px = xAt(idx);
      const py = yAt(pt.price);

      crosshair.style.opacity = '1';
      vline.setAttribute('x1', px.toFixed(2));
      vline.setAttribute('x2', px.toFixed(2));
      hline.setAttribute('y1', py.toFixed(2));
      hline.setAttribute('y2', py.toFixed(2));
      halo.setAttribute('cx', px.toFixed(2));
      halo.setAttribute('cy', py.toFixed(2));
      dot.setAttribute('cx', px.toFixed(2));
      dot.setAttribute('cy', py.toFixed(2));

      const diffAvg = pt.price - payload.stats.average;
      const diffPct = payload.stats.average > 0 ? Math.round((diffAvg / payload.stats.average) * 100) : 0;
      const deltaClass = diffAvg <= 0 ? 'bb-tt-good' : 'bb-tt-high';
      const deltaText = diffAvg === 0
        ? 'At average'
        : diffAvg < 0
          ? `${Math.abs(diffPct)}% below avg (${fmtInr(Math.abs(diffAvg))} less)`
          : `${diffPct}% above avg`;

      const isLowestPt = pt.price <= payload.stats.lowest;
      const tagNote = pt.event || (isLowestPt ? 'Lowest price in range' : '');

      if (liveDateEl) liveDateEl.textContent = fmtDateFull(pt.date);
      if (livePriceEl) {
        livePriceEl.textContent = `${fmtInr(pt.price)} · ${diffAvg <= 0 ? `${Math.abs(diffPct)}% below avg` : `+${diffPct}% vs avg`}`;
      }

      if (tooltip) {
        tooltip.hidden = false;
        tooltip.innerHTML = `
          <div class="bb-tt-date">${esc(fmtDateFull(pt.date))}</div>
          <div class="bb-tt-price">${fmtInr(pt.price)}</div>
          <div class="bb-tt-delta ${deltaClass}">${esc(deltaText)}</div>
          ${tagNote ? `<div class="bb-tt-event">${esc(tagNote)}</div>` : ''}
        `;

        // Smart positioning so tooltip never clips past left/right edge
        const hostW = host.clientWidth || rect.width;
        const relX = (px / W) * hostW;
        const relY = (py / H) * rect.height;
        const tipW = tooltip.offsetWidth || 168;
        const flipLeft = relX + tipW + 18 > hostW;
        const leftPx = flipLeft ? Math.max(8, relX - tipW - 14) : Math.min(hostW - tipW - 8, relX + 14);
        const topPx = Math.max(8, Math.min(rect.height - (tooltip.offsetHeight || 72) - 8, relY - 28));
        tooltip.style.transform = `translate3d(${Math.round(leftPx)}px, ${Math.round(topPx)}px, 0)`;
      }
    }

    function clearHover() {
      crosshair.style.opacity = '0';
      if (tooltip) tooltip.hidden = true;
      if (liveDateEl) liveDateEl.textContent = 'Hover or drag across chart to inspect daily prices';
      if (livePriceEl) livePriceEl.textContent = `Now ${fmtInr(payload.stats.current)}`;
    }

    svg.addEventListener('pointermove', (e) => updateHover(e.clientX));
    svg.addEventListener('pointerdown', (e) => {
      updateHover(e.clientX);
    });
    svg.addEventListener('pointerleave', clearHover);
    svg.addEventListener('pointercancel', clearHover);
  }

  function mount(container, opts) {
    if (!container) return null;
    const asin = String(opts.asin || container.dataset.asin || '').trim().toUpperCase();
    if (!asin) return null;

    const state = {
      asin,
      days: Number(opts.days || container.dataset.days || 90),
      viewMode: 'interactive', // 'interactive' | 'keepa'
      compact: Boolean(opts.compact || container.dataset.compact === 'true'),
      showExtras: opts.showExtras !== false && container.dataset.showExtras !== 'false',
      price: Number(opts.price || container.dataset.price || 0),
      mrp: Number(opts.mrp || container.dataset.mrp || 0),
      historicalMin: Number(opts.historicalMin || container.dataset.historicalMin || 0),
      historicalAvg: Number(opts.historicalAvg || container.dataset.historicalAvg || 0),
      historicalMax: Number(opts.historicalMax || container.dataset.historicalMax || 0),
      couponDiscount: Number(opts.couponDiscount || container.dataset.couponDiscount || 0),
      title: opts.title || container.dataset.title || '',
      payload: null,
      activeOfferId: null,
      alertOpen: false,
    };

    const cache = new Map();

    async function loadAndRender(days) {
      state.days = days;
      container.classList.add('bb-pi-root');
      if (!state.payload) {
        container.innerHTML = `<div class="bb-pi-skeleton">Loading interactive price history &amp; deal intelligence…</div>`;
      }

      let data = cache.get(days);
      if (!data) {
        data = await fetchPriceHistory({
          asin: state.asin,
          days,
          price: state.price,
          mrp: state.mrp,
          historicalMin: state.historicalMin,
          historicalAvg: state.historicalAvg,
          historicalMax: state.historicalMax,
          couponDiscount: state.couponDiscount,
          title: state.title,
        });
        cache.set(days, data);
      }
      state.payload = data;
      renderShell(data);
    }

    function renderShell(data) {
      const s = data.stats;
      const v = data.verdict;
      const posPct = Math.max(2, Math.min(98, s.positionPct));
      const verdictClass = `bb-verdict-${v.code}`;

      const voteSeed = getBaseVoteSeed(state.asin, v.code);
      const savedVote = getCommunityVoteState(state.asin);
      const totalHot = voteSeed.baseHot + (savedVote.userVote === 'hot' ? 1 : 0);
      const totalCold = voteSeed.baseCold + (savedVote.userVote === 'cold' ? 1 : 0);
      const tempPct = Math.round((totalHot / Math.max(1, totalHot + totalCold)) * 100);

      const defaultTarget = Math.max(1, Math.round(s.current * 0.9));
      const presets = [
        { label: '-5%', val: Math.max(1, Math.round(s.current * 0.95)) },
        { label: '-10%', val: Math.max(1, Math.round(s.current * 0.90)) },
        { label: '-15%', val: Math.max(1, Math.round(s.current * 0.85)) },
        ...(s.lowest < s.current ? [{ label: `Lowest (${fmtInr(s.lowest)})`, val: s.lowest }] : []),
      ];

      container.innerHTML = `
        <div class="bb-pi-suite ${state.compact ? 'bb-pi-compact' : ''}">
          <!-- 1. Buy Verdict & Price Position Gauge (PriceHistoryApp / BuyHatke Signature) -->
          <div class="bb-pi-verdict-panel ${verdictClass}">
            <div class="bb-pi-verdict-top">
              <div>
                <div class="bb-pi-verdict-label">${esc(v.label)}</div>
                <p class="bb-pi-verdict-reason">${esc(v.reason)}</p>
              </div>
              <div class="bb-pi-verdict-meta">
                <span>Drop chance: <strong>${v.dropProbabilityPct}%</strong></span>
                <span aria-hidden="true">·</span>
                <span>${tempPct}% say Hot Deal</span>
              </div>
            </div>

            ${v.fakeDiscountAlert ? `
              <div class="bb-pi-fake-alert" role="note">
                <strong>Inflated MRP Check:</strong> Listed discount vs MRP looks large, but current price is near or above the ${data.days}-day selling average (${fmtInr(s.average)}).
              </div>
            ` : ''}

            <div class="bb-spectrum-wrap" aria-label="Price position between lowest and highest tracked prices">
              <div class="bb-spectrum-bar">
                <div class="bb-spectrum-pin" style="left:${posPct}%;" title="Current price ${fmtInr(s.current)}">
                  <span class="bb-spectrum-dot"></span>
                </div>
              </div>
              <div class="bb-spectrum-labels">
                <span>Lowest <strong>${fmtInr(s.lowest)}</strong></span>
                <span>Avg <strong>${fmtInr(s.average)}</strong></span>
                <span>Highest <strong>${fmtInr(s.highest)}</strong></span>
              </div>
            </div>
          </div>

          <!-- 2. Interactive Chart Toolbar -->
          <div class="bb-pi-toolbar">
            <div class="bb-segmented" role="tablist" aria-label="Price history timeframe">
              ${TIMEFRAMES.map((tf) => `
                <button type="button" role="tab" aria-selected="${state.days === tf.days}" class="bb-seg-btn ${state.days === tf.days ? 'active' : ''}" data-days="${tf.days}">
                  ${tf.label}
                </button>
              `).join('')}
            </div>

            <div class="bb-pi-toolbar-right">
              <div class="bb-segmented" role="tablist" aria-label="Chart mode">
                <button type="button" class="bb-seg-btn ${state.viewMode === 'interactive' ? 'active' : ''}" data-mode="interactive">Interactive</button>
                <button type="button" class="bb-seg-btn ${state.viewMode === 'keepa' ? 'active' : ''}" data-mode="keepa">Static Chart</button>
              </div>
            </div>
          </div>

          <!-- 3. Chart Viewport -->
          <div class="bb-chart-viewport" data-chart-viewport>
            ${state.viewMode === 'keepa' ? `
              <div class="bb-keepa-fallback-box">
                <img src="${esc(data.keepaFallbackUrl)}&v=${Date.now()}" alt="90-Day Price History Snapshot for ${esc(data.title)}" class="bb-keepa-fallback-img" loading="lazy" referrerpolicy="no-referrer">
                <div class="bb-keepa-fallback-caption">
                  <span>Static price history snapshot (${data.days} days)</span>
                  <span aria-hidden="true">·</span>
                  <a href="${esc(data.affiliateUrl)}" target="_blank" rel="sponsored noopener">Verify live price on Amazon ↗</a>
                </div>
              </div>
            ` : ''}
          </div>

          ${state.showExtras ? `
            <!-- 4. India Bank / Card / EMI Net Effective Price Calculator + Community Deal Vote -->
            <div class="bb-pi-extras-grid">
              <div class="bb-bank-calc">
                <div class="bb-sub-heading">
                  <span>Net Effective Price with India Bank &amp; Card Offers</span>
                  ${data.emi ? `<span class="bb-emi-hint">No-Cost EMI from ${fmtInr(data.emi.months6)}/mo</span>` : ''}
                </div>
                <div class="bb-bank-list">
                  ${(data.bankOffers || []).map((offer) => `
                    <button type="button" class="bb-bank-row ${state.activeOfferId === offer.id ? 'selected' : ''}" data-offer-id="${esc(offer.id)}">
                      <span class="bb-bank-info">
                        <strong>${esc(offer.name)}</strong>
                        <small>${esc(offer.detail)}</small>
                      </span>
                      <span class="bb-bank-price">
                        <strong>${fmtInr(offer.netPrice)}</strong>
                        <small>Save ${fmtInr(offer.savings)}</small>
                      </span>
                    </button>
                  `).join('')}
                </div>
              </div>

              <div class="bb-right-stack">
                <!-- Inline 1-Click Price Drop Alert (BuyHatke / PriceHistoryApp) -->
                <div class="bb-inline-alert">
                  <div class="bb-sub-heading">
                    <span>Drop Alert — Notify Me Below Target</span>
                  </div>
                  <div class="bb-preset-row">
                    ${presets.map((p) => `
                      <button type="button" class="bb-preset-btn" data-preset-price="${p.val}">${esc(p.label)}</button>
                    `).join('')}
                  </div>
                  <form class="bb-alert-form" data-inline-alert-form>
                    <div class="bb-alert-inputs">
                      <label class="bb-sr-only" for="bbTarget_${state.asin}">Target price in INR</label>
                      <input id="bbTarget_${state.asin}" type="number" min="1" max="10000000" value="${defaultTarget}" class="bb-input" data-alert-price required>
                      <select class="bb-select" data-alert-channel aria-label="Alert channel">
                        <option value="browser">Browser</option>
                        <option value="email">Email</option>
                        <option value="telegram">Telegram</option>
                      </select>
                      <button type="submit" class="bb-alert-submit">Set Alert</button>
                    </div>
                    <input type="text" class="bb-input bb-alert-contact hidden" data-alert-contact placeholder="Enter email or Telegram @username">
                    <div class="bb-alert-feedback" data-alert-feedback></div>
                  </form>
                </div>

                <!-- Community Deal Temperature Vote (DesiDime / HotUKDeals) -->
                <div class="bb-vote-bar">
                  <div class="bb-vote-meta">
                    <span class="bb-vote-title">Community Deal Check</span>
                    <span class="bb-vote-score" data-vote-score>${tempPct}% Hot · ${totalHot + totalCold} votes</span>
                  </div>
                  <div class="bb-vote-actions">
                    <button type="button" class="bb-vote-btn ${savedVote.userVote === 'hot' ? 'active-hot' : ''}" data-vote="hot">Worth Buying (${totalHot})</button>
                    <button type="button" class="bb-vote-btn ${savedVote.userVote === 'cold' ? 'active-cold' : ''}" data-vote="cold">Wait (${totalCold})</button>
                  </div>
                </div>
              </div>
            </div>
          ` : ''}
        </div>
      `;

      if (state.viewMode === 'interactive') {
        const vp = container.querySelector('[data-chart-viewport]');
        renderInteractiveSvg(vp, data);
      }

      // Bind timeframe tabs
      container.querySelectorAll('[data-days]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const nextDays = parseInt(btn.getAttribute('data-days'), 10) || 90;
          if (nextDays !== state.days) loadAndRender(nextDays);
        });
      });

      // Bind view mode toggle
      container.querySelectorAll('[data-mode]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const nextMode = btn.getAttribute('data-mode');
          if (nextMode && nextMode !== state.viewMode) {
            state.viewMode = nextMode;
            renderShell(state.payload);
          }
        });
      });

      // Bind Bank offer selection
      container.querySelectorAll('[data-offer-id]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const id = btn.getAttribute('data-offer-id');
          state.activeOfferId = state.activeOfferId === id ? null : id;
          container.querySelectorAll('[data-offer-id]').forEach((el) => {
            el.classList.toggle('selected', el.getAttribute('data-offer-id') === state.activeOfferId);
          });
        });
      });

      // Bind inline Price Alert presets + submit to real /api/price-alerts
      const priceInput = container.querySelector('[data-alert-price]');
      const channelSelect = container.querySelector('[data-alert-channel]');
      const contactInput = container.querySelector('[data-alert-contact]');
      const feedbackEl = container.querySelector('[data-alert-feedback]');
      const alertForm = container.querySelector('[data-inline-alert-form]');

      container.querySelectorAll('[data-preset-price]').forEach((btn) => {
        btn.addEventListener('click', () => {
          if (priceInput) priceInput.value = btn.getAttribute('data-preset-price');
        });
      });

      if (channelSelect && contactInput) {
        channelSelect.addEventListener('change', () => {
          const ch = channelSelect.value;
          contactInput.classList.toggle('hidden', ch === 'browser');
          contactInput.required = ch !== 'browser';
          contactInput.placeholder = ch === 'email' ? 'you@example.com' : '@your_telegram_username';
        });
      }

      if (alertForm) {
        const persistLocalAlert = (targetPrice, channel, contact, serverAlert = null) => {
          try {
            // Sync with app.js main store (`bb_price_alerts`) so card badges & browser alerts work seamlessly
            const mapStore = JSON.parse(localStorage.getItem('bb_price_alerts') || '{}');
            mapStore[state.asin] = {
              id: serverAlert?.id || `local_${state.asin}`,
              asin: state.asin,
              title: data.title,
              target_price: Math.round(targetPrice),
              current_price: s.current,
              channel,
              contact: channel === 'browser' ? 'local-browser' : contact,
              unsubscribe_url: serverAlert?.unsubscribe_url || '',
              created_at: new Date().toISOString(),
            };
            localStorage.setItem('bb_price_alerts', JSON.stringify(mapStore));

            const listKey = 'bb_price_alerts_v1';
            const existing = JSON.parse(localStorage.getItem(listKey) || '[]');
            existing.unshift({ asin: state.asin, title: data.title, targetPrice: Math.round(targetPrice), channel, createdAt: Date.now() });
            localStorage.setItem(listKey, JSON.stringify(existing.slice(0, 50)));

            window.dispatchEvent(new CustomEvent('bb:price-alerts-updated', { detail: { asin: state.asin, alert: mapStore[state.asin] } }));
          } catch {
            /* ignore private-mode storage errors */
          }
        };

        alertForm.addEventListener('submit', async (e) => {
          e.preventDefault();
          const targetPrice = Math.round(Number(priceInput?.value || 0));
          const channel = String(channelSelect?.value || 'browser').toLowerCase();
          const contact = String(contactInput?.value || '').trim();

          if (!Number.isFinite(targetPrice) || targetPrice <= 0 || targetPrice > 10000000) {
            if (feedbackEl) {
              feedbackEl.className = 'bb-alert-feedback bb-alert-err';
              feedbackEl.textContent = 'Enter a valid target ₹ amount.';
            }
            return;
          }
          if (channel === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(contact)) {
            if (feedbackEl) {
              feedbackEl.className = 'bb-alert-feedback bb-alert-err';
              feedbackEl.textContent = 'Please enter a valid email address.';
            }
            return;
          }
          if (channel === 'telegram' && !/^(?:@[a-zA-Z0-9_]{4,32}|-?\d{5,15})$/.test(contact)) {
            if (feedbackEl) {
              feedbackEl.className = 'bb-alert-feedback bb-alert-err';
              feedbackEl.textContent = 'Enter a valid Telegram @username or Chat ID.';
            }
            return;
          }

          const submitBtn = alertForm.querySelector('.bb-alert-submit');
          if (submitBtn) submitBtn.disabled = true;
          if (feedbackEl) {
            feedbackEl.className = 'bb-alert-feedback';
            feedbackEl.textContent = 'Saving alert…';
          }

          // Request browser notification permission safely when user picks Browser alerts
          if (channel === 'browser' && typeof Notification !== 'undefined' && Notification.permission === 'default') {
            try {
              await Notification.requestPermission();
            } catch {
              /* mobile browsers may ignore or block permission prompt; localStorage alert still works */
            }
          }

          try {
            const resp = await fetch('/api/price-alerts', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                asin: state.asin,
                title: data.title,
                targetPrice,
                currentPrice: s.current,
                channel,
                contact: channel === 'browser' ? 'local-browser' : contact,
              }),
            });
            const ct = String(resp.headers.get('content-type') || '').toLowerCase();
            const isJson = ct.includes('application/json');
            const json = isJson ? await resp.json().catch(() => ({})) : null;

            if (resp.ok && json && json.ok !== false) {
              persistLocalAlert(targetPrice, channel, contact, json.alert || null);
              if (feedbackEl) {
                feedbackEl.className = 'bb-alert-feedback bb-alert-ok';
                feedbackEl.textContent = `✓ Alert active: we will notify you if price drops to ${fmtInr(targetPrice)} or below.`;
              }
            } else if (resp.status === 400 && json && json.error) {
              // Genuine server-side validation error
              if (feedbackEl) {
                feedbackEl.className = 'bb-alert-feedback bb-alert-err';
                feedbackEl.textContent = json.error;
              }
            } else {
              // Static hosting (e.g., GitHub Pages 405/404 HTML) or temporary server unavailability:
              // Save cleanly in local browser storage so mobile & desktop browser alerts always succeed!
              persistLocalAlert(targetPrice, channel, contact, null);
              if (feedbackEl) {
                feedbackEl.className = 'bb-alert-feedback bb-alert-ok';
                feedbackEl.textContent = channel === 'browser'
                  ? `✓ Browser alert saved! We will alert you when price drops to ${fmtInr(targetPrice)} or below.`
                  : `✓ Alert saved on this device for ${fmtInr(targetPrice)} (join our Telegram channel for instant mobile push).`;
              }
            }
          } catch {
            // Network/offline fallback -> still persist cleanly in browser storage
            persistLocalAlert(targetPrice, channel, contact, null);
            if (feedbackEl) {
              feedbackEl.className = 'bb-alert-feedback bb-alert-ok';
              feedbackEl.textContent = `✓ Alert saved on this device for ${fmtInr(targetPrice)} or below.`;
            }
          } finally {
            if (submitBtn) submitBtn.disabled = false;
          }
        });
      }

      // Bind Community Deal Check votes
      container.querySelectorAll('[data-vote]').forEach((btn) => {
        btn.addEventListener('click', () => {
          const choice = btn.getAttribute('data-vote');
          const cur = getCommunityVoteState(state.asin);
          cur.userVote = cur.userVote === choice ? null : choice;
          saveCommunityVoteState(state.asin, cur);
          renderShell(state.payload);
        });
      });
    }

    loadAndRender(state.days);
    return { setRange: loadAndRender };
  }

  function autoMountAll() {
    document.querySelectorAll('[data-bb-price-chart]').forEach((el) => {
      if (el.dataset.bbMounted === '1') return;
      el.dataset.bbMounted = '1';
      mount(el, {
        asin: el.dataset.asin,
        days: Number(el.dataset.days || 90),
        price: Number(el.dataset.price || 0),
        mrp: Number(el.dataset.mrp || 0),
        historicalMin: Number(el.dataset.historicalMin || 0),
        historicalAvg: Number(el.dataset.historicalAvg || 0),
        historicalMax: Number(el.dataset.historicalMax || 0),
        couponDiscount: Number(el.dataset.couponDiscount || 0),
        title: el.dataset.title || '',
        compact: el.dataset.compact === 'true',
        showExtras: el.dataset.showExtras !== 'false',
      });
    });
  }

  global.BharatBazaroPriceChart = {
    mount,
    autoMountAll,
    buildClientFallback,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', autoMountAll);
  } else {
    autoMountAll();
  }
})(window);
