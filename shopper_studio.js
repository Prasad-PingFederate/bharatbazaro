/**
 * shopper_studio.js
 * Interactive Shopper Visual Commerce Toolkit for BharatBazaro.com
 * 100% Zero-API-Cost (works on Express, Vercel, and static GitHub Pages):
 *  1. Interactive "Preview in Your Room" Visualizer (Indian Kitchen, Living Room, Study Desk, or Custom Room Upload)
 *  2. Shopper-Facing 1-Tap "Share Deal Card" HD PNG Generator (Viral WhatsApp / Family Share Loop)
 *  3. Visual "Compare 2 Deals" Floating Tray + Side-by-Side Comparison Modal + VS Image Export
 */

(function () {
  'use strict';

  const AMAZON_TAG = 'dammaiprasad-21';
  const COMPARE_STORAGE_KEY = 'bb_compare_asins_v1';

  const ROOM_SCENES = [
    {
      id: 'kitchen',
      label: 'Indian Kitchen',
      src: '/src/assets/images/scene_indian_kitchen_1796751287170.webp',
      defaultX: 0.5,
      defaultY: 0.54,
      defaultScale: 0.9,
    },
    {
      id: 'living',
      label: 'Living Room',
      src: '/src/assets/images/scene_indian_living_room_1796751285665.webp',
      defaultX: 0.5,
      defaultY: 0.44,
      defaultScale: 0.86,
    },
    {
      id: 'desk',
      label: 'Study Desk',
      src: '/src/assets/images/scene_modern_desk_1796751289073.webp',
      defaultX: 0.54,
      defaultY: 0.48,
      defaultScale: 0.82,
    },
  ];

  const studio = {
    activeDeal: null,
    activeTab: 'room', // 'room' | 'card'
    sceneId: 'kitchen',
    customRoomUrl: '',
    posX: 0.5,
    posY: 0.52,
    scale: 0.9,
    blendMode: 'multiply', // 'multiply' | 'normal'
    lighting: 'natural', // 'natural' | 'warm' | 'crisp'
    cardLang: 'en', // 'en' | 'hi'
    cardTheme: 'dark', // 'dark' | 'light'
    dragging: false,
    compareAsins: [],
    imgCache: new Map(),
  };

  try {
    const saved = JSON.parse(localStorage.getItem(COMPARE_STORAGE_KEY) || '[]');
    if (Array.isArray(saved)) {
      studio.compareAsins = saved.filter(a => typeof a === 'string' && /^[A-Z0-9]{10}$/i.test(a)).slice(0, 2);
    }
  } catch (_) {}

  function saveCompareList() {
    try {
      localStorage.setItem(COMPARE_STORAGE_KEY, JSON.stringify(studio.compareAsins));
    } catch (_) {}
  }

  function escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function formatInr(val) {
    const n = Math.round(Number(val) || 0);
    return n > 0 ? '₹' + n.toLocaleString('en-IN') : 'Check price on Amazon';
  }

  // Amazon Associates: a scraped price may be shown only with its "as of" time
  // and only within 24h of the fetch. Older/unknown -> price fields zeroed so
  // every renderer below falls back to "Check price on Amazon".
  function priceEpochOf(d) {
    const pc = window.BBPriceCompliance;
    if (pc && typeof pc.priceEpoch === 'function') return pc.priceEpoch(d);
    return Math.max(0, Math.floor(Number(d && d.price_verified_at_epoch) || 0));
  }
  function asOfLabel(d) {
    const pc = window.BBPriceCompliance;
    if (pc && typeof pc.priceAsOfLabel === 'function') return pc.priceAsOfLabel(d);
    const ep = priceEpochOf(d);
    if (!ep) return '';
    const ist = new Date((ep + 5.5 * 3600) * 1000);
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return `${String(ist.getUTCDate()).padStart(2, '0')} ${months[ist.getUTCMonth()]}, ${String(ist.getUTCHours()).padStart(2, '0')}:${String(ist.getUTCMinutes()).padStart(2, '0')} IST`;
  }
  function maskStalePrice(d) {
    if (!d) return d;
    const ep = priceEpochOf(d);
    const age = Date.now() / 1000 - ep;
    const fresh = ep > 0 && age >= -600 && age <= 86400;
    if (fresh) return Object.assign({}, d, { _priceAsOf: asOfLabel(d) });
    return Object.assign({}, d, {
      effective_price: 0, list_price: 0, price: 0, mrp: 0,
      discount_pct: 0, effective_discount_pct: 0, savings_inr: 0,
      coupon_text: null, coupon_discount: 0, price_context: 'normal', is_loot: false, _priceAsOf: '',
    });
  }
  const PRICE_NOTE = 'Prices may change; the price on Amazon at time of purchase applies.';

  function cleanTitle(raw, maxLen = 78) {
    const s = String(raw || 'Amazon India Verified Deal').split('|')[0].replace(/\s+/g, ' ').trim();
    return s.length > maxLen ? s.slice(0, maxLen - 1).trim() + '…' : s;
  }

  function affiliateUrl(dealOrAsin, subtag) {
    const asin = typeof dealOrAsin === 'string' ? dealOrAsin : (dealOrAsin && dealOrAsin.asin) || '';
    if (asin && /^[A-Z0-9]{10}$/i.test(asin)) {
      return `https://www.amazon.in/dp/${asin.toUpperCase()}?tag=${AMAZON_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag || 'bb-studio')}`;
    }
    return `https://www.amazon.in/?tag=${AMAZON_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag || 'bb-studio')}`;
  }

  function getDealByAsin(asin) {
    return maskStalePrice(rawGetDealByAsin(asin));
  }

  function rawGetDealByAsin(asin) {
    if (!asin) return null;
    const norm = String(asin).trim().toUpperCase();
    if (typeof window.__bbGetDealByAsin === 'function') {
      const found = window.__bbGetDealByAsin(norm);
      if (found) return found;
    }
    // DOM fallback if live JSON hasn't hydrated yet
    const card = document.querySelector(`[data-asin="${norm}"]`);
    if (card) {
      const titleEl = card.querySelector('.card-title, .bb-hero-deal-title, a[title]');
      const imgEl = card.querySelector('img');
      const priceEl = card.querySelector('.effective-price, .bb-hero-deal-price');
      const mrpEl = card.querySelector('.original-mrp, .bb-hero-deal-mrp');
      const parsePrice = (el) => el ? Number(String(el.textContent || '').replace(/[^0-9.]/g, '')) || 0 : 0;
      const eff = parsePrice(priceEl);
      const mrp = parsePrice(mrpEl);
      return maskStalePrice({
        asin: norm,
        price_verified_at_epoch: Number(card.getAttribute('data-price-ts')) || 0,
        title: (titleEl && (titleEl.getAttribute('title') || titleEl.textContent)) || `Amazon Deal (${norm})`,
        image_url: (imgEl && imgEl.src) || '',
        effective_price: eff,
        mrp: mrp > eff ? mrp : 0,
        effective_discount_pct: mrp > eff ? Math.round(((mrp - eff) / mrp) * 100) : 0,
        brand: '',
        category: '',
      });
    }
    return null;
  }

  function getAllDeals() {
    if (typeof window.__bbGetAllDeals === 'function') {
      return (window.__bbGetAllDeals() || []).map(maskStalePrice);
    }
    return [];
  }

  function pickDefaultSceneForDeal(deal) {
    const text = `${deal?.category || ''} ${deal?.title || ''}`.toLowerCase();
    if (/kitchen|kettle|cookware|mixer|grinder|kadhai|fryer|tiffin|lunch|bottle|cooktop|blender|water purifier|induction/.test(text)) {
      return 'kitchen';
    }
    if (/earbud|headphone|mouse|keyboard|watch|smartwatch|laptop|charger|power bank|speaker|bulb|trimmer|ssd|camera|sony|boat/.test(text)) {
      return 'desk';
    }
    return 'living';
  }

  function trackInteraction(asin, action, channel) {
    if (!navigator.sendBeacon) return;
    try {
      const h = location.hostname;
      if (!window.BB_API_BASE && h !== 'localhost' && h !== '127.0.0.1') return; // static hosting: no /api
      navigator.sendBeacon((window.BB_API_BASE || '') + '/api/track-click', JSON.stringify({
        asin: asin || '',
        action,
        channel: channel || 'shopper_studio',
        timestamp: new Date().toISOString(),
      }));
    } catch (_) {}
  }

  function loadImageObj(src, cors) {
    return new Promise((resolve, reject) => {
      const img = new Image();
      if (cors) img.crossOrigin = 'anonymous';
      img.onload = () => (img.naturalWidth > 1 ? resolve(img) : reject(new Error('empty image')));
      img.onerror = reject;
      img.src = src;
    });
  }

  async function loadProductCanvasImage(rawUrl) {
    if (!rawUrl) return null;
    if (studio.imgCache.has(rawUrl)) return studio.imgCache.get(rawUrl);

    // 1. Try same-origin SSRF-safe proxy for clean canvas export
    const hasApi = !!window.BB_API_BASE || ['localhost', '127.0.0.1'].includes(location.hostname);
    if (hasApi && /^https:\/\/(m\.media-amazon\.com|images-eu\.ssl-images-amazon\.com|images-na\.ssl-images-amazon\.com|images-amazon\.com)\//i.test(rawUrl)) {
      try {
        const res = await fetch(`/api/img-proxy?url=${encodeURIComponent(rawUrl)}`);
        if (res.ok && (res.headers.get('content-type') || '').startsWith('image/')) {
          const blob = await res.blob();
          const url = URL.createObjectURL(blob);
          const img = await loadImageObj(url, false);
          studio.imgCache.set(rawUrl, img);
          return img;
        }
      } catch (_) {}
    }

    // 2. Fallback anonymous CORS load
    try {
      const img = await loadImageObj(rawUrl, true);
      studio.imgCache.set(rawUrl, img);
      return img;
    } catch (_) {}

    return null;
  }

  function drawRoundRect(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function wrapCanvasText(ctx, text, maxW, maxLines) {
    const words = String(text || '').split(/\s+/).filter(Boolean);
    if (!words.length) return [''];
    const lines = [];
    let cur = words[0];
    for (let i = 1; i < words.length; i++) {
      const test = cur + ' ' + words[i];
      if (ctx.measureText(test).width <= maxW) {
        cur = test;
      } else {
        lines.push(cur);
        cur = words[i];
        if (lines.length >= maxLines - 1) break;
      }
    }
    if (lines.length < maxLines) lines.push(cur);
    return lines;
  }

  function downloadCanvasPng(canvas, filename) {
    try {
      canvas.toBlob((blob) => {
        if (!blob) return;
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 4000);
      }, 'image/png');
      return true;
    } catch (_) {
      return false;
    }
  }

  // ── 1. BUILD PERSISTENT SHELL DOM (Studio Modal + Compare Tray + Compare Modal) ──
  function ensureShellMounted() {
    if (document.getElementById('bbShopperStudioModal')) return;

    const host = document.createElement('div');
    host.id = 'bbShopperStudioRoot';
    host.innerHTML = `
      <!-- Shopper Studio Modal: Room Visualizer + 1-Tap Share Deal Card -->
      <div id="bbShopperStudioModal" class="bb-studio-backdrop hidden" role="dialog" aria-modal="true" aria-labelledby="bbStudioModalTitle">
        <div class="bb-studio-dialog">
          <div class="bb-studio-head">
            <div>
              <div class="bb-studio-kicker" id="bbStudioKicker">Visual Commerce Studio</div>
              <h2 class="bb-studio-title" id="bbStudioModalTitle">Preview &amp; Share Deal</h2>
            </div>
            <button type="button" class="bb-studio-close" id="bbStudioCloseBtn" aria-label="Close Studio">✕</button>
          </div>

          <div class="bb-studio-tabs" role="tablist">
            <button type="button" class="bb-studio-tab active" data-studio-tab="room" role="tab" aria-selected="true">Preview in Your Room</button>
            <button type="button" class="bb-studio-tab" data-studio-tab="card" role="tab" aria-selected="false">Share Deal Card</button>
          </div>

          <!-- TAB 1: Interactive Room Visualizer -->
          <div id="bbStudioRoomPane" class="bb-studio-pane">
            <div class="bb-room-layout">
              <div class="bb-room-stage-col">
                <div class="bb-room-stage" id="bbRoomStage" title="Drag product to reposition">
                  <img id="bbRoomBgImg" src="/src/assets/images/scene_indian_kitchen_1796751287170.webp" alt="Room scene backdrop" class="bb-room-bg-img" width="1376" height="768" referrerpolicy="no-referrer">
                  <div class="bb-room-light-overlay" id="bbRoomLightOverlay"></div>
                  <div class="bb-room-product-wrap" id="bbRoomProductWrap" style="left:50%;top:54%;">
                    <div class="bb-room-shadow" aria-hidden="true"></div>
                    <img id="bbRoomProductImg" src="/fallback-deal.svg" alt="Product preview" class="bb-room-product-img blend-multiply" draggable="false" referrerpolicy="no-referrer">
                  </div>
                  <div class="bb-room-hint">Drag product to place · Adjust size &amp; lighting</div>
                </div>
              </div>

              <div class="bb-room-controls-col">
                <div class="bb-room-price-summary">
                  <div class="bb-room-deal-name" id="bbRoomDealName"></div>
                  <div class="bb-room-price-row">
                    <span class="bb-room-price" id="bbRoomDealPrice"></span>
                    <span class="bb-room-mrp" id="bbRoomDealMrp"></span>
                    <span class="bb-room-off" id="bbRoomDealOff"></span>
                  </div>
                  <div class="bb-room-net" id="bbRoomDealNet"></div>
                </div>

                <div class="bb-ctrl-group">
                  <span class="bb-ctrl-label">Choose Room Backdrop</span>
                  <div class="bb-scene-btns" id="bbSceneBtns">
                    ${ROOM_SCENES.map((s) => `<button type="button" class="bb-seg-pill ${s.id === 'kitchen' ? 'active' : ''}" data-scene-id="${s.id}">${s.label}</button>`).join('')}
                    <label class="bb-seg-pill bb-upload-pill">
                      Your Room Photo
                      <input type="file" id="bbCustomRoomInput" accept="image/*" style="display:none;">
                    </label>
                  </div>
                </div>

                <div class="bb-ctrl-group">
                  <div class="bb-ctrl-row-between">
                    <span class="bb-ctrl-label">Product Size</span>
                    <span class="bb-ctrl-val" id="bbRoomScaleVal">90%</span>
                  </div>
                  <input type="range" id="bbRoomScaleSlider" min="45" max="140" value="90" class="bb-range-input">
                </div>

                <div class="bb-ctrl-group">
                  <span class="bb-ctrl-label">Lighting &amp; Cutout Blend</span>
                  <div class="bb-scene-btns">
                    <button type="button" class="bb-seg-pill active" data-room-light="natural">Daylight</button>
                    <button type="button" class="bb-seg-pill" data-room-light="warm">Warm Lamp</button>
                    <button type="button" class="bb-seg-pill" data-room-light="crisp">Cool Studio</button>
                    <button type="button" class="bb-seg-pill active" id="bbBlendToggleBtn">Blend White BG: ON</button>
                  </div>
                </div>

                <div class="bb-studio-cta-stack">
                  <a id="bbRoomBuyBtn" href="#" target="_blank" rel="sponsored nofollow noopener" class="bb-studio-buy-primary">
                    Buy This Deal on Amazon ↗
                  </a>
                  <button type="button" id="bbSaveRoomPngBtn" class="bb-studio-btn-secondary">
                    Save Room Preview (PNG)
                  </button>
                </div>
                <p id="bbRoomFeedback" class="bb-studio-feedback" aria-live="polite"></p>
              </div>
            </div>
          </div>

          <!-- TAB 2: Shopper 1-Tap Deal Share Card -->
          <div id="bbStudioCardPane" class="bb-studio-pane hidden">
            <div class="bb-card-studio-layout">
              <div class="bb-card-canvas-wrap">
                <canvas id="bbShopperCardCanvas" width="1080" height="1080" aria-label="Shareable Deal Card Preview"></canvas>
              </div>
              <div class="bb-card-controls-col">
                <p class="bb-card-intro">Share a clean, verified price-drop card with family or WhatsApp groups so they can check the exact discount before stock sells out.</p>

                <div class="bb-ctrl-group">
                  <span class="bb-ctrl-label">Card Language</span>
                  <div class="bb-scene-btns">
                    <button type="button" class="bb-seg-pill active" data-card-lang="en">English</button>
                    <button type="button" class="bb-seg-pill" data-card-lang="hi">Hindi / Hinglish</button>
                  </div>
                </div>

                <div class="bb-ctrl-group">
                  <span class="bb-ctrl-label">Card Style</span>
                  <div class="bb-scene-btns">
                    <button type="button" class="bb-seg-pill active" data-card-theme="dark">Night Emerald</button>
                    <button type="button" class="bb-seg-pill" data-card-theme="light">Studio Light</button>
                  </div>
                </div>

                <div class="bb-studio-cta-stack">
                  <button type="button" id="bbShareCardWaBtn" class="bb-studio-buy-primary">
                    Send on WhatsApp with Link ↗
                  </button>
                  <button type="button" id="bbDownloadCardBtn" class="bb-studio-btn-secondary">
                    Download Deal Card (PNG)
                  </button>
                  <a id="bbCardBuyBtn" href="#" target="_blank" rel="sponsored nofollow noopener" class="bb-studio-btn-ghost">
                    Open Deal on Amazon ↗
                  </a>
                </div>
                <p id="bbCardFeedback" class="bb-studio-feedback" aria-live="polite"></p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Floating Compare 2 Deals Tray (Only visible when 1 or 2 deals selected) -->
      <aside id="bbCompareTray" class="bb-compare-tray hidden" aria-label="Compare Deals Tray">
        <div class="bb-compare-tray-inner">
          <div class="bb-compare-slots" id="bbCompareTraySlots"></div>
          <div class="bb-compare-tray-actions">
            <button type="button" id="bbOpenCompareBtn" class="bb-compare-go-btn">Compare Now →</button>
            <button type="button" id="bbClearCompareBtn" class="bb-compare-clear-btn" title="Clear comparison">Clear</button>
          </div>
        </div>
      </aside>

      <!-- Visual Side-by-Side 2-Deal Comparison Modal -->
      <div id="bbCompareModal" class="bb-studio-backdrop hidden" role="dialog" aria-modal="true" aria-labelledby="bbCompareModalTitle">
        <div class="bb-studio-dialog bb-compare-dialog">
          <div class="bb-studio-head">
            <div>
              <div class="bb-studio-kicker">Side-by-Side Value Check</div>
              <h2 class="bb-studio-title" id="bbCompareModalTitle">Compare Two Verified Deals</h2>
            </div>
            <button type="button" class="bb-studio-close" id="bbCompareCloseBtn" aria-label="Close Comparison">✕</button>
          </div>

          <div id="bbCompareBody" class="bb-compare-body"></div>

          <div class="bb-compare-footer">
            <button type="button" id="bbCompareDownloadVsBtn" class="bb-studio-btn-secondary">Download VS Image (PNG)</button>
            <button type="button" id="bbCompareAskWaBtn" class="bb-studio-buy-primary">Ask Friends on WhatsApp ↗</button>
          </div>
          <p id="bbCompareFeedback" class="bb-studio-feedback" style="padding:0 20px 14px;" aria-live="polite"></p>
        </div>
      </div>
    `;
    document.body.appendChild(host);
    bindShellEvents();
  }

  // ── 2. STUDIO MODAL LOGIC (Room Visualizer + Share Card) ──
  function setActiveStudioTab(tab) {
    studio.activeTab = tab === 'card' ? 'card' : 'room';
    document.querySelectorAll('[data-studio-tab]').forEach((b) => {
      const isAct = b.getAttribute('data-studio-tab') === studio.activeTab;
      b.classList.toggle('active', isAct);
      b.setAttribute('aria-selected', String(isAct));
    });
    const roomPane = document.getElementById('bbStudioRoomPane');
    const cardPane = document.getElementById('bbStudioCardPane');
    if (roomPane) roomPane.classList.toggle('hidden', studio.activeTab !== 'room');
    if (cardPane) cardPane.classList.toggle('hidden', studio.activeTab !== 'card');
    if (studio.activeTab === 'card' && studio.activeDeal) {
      renderShopperShareCard(studio.activeDeal);
    }
  }

  function applyRoomVisualTransforms() {
    const wrap = document.getElementById('bbRoomProductWrap');
    const img = document.getElementById('bbRoomProductImg');
    const overlay = document.getElementById('bbRoomLightOverlay');
    const scaleVal = document.getElementById('bbRoomScaleVal');
    const slider = document.getElementById('bbRoomScaleSlider');

    if (wrap) {
      wrap.style.left = `${Math.round(studio.posX * 100)}%`;
      wrap.style.top = `${Math.round(studio.posY * 100)}%`;
      wrap.style.transform = `translate(-50%, -50%) scale(${studio.scale})`;
    }
    if (img) {
      img.classList.toggle('blend-multiply', studio.blendMode === 'multiply');
      if (studio.lighting === 'warm') {
        img.style.filter = 'sepia(0.14) saturate(1.08) brightness(0.98) contrast(1.03)';
      } else if (studio.lighting === 'crisp') {
        img.style.filter = 'brightness(1.04) contrast(1.06) saturate(1.02)';
      } else {
        img.style.filter = 'brightness(0.99) contrast(1.02)';
      }
    }
    if (overlay) {
      overlay.className = `bb-room-light-overlay light-${studio.lighting}`;
    }
    if (scaleVal) scaleVal.textContent = `${Math.round(studio.scale * 100)}%`;
    if (slider) slider.value = String(Math.round(studio.scale * 100));
  }

  function selectRoomScene(sceneId) {
    const found = ROOM_SCENES.find(s => s.id === sceneId) || ROOM_SCENES[0];
    studio.sceneId = found.id;
    studio.customRoomUrl = '';
    studio.posX = found.defaultX;
    studio.posY = found.defaultY;
    studio.scale = found.defaultScale;

    const bg = document.getElementById('bbRoomBgImg');
    if (bg) bg.src = found.src;

    document.querySelectorAll('[data-scene-id]').forEach((b) => {
      b.classList.toggle('active', b.getAttribute('data-scene-id') === found.id);
    });
    applyRoomVisualTransforms();
  }

  function openStudioModal(asin, initialTab) {
    ensureShellMounted();
    const deal = getDealByAsin(asin);
    if (!deal) return;
    studio.activeDeal = deal;

    const eff = Number(deal.effective_price || deal.list_price) || 0;
    const mrp = deal.mrp_verified !== false && deal.mrp && deal.mrp > eff ? Number(deal.mrp) : 0;
    const disc = mrp > eff ? Math.round(deal.effective_discount_pct || deal.discount_pct || ((mrp - eff) / mrp) * 100) : 0;
    const net = eff > 0 ? Math.round(eff * 0.95) : 0;

    const titleEl = document.getElementById('bbStudioModalTitle');
    const kickerEl = document.getElementById('bbStudioKicker');
    const nameEl = document.getElementById('bbRoomDealName');
    const priceEl = document.getElementById('bbRoomDealPrice');
    const mrpEl = document.getElementById('bbRoomDealMrp');
    const offEl = document.getElementById('bbRoomDealOff');
    const netEl = document.getElementById('bbRoomDealNet');
    const prodImg = document.getElementById('bbRoomProductImg');
    const roomBuy = document.getElementById('bbRoomBuyBtn');
    const cardBuy = document.getElementById('bbCardBuyBtn');
    const roomFb = document.getElementById('bbRoomFeedback');
    const cardFb = document.getElementById('bbCardFeedback');

    if (kickerEl) kickerEl.textContent = `${deal.brand || 'Amazon India'} · ASIN ${deal.asin}`;
    if (titleEl) titleEl.textContent = cleanTitle(deal.title, 62);
    if (nameEl) nameEl.textContent = cleanTitle(deal.title, 92);
    if (priceEl) priceEl.textContent = formatInr(eff);
    if (mrpEl) {
      mrpEl.textContent = mrp > eff ? formatInr(mrp) : '';
      mrpEl.style.display = mrp > eff ? '' : 'none';
    }
    if (offEl) {
      offEl.textContent = disc > 0 ? `${disc}% OFF` : '';
      offEl.style.display = disc > 0 ? '' : 'none';
    }
    if (netEl) {
      netEl.textContent = net > 0
        ? `Price as of ${deal._priceAsOf}. ${PRICE_NOTE}`
        : 'Prices on Amazon change often; see the current price there.';
    }
    if (prodImg) prodImg.src = deal.image_url || '/fallback-deal.svg';
    if (roomBuy) roomBuy.href = affiliateUrl(deal, 'bb-room-preview');
    if (cardBuy) cardBuy.href = affiliateUrl(deal, 'bb-shopper-card');
    if (roomFb) roomFb.textContent = '';
    if (cardFb) cardFb.textContent = '';

    selectRoomScene(pickDefaultSceneForDeal(deal));
    setActiveStudioTab(initialTab || 'room');

    const modal = document.getElementById('bbShopperStudioModal');
    if (modal) modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    trackInteraction(deal.asin, initialTab === 'card' ? 'open_share_card' : 'open_room_preview', 'shopper_studio');
  }

  function closeStudioModal() {
    const modal = document.getElementById('bbShopperStudioModal');
    if (modal) modal.classList.add('hidden');
    document.body.style.overflow = '';
  }

  async function saveRoomCompositePng() {
    const deal = studio.activeDeal;
    if (!deal) return;
    const fb = document.getElementById('bbRoomFeedback');
    const canvas = document.createElement('canvas');
    canvas.width = 1280;
    canvas.height = 720;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    try {
      const bgSrc = studio.customRoomUrl || (ROOM_SCENES.find(s => s.id === studio.sceneId) || ROOM_SCENES[0]).src;
      const bgImg = await loadImageObj(bgSrc, true);
      ctx.drawImage(bgImg, 0, 0, canvas.width, canvas.height);

      // Lighting tint
      if (studio.lighting === 'warm') {
        ctx.fillStyle = 'rgba(245, 158, 11, 0.12)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      } else if (studio.lighting === 'crisp') {
        ctx.fillStyle = 'rgba(56, 189, 248, 0.08)';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      }

      const prodImg = await loadProductCanvasImage(deal.image_url);
      if (prodImg) {
        const baseBox = 300 * studio.scale;
        const ratio = Math.min(baseBox / prodImg.naturalWidth, baseBox / prodImg.naturalHeight);
        const dw = prodImg.naturalWidth * ratio;
        const dh = prodImg.naturalHeight * ratio;
        const cx = studio.posX * canvas.width;
        const cy = studio.posY * canvas.height;

        // Soft ground contact shadow
        ctx.save();
        const sh = ctx.createRadialGradient(cx, cy + dh * 0.48, 10, cx, cy + dh * 0.48, dw * 0.52);
        sh.addColorStop(0, 'rgba(0,0,0,0.42)');
        sh.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.fillStyle = sh;
        ctx.beginPath();
        ctx.ellipse(cx, cy + dh * 0.48, dw * 0.5, Math.max(16, dh * 0.12), 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();

        ctx.save();
        if (studio.blendMode === 'multiply') ctx.globalCompositeOperation = 'multiply';
        ctx.drawImage(prodImg, cx - dw / 2, cy - dh / 2, dw, dh);
        ctx.restore();
      }

      // Clean price tag footer overlay
      const eff = Number(deal.effective_price || deal.list_price) || 0;
      const barH = 74;
      // Exported image outlives the 24h window: never bake a price into it.
      ctx.fillStyle = 'rgba(11, 17, 32, 0.88)';
      ctx.fillRect(0, canvas.height - barH, canvas.width, barH);
      ctx.fillStyle = '#34d399';
      ctx.font = '700 28px Outfit, system-ui, sans-serif';
      ctx.fillText(eff > 0 ? 'See price ↗' : 'Check price', 28, canvas.height - 26);
      ctx.fillStyle = '#f8fafc';
      ctx.font = '500 22px Outfit, system-ui, sans-serif';
      ctx.fillText(cleanTitle(deal.title, 62), 185, canvas.height - 28);
      ctx.fillStyle = '#94a3b8';
      ctx.font = '600 18px Outfit, system-ui, sans-serif';
      const wm = 'bharatbazaro.com';
      ctx.fillText(wm, canvas.width - ctx.measureText(wm).width - 28, canvas.height - 28);

      const ok = downloadCanvasPng(canvas, `bharatbazaro-room-${deal.asin}.png`);
      if (fb) fb.textContent = ok ? 'Room preview downloaded — share it with family before buying!' : 'Could not export preview image.';
    } catch (_) {
      if (fb) fb.textContent = 'Preview export unavailable for this image source.';
    }
  }

  async function renderShopperShareCard(deal) {
    const canvas = document.getElementById('bbShopperCardCanvas');
    if (!canvas || !deal) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const w = 1080;
    const h = 1080;
    canvas.width = w;
    canvas.height = h;

    const isDark = studio.cardTheme !== 'light';
    const isHi = studio.cardLang === 'hi';
    const bgTop = isDark ? '#0b1120' : '#f8fafc';
    const bgBot = isDark ? '#142038' : '#eef2f6';
    const accent = isDark ? '#10b981' : '#059669';
    const ink = isDark ? '#f8fafc' : '#0f172a';
    const subInk = isDark ? '#cbd5e1' : '#334155';
    const muted = isDark ? '#94a3b8' : '#64748b';

    const grad = ctx.createLinearGradient(0, 0, w, h);
    grad.addColorStop(0, bgTop);
    grad.addColorStop(1, bgBot);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, h);

    // Subtle accent glow
    const glow = ctx.createRadialGradient(260, 220, 30, 260, 220, 620);
    glow.addColorStop(0, isDark ? 'rgba(16, 185, 129, 0.2)' : 'rgba(5, 150, 105, 0.1)');
    glow.addColorStop(1, 'rgba(16, 185, 129, 0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, w, h);

    // Top bar
    ctx.fillStyle = accent;
    ctx.font = '700 26px Outfit, system-ui, sans-serif';
    ctx.fillText('BHARATBAZARO.COM', 56, 72);
    ctx.fillStyle = muted;
    ctx.font = '500 22px Outfit, system-ui, sans-serif';
    const rightHdr = isHi ? 'वेरिफाइड Amazon India ऑफर' : 'Verified Amazon India Deal';
    ctx.fillText(rightHdr, w - 56 - ctx.measureText(rightHdr).width, 72);

    ctx.strokeStyle = isDark ? 'rgba(148,163,184,0.22)' : 'rgba(15,23,42,0.12)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(56, 98);
    ctx.lineTo(w - 56, 98);
    ctx.stroke();

    // Porcelain product stage
    const sx = 56;
    const sy = 132;
    const sw = 440;
    const sh = 510;
    ctx.save();
    drawRoundRect(ctx, sx, sy, sw, sh, 28);
    const stGrad = ctx.createRadialGradient(sx + sw / 2, sy + sh * 0.42, 24, sx + sw / 2, sy + sh / 2, 320);
    stGrad.addColorStop(0, '#ffffff');
    stGrad.addColorStop(1, '#f4f0e7');
    ctx.fillStyle = stGrad;
    ctx.fill();
    ctx.strokeStyle = isDark ? 'rgba(148,163,184,0.25)' : 'rgba(15,23,42,0.12)';
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.clip();

    const prodImg = await loadProductCanvasImage(deal.image_url);
    if (prodImg) {
      const pad = 34;
      const sc = Math.min((sw - pad * 2) / prodImg.naturalWidth, (sh - pad * 2) / prodImg.naturalHeight);
      const dw = prodImg.naturalWidth * sc;
      const dh = prodImg.naturalHeight * sc;
      ctx.drawImage(prodImg, sx + (sw - dw) / 2, sy + (sh - dh) / 2, dw, dh);
    }
    ctx.restore();

    const eff = Number(deal.effective_price || deal.list_price) || 0;
    const mrp = deal.mrp_verified !== false && deal.mrp && deal.mrp > eff ? Number(deal.mrp) : 0;
    const disc = mrp > eff ? Math.round(deal.effective_discount_pct || deal.discount_pct || ((mrp - eff) / mrp) * 100) : 0;
    const saveAmt = mrp > eff ? Math.max(0, mrp - eff) : 0;

    if (disc > 0) {
      const bTxt = `${disc}% OFF`;
      ctx.font = '800 30px Outfit, system-ui, sans-serif';
      const bw = ctx.measureText(bTxt).width + 36;
      drawRoundRect(ctx, sx + sw - bw - 16, sy + 16, bw, 52, 12);
      ctx.fillStyle = '#dc2626';
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      ctx.fillText(bTxt, sx + sw - bw + 2, sy + 52);
    }

    // Right column copy
    const cx = 532;
    const cw = w - cx - 56;
    ctx.fillStyle = accent;
    ctx.font = '700 23px Outfit, system-ui, sans-serif';
    ctx.fillText(isHi ? 'आज की वेरिफाइड कीमत' : 'VERIFIED PRICE DROP', cx, 164);

    ctx.fillStyle = ink;
    ctx.font = '600 38px Fraunces, Georgia, serif';
    const lines = wrapCanvasText(ctx, cleanTitle(deal.title, 84), cw, 4);
    lines.forEach((ln, i) => ctx.fillText(ln, cx, 224 + i * 50));

    ctx.fillStyle = accent;
    ctx.font = '800 84px Outfit, system-ui, sans-serif';
    const pTxt = formatInr(eff);
    ctx.fillText(pTxt, cx, 504);

    if (mrp > eff) {
      const pw = ctx.measureText(pTxt).width;
      const mTxt = formatInr(mrp);
      ctx.fillStyle = muted;
      ctx.font = '500 34px Outfit, system-ui, sans-serif';
      const mx = cx + pw + 18;
      const my = 492;
      ctx.fillText(mTxt, mx, my);
      ctx.strokeStyle = muted;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(mx - 2, my - 11);
      ctx.lineTo(mx + ctx.measureText(mTxt).width + 2, my - 11);
      ctx.stroke();
    }

    ctx.fillStyle = subInk;
    ctx.font = '600 26px Outfit, system-ui, sans-serif';
    const savLine = saveAmt > 0
      ? (isHi ? `सीधी बचत ${formatInr(saveAmt)}` : `You save ${formatInr(saveAmt)} below MRP`)
      : (isHi ? 'सीमित समय का ऑफर' : 'Verified live price drop');
    ctx.fillText(savLine, cx, 562);

    if (eff > 0) {
      ctx.fillStyle = muted;
      ctx.font = '500 21px Outfit, system-ui, sans-serif';
      const netLine = isHi
        ? `Amazon Pay ICICI कार्ड: नेट ${formatInr(Math.round(eff * 0.95))}`
        : `Extra 5% w/ Amazon Pay ICICI · Net ${formatInr(Math.round(eff * 0.95))}`;
      ctx.fillText(netLine, cx, 608);
    }

    // Bottom CTA bar
    drawRoundRect(ctx, 56, 710, w - 112, 92, 16);
    ctx.fillStyle = accent;
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.font = '700 30px Outfit, system-ui, sans-serif';
    const ctaTxt = isHi ? 'Amazon India पर अभी देखें · bharatbazaro.com' : 'Grab This Verified Deal on Amazon · bharatbazaro.com';
    ctx.fillText(ctaTxt, (w - ctx.measureText(ctaTxt).width) / 2, 767);

    // Footer note
    ctx.fillStyle = muted;
    ctx.font = '500 21px Outfit, system-ui, sans-serif';
    const foot = deal._priceAsOf
      ? `Price as of ${deal._priceAsOf} · may change; Amazon's price at purchase applies`
      : 'Check the current price on Amazon · bharatbazaro.com';
    ctx.fillText(foot, (w - ctx.measureText(foot).width) / 2, h - 46);
  }

  // ── 3. COMPARE 2 DEALS TRAY + VISUAL VS MODAL ──
  function toggleCompareAsin(asin) {
    if (!asin) return;
    ensureShellMounted();
    const norm = String(asin).trim().toUpperCase();
    const idx = studio.compareAsins.indexOf(norm);
    if (idx >= 0) {
      studio.compareAsins.splice(idx, 1);
    } else {
      if (studio.compareAsins.length >= 2) {
        studio.compareAsins.shift();
      }
      studio.compareAsins.push(norm);
    }
    saveCompareList();
    syncCompareButtons();
    renderCompareTray();
  }

  function syncCompareButtons() {
    const activeSet = new Set(studio.compareAsins);
    document.querySelectorAll('.btn-toggle-compare[data-asin]').forEach((btn) => {
      const a = String(btn.getAttribute('data-asin') || '').toUpperCase();
      const isOn = activeSet.has(a);
      btn.classList.toggle('is-comparing', isOn);
      btn.textContent = isOn ? '✓ Comparing' : '+ Compare';
      btn.setAttribute('aria-pressed', String(isOn));
    });
  }

  function findSuggestedRival(baseDeal) {
    const pool = getAllDeals().filter(d => d && d.asin && d.asin !== baseDeal.asin && !d.expired && !d.price_spiked && (d.effective_price || 0) > 0);
    if (!pool.length) return null;
    const sameCat = pool.filter(d => d.category && baseDeal.category && d.category === baseDeal.category);
    const list = sameCat.length ? sameCat : pool;
    const basePrice = Number(baseDeal.effective_price || baseDeal.list_price) || 1000;
    return list.sort((a, b) => Math.abs((a.effective_price || 0) - basePrice) - Math.abs((b.effective_price || 0) - basePrice))[0] || null;
  }

  function renderCompareTray() {
    const tray = document.getElementById('bbCompareTray');
    const slots = document.getElementById('bbCompareTraySlots');
    const goBtn = document.getElementById('bbOpenCompareBtn');
    if (!tray || !slots || !goBtn) return;

    if (!studio.compareAsins.length) {
      tray.classList.add('hidden');
      return;
    }

    tray.classList.remove('hidden');
    const items = studio.compareAsins.map(getDealByAsin).filter(Boolean);
    const slotHtml = items.map((d) => `
      <div class="bb-compare-chip">
        <img src="${escapeHtml(d.image_url)}" alt="" class="bb-compare-chip-img" referrerpolicy="no-referrer">
        <div class="bb-compare-chip-meta">
          <span class="bb-compare-chip-title">${escapeHtml(cleanTitle(d.title, 26))}</span>
          <span class="bb-compare-chip-price">${escapeHtml(formatInr(d.effective_price || d.list_price))}</span>
        </div>
        <button type="button" class="bb-compare-chip-rm" data-remove-compare="${escapeHtml(d.asin)}" aria-label="Remove">✕</button>
      </div>
    `).join('');

    const emptyHint = items.length === 1
      ? `<div class="bb-compare-empty-slot">Pick 1 more deal or auto-match rival</div>`
      : '';

    slots.innerHTML = slotHtml + emptyHint;
    goBtn.textContent = items.length >= 2 ? 'Compare 2 Deals →' : 'Auto-Match & Compare →';

    slots.querySelectorAll('[data-remove-compare]').forEach((b) => {
      b.addEventListener('click', () => toggleCompareAsin(b.getAttribute('data-remove-compare')));
    });
  }

  function getComparePair() {
    const pair = studio.compareAsins.map(getDealByAsin).filter(Boolean);
    if (pair.length === 1) {
      const rival = findSuggestedRival(pair[0]);
      if (rival) {
        studio.compareAsins = [pair[0].asin, rival.asin];
        saveCompareList();
        syncCompareButtons();
        renderCompareTray();
        return [pair[0], rival];
      }
    }
    return pair.slice(0, 2);
  }

  function scoreForCompare(d) {
    const eff = Number(d.effective_price || d.list_price) || 0;
    const mrp = d.mrp_verified !== false && d.mrp > eff ? Number(d.mrp) : 0;
    const disc = mrp > eff ? Math.round(d.effective_discount_pct || d.discount_pct || ((mrp - eff) / mrp) * 100) : 0;
    const rating = Number(d.rating) || 4.0;
    return disc * 1.4 + rating * 10 + (d.brand_tier === 'tier1' ? 8 : 0);
  }

  function openCompareModal() {
    ensureShellMounted();
    const pair = getComparePair();
    if (pair.length < 2) return;

    const [a, b] = pair;
    const scoreA = scoreForCompare(a);
    const scoreB = scoreForCompare(b);
    const winnerIdx = scoreA >= scoreB ? 0 : 1;

    const renderCol = (d, idx, tagSuffix) => {
      const eff = Number(d.effective_price || d.list_price) || 0;
      const mrp = d.mrp_verified !== false && d.mrp > eff ? Number(d.mrp) : 0;
      const disc = mrp > eff ? Math.round(d.effective_discount_pct || d.discount_pct || ((mrp - eff) / mrp) * 100) : 0;
      const sav = mrp > eff ? Math.max(0, mrp - eff) : 0;
      const net = eff > 0 ? Math.round(eff * 0.95) : 0;
      const isWin = idx === winnerIdx;
      return `
        <div class="bb-cmp-card ${isWin ? 'is-winner' : ''}">
          <div class="bb-cmp-kicker">
            <span>Option ${idx === 0 ? 'A' : 'B'}</span>
            ${isWin ? '<span class="bb-cmp-win-tag">Best Value Pick</span>' : ''}
          </div>
          <a href="${escapeHtml(affiliateUrl(d, tagSuffix))}" target="_blank" rel="sponsored nofollow noopener" class="bb-cmp-stage">
            <img src="${escapeHtml(d.image_url)}" alt="${escapeHtml(d.title)}" referrerpolicy="no-referrer">
          </a>
          <a href="${escapeHtml(affiliateUrl(d, tagSuffix))}" target="_blank" rel="sponsored nofollow noopener" class="bb-cmp-title">${escapeHtml(cleanTitle(d.title, 74))}</a>
          <div class="bb-cmp-metrics">
            <div class="bb-cmp-row"><span>Deal Price</span><strong class="bb-cmp-price">${escapeHtml(formatInr(eff))}</strong></div>
            <div class="bb-cmp-row"><span>MRP / Savings</span><span>${mrp > eff ? `${escapeHtml(formatInr(mrp))} · Save ${escapeHtml(formatInr(sav))}` : 'See Amazon'}</span></div>
            <div class="bb-cmp-row"><span>Discount</span><strong>${disc > 0 ? `${disc}% OFF` : '—'}</strong></div>
            <div class="bb-cmp-row"><span>Amazon Pay 5% Net</span><strong>${escapeHtml(formatInr(net))}</strong></div>
            <div class="bb-cmp-row"><span>Rating</span><span>${d.rating ? `${d.rating}★` : 'Verified Seller'}</span></div>
          </div>
          <a href="${escapeHtml(affiliateUrl(d, tagSuffix))}" target="_blank" rel="sponsored nofollow noopener" class="bb-studio-buy-primary" style="margin-top:auto;">
            ${isWin ? 'Buy Best Value on Amazon ↗' : `Buy Option ${idx === 0 ? 'A' : 'B'} on Amazon ↗`}
          </a>
        </div>
      `;
    };

    const body = document.getElementById('bbCompareBody');
    if (body) {
      body.innerHTML = `<div class="bb-cmp-grid">${renderCol(a, 0, 'bb-compare-a')}${renderCol(b, 1, 'bb-compare-b')}</div>`;
    }
    const fb = document.getElementById('bbCompareFeedback');
    if (fb) fb.textContent = '';

    const modal = document.getElementById('bbCompareModal');
    if (modal) modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
    trackInteraction(`${a.asin}_vs_${b.asin}`, 'open_compare_modal', 'shopper_studio');
  }

  function closeCompareModal() {
    const modal = document.getElementById('bbCompareModal');
    if (modal) modal.classList.add('hidden');
    document.body.style.overflow = '';
  }

  async function downloadCompareVsPng() {
    const pair = getComparePair();
    if (pair.length < 2) return;
    const [a, b] = pair;
    const fb = document.getElementById('bbCompareFeedback');

    const canvas = document.createElement('canvas');
    canvas.width = 1200;
    canvas.height = 720;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const grad = ctx.createLinearGradient(0, 0, 1200, 720);
    grad.addColorStop(0, '#0b1120');
    grad.addColorStop(1, '#152238');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1200, 720);

    ctx.fillStyle = '#34d399';
    ctx.font = '700 24px Outfit, system-ui, sans-serif';
    ctx.fillText('BHARATBAZARO · DEAL COMPARISON', 48, 56);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '500 20px Outfit, system-ui, sans-serif';
    const ask = 'Which one would you pick?';
    ctx.fillText(ask, 1200 - 48 - ctx.measureText(ask).width, 56);

    const drawHalf = async (d, x, label) => {
      const w = 524;
      drawRoundRect(ctx, x, 86, w, 568, 20);
      ctx.fillStyle = 'rgba(21, 31, 50, 0.92)';
      ctx.fill();
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.24)';
      ctx.lineWidth = 2;
      ctx.stroke();

      // Stage
      drawRoundRect(ctx, x + 24, 110, w - 48, 250, 14);
      ctx.fillStyle = '#f8f6f0';
      ctx.fill();
      const img = await loadProductCanvasImage(d.image_url);
      if (img) {
        const sc = Math.min((w - 96) / img.naturalWidth, 210 / img.naturalHeight);
        const dw = img.naturalWidth * sc;
        const dh = img.naturalHeight * sc;
        ctx.drawImage(img, x + (w - dw) / 2, 110 + (250 - dh) / 2, dw, dh);
      }

      ctx.fillStyle = '#34d399';
      ctx.font = '700 18px Outfit, system-ui, sans-serif';
      ctx.fillText(label, x + 24, 394);

      ctx.fillStyle = '#f8fafc';
      ctx.font = '600 26px Fraunces, Georgia, serif';
      const lines = wrapCanvasText(ctx, cleanTitle(d.title, 66), w - 48, 2);
      lines.forEach((ln, i) => ctx.fillText(ln, x + 24, 434 + i * 34));

      const eff = Number(d.effective_price || d.list_price) || 0;
      const mrp = d.mrp_verified !== false && d.mrp > eff ? Number(d.mrp) : 0;
      const disc = mrp > eff ? Math.round(d.effective_discount_pct || d.discount_pct || ((mrp - eff) / mrp) * 100) : 0;

      ctx.fillStyle = '#34d399';
      ctx.font = '800 54px Outfit, system-ui, sans-serif';
      ctx.fillText(formatInr(eff), x + 24, 560);

      if (disc > 0) {
        ctx.fillStyle = '#fbbf24';
        ctx.font = '700 24px Outfit, system-ui, sans-serif';
        ctx.fillText(`${disc}% OFF · MRP ${formatInr(mrp)}`, x + 24, 602);
      }
      ctx.fillStyle = '#94a3b8';
      ctx.font = '500 20px Outfit, system-ui, sans-serif';
      ctx.fillText(`Amazon Pay ICICI Net: ${formatInr(Math.round(eff * 0.95))}`, x + 24, 634);
    };

    await drawHalf(a, 48, 'OPTION A');
    await drawHalf(b, 628, 'OPTION B');

    // Center VS badge
    ctx.beginPath();
    ctx.arc(600, 340, 34, 0, Math.PI * 2);
    ctx.fillStyle = '#059669';
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.font = '800 24px Outfit, system-ui, sans-serif';
    ctx.fillText('VS', 583, 349);

    ctx.fillStyle = '#94a3b8';
    ctx.font = '500 18px Outfit, system-ui, sans-serif';
    const foot = 'Compare live Amazon India drops at bharatbazaro.com';
    ctx.fillText(foot, (1200 - ctx.measureText(foot).width) / 2, 692);

    const ok = downloadCanvasPng(canvas, `bharatbazaro-compare-${a.asin}-vs-${b.asin}.png`);
    if (fb) fb.textContent = ok ? 'VS Comparison card saved — drop it in your WhatsApp group!' : 'Could not export image.';
  }

  // ── 4. BIND INTERACTIVE EVENTS ──
  function bindShellEvents() {
    document.getElementById('bbStudioCloseBtn')?.addEventListener('click', closeStudioModal);
    document.getElementById('bbCompareCloseBtn')?.addEventListener('click', closeCompareModal);

    document.getElementById('bbShopperStudioModal')?.addEventListener('click', (e) => {
      if (e.target.id === 'bbShopperStudioModal') closeStudioModal();
    });
    document.getElementById('bbCompareModal')?.addEventListener('click', (e) => {
      if (e.target.id === 'bbCompareModal') closeCompareModal();
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeStudioModal();
        closeCompareModal();
      }
    });

    // Tab switching
    document.querySelectorAll('[data-studio-tab]').forEach((btn) => {
      btn.addEventListener('click', () => setActiveStudioTab(btn.getAttribute('data-studio-tab')));
    });

    // Scene switching
    document.querySelectorAll('[data-scene-id]').forEach((btn) => {
      btn.addEventListener('click', () => selectRoomScene(btn.getAttribute('data-scene-id')));
    });

    // Custom Room Photo Upload
    document.getElementById('bbCustomRoomInput')?.addEventListener('change', (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        studio.customRoomUrl = String(reader.result || '');
        const bg = document.getElementById('bbRoomBgImg');
        if (bg) bg.src = studio.customRoomUrl;
        document.querySelectorAll('[data-scene-id]').forEach((b) => b.classList.remove('active'));
        const fb = document.getElementById('bbRoomFeedback');
        if (fb) fb.textContent = 'Loaded your room photo — drag & resize the product to fit!';
      };
      reader.readAsDataURL(file);
    });

    // Scale slider
    document.getElementById('bbRoomScaleSlider')?.addEventListener('input', (e) => {
      studio.scale = Math.max(0.45, Math.min(1.4, Number(e.target.value) / 100));
      applyRoomVisualTransforms();
    });

    // Lighting presets
    document.querySelectorAll('[data-room-light]').forEach((btn) => {
      btn.addEventListener('click', () => {
        studio.lighting = btn.getAttribute('data-room-light') || 'natural';
        document.querySelectorAll('[data-room-light]').forEach((b) => b.classList.toggle('active', b === btn));
        applyRoomVisualTransforms();
      });
    });

    // Multiply blend toggle (makes white Amazon backgrounds vanish into the room)
    document.getElementById('bbBlendToggleBtn')?.addEventListener('click', (e) => {
      studio.blendMode = studio.blendMode === 'multiply' ? 'normal' : 'multiply';
      e.currentTarget.classList.toggle('active', studio.blendMode === 'multiply');
      e.currentTarget.textContent = `Blend White BG: ${studio.blendMode === 'multiply' ? 'ON' : 'OFF'}`;
      applyRoomVisualTransforms();
    });

    // Pointer Dragging inside Room Stage
    const stage = document.getElementById('bbRoomStage');
    const updateDragPos = (clientX, clientY) => {
      if (!stage) return;
      const rect = stage.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      studio.posX = Math.max(0.12, Math.min(0.88, (clientX - rect.left) / rect.width));
      studio.posY = Math.max(0.15, Math.min(0.85, (clientY - rect.top) / rect.height));
      applyRoomVisualTransforms();
    };
    if (stage) {
      stage.addEventListener('pointerdown', (e) => {
        studio.dragging = true;
        stage.setPointerCapture?.(e.pointerId);
        updateDragPos(e.clientX, e.clientY);
      });
      stage.addEventListener('pointermove', (e) => {
        if (!studio.dragging) return;
        updateDragPos(e.clientX, e.clientY);
      });
      stage.addEventListener('pointerup', () => { studio.dragging = false; });
      stage.addEventListener('pointercancel', () => { studio.dragging = false; });
    }

    document.getElementById('bbSaveRoomPngBtn')?.addEventListener('click', saveRoomCompositePng);

    // Share Card controls
    document.querySelectorAll('[data-card-lang]').forEach((btn) => {
      btn.addEventListener('click', () => {
        studio.cardLang = btn.getAttribute('data-card-lang') || 'en';
        document.querySelectorAll('[data-card-lang]').forEach((b) => b.classList.toggle('active', b === btn));
        if (studio.activeDeal) renderShopperShareCard(studio.activeDeal);
      });
    });
    document.querySelectorAll('[data-card-theme]').forEach((btn) => {
      btn.addEventListener('click', () => {
        studio.cardTheme = btn.getAttribute('data-card-theme') || 'dark';
        document.querySelectorAll('[data-card-theme]').forEach((b) => b.classList.toggle('active', b === btn));
        if (studio.activeDeal) renderShopperShareCard(studio.activeDeal);
      });
    });

    document.getElementById('bbDownloadCardBtn')?.addEventListener('click', () => {
      const canvas = document.getElementById('bbShopperCardCanvas');
      const fb = document.getElementById('bbCardFeedback');
      if (!canvas || !studio.activeDeal) return;
      const ok = downloadCanvasPng(canvas, `bharatbazaro-deal-${studio.activeDeal.asin}.png`);
      if (fb) fb.textContent = ok ? 'Deal card PNG downloaded — ready to share on WhatsApp or Instagram!' : 'Could not download card.';
      trackInteraction(studio.activeDeal.asin, 'download_shopper_card', 'shopper_studio');
    });

    document.getElementById('bbShareCardWaBtn')?.addEventListener('click', () => {
      const d = studio.activeDeal;
      if (!d) return;
      const eff = formatInr(d.effective_price || d.list_price);
      const disc = d.effective_discount_pct || d.discount_pct || 0;
      const url = affiliateUrl(d, 'bb-shopper-wa-card');
      const text = `Check this verified Amazon India drop: ${cleanTitle(d.title, 76)} at ${eff}${disc ? ` (${disc}% OFF)` : ''}!\n\nBuy directly on Amazon:\n${url}\n\nFound on BharatBazaro.com`;
      const waHref = `https://api.whatsapp.com/send?text=${encodeURIComponent(text)}`;
      const a = document.createElement('a');
      a.href = waHref;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.click();
      trackInteraction(d.asin, 'share_shopper_wa', 'whatsapp');
    });

    // Compare tray buttons
    document.getElementById('bbOpenCompareBtn')?.addEventListener('click', openCompareModal);
    document.getElementById('bbClearCompareBtn')?.addEventListener('click', () => {
      studio.compareAsins = [];
      saveCompareList();
      syncCompareButtons();
      renderCompareTray();
    });

    document.getElementById('bbCompareDownloadVsBtn')?.addEventListener('click', downloadCompareVsPng);
    document.getElementById('bbCompareAskWaBtn')?.addEventListener('click', () => {
      const pair = getComparePair();
      if (pair.length < 2) return;
      const [a, b] = pair;
      const msg = [
        `Help me pick between these 2 Amazon India deals:`,
        ``,
        `Option A: ${cleanTitle(a.title, 58)} — ${formatInr(a.effective_price || a.list_price)}`,
        affiliateUrl(a, 'bb-compare-wa-a'),
        ``,
        `Option B: ${cleanTitle(b.title, 58)} — ${formatInr(b.effective_price || b.list_price)}`,
        affiliateUrl(b, 'bb-compare-wa-b'),
        ``,
        `Which one is better value?`
      ].join('\n');
      const link = document.createElement('a');
      link.href = `https://api.whatsapp.com/send?text=${encodeURIComponent(msg)}`;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.click();
      trackInteraction(`${a.asin}_vs_${b.asin}`, 'compare_ask_wa', 'whatsapp');
    });
  }

  // Delegated click listeners for dynamically rendered deal cards & hero card
  document.addEventListener('click', (e) => {
    const studioBtn = e.target.closest('.btn-open-studio[data-asin]');
    if (studioBtn) {
      e.preventDefault();
      openStudioModal(studioBtn.getAttribute('data-asin'), studioBtn.getAttribute('data-studio-mode') || 'room');
      return;
    }
    const cmpBtn = e.target.closest('.btn-toggle-compare[data-asin]');
    if (cmpBtn) {
      e.preventDefault();
      toggleCompareAsin(cmpBtn.getAttribute('data-asin'));
    }
  });

  window.BBShopperStudio = {
    openRoom: (asin) => openStudioModal(asin, 'room'),
    openCard: (asin) => openStudioModal(asin, 'card'),
    toggleCompare: toggleCompareAsin,
    openCompare: openCompareModal,
    syncButtons: () => {
      ensureShellMounted();
      syncCompareButtons();
      renderCompareTray();
    },
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      ensureShellMounted();
      syncCompareButtons();
      renderCompareTray();
    });
  } else {
    ensureShellMounted();
    syncCompareButtons();
    renderCompareTray();
  }
})();
