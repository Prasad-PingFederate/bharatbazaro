/**
 * poster_studio.js
 * BharatBazaro 1-Click Layered Deal Poster & Editable SVG Studio.
 * Zero-API-cost creative generator for WhatsApp, Telegram, Instagram Stories, and X.
 * Supports:
 * - 3 production formats (1:1 Square, 9:16 Story, 16:9 Banner)
 * - English & Hindi/Hinglish localization
 * - Brand-locked color themes + exact custom hex accent override
 * - Live editable layers (badge, headline, price, MRP, CTA, visibility toggles)
 * - Optional custom transparent PNG cutout upload
 * - 1-click HD PNG download + true layered Editable SVG download
 */

(function () {
  'use strict';

  const FORMATS = {
    square: { w: 1080, h: 1080, label: '1:1 WhatsApp / Telegram' },
    story: { w: 1080, h: 1920, label: '9:16 IG / WA Status' },
    banner: { w: 1200, h: 630, label: '16:9 X / OG Banner' },
  };

  const THEMES = {
    emerald: {
      name: 'BharatBazaro Night Emerald',
      bgTop: '#0b1120',
      bgBottom: '#111d33',
      cardBg: 'rgba(21, 31, 50, 0.9)',
      cardStroke: 'rgba(148, 163, 184, 0.25)',
      textPrimary: '#f8fafc',
      textSecondary: '#cbd5e1',
      textMuted: '#94a3b8',
      defaultAccent: '#10b981',
      badgeBg: '#ef4444',
      badgeText: '#ffffff',
      stageBg1: '#ffffff',
      stageBg2: '#f3efe6',
      isLight: false,
    },
    festive: {
      name: 'Festive Gold & Crimson',
      bgTop: '#1a0b07',
      bgBottom: '#2d120a',
      cardBg: 'rgba(42, 19, 12, 0.92)',
      cardStroke: 'rgba(251, 191, 36, 0.32)',
      textPrimary: '#fffbeb',
      textSecondary: '#fde68a',
      textMuted: '#d6b68d',
      defaultAccent: '#f59e0b',
      badgeBg: '#dc2626',
      badgeText: '#ffffff',
      stageBg1: '#ffffff',
      stageBg2: '#faf3e6',
      isLight: false,
    },
    light: {
      name: 'Porcelain Studio Light',
      bgTop: '#f8fafc',
      bgBottom: '#eef2f6',
      cardBg: '#ffffff',
      cardStroke: 'rgba(15, 23, 42, 0.14)',
      textPrimary: '#0f172a',
      textSecondary: '#334155',
      textMuted: '#64748b',
      defaultAccent: '#059669',
      badgeBg: '#dc2626',
      badgeText: '#ffffff',
      stageBg1: '#ffffff',
      stageBg2: '#f6f3ec',
      isLight: true,
    },
  };

  const studioState = {
    deal: null,
    format: 'square',
    lang: 'en',
    theme: 'emerald',
    accentHex: '#10b981',
    badgeText: 'VERIFIED PRICE DROP',
    headline: 'Select a deal above to preview your poster',
    priceText: '₹999',
    mrpText: '₹2,499',
    discPct: 60,
    savingsText: 'Save ₹1,500',
    ctaText: 'Grab on Amazon India · Link in post',
    showGlow: true,
    showDiscountBadge: true,
    showCardOffer: true,
    showWatermark: true,
    customCutoutDataUrl: '',
    loadedImg: null,
    loadedImgDataUrl: '',
    imgRequestSeq: 0,
  };

  function inr(n) {
    const num = Math.round(Number(n) || 0);
    return num > 0 ? '₹' + num.toLocaleString('en-IN') : '';
  }

  function cleanHeadline(raw) {
    const s = String(raw || '').split('|')[0].replace(/\s+/g, ' ').trim();
    return s.length > 86 ? s.slice(0, 85).trim() + '…' : s;
  }

  function escapeXml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&apos;');
  }

  function getApiBase() {
    try {
      const saved = localStorage.getItem('bb_api_base') || '';
      if (/^https?:\/\//i.test(saved)) return saved.replace(/\/$/, '');
    } catch (_) {}
    return '';
  }

  function applyLocaleDefaults(deal) {
    if (!deal) return;
    // Only a price that was read on Amazon in the last 24 hours goes on a poster.
    const age = Date.now() / 1000 - Number(deal.price_verified_at_epoch || 0);
    const eff = age <= 86400 ? Number(deal.effective_price || deal.list_price) || 0 : 0;
    const mrp = eff > 0 && deal.mrp > eff ? Number(deal.mrp) : 0;
    const disc = mrp > eff
      ? Math.round(deal.effective_discount_pct || deal.discount_pct || ((mrp - eff) / mrp) * 100)
      : 0;
    const saveAmt = mrp > eff ? Math.max(0, mrp - eff) : 0;

    studioState.priceText = inr(eff) || '₹--';
    studioState.mrpText = mrp > eff ? inr(mrp) : '';
    studioState.discPct = disc;
    studioState.headline = cleanHeadline(deal.title || 'Verified Amazon India Deal');

    if (studioState.lang === 'hi') {
      studioState.badgeText = eff > 0 && deal.price_context === 'all_time_low'
        ? 'हमारे रिकॉर्ड में सबसे कम कीमत'
        : disc >= 50
          ? 'आज का लूट ऑफर'
          : 'Amazon India डील';
      studioState.savingsText = saveAmt > 0 ? `सीधी बचत ${inr(saveAmt)}` : 'सीमित समय का ऑफर';
      studioState.ctaText = 'अभी खरीदें · Amazon India पर डायरेक्ट लिंक';
    } else {
      studioState.badgeText = eff > 0 && deal.price_context === 'all_time_low'
        ? 'LOWEST PRICE WE HAVE SEEN'
        : disc >= 50
          ? 'TODAY’S LOOT DEAL'
          : 'AMAZON INDIA DEAL';
      studioState.savingsText = saveAmt > 0 ? `You save ${inr(saveAmt)} below MRP` : "Check today's price on Amazon";
      studioState.ctaText = 'Shop on Amazon India · Direct link in post';
    }
  }

  function syncInputsFromState() {
    const setVal = (id, val) => {
      const node = document.getElementById(id);
      if (node) node.value = val;
    };
    setVal('psBadgeInput', studioState.badgeText);
    setVal('psHeadlineInput', studioState.headline);
    setVal('psPriceInput', studioState.priceText);
    setVal('psMrpInput', studioState.mrpText);
    setVal('psCtaInput', studioState.ctaText);
    setVal('psAccentHexInput', studioState.accentHex);
    const hexLbl = document.getElementById('psAccentHexLabel');
    if (hexLbl) hexLbl.textContent = studioState.accentHex.toUpperCase();
  }

  async function blobToDataUrl(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ''));
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  }

  function loadImageElement(src, allowCors) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      if (allowCors) img.crossOrigin = 'anonymous';
      img.onload = () => {
        if (img.naturalWidth > 1 && img.naturalHeight > 1) resolve(img);
        else reject(new Error('Invalid image dimensions'));
      };
      img.onerror = reject;
      img.src = src;
    });
  }

  async function resolveProductImage(deal) {
    const seq = ++studioState.imgRequestSeq;
    if (studioState.customCutoutDataUrl) {
      try {
        const img = await loadImageElement(studioState.customCutoutDataUrl, false);
        if (seq !== studioState.imgRequestSeq) return;
        studioState.loadedImg = img;
        studioState.loadedImgDataUrl = studioState.customCutoutDataUrl;
        drawCanvas();
        return;
      } catch (_) {}
    }

    const rawUrl = deal && deal.image_url ? String(deal.image_url) : '';
    if (!rawUrl || rawUrl.includes('/images/P/')) {
      studioState.loadedImg = null;
      studioState.loadedImgDataUrl = '';
      drawCanvas();
      return;
    }

    // Attempt 1: Same-origin / configured backend SSRF-safe proxy (gives clean dataURL for both Canvas PNG & Editable SVG)
    const proxyEndpoint = `${getApiBase()}/api/img-proxy?url=${encodeURIComponent(rawUrl)}`;
    try {
      const res = await fetch(proxyEndpoint);
      if (res.ok) {
        const ct = (res.headers.get('content-type') || '').toLowerCase();
        if (ct.startsWith('image/')) {
          const blob = await res.blob();
          const dataUrl = await blobToDataUrl(blob);
          const img = await loadImageElement(dataUrl, false);
          if (seq !== studioState.imgRequestSeq) return;
          studioState.loadedImg = img;
          studioState.loadedImgDataUrl = dataUrl;
          drawCanvas();
          return;
        }
      }
    } catch (_) {}

    // Attempt 2: Direct CORS fetch (for static hosts where Amazon CDN permits anonymous load)
    try {
      const img = await loadImageElement(rawUrl, true);
      if (seq !== studioState.imgRequestSeq) return;
      studioState.loadedImg = img;
      studioState.loadedImgDataUrl = rawUrl;
      drawCanvas();
      return;
    } catch (_) {}

    if (seq !== studioState.imgRequestSeq) return;
    studioState.loadedImg = null;
    studioState.loadedImgDataUrl = rawUrl;
    drawCanvas();
  }

  function wrapLines(ctx, text, maxWidth, maxLines) {
    const words = String(text || '').trim().split(/\s+/).filter(Boolean);
    if (!words.length) return [''];
    const lines = [];
    let current = words[0];
    for (let i = 1; i < words.length; i++) {
      const test = current + ' ' + words[i];
      if (ctx.measureText(test).width <= maxWidth) {
        current = test;
      } else {
        lines.push(current);
        current = words[i];
        if (lines.length >= maxLines - 1) break;
      }
    }
    if (lines.length < maxLines) lines.push(current);
    if (lines.length === maxLines && words.join(' ').length > lines.join(' ').length + 2) {
      let last = lines[maxLines - 1];
      while (last.length > 6 && ctx.measureText(last + '…').width > maxWidth) {
        last = last.slice(0, -1).trim();
      }
      lines[maxLines - 1] = last + '…';
    }
    return lines;
  }

  function drawRoundedRect(ctx, x, y, w, h, r) {
    const radius = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + radius, y);
    ctx.arcTo(x + w, y, x + w, y + h, radius);
    ctx.arcTo(x + w, y + h, x, y + h, radius);
    ctx.arcTo(x, y + h, x, y, radius);
    ctx.arcTo(x, y, x + w, y, radius);
    ctx.closePath();
  }

  function computeLayout(w, h) {
    const isStory = studioState.format === 'story';
    const isBanner = studioState.format === 'banner';

    if (isBanner) {
      return {
        pad: 48,
        stage: { x: 48, y: 88, w: 430, h: 430, r: 28 },
        copyX: 522,
        copyW: w - 522 - 48,
        badgeY: 112,
        titleY: 162,
        titleSize: 38,
        titleLH: 48,
        titleMaxLines: 3,
        priceY: 368,
        priceSize: 74,
        saveY: 422,
        cardOfferY: 460,
        ctaY: 500,
        ctaH: 64,
        footerY: h - 22,
      };
    }

    if (isStory) {
      return {
        pad: 68,
        stage: { x: 110, y: 270, w: w - 220, h: 740, r: 36 },
        copyX: 76,
        copyW: w - 152,
        badgeY: 158,
        titleY: 1090,
        titleSize: 48,
        titleLH: 62,
        titleMaxLines: 3,
        priceY: 1365,
        priceSize: 112,
        saveY: 1445,
        cardOfferY: 1500,
        ctaY: 1575,
        ctaH: 96,
        footerY: h - 76,
      };
    }

    // 1:1 Square (1080 x 1080)
    return {
      pad: 56,
      stage: { x: 56, y: 128, w: 440, h: 520, r: 28 },
      copyX: 536,
      copyW: w - 536 - 56,
      badgeY: 156,
      titleY: 222,
      titleSize: 40,
      titleLH: 52,
      titleMaxLines: 4,
      priceY: 505,
      priceSize: 84,
      saveY: 565,
      cardOfferY: 612,
      ctaY: 718,
      ctaH: 88,
      ctaFullWidth: true,
      footerY: h - 42,
    };
  }

  function getCardOfferLine() {
    const deal = studioState.deal;
    const rawNum = Number(String(studioState.priceText).replace(/[^0-9.]/g, '')) || 0;
    if (!rawNum) return '';
    const net = Math.round(rawNum * 0.95);
    if (studioState.lang === 'hi') {
      return `Amazon Pay ICICI कार्ड पर अतिरिक्त 5% बचत · नेट ${inr(net)}`;
    }
    return `Extra 5% off w/ Amazon Pay ICICI · Net ${inr(net)}`;
  }

  function drawCanvas() {
    const canvas = document.getElementById('posterStudioCanvas');
    if (!canvas) return;
    const fmt = FORMATS[studioState.format] || FORMATS.square;
    const theme = THEMES[studioState.theme] || THEMES.emerald;
    const accent = studioState.accentHex || theme.defaultAccent;

    canvas.width = fmt.w;
    canvas.height = fmt.h;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const { w, h } = fmt;
    const L = computeLayout(w, h);

    // Layer 1: Background Canvas
    const bgGrad = ctx.createLinearGradient(0, 0, w, h);
    bgGrad.addColorStop(0, theme.bgTop);
    bgGrad.addColorStop(1, theme.bgBottom);
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);

    // Layer 2: Ambient Accent Glow
    if (studioState.showGlow) {
      const glow = ctx.createRadialGradient(w * 0.25, h * 0.22, 40, w * 0.25, h * 0.22, Math.max(w, h) * 0.65);
      glow.addColorStop(0, accent + '36');
      glow.addColorStop(1, accent + '00');
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, w, h);

      const glow2 = ctx.createRadialGradient(w * 0.85, h * 0.82, 20, w * 0.85, h * 0.82, Math.max(w, h) * 0.5);
      glow2.addColorStop(0, '#f59e0b22');
      glow2.addColorStop(1, '#f59e0b00');
      ctx.fillStyle = glow2;
      ctx.fillRect(0, 0, w, h);
    }

    // Top Brand Header Line
    ctx.fillStyle = accent;
    ctx.font = '700 26px Outfit, system-ui, -apple-system, sans-serif';
    ctx.fillText('BHARATBAZARO.COM', L.pad, studioState.format === 'story' ? 92 : 70);

    ctx.fillStyle = theme.textMuted;
    ctx.font = '500 22px Outfit, system-ui, -apple-system, sans-serif';
    const topRight = studioState.lang === 'hi' ? 'Amazon India वेरिफाइड डील' : 'Amazon India · Verified Drop';
    const trW = ctx.measureText(topRight).width;
    ctx.fillText(topRight, w - L.pad - trW, studioState.format === 'story' ? 92 : 70);

    // Subtle hairline divider
    ctx.strokeStyle = theme.cardStroke;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(L.pad, studioState.format === 'story' ? 114 : 92);
    ctx.lineTo(w - L.pad, studioState.format === 'story' ? 114 : 92);
    ctx.stroke();

    // Layer 3: Studio Product Stage (Porcelain pedestal or transparent cutout stage)
    ctx.save();
    drawRoundedRect(ctx, L.stage.x, L.stage.y, L.stage.w, L.stage.h, L.stage.r);
    if (studioState.customCutoutDataUrl) {
      // Transparent cutout floats on sleek tinted glass pedestal
      ctx.fillStyle = theme.cardBg;
      ctx.fill();
      ctx.strokeStyle = theme.cardStroke;
      ctx.lineWidth = 2;
      ctx.stroke();
    } else {
      const stageGrad = ctx.createRadialGradient(
        L.stage.x + L.stage.w / 2,
        L.stage.y + L.stage.h * 0.42,
        24,
        L.stage.x + L.stage.w / 2,
        L.stage.y + L.stage.h / 2,
        L.stage.w * 0.72
      );
      stageGrad.addColorStop(0, theme.stageBg1);
      stageGrad.addColorStop(1, theme.stageBg2);
      ctx.fillStyle = stageGrad;
      ctx.fill();
      ctx.strokeStyle = theme.cardStroke;
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    ctx.clip();

    if (studioState.loadedImg) {
      const img = studioState.loadedImg;
      const padImg = 36;
      const availW = L.stage.w - padImg * 2;
      const availH = L.stage.h - padImg * 2;
      const scale = Math.min(availW / img.naturalWidth, availH / img.naturalHeight);
      const drawW = img.naturalWidth * scale;
      const drawH = img.naturalHeight * scale;
      const dx = L.stage.x + (L.stage.w - drawW) / 2;
      const dy = L.stage.y + (L.stage.h - drawH) / 2;
      ctx.drawImage(img, dx, dy, drawW, drawH);
    } else {
      ctx.fillStyle = '#64748b';
      ctx.font = '600 24px Outfit, system-ui, sans-serif';
      const ph = 'Product Visual Preview';
      const phW = ctx.measureText(ph).width;
      ctx.fillText(ph, L.stage.x + (L.stage.w - phW) / 2, L.stage.y + L.stage.h / 2);
    }
    ctx.restore();

    // Layer 4: Discount Sticker Badge (on Product Stage Corner)
    if (studioState.showDiscountBadge && studioState.discPct > 0) {
      const bText = `${studioState.discPct}% OFF`;
      ctx.font = '800 30px Outfit, system-ui, sans-serif';
      const bw = ctx.measureText(bText).width + 38;
      const bh = 54;
      const bx = L.stage.x + L.stage.w - bw - 18;
      const by = L.stage.y + 18;
      drawRoundedRect(ctx, bx, by, bw, bh, 12);
      ctx.fillStyle = theme.badgeBg;
      ctx.fill();
      ctx.fillStyle = theme.badgeText;
      ctx.fillText(bText, bx + 19, by + 38);
    }

    // Layer 5: Typography (Badge Kicker, Headline, Price, MRP, Savings)
    const copyX = studioState.format === 'story' ? L.copyX : L.copyX;

    // Kicker label
    ctx.fillStyle = accent;
    ctx.font = '700 24px Outfit, system-ui, sans-serif';
    ctx.fillText(String(studioState.badgeText || '').toUpperCase(), copyX, L.badgeY);

    // Product Headline
    ctx.fillStyle = theme.textPrimary;
    ctx.font = `600 ${L.titleSize}px Fraunces, Georgia, serif`;
    const titleLines = wrapLines(ctx, studioState.headline, L.copyW, L.titleMaxLines);
    titleLines.forEach((line, idx) => {
      ctx.fillText(line, copyX, L.titleY + idx * L.titleLH);
    });

    // Deal Price + Strikethrough MRP
    ctx.fillStyle = accent;
    ctx.font = `800 ${L.priceSize}px Outfit, system-ui, sans-serif`;
    ctx.fillText(studioState.priceText || '₹--', copyX, L.priceY);
    const priceW = ctx.measureText(studioState.priceText || '₹--').width;

    if (studioState.mrpText) {
      const mrpSize = Math.round(L.priceSize * 0.42);
      ctx.fillStyle = theme.textMuted;
      ctx.font = `500 ${mrpSize}px Outfit, system-ui, sans-serif`;
      const mrpX = copyX + priceW + 18;
      const mrpY = L.priceY - Math.round(L.priceSize * 0.14);
      ctx.fillText(studioState.mrpText, mrpX, mrpY);
      const mrpW = ctx.measureText(studioState.mrpText).width;
      ctx.strokeStyle = theme.textMuted;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(mrpX - 2, mrpY - mrpSize * 0.32);
      ctx.lineTo(mrpX + mrpW + 2, mrpY - mrpSize * 0.32);
      ctx.stroke();
    }

    // Savings Line
    ctx.fillStyle = theme.textSecondary;
    ctx.font = `600 ${studioState.format === 'story' ? 32 : 26}px Outfit, system-ui, sans-serif`;
    ctx.fillText(studioState.savingsText, copyX, L.saveY);

    // Amazon Pay ICICI 5% Layer
    if (studioState.showCardOffer) {
      const cardLine = getCardOfferLine();
      if (cardLine) {
        ctx.fillStyle = theme.textMuted;
        ctx.font = `500 ${studioState.format === 'story' ? 26 : 21}px Outfit, system-ui, sans-serif`;
        ctx.fillText(cardLine, copyX, L.cardOfferY);
      }
    }

    // Layer 6: Primary CTA Pill Bar
    const ctaX = L.ctaFullWidth ? L.pad : copyX;
    const ctaW = L.ctaFullWidth ? w - L.pad * 2 : L.copyW;
    drawRoundedRect(ctx, ctaX, L.ctaY, ctaW, L.ctaH, 16);
    ctx.fillStyle = accent;
    ctx.fill();

    ctx.fillStyle = '#ffffff';
    ctx.font = `700 ${studioState.format === 'story' ? 34 : 26}px Outfit, system-ui, sans-serif`;
    const ctaLabel = studioState.ctaText || 'Grab Deal on Amazon India ↗';
    const ctaTW = ctx.measureText(ctaLabel).width;
    ctx.fillText(ctaLabel, ctaX + Math.max(24, (ctaW - ctaTW) / 2), L.ctaY + L.ctaH * 0.62);

    // Layer 7: Footer Brand Watermark & Disclosure
    if (studioState.showWatermark) {
      ctx.fillStyle = theme.textMuted;
      ctx.font = `500 ${studioState.format === 'story' ? 24 : 20}px Outfit, system-ui, sans-serif`;
      const wm = 'bharatbazaro.com · Verified Amazon India Deals · Prices subject to change';
      const wmW = ctx.measureText(wm).width;
      ctx.fillText(wm, (w - wmW) / 2, L.footerY);
    }
  }

  function buildEditableSvgMarkup() {
    const fmt = FORMATS[studioState.format] || FORMATS.square;
    const theme = THEMES[studioState.theme] || THEMES.emerald;
    const accent = studioState.accentHex || theme.defaultAccent;
    const { w, h } = fmt;
    const L = computeLayout(w, h);

    // Compute rough word-wrapped headline lines for live SVG <tspan> elements
    const maxCharsPerLine = studioState.format === 'story' ? 30 : 24;
    const words = String(studioState.headline || '').split(/\s+/).filter(Boolean);
    const lines = [];
    let cur = '';
    for (const word of words) {
      if ((cur + ' ' + word).trim().length <= maxCharsPerLine) {
        cur = (cur + ' ' + word).trim();
      } else {
        if (cur) lines.push(cur);
        cur = word;
        if (lines.length >= L.titleMaxLines - 1) break;
      }
    }
    if (cur && lines.length < L.titleMaxLines) lines.push(cur);

    const ctaX = L.ctaFullWidth ? L.pad : L.copyX;
    const ctaW = L.ctaFullWidth ? w - L.pad * 2 : L.copyW;
    const imgHref = studioState.loadedImgDataUrl || (studioState.deal && studioState.deal.image_url) || '';
    const cardLine = studioState.showCardOffer ? getCardOfferLine() : '';

    return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
  <defs>
    <linearGradient id="bbBgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="${escapeXml(theme.bgTop)}"/>
      <stop offset="100%" stop-color="${escapeXml(theme.bgBottom)}"/>
    </linearGradient>
    <radialGradient id="bbAccentGlow" cx="25%" cy="22%" r="65%">
      <stop offset="0%" stop-color="${escapeXml(accent)}" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="${escapeXml(accent)}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="bbStageGrad" cx="50%" cy="42%" r="65%">
      <stop offset="0%" stop-color="${escapeXml(theme.stageBg1)}"/>
      <stop offset="100%" stop-color="${escapeXml(theme.stageBg2)}"/>
    </radialGradient>
    <clipPath id="bbStageClip">
      <rect x="${L.stage.x}" y="${L.stage.y}" width="${L.stage.w}" height="${L.stage.h}" rx="${L.stage.r}"/>
    </clipPath>
  </defs>

  <!-- Layer 1: Background -->
  <g id="layer-background">
    <rect width="${w}" height="${h}" fill="url(#bbBgGrad)"/>
    ${studioState.showGlow ? `<rect width="${w}" height="${h}" fill="url(#bbAccentGlow)"/>` : ''}
    <text x="${L.pad}" y="${studioState.format === 'story' ? 92 : 70}" fill="${escapeXml(accent)}" font-family="Outfit, system-ui, sans-serif" font-size="26" font-weight="700">BHARATBAZARO.COM</text>
    <text x="${w - L.pad}" y="${studioState.format === 'story' ? 92 : 70}" text-anchor="end" fill="${escapeXml(theme.textMuted)}" font-family="Outfit, system-ui, sans-serif" font-size="22" font-weight="500">${escapeXml(studioState.lang === 'hi' ? 'Amazon India वेरिफाइड डील' : 'Amazon India · Verified Drop')}</text>
    <line x1="${L.pad}" y1="${studioState.format === 'story' ? 114 : 92}" x2="${w - L.pad}" y2="${studioState.format === 'story' ? 114 : 92}" stroke="${escapeXml(theme.cardStroke)}" stroke-width="1.5"/>
  </g>

  <!-- Layer 2: Product Stage -->
  <g id="layer-product-stage">
    <rect x="${L.stage.x}" y="${L.stage.y}" width="${L.stage.w}" height="${L.stage.h}" rx="${L.stage.r}" fill="${studioState.customCutoutDataUrl ? escapeXml(theme.cardBg) : 'url(#bbStageGrad)'}" stroke="${escapeXml(theme.cardStroke)}" stroke-width="2"/>
    ${imgHref ? `<image href="${escapeXml(imgHref)}" x="${L.stage.x + 32}" y="${L.stage.y + 32}" width="${L.stage.w - 64}" height="${L.stage.h - 64}" preserveAspectRatio="xMidYMid meet" clip-path="url(#bbStageClip)"/>` : ''}
  </g>

  <!-- Layer 3: Discount Sticker -->
  ${studioState.showDiscountBadge && studioState.discPct > 0 ? `
  <g id="layer-discount-badge">
    <rect x="${L.stage.x + L.stage.w - 178}" y="${L.stage.y + 18}" width="160" height="54" rx="12" fill="${escapeXml(theme.badgeBg)}"/>
    <text x="${L.stage.x + L.stage.w - 98}" y="${L.stage.y + 55}" text-anchor="middle" fill="${escapeXml(theme.badgeText)}" font-family="Outfit, system-ui, sans-serif" font-size="28" font-weight="800">${escapeXml(studioState.discPct + '% OFF')}</text>
  </g>` : ''}

  <!-- Layer 4: Live Editable Typography -->
  <g id="layer-typography">
    <text x="${L.copyX}" y="${L.badgeY}" fill="${escapeXml(accent)}" font-family="Outfit, system-ui, sans-serif" font-size="24" font-weight="700">${escapeXml(String(studioState.badgeText || '').toUpperCase())}</text>
    <text x="${L.copyX}" y="${L.titleY}" fill="${escapeXml(theme.textPrimary)}" font-family="Fraunces, Georgia, serif" font-size="${L.titleSize}" font-weight="600">
      ${lines.map((ln, idx) => `<tspan x="${L.copyX}" dy="${idx === 0 ? 0 : L.titleLH}">${escapeXml(ln)}</tspan>`).join('\n      ')}
    </text>
    <text x="${L.copyX}" y="${L.priceY}" fill="${escapeXml(accent)}" font-family="Outfit, system-ui, sans-serif" font-size="${L.priceSize}" font-weight="800">${escapeXml(studioState.priceText)}</text>
    ${studioState.mrpText ? `<text x="${L.copyX + 260}" y="${L.priceY - 12}" fill="${escapeXml(theme.textMuted)}" font-family="Outfit, system-ui, sans-serif" font-size="${Math.round(L.priceSize * 0.42)}" text-decoration="line-through">${escapeXml(studioState.mrpText)}</text>` : ''}
    <text x="${L.copyX}" y="${L.saveY}" fill="${escapeXml(theme.textSecondary)}" font-family="Outfit, system-ui, sans-serif" font-size="${studioState.format === 'story' ? 32 : 26}" font-weight="600">${escapeXml(studioState.savingsText)}</text>
    ${cardLine ? `<text x="${L.copyX}" y="${L.cardOfferY}" fill="${escapeXml(theme.textMuted)}" font-family="Outfit, system-ui, sans-serif" font-size="${studioState.format === 'story' ? 26 : 21}" font-weight="500">${escapeXml(cardLine)}</text>` : ''}
  </g>

  <!-- Layer 5: CTA Button & Brand Watermark -->
  <g id="layer-cta-brand">
    <rect x="${ctaX}" y="${L.ctaY}" width="${ctaW}" height="${L.ctaH}" rx="16" fill="${escapeXml(accent)}"/>
    <text x="${ctaX + ctaW / 2}" y="${L.ctaY + L.ctaH * 0.62}" text-anchor="middle" fill="#ffffff" font-family="Outfit, system-ui, sans-serif" font-size="${studioState.format === 'story' ? 32 : 25}" font-weight="700">${escapeXml(studioState.ctaText)}</text>
    ${studioState.showWatermark ? `<text x="${w / 2}" y="${L.footerY}" text-anchor="middle" fill="${escapeXml(theme.textMuted)}" font-family="Outfit, system-ui, sans-serif" font-size="${studioState.format === 'story' ? 24 : 20}" font-weight="500">bharatbazaro.com · Verified Amazon India Deals · Prices subject to change</text>` : ''}
  </g>
</svg>`;
  }

  function triggerDownload(blobOrUrl, filename) {
    const a = document.createElement('a');
    a.href = typeof blobOrUrl === 'string' ? blobOrUrl : URL.createObjectURL(blobOrUrl);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    if (typeof blobOrUrl !== 'string') {
      setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    }
  }

  function setStatusMessage(msg, isError) {
    const el = document.getElementById('psStatusMsg');
    if (!el) return;
    el.textContent = msg;
    el.style.color = isError ? '#fca5a5' : '#4ade80';
    el.style.display = 'block';
  }

  function bindControls() {
    const root = document.getElementById('dealPosterStudioSection');
    if (!root || root.dataset.bound) return;
    root.dataset.bound = '1';

    // Format buttons
    root.querySelectorAll('[data-ps-format]').forEach((btn) => {
      btn.addEventListener('click', () => {
        studioState.format = btn.getAttribute('data-ps-format') || 'square';
        root.querySelectorAll('[data-ps-format]').forEach((b) => b.classList.toggle('active', b === btn));
        drawCanvas();
      });
    });

    // Language buttons
    root.querySelectorAll('[data-ps-lang]').forEach((btn) => {
      btn.addEventListener('click', () => {
        studioState.lang = btn.getAttribute('data-ps-lang') || 'en';
        root.querySelectorAll('[data-ps-lang]').forEach((b) => b.classList.toggle('active', b === btn));
        applyLocaleDefaults(studioState.deal);
        syncInputsFromState();
        drawCanvas();
      });
    });

    // Theme select
    const themeSel = document.getElementById('psThemeSelect');
    if (themeSel) {
      themeSel.addEventListener('change', () => {
        studioState.theme = themeSel.value;
        const t = THEMES[studioState.theme] || THEMES.emerald;
        studioState.accentHex = t.defaultAccent;
        syncInputsFromState();
        drawCanvas();
      });
    }

    // Exact hex color picker
    const hexInput = document.getElementById('psAccentHexInput');
    if (hexInput) {
      hexInput.addEventListener('input', () => {
        studioState.accentHex = hexInput.value;
        const lbl = document.getElementById('psAccentHexLabel');
        if (lbl) lbl.textContent = hexInput.value.toUpperCase();
        drawCanvas();
      });
    }

    // Live editable layer text fields
    const wireText = (id, key) => {
      const node = document.getElementById(id);
      if (!node) return;
      node.addEventListener('input', () => {
        studioState[key] = node.value;
        drawCanvas();
      });
    };
    wireText('psBadgeInput', 'badgeText');
    wireText('psHeadlineInput', 'headline');
    wireText('psPriceInput', 'priceText');
    wireText('psMrpInput', 'mrpText');
    wireText('psCtaInput', 'ctaText');

    // Layer visibility toggles
    const wireToggle = (id, key) => {
      const node = document.getElementById(id);
      if (!node) return;
      node.addEventListener('change', () => {
        studioState[key] = Boolean(node.checked);
        drawCanvas();
      });
    };
    wireToggle('psLayerGlow', 'showGlow');
    wireToggle('psLayerBadge', 'showDiscountBadge');
    wireToggle('psLayerCardOffer', 'showCardOffer');
    wireToggle('psLayerWatermark', 'showWatermark');

    // Optional Custom Transparent PNG Cutout Upload
    const uploadInput = document.getElementById('psCutoutUpload');
    const resetCutoutBtn = document.getElementById('psResetCutoutBtn');
    if (uploadInput) {
      uploadInput.addEventListener('change', async () => {
        const file = uploadInput.files && uploadInput.files[0];
        if (!file) return;
        try {
          studioState.customCutoutDataUrl = await blobToDataUrl(file);
          if (resetCutoutBtn) resetCutoutBtn.style.display = 'inline-flex';
          await resolveProductImage(studioState.deal);
          setStatusMessage('Custom cutout applied to studio stage.', false);
        } catch {
          setStatusMessage('Could not load uploaded image file.', true);
        }
      });
    }
    if (resetCutoutBtn) {
      resetCutoutBtn.addEventListener('click', async () => {
        studioState.customCutoutDataUrl = '';
        if (uploadInput) uploadInput.value = '';
        resetCutoutBtn.style.display = 'none';
        await resolveProductImage(studioState.deal);
        setStatusMessage('Restored original Amazon product photo.', false);
      });
    }

    // 1-Click HD PNG Download
    const pngBtn = document.getElementById('psDownloadPngBtn');
    if (pngBtn) {
      pngBtn.addEventListener('click', () => {
        const canvas = document.getElementById('posterStudioCanvas');
        if (!canvas) return;
        const asin = (studioState.deal && studioState.deal.asin) || 'deal';
        try {
          canvas.toBlob((blob) => {
            if (!blob) {
              setStatusMessage('PNG export unavailable in this browser context. Use Download Editable SVG.', true);
              return;
            }
            triggerDownload(blob, `bharatbazaro-${asin}-${studioState.format}.png`);
            setStatusMessage(`Exported HD PNG (${FORMATS[studioState.format].w}×${FORMATS[studioState.format].h}) ready for WhatsApp/Telegram/IG.`, false);
          }, 'image/png');
        } catch {
          setStatusMessage('Cross-origin image blocked PNG export on static host. Upload a cutout or download the Editable SVG.', true);
        }
      });
    }

    // 1-Click Layered Editable SVG Download
    const svgBtn = document.getElementById('psDownloadSvgBtn');
    if (svgBtn) {
      svgBtn.addEventListener('click', () => {
        const asin = (studioState.deal && studioState.deal.asin) || 'deal';
        const svgMarkup = buildEditableSvgMarkup();
        const blob = new Blob([svgMarkup], { type: 'image/svg+xml;charset=utf-8' });
        triggerDownload(blob, `bharatbazaro-${asin}-${studioState.format}.svg`);
        setStatusMessage('Exported layered Editable SVG with live text nodes (open in Figma, Illustrator, or browser).', false);
      });
    }
  }

  function setDeal(deal) {
    if (!deal) return;
    studioState.deal = deal;
    applyLocaleDefaults(deal);
    bindControls();
    syncInputsFromState();
    drawCanvas();
    resolveProductImage(deal);
  }

  window.BBPosterStudio = {
    setDeal,
    redraw: drawCanvas,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bindControls);
  } else {
    bindControls();
  }
})();
