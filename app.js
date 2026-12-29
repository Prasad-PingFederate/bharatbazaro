/**
 * BharatBazaro.com — 24/7 AI Deal & Price Drop Radar
 * Interactive Frontend Engine (Phase 8 / Commit #159 Upgrade)
 */

(function () {
  'use strict';

  // ── 1. GLOBAL STATE ────────────────────────────────────────────────────────
  const state = {
    allDeals: [],
    imageCache: {},
    stats: {},
    filters: {
      search: '',
      tab: 'all',
      priceBucket: 'all',
      maxVoicePrice: null,
      category: 'all',
      sort: 'score',
      hideExpired: true,
    },
    top3Asins: new Set(),
    priceAlerts: JSON.parse(localStorage.getItem('bb_price_alerts') || '{}'),
    voiceLang: localStorage.getItem('bb_voice_lang') || 'en-IN',
    voiceListening: false,
    cardDiscount: false, // Amazon Pay ICICI 5% Cashback Mode
    alertsEnabled: JSON.parse(localStorage.getItem('bb_alerts') ?? 'true'),
    activeModalRange: 90,
    activeInspectorRange: 90,
    lastSyncEpoch: Date.now(),
    knownAsins: new Set(),
    originalTitle: document.title,
    titleFlashTimer: null,
    watchlist: new Set(JSON.parse(localStorage.getItem('bb_watchlist') || '[]')),
    upvotedDeals: new Set(JSON.parse(localStorage.getItem('bb_upvoted_deals') || '[]')),
    keywordAlerts: JSON.parse(localStorage.getItem('bb_keyword_alerts') || '["earbuds", "smartwatch"]'),
    viewMode: localStorage.getItem('bb_view_mode') || 'grid',
    activeModalDeal: null,
    activePriceAlertDeal: null,
    refreshIntervalSeconds: 60,
    countdownSeconds: 60,
    countdownTimer: null,
    syncTimerInterval: null,
  };

  const SVG_FALLBACK_DATA_URI = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PGRlZnM+PGxpbmVhckdyYWRpZW50IGlkPSJiZyIgeDE9IjAlIiB5MT0iMCUiIHgyPSIxMDAlIiB5Mj0iMTAwJSI+PHN0b3Agb2Zmc2V0PSIwJSIgc3RvcC1jb2xvcj0iI2Y4ZmFmYyIvPjxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2UyZThmMCIvPjwvbGluZWFyR3JhZGllbnQ+PC9kZWZzPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbGw9InVybCgjYmcpIiByeD0iMTYiLz48Y2lyY2xlIGN4PSIxNTAiIGN5PSIxMjAiIHI9IjUwIiBmaWxsPSIjZmVmM2M3Ii8+PHRleHQgeD0iMTUwIiB5PSIxMzIiIGZvbnQtc2l6ZT0iNTIiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGRvbWluYW50LWJhc2VsaW5lPSJtaWRkbGUiPvKaITwvdGV4dD48dGV4dCB4PSIxNTAiIHk9IjIwMCIgZm9udC1zaXplPSIxNSIgZm9udC13ZWlnaHQ9IjcwMCIgZmlsbD0iIzBmMTcyYSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZm9udC1mYW1pbHk9InNhbnMtc2VyaWYiPkFtYXpvbiBWZXJpZmllZCBEZWFsPC90ZXh0Pjx0ZXh0IHg9IjE1MCIgeT0iMjIyIiBmb250LXNpemU9IjEyIiBmb250LXdlaWdodD0iNjAwIiBmaWxsPSIjNjQ3NDhiIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmb250LWZhbWlseT0ic2Fucy1zZXJpZiI+Q2xpY2sgdG8gZmluZCBvbiBBbWF6b24g4oaXPC90ZXh0Pjwvc3ZnPg==";

  const AMAZON_TAG = 'dammaiprasad-21';
  const BB_TELEGRAM_URL = 'https://t.me/Flash_Deals_Flipkart_Amazon';
  const BB_WHATSAPP_URL = 'https://chat.whatsapp.com/GspHsCGTRm29orUszbuvh3?s=cl&p=a&mlu=4&ilr=4&iam=2';
  // The live site is static (GitHub Pages): /api/* routes do not exist there.
  // Only call them on a local dev server or when a backend base is configured.
  function hasBackendApi() {
    if (window.BB_API_BASE) return true;
    const h = (location && location.hostname) || '';
    return h === 'localhost' || h === '127.0.0.1';
  }
  function apiUrl(path) {
    return (window.BB_API_BASE ? String(window.BB_API_BASE).replace(/\/$/, '') : '') + path;
  }
  function alertChannelsHtml() {
    return `<div class="bb-alert-channels" style="margin:10px 0;padding:10px 12px;border-radius:10px;background:rgba(56,189,248,0.08);border:1px solid rgba(56,189,248,0.3);font-size:0.85rem;">
      <b>Get price drop alerts on Telegram/WhatsApp</b>
      <div style="display:flex;gap:8px;margin-top:8px;flex-wrap:wrap;">
        <a href="${BB_TELEGRAM_URL}" target="_blank" rel="noopener noreferrer" style="background:#0284c7;color:#fff;font-weight:700;padding:7px 12px;border-radius:8px;text-decoration:none;">📢 Telegram</a>
        <a href="${BB_WHATSAPP_URL}" target="_blank" rel="noopener noreferrer" style="background:#16a34a;color:#fff;font-weight:700;padding:7px 12px;border-radius:8px;text-decoration:none;">💬 WhatsApp</a>
      </div>
    </div>`;
  }
  const BB_TAG = 'dammaiprasad-21';
  const DEFAULT_TELEGRAM_URL = 'https://t.me/Flash_Deals_Flipkart_Amazon';

  function getTagForAsin() {
    return BB_TAG;
  }

  // 1. Canonicalize ANY Amazon URL so cookies/tags are never dropped
  function toSafeSearchUrl(title, subtag = 'bb-grid') {
    const cleanTitle = String(title || '').replace(/^Amazon Deal\s*\(?[A-Z0-9]{10}\)?$/i, '').trim() || 'Amazon India Deals';
    return `https://www.amazon.in/s?k=${encodeURIComponent(cleanTitle)}&tag=${BB_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag)}`;
  }

  function toSafeAffiliateUrl(urlOrAsin, subtag = 'bb-grid', fallbackTitle = '') {
    if (!urlOrAsin) return toSafeSearchUrl(fallbackTitle, subtag);

    const raw = String(urlOrAsin).trim();
    // Keep non-Amazon stores (Flipkart, Myntra, Ajio, Croma, Nykaa, TataCliq, Cuelinks) on Cuelinks
    if (/^https?:\/\//i.test(raw) && !/(amazon\.(in|com|co\.uk|ae)|amzn\.(to|in|eu))/i.test(raw)) {
      if (typeof window.bbMonetizeNonAmazonUrl === 'function') {
        return window.bbMonetizeNonAmazonUrl(raw, subtag);
      }
      return raw;
    }
    if (/amazon\.in\/s\b/i.test(raw)) {
      try {
        const u = new URL(raw.startsWith('http') ? raw : `https://www.amazon.in/${raw}`);
        const q = u.searchParams.get('k') || fallbackTitle;
        return toSafeSearchUrl(q, subtag);
      } catch {
        return toSafeSearchUrl(fallbackTitle, subtag);
      }
    }

    const isStandaloneAsin = (/^(?:B0[A-Z0-9]{8}|[0-9]{9}[0-9X]|B[A-Z0-9]{9})$/i.test(raw) && /\d/.test(raw) && raw.toUpperCase() !== 'B0UNKNOWN0' && raw.toUpperCase() !== 'B000000000');
    const pathAsin = raw.match(/(?:\/dp\/|\/gp\/product\/|\/gp\/aw\/d\/|\/asin\/|\/d\/)([A-Z0-9]{10})(?:[/?#]|$)/i);
    const extractedAsin = isStandaloneAsin ? raw.toUpperCase() : (pathAsin ? pathAsin[1].toUpperCase() : null);
    const asin = (extractedAsin && /\d/.test(extractedAsin) && extractedAsin !== 'B0UNKNOWN0' && extractedAsin !== 'B000000000') ? extractedAsin : null;

    // Cleanest URL format for Android/iOS Amazon Shopping App Universal Links:
    if (asin) {
      return `https://www.amazon.in/dp/${asin}?tag=${BB_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag)}`;
    }

    // Fallback for search/category URLs: strip any competing tag/ref params properly
    try {
      const u = new URL(raw.startsWith('http') ? raw : `https://www.amazon.in/${raw}`);
      ['tag', 'ascsubtag', 'linkCode', 'ref', 'ref_'].forEach(p => u.searchParams.delete(p));
      u.searchParams.set('tag', BB_TAG);
      u.searchParams.set('linkCode', 'll1');
      u.searchParams.set('ascsubtag', subtag);
      return u.toString();
    } catch {
      return toSafeSearchUrl(fallbackTitle, subtag);
    }
  }

  // 2. Resolve pasted text/shortlinks (amzn.in/d/...) in Unified Search + Analyzer Bar
  async function resolveUserPastedAmazonInput(rawInput, subtag = 'bb-analyzer') {
    if (!rawInput) return null;
    const raw = String(rawInput).trim();

    // 1. Direct standalone genuine ASIN check (e.g. B0... or ISBN-10)
    if (/^(?:B0[A-Z0-9]{8}|[0-9]{9}[0-9X]|B[A-Z0-9]{9})$/i.test(raw) && /\d/.test(raw)) {
      const asin = raw.toUpperCase();
      return { asin, affiliate_url: toSafeAffiliateUrl(asin, subtag) };
    }

    // 2. Amazon URL with standard product path (/dp/, /gp/product/, /d/, /asin/)
    const pathMatch = raw.match(/(?:\/dp\/|\/gp\/product\/|\/gp\/aw\/d\/|\/asin\/|\/d\/)([A-Z0-9]{10})/i);
    if (pathMatch) {
      const asin = pathMatch[1].toUpperCase();
      return { asin, affiliate_url: toSafeAffiliateUrl(asin, subtag) };
    }

    // 3. Shortlink or domain redirect
    if (/(amzn\.in|amzn\.to|amzn\.eu|amazon\.in)/i.test(raw)) {
      if (hasBackendApi()) {
        try {
          const res = await fetch(apiUrl(`/api/resolve?input=${encodeURIComponent(raw)}&subtag=${encodeURIComponent(subtag)}`));
          if (res.ok) return await res.json();
        } catch (e) {
          console.warn("API resolve network error:", e);
        }
      }
    }
    return null;
  }

  // 3. Detect Instagram/Facebook In-App Browser (where Amazon cookies die)
  function isLockedInAppWebView() {
    const ua = navigator.userAgent || '';
    return /Instagram|FBAN|FBAV/i.test(ua);
  }

  function checkInAppWebView() {
    if (isLockedInAppWebView()) {
      const banner = document.getElementById('inAppBrowserBanner');
      if (banner) banner.classList.remove('hidden');
    }
  }

  function getAffiliateUrlWithSubtag(deal, subtag = 'bb-grid') {
    if (typeof deal === 'string') return toSafeAffiliateUrl(deal, subtag);
    if (!deal) return toSafeSearchUrl('', subtag);
    const rawUrl = String(deal.affiliate_url || deal.url || '').trim();
    const isNonAmazon =
      (deal.retailer && !/^amazon/i.test(String(deal.retailer))) ||
      (/^https?:\/\//i.test(rawUrl) && !/(amazon\.(in|com|co\.uk|ae)|amzn\.(to|in|eu))/i.test(rawUrl));
    if (isNonAmazon && /^https?:\/\//i.test(rawUrl)) {
      return toSafeAffiliateUrl(rawUrl, subtag, deal.title || '');
    }
    if (deal.link_status === 'fallback_search' || deal.asin_verified === false || (deal.affiliate_url && /amazon\.in\/s\b/i.test(deal.affiliate_url))) {
      return toSafeSearchUrl(deal.title || '', subtag);
    }
    const target = deal.asin || deal.affiliate_url || '';
    return toSafeAffiliateUrl(target, subtag, deal.title || '');
  }

  // ── 2. DOM ELEMENT REFERENCES ──────────────────────────────────────────────
  const el = {
    themeToggleBtn: document.getElementById('themeToggleBtn'),
    statusText: document.getElementById('statusText'),
    radarStatusBadge: document.getElementById('radarStatusBadge'),
    tickerContent: document.getElementById('tickerContent'),
    btnViewGrid: document.getElementById('btnViewGrid'),
    btnViewCompact: document.getElementById('btnViewCompact'),
    btnKeywordAlerts: document.getElementById('btnKeywordAlerts'),
    keywordAlertsPopover: document.getElementById('keywordAlertsPopover'),
    keywordAlertsClose: document.getElementById('keywordAlertsClose'),
    keywordAlertInput: document.getElementById('keywordAlertInput'),
    keywordAlertAddBtn: document.getElementById('keywordAlertAddBtn'),
    keywordTagsContainer: document.getElementById('keywordTagsContainer'),
    keywordAlertsCount: document.getElementById('keywordAlertsCount'),
    top3SpotlightStrip: document.getElementById('top3SpotlightStrip'),
    statCardLiveDeals: document.getElementById('statCardLiveDeals'),
    statCardLoot: document.getElementById('statCardLoot'),
    statCardMaxDiscount: document.getElementById('statCardMaxDiscount'),
    statCardSavings: document.getElementById('statCardSavings'),
    statLiveDeals: document.getElementById('statLiveDeals'),
    statLootCount: document.getElementById('statLootCount'),
    statMaxDiscount: document.getElementById('statMaxDiscount'),
    statTotalSavings: document.getElementById('statTotalSavings'),
    alertsToggleBtn: document.getElementById('alertsToggleBtn'),
    alertsStatusText: document.getElementById('alertsStatusText'),
    btnPriceModeStd: document.getElementById('btnPriceModeStd'),
    btnPriceModeCard: document.getElementById('btnPriceModeCard'),
    searchInput: document.getElementById('searchInput'),
    clearSearchBtn: document.getElementById('clearSearchBtn'),
    searchSubmitBtn: document.getElementById('searchSubmitBtn'),
    directAmazonSearchBtn: document.getElementById('directAmazonSearchBtn'),
    quickSearchChips: document.getElementById('quickSearchChips'),
    instantSearchPanel: document.getElementById('instantSearchPanel'),
    asinInspectorCard: document.getElementById('asinInspectorCard'),
    closeInspectorBtn: document.getElementById('closeInspectorBtn'),
    inspectorAsin: document.getElementById('inspectorAsin'),
    inspectorTitle: document.getElementById('inspectorTitle'),
    inspectorGraphImg: document.getElementById('inspectorGraphImg'),
    inspectorBuyBtn: document.getElementById('inspectorBuyBtn'),
    inspectorCopyBtn: document.getElementById('inspectorCopyBtn'),
    inspectorWhatsAppBtn: document.getElementById('inspectorWhatsAppBtn'),
    inspectorKeepaBtn: document.getElementById('inspectorKeepaBtn'),
    inspectorPhBtn: document.getElementById('inspectorPhBtn'),
    btnToggleFilters: document.getElementById('btnToggleFilters'),
    filtersDrawer: document.getElementById('filtersDrawer'),
    watchlistTotalCount: document.getElementById('watchlistTotalCount'),
    countDiwali: document.getElementById('countDiwali'),
    countDaily: document.getElementById('countDaily'),
    countUnder399: document.getElementById('countUnder399'),
    filterTabs: document.querySelectorAll('.filter-tab'),
    pricePills: document.querySelectorAll('.price-pill'),
    catPills: document.querySelectorAll('.cat-pill'),
    hideExpiredCheck: document.getElementById('hideExpiredCheck'),
    sortSelect: document.getElementById('sortSelect'),
    refreshBtn: document.getElementById('refreshBtn'),
    dealsGrid: document.getElementById('dealsGrid'),
    emptyState: document.getElementById('emptyState'),
    resetFiltersBtn: document.getElementById('resetFiltersBtn'),
    visibleCount: document.getElementById('visibleCount'),
    activeFilterBadge: document.getElementById('activeFilterBadge'),
    syncTime: document.getElementById('syncTime'),
    feedLiveTimestamp: document.getElementById('feedLiveTimestamp'),
    // Modal
    chartModal: document.getElementById('chartModal'),
    modalTitle: document.getElementById('modalTitle'),
    modalCurrentPrice: document.getElementById('modalCurrentPrice'),
    modalMinPrice: document.getElementById('modalMinPrice'),
    modalAvgPrice: document.getElementById('modalAvgPrice'),
    modalMrpPrice: document.getElementById('modalMrpPrice'),
    modalChartImg: document.getElementById('modalChartImg'),
    chartLoading: document.getElementById('chartLoading'),
    modalVerdictBox: document.getElementById('modalVerdictBox'),
    modalVerdictPill: document.getElementById('modalVerdictPill'),
    modalVerdictText: document.getElementById('modalVerdictText'),
    modalInsight: document.getElementById('modalInsight'),
    modalClaimBox: document.getElementById('modalClaimBox'),
    modalClaimTitle: document.getElementById('modalClaimTitle'),
    modalClaimStepsList: document.getElementById('modalClaimStepsList'),
    closeModalBtn: document.getElementById('closeModalBtn'),
    modalBuyBtn: document.getElementById('modalBuyBtn'),
    modalShareBtn: document.getElementById('modalShareBtn'),
    // Counts
    countAll: document.getElementById('countAll'),
    countLoot: document.getElementById('countLoot'),
    countDrops: document.getElementById('countDrops'),
    countCoupons: document.getElementById('countCoupons'),
    countTier1: document.getElementById('countTier1'),
    countWatchlist: document.getElementById('countWatchlist'),
    toastContainer: document.getElementById('toastContainer'),
    // Mobile Navigation
    mobileBottomNav: document.getElementById('mobileBottomNav'),
    mNavAll: document.getElementById('mNavAll'),
    mNavLoot: document.getElementById('mNavLoot'),
    mNavCoupons: document.getElementById('mNavCoupons'),
    mNavAsin: document.getElementById('mNavAsin'),
    mNavTelegram: document.getElementById('mNavTelegram'),
  };

  // ── 3. INITIALIZATION ──────────────────────────────────────────────────────
  function init() {
    checkInAppWebView();
    initTheme();
    initAlertsUI();
    initViewMode();
    initKeywordAlerts();
    initVoiceSearch();
    handleUrlRouting();
    setupEventListeners();
    fetchData(true);
    startAutoRefreshTimer();
    startLiveSyncTimer();
    setupExitIntentListeners();
  }

  // Expose read-only deal lookups for Shopper Visual Commerce Studio
  window.__bbGetDealByAsin = function (asin) {
    if (!asin) return null;
    const norm = String(asin).trim().toUpperCase();
    return (state.allDeals || []).find(d => d && String(d.asin || '').toUpperCase() === norm) || null;
  };
  window.__bbGetAllDeals = function () {
    return state.allDeals || [];
  };

  function initViewMode() {
    setViewMode(state.viewMode || 'grid');
  }

  function setViewMode(mode) {
    state.viewMode = mode;
    localStorage.setItem('bb_view_mode', mode);
    if (el.dealsGrid) {
      el.dealsGrid.classList.toggle('compact-view', mode === 'compact');
    }
    if (el.btnViewGrid) el.btnViewGrid.classList.toggle('active', mode === 'grid');
    if (el.btnViewCompact) el.btnViewCompact.classList.toggle('active', mode === 'compact');
  }

  function initKeywordAlerts() {
    renderKeywordAlertTags();
  }

  function renderKeywordAlertTags() {
    if (!el.keywordTagsContainer) return;
    if (!state.keywordAlerts.length) {
      el.keywordTagsContainer.innerHTML = '<span style="font-size:0.75rem; color:var(--text-muted);">No alert keywords yet. Add some above!</span>';
    } else {
      el.keywordTagsContainer.innerHTML = state.keywordAlerts.map(kw => `
        <span class="keyword-tag-pill">
          <span>${escapeHtml(kw)}</span>
          <span class="remove-tag" data-kw="${escapeHtml(kw)}" title="Remove keyword">&times;</span>
        </span>
      `).join('');
    }
    if (el.keywordAlertsCount) el.keywordAlertsCount.textContent = state.keywordAlerts.length;
  }

  function addKeywordAlert(kw) {
    const clean = (kw || '').trim().toLowerCase();
    if (!clean || clean.length < 2) return;
    if (!state.keywordAlerts.includes(clean)) {
      state.keywordAlerts.push(clean);
      localStorage.setItem('bb_keyword_alerts', JSON.stringify(state.keywordAlerts));
      renderKeywordAlertTags();
      renderDeals();
      const matches = state.allDeals.filter(d => `${d.title || ''} ${d.brand || ''} ${d.category || ''}`.toLowerCase().includes(clean));
      showToast(`🔔 Added alert for "${clean}"! Found ${matches.length} matching deals.`, 'success', 3500);
    }
    if (el.keywordAlertInput) el.keywordAlertInput.value = '';
  }

  function removeKeywordAlert(kw) {
    state.keywordAlerts = state.keywordAlerts.filter(k => k !== kw);
    localStorage.setItem('bb_keyword_alerts', JSON.stringify(state.keywordAlerts));
    renderKeywordAlertTags();
    renderDeals();
    showToast(`Removed alert for "${kw}"`, 'info', 2000);
  }

  // ── 4. THEME MANAGEMENT ────────────────────────────────────────────────────
  function applyThemeMeta(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    document.documentElement.style.colorScheme = theme;
    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) {
      metaTheme.setAttribute('content', theme === 'light' ? '#f8fafc' : '#0b1120');
    }
  }

  function initTheme() {
    const savedTheme = localStorage.getItem('bb_theme') || 'dark';
    applyThemeMeta(savedTheme);
  }

  function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme') || 'dark';
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    applyThemeMeta(newTheme);
    localStorage.setItem('bb_theme', newTheme);
    showToast(`Switched to ${newTheme} mode`);
  }

  // ── 5. AUDIO CHIME & LIVE LOOT ALERTS (Requirement 6) ──────────────────────
  function initAlertsUI() {
    if (el.alertsToggleBtn && el.alertsStatusText) {
      el.alertsToggleBtn.classList.toggle('active', !!state.alertsEnabled);
      el.alertsStatusText.textContent = state.alertsEnabled ? 'Alerts: ON' : 'Alerts: OFF';
    }
  }

  function toggleAlerts() {
    state.alertsEnabled = !state.alertsEnabled;
    localStorage.setItem('bb_alerts', JSON.stringify(state.alertsEnabled));
    initAlertsUI();
    if (state.alertsEnabled) {
      playLootChime();
      showToast('🔔 Live Loot Audio & Tab alerts enabled!');
    } else {
      showToast('🔕 Live Loot alerts disabled.');
    }
  }

  function playLootChime() {
    if (!state.alertsEnabled) return;
    try {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (!AudioCtx) return;
      const ctx = new AudioCtx();
      const now = ctx.currentTime;

      // Tone 1: D5 (587.33 Hz)
      const osc1 = ctx.createOscillator();
      const gain1 = ctx.createGain();
      osc1.type = 'sine';
      osc1.frequency.setValueAtTime(587.33, now);
      gain1.gain.setValueAtTime(0.12, now);
      gain1.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
      osc1.connect(gain1);
      gain1.connect(ctx.destination);
      osc1.start(now);
      osc1.stop(now + 0.22);

      // Tone 2: A5 (880.00 Hz)
      const osc2 = ctx.createOscillator();
      const gain2 = ctx.createGain();
      osc2.type = 'sine';
      osc2.frequency.setValueAtTime(880.00, now + 0.10);
      gain2.gain.setValueAtTime(0.15, now + 0.10);
      gain2.gain.exponentialRampToValueAtTime(0.001, now + 0.38);
      osc2.connect(gain2);
      gain2.connect(ctx.destination);
      osc2.start(now + 0.10);
      osc2.stop(now + 0.38);
    } catch (e) {
      // Audio context may be restricted before first user interaction
    }
  }

  function notifyNewLoot(newCount) {
    if (state.alertsEnabled) {
      playLootChime();
    }
    showToast(`🚨 ${newCount} brand new live deal(s) detected!`);

    if (document.hidden) {
      if (state.titleFlashTimer) clearInterval(state.titleFlashTimer);
      let flash = false;
      state.titleFlashTimer = setInterval(() => {
        document.title = flash ? `(🔥 ${newCount} New Loot!) BharatBazaro` : state.originalTitle;
        flash = !flash;
      }, 1200);
    }
  }

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && state.titleFlashTimer) {
      clearInterval(state.titleFlashTimer);
      state.titleFlashTimer = null;
      document.title = state.originalTitle;
    }
  });

  // ── 6. DATA FETCHING (Cache-Busting, Image Cache & Sanitization) ────────────
  function isPlaceholderTitle(title) {
    if (window.BBDealHelpers && typeof window.BBDealHelpers.isPlaceholderDealTitle === 'function') {
      return window.BBDealHelpers.isPlaceholderDealTitle(title);
    }
    const t = String(title || '').trim();
    if (!t || t.length < 6) return true;
    return /^(?:Amazon\s+(?:Verified\s+|India\s+)?Deal|Deal)\s*(?:[:\-]?\s*\(?\s*B0[A-Z0-9]{8}\s*\)?)$/i.test(t) ||
      /^B0[A-Z0-9]{8}$/i.test(t);
  }

  function normalizeAndVerifyDeal(rawDeal) {
    if (!rawDeal || typeof rawDeal !== 'object') return null;
    const d = { ...rawDeal };
    const asin = String(d.asin || '').trim().toUpperCase();
    if (!asin || !/^B0[A-Z0-9]{8}$/i.test(asin)) return null;
    d.asin = asin;

    const cached = state.imageCache[asin] || {};
    if (isPlaceholderTitle(d.title) && cached.title && !isPlaceholderTitle(cached.title)) {
      d.title = String(cached.title).trim();
    }
    if (isPlaceholderTitle(d.title)) {
      return null;
    }

    let imgUrl = String(d.image_url || '').trim();
    if ((!imgUrl || imgUrl.includes('/images/P/')) && cached.image_url && !String(cached.image_url).includes('/images/P/')) {
      imgUrl = String(cached.image_url).trim();
    }
    if (!imgUrl || imgUrl.includes('/images/P/')) {
      return null;
    }
    d.image_url = imgUrl;

    const effPrice = Number(d.effective_price || d.list_price || d.price || 0);
    if (!Number.isFinite(effPrice) || effPrice <= 0) return null;
    d.effective_price = effPrice;
    d.list_price = Number(d.list_price || effPrice);

    // Strip synthetic 1.5x MRP (33% OFF) and synthetic 4.2 (1500) ratings
    if (window.BBDealHelpers && typeof window.BBDealHelpers.sanitizeDealPricingAndRatings === 'function') {
      const sanitized = window.BBDealHelpers.sanitizeDealPricingAndRatings(d);
      Object.assign(d, sanitized);
    } else {
      const mrp = Number(d.mrp || 0);
      const isSynthMrp = mrp > 0 && (Math.abs(mrp - Math.round(effPrice * 1.5)) <= 2 || Math.abs(mrp - Math.floor(effPrice * 1.5)) <= 2) && d.mrp_verified !== true;
      if (isSynthMrp || mrp <= effPrice) {
        d.mrp = null;
        d.mrp_verified = false;
        d.discount_pct = 0;
        d.effective_discount_pct = 0;
        d.savings_inr = 0;
      }
      const rat = Number(d.rating || 0);
      const rev = Number(d.review_count || 0);
      if (Math.abs(rat - 4.2) < 0.01 && rev === 1500 && d.rating_verified !== true) {
        d.rating = null;
        d.review_count = null;
        d.rating_verified = false;
      }
    }

    // Parse timestamp safely so last_verified_at_epoch is always valid or null
    const rawTs = d.last_verified_at_epoch || d.updated_at_epoch || d.posted_at_epoch || d.last_verified_at_ist || d.updated_at;
    if (window.BBDealHelpers && typeof window.BBDealHelpers.parseTimestampToEpochSec === 'function') {
      d.last_verified_at_epoch = window.BBDealHelpers.parseTimestampToEpochSec(rawTs);
    }

    return d;
  }

  async function fetchData(isInitial = false) {
    if (el.refreshBtn) el.refreshBtn.classList.add('spinning');
    try {
      const cacheBust = `?v=${Math.floor(Date.now() / 60000)}&_t=${Date.now()}`;
      const fetches = [
        fetch(`data/live_deals.json${cacheBust}`).catch(() => null),
        fetch(`data/stats.json${cacheBust}`).catch(() => null),
      ];
      if (Object.keys(state.imageCache).length === 0) {
        fetches.push(fetch(`data/image_cache.json${cacheBust}`).catch(() => null));
      }
      const [dealsRes, statsRes, imgCacheRes] = await Promise.all(fetches);

      if (imgCacheRes && imgCacheRes.ok) {
        try {
          const cacheJson = await imgCacheRes.json();
          if (cacheJson && typeof cacheJson === 'object') {
            state.imageCache = cacheJson;
          }
        } catch (_e) {}
      }

      if (dealsRes && dealsRes.ok) {
        const fetchedPayload = await dealsRes.json();
        const rawList = Array.isArray(fetchedPayload)
          ? fetchedPayload
          : (fetchedPayload && Array.isArray(fetchedPayload.deals) ? fetchedPayload.deals : []);

        const validDeals = rawList
          .map(normalizeAndVerifyDeal)
          .filter(Boolean)
          .map((d, idx) => {
            d._feedIdx = idx;
            if (d.title) d.title = cleanDisplayTitle(d.title);
            return d;
          });

        if (state.knownAsins.size > 0) {
          const freshDeals = validDeals.filter(d => !state.knownAsins.has(d.asin));
          if (freshDeals.length > 0) {
            notifyNewLoot(freshDeals.length);
          }
        }
        validDeals.forEach(d => state.knownAsins.add(d.asin));
        state.allDeals = validDeals;
        checkLocalBrowserPriceAlerts(validDeals);
        initFloatingStealBar(validDeals);
      }

      if (statsRes && statsRes.ok) {
        state.stats = await statsRes.json();
      }

      state.lastSyncEpoch = Date.now();
      updateRadarStatusPill();
      updateStatsUI();
      updateTabCounts();
      updateTicker();
      renderDeals();

      state.countdownSeconds = state.refreshIntervalSeconds;

      if (!isInitial) {
        showToast(`Refreshed! ${state.allDeals.length} live verified deals loaded.`);
      }
    } catch (err) {
      console.warn('Error fetching live deals feed:', err);
    } finally {
      if (el.refreshBtn) el.refreshBtn.classList.remove('spinning');
    }
  }

  function updateRadarStatusPill() {
    if (!el.statusText) return;
    const diffSec = Math.max(0, Math.floor((Date.now() - state.lastSyncEpoch) / 1000));
    let timeStr = 'just now';
    if (diffSec >= 60) {
      const m = Math.floor(diffSec / 60);
      timeStr = `${m}m ago`;
    }
    el.statusText.textContent = `Live Radar • ${state.allDeals.length} Deals • Synced ${timeStr}`;
  }

  function startLiveSyncTimer() {
    clearInterval(state.syncTimerInterval);
    state.syncTimerInterval = setInterval(() => {
      updateRadarStatusPill();
    }, 30000);
  }

  // ── 7. UI UPDATES (STATS, COUNTERS, TICKER) ────────────────────────────────
  function formatLiveIstTimestamp(timestampStr) {
    if (timestampStr) return timestampStr;
    const now = new Date();
    const istOffset = 5.5 * 60 * 60 * 1000;
    const istDate = new Date(now.getTime() + istOffset + (now.getTimezoneOffset() * 60 * 1000));
    const day = String(istDate.getDate()).padStart(2, '0');
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const month = months[istDate.getMonth()];
    const year = istDate.getFullYear();
    let hours = istDate.getHours();
    const minutes = String(istDate.getMinutes()).padStart(2, '0');
    const ampm = hours >= 12 ? 'PM' : 'AM';
    hours = hours % 12 || 12;
    return `${day} ${month} ${year}, ${hours}:${minutes} ${ampm} IST`;
  }

  function updateStatsUI() {
    const freshDeals = state.allDeals.filter(d => (d.is_fresh !== false && (d.age_hours === undefined || d.age_hours <= 24.0)));
    const freshCount = state.stats.fresh_deals_count !== undefined ? state.stats.fresh_deals_count : freshDeals.length;
    const lootCount = freshDeals.filter(d => d.is_loot).length;
    const maxDiscount = freshDeals.reduce((max, d) => Math.max(max, d.effective_discount_pct || d.discount_pct || 0), 0);
    const totalSavings = freshDeals.reduce((sum, d) => sum + (d.savings_inr || 0), 0);

    if (el.statLiveDeals) el.statLiveDeals.textContent = freshCount;
    if (el.watchlistTotalCount) el.watchlistTotalCount.textContent = freshCount;
    if (el.statLootCount) el.statLootCount.textContent = state.stats.loot_count || lootCount;
    if (el.statMaxDiscount) el.statMaxDiscount.textContent = `${state.stats.max_discount_pct || maxDiscount}%`;
    if (el.statTotalSavings) {
      const savings = state.stats.total_savings_available || totalSavings;
      el.statTotalSavings.textContent = formatCurrencyShort(savings);
    }

    if (el.feedLiveTimestamp) {
      el.feedLiveTimestamp.textContent = formatLiveIstTimestamp(state.stats.last_updated_ist);
    }
    if (el.statusText) {
      el.statusText.textContent = "Latest Amazon Deals: Live";
    }

    // Dynamic binding of real Telegram URL
    const tgUrl = state.stats.telegram_url || DEFAULT_TELEGRAM_URL;
    document.querySelectorAll('a.btn-telegram, a.footer-link[href*="t.me"], #mNavTelegram').forEach(link => {
      link.href = tgUrl;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
    });
  }

  function deduplicateDeals(dealList) {
    const seenAsins = new Set();
    const seenTitles = new Set();
    return (dealList || []).filter(d => {
      if (!d || !d.asin) return false;
      const asin = String(d.asin).trim().toUpperCase();
      if (seenAsins.has(asin)) return false;
      seenAsins.add(asin);

      const normTitle = String(d.title || '')
        .toLowerCase()
        .replace(/[^a-z0-9]/g, ' ')
        .replace(/\s+/g, ' ')
        .trim()
        .slice(0, 45);
      if (normTitle && seenTitles.has(normTitle)) return false;
      if (normTitle) seenTitles.add(normTitle);

      return true;
    });
  }

  function updateTabCounts() {
    if (!state.allDeals) return;
    const dedupedAll = deduplicateDeals(state.allDeals);
    const freshDeals = dedupedAll.filter(d => (d.is_fresh !== false && (d.age_hours === undefined || d.age_hours <= 24.0)));
    const all = freshDeals.length;
    const priceDrops = freshDeals.filter(d => d.is_price_drop || (d.savings_inr && d.savings_inr >= 1000)).length;
    const daily = freshDeals.filter(d => d.is_daily_essential || d.is_cookie_magnet || (d.category && (d.category.includes('Personal Care') || d.category.includes('Grocery') || d.category.includes('Beauty'))) || /dove|nivea|pears|cetaphil|minimalist|derma co|plum|l'oreal|tresemme|vaseline|lakme|beardo|colgate|dettol|savlon|listerine|whisper|surf excel|ariel|vim|comfort|harpic|lizol|presto|cadbury|ferrero|happilo|sampann|nescafe|davidoff/i.test(d.title || '')).length;
    const under399 = freshDeals.filter(d => (d.effective_price || d.list_price || 999999) <= 399).length;
    const loot = freshDeals.filter(d => d.is_loot).length;
    const drops = freshDeals.filter(d => d.price_context === 'all_time_low' || d.price_context === 'real_drop' || d.is_further_drop).length;
    const coupons = freshDeals.filter(d => (d.coupon_discount && d.coupon_discount > 0) || d.coupon_text || d.promo_code || d.bank_offer).length;
    const tier1 = freshDeals.filter(d => d.brand_tier === 'tier1').length;
    const watchlist = state.watchlist.size;

    if (el.countAll) el.countAll.textContent = all;
    const statLive = document.getElementById('statLiveDeals');
    if (statLive) statLive.textContent = all;
    if (el.countDiwali) el.countDiwali.textContent = priceDrops;
    if (el.countDrops) el.countDrops.textContent = drops || priceDrops;
    if (el.countDaily) el.countDaily.textContent = daily;
    if (el.countUnder399) el.countUnder399.textContent = under399;
    if (el.countLoot) el.countLoot.textContent = loot;
    if (el.countDrops) el.countDrops.textContent = drops;
    if (el.countCoupons) el.countCoupons.textContent = coupons;
    if (el.countTier1) el.countTier1.textContent = tier1;
    if (el.countWatchlist) el.countWatchlist.textContent = watchlist;
    const navCount = document.getElementById('navWatchlistCount');
    if (navCount) navCount.textContent = watchlist;
    const navBtn = document.getElementById('navWatchlistBtn');
    if (navBtn) {
      navBtn.classList.toggle('active', state.filters.tab === 'watchlist');
    }
  }

  function updateTicker() {
    if (!el.tickerContent || !state.allDeals.length) return;
    const topPicks = state.allDeals
      .filter(d => d.is_loot || (d.trending_score || d.score || 0) >= 80 || d.price_context === 'all_time_low')
      .slice(0, 8);

    if (!topPicks.length) return;

    const html = topPicks.map(d => `
      <span class="ticker-item" data-asin="${escapeHtml(d.asin)}">
        <span class="ticker-fire">${d.is_loot ? '🚨' : '🔥'}</span>
        <span class="ticker-brand">${escapeHtml(d.brand || 'Amazon')}:</span>
        <span class="ticker-title-text">${escapeHtml(d.title.substring(0, 48))}...</span>
        ${isPriceFresh(d) ? `<span class="ticker-price">₹${formatNumber(d.effective_price || d.list_price)}</span>
        <span class="ticker-drop">${d.effective_discount_pct || d.discount_pct}% OFF · as of ${escapeHtml(priceAsOfLabel(d))}</span>` : '<span class="ticker-price">Check price on Amazon</span>'}
      </span>
    `).join('');

    el.tickerContent.innerHTML = html;
  }

  // ── 8. SEARCH & ASIN INSPECTOR ─────────────────────────────────────────────
  function updateDirectAmazonSearchBtn(query) {
    const btn = el.directAmazonSearchBtn || document.getElementById('directAmazonSearchBtn');
    if (!btn) return;
    const raw = (query || '').trim();
    const qEnc = encodeURIComponent(raw || 'todays deals');
    const tag = 'dammaiprasad-21';
    const url = raw
      ? `https://www.amazon.in/s?k=${qEnc}&rh=p_72%3A1318476031&s=review-rank&tag=${tag}&linkCode=ll2&ascsubtag=bb-search-bar`
      : `https://www.amazon.in/s?k=todays+deals&rh=p_72%3A1318476031%2Cp_n_pct-off-with-tax%3A2665399031&tag=${tag}&linkCode=ll2&ascsubtag=bb-search-bar`;
    btn.setAttribute('href', url);
    const shortQ = raw.length > 18 ? `${raw.substring(0, 16)}…` : raw;
    btn.innerHTML = raw
      ? `<span>🛒 Search "${escapeHtml(shortQ)}" on Amazon ↗</span>`
      : `<span>🛒 Search on Amazon ↗</span>`;
  }

  async function handleSearchInput(query, shouldScroll = false) {
    const raw = (query || '').trim();
    let cleanSearch = raw;

    // Parse budget intent when user types e.g. "earbuds under 999"
    if (raw && /\b(under|below|less\s+than|upto|up\s+to|within|से\s+कम|के\s+अंदर)\s*₹?\s*\d+/i.test(raw) && window.BBDealHelpers && typeof window.BBDealHelpers.parseVoiceBudgetIntent === 'function') {
      const parsed = window.BBDealHelpers.parseVoiceBudgetIntent(raw);
      if (parsed && parsed.maxPrice) {
        cleanSearch = parsed.query || '';
        state.filters.maxVoicePrice = parsed.maxPrice;
      }
    } else if (!raw) {
      state.filters.maxVoicePrice = null;
    }

    state.filters.search = cleanSearch;

    if (el.clearSearchBtn) {
      el.clearSearchBtn.classList.toggle('visible', raw.length > 0);
    }
    updateDirectAmazonSearchBtn(cleanSearch || raw);

    // Highlight active quick chip
    if (el.quickSearchChips) {
      el.quickSearchChips.querySelectorAll('.quick-search-chip[data-query]').forEach(chip => {
        const cq = (chip.getAttribute('data-query') || '').toLowerCase();
        chip.classList.toggle('active', cleanSearch.toLowerCase() === cq && cq.length > 0);
      });
    }

    // Reels / Short-form quick-number jump: e.g. #14 or #1
    if (/^#(\d+)$/.test(raw)) {
      const reelsNum = parseInt(raw.replace(/^#/, ''), 10);
      const targetCard = document.getElementById(`deal-${reelsNum}`) || document.querySelector(`[data-reels-num="${reelsNum}"]`);
      if (targetCard) {
        targetCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
        targetCard.classList.remove('deal-reels-highlight');
        void targetCard.offsetWidth;
        targetCard.classList.add('deal-reels-highlight');
        setTimeout(() => {
          targetCard.classList.remove('deal-reels-highlight');
        }, 3600);
        showToast(`📍 Highlighted Reel / Deal #${reelsNum}`);
        return;
      }
    }

    if (raw) {
      const resolved = await resolveUserPastedAmazonInput(raw, 'bb-analyzer');
      if (resolved && resolved.asin) {
        showAsinInspector(resolved.asin, resolved.affiliate_url);
        renderDeals();
        return;
      }
    }

    hideAsinInspector();
    renderDeals();

    if (shouldScroll) {
      const panel = el.instantSearchPanel || document.getElementById('instantSearchPanel');
      if (panel && !panel.classList.contains('hidden')) {
        panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      } else if (el.dealsGrid) {
        el.dealsGrid.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  }

  function extractAsinFromQuery(text) {
    if (!text) return null;
    const asinMatch = text.match(/\b([B0-9][A-Z0-9]{9})\b/i);
    if (asinMatch) return asinMatch[1].toUpperCase();

    const urlMatch = text.match(/(?:\/dp\/|\/gp\/product\/|\/asin\/)([A-Z0-9]{10})/i);
    if (urlMatch) return urlMatch[1].toUpperCase();

    return null;
  }

  function showAsinInspector(asin, customAffiliateUrl) {
    if (!el.asinInspectorCard) return;
    const deal = state.allDeals.find(d => d.asin === asin);
    const partnerUrl = customAffiliateUrl || toSafeAffiliateUrl(asin, 'bb-analyzer');
    const titleText = deal ? deal.title : `Amazon India Verified Product: ${asin}`;

    // Lazy-render ASIN Inspector DOM so placeholder "B0XXXXXXXX" never exists in initial HTML
    el.asinInspectorCard.innerHTML = `
      <div class="inspector-header">
        <div class="inspector-badge">⚡ INSTANT AMAZON DEAL TRACKER</div>
        <button id="closeInspectorBtn" class="btn-close-inspector" aria-label="Close Inspector">✕</button>
      </div>
      <div class="inspector-body">
        <div class="inspector-info">
          <div class="inspector-asin-chip">ASIN: <code id="inspectorAsin">${escapeHtml(asin)}</code></div>
          <h3 data-nosnippet class="inspector-title" id="inspectorTitle">${escapeHtml(titleText)}</h3>
          <p class="inspector-desc">Interactive Amazon India price history, buy verdict, bank offer calculator, and direct affiliate link:</p>
          <div class="inspector-actions">
            <a id="inspectorBuyBtn" href="${escapeHtml(partnerUrl)}" target="_blank" rel="sponsored nofollow noopener" class="btn btn-primary">
              View Deal on Amazon ↗
            </a>
            <button id="inspectorCopyBtn" type="button" class="btn btn-secondary">
              Copy Tracked Link
            </button>
            <button id="inspectorWhatsAppBtn" type="button" class="btn btn-whatsapp" style="background:#25d366;color:#fff;font-weight:700;">
              Share to WhatsApp
            </button>
          </div>
        </div>
        <div class="inspector-graph-container">
          <div id="inspectorInteractiveChart"></div>
        </div>
      </div>
    `;

    const closeBtn = el.asinInspectorCard.querySelector('#closeInspectorBtn');
    if (closeBtn) closeBtn.onclick = hideAsinInspector;

    const copyBtn = el.asinInspectorCard.querySelector('#inspectorCopyBtn');
    if (copyBtn) {
      copyBtn.onclick = () => {
        navigator.clipboard.writeText(partnerUrl).then(() => {
          copyBtn.textContent = 'Copied!';
          showToast('Tracked affiliate link copied to clipboard!');
          setTimeout(() => {
            copyBtn.textContent = 'Copy Tracked Link';
          }, 2000);
        });
      };
    }

    const waBtn = el.asinInspectorCard.querySelector('#inspectorWhatsAppBtn');
    if (waBtn) {
      waBtn.onclick = () => {
        const text = `Check out this verified Amazon deal: ${partnerUrl}`;
        window.open(`https://api.whatsapp.com/send?text=${encodeURIComponent(text)}`, '_blank', 'noopener');
      };
    }

    const chartHost = el.asinInspectorCard.querySelector('#inspectorInteractiveChart');
    if (chartHost && window.BharatBazaroPriceChart) {
      window.BharatBazaroPriceChart.mount(chartHost, {
        asin,
        days: state.activeInspectorRange || 90,
        price: deal ? (deal.effective_price || deal.list_price || 0) : 0,
        mrp: deal ? (deal.mrp || 0) : 0,
        historicalMin: deal ? (deal.historical_min || 0) : 0,
        historicalAvg: deal ? (deal.historical_avg || 0) : 0,
        historicalMax: deal ? (deal.historical_max || 0) : 0,
        couponDiscount: deal ? (deal.coupon_discount || 0) : 0,
        title: titleText,
        compact: true,
        showExtras: true,
      });
    }

    el.asinInspectorCard.classList.remove('hidden');
  }

  function updateInspectorChart(_asin, range) {
    state.activeInspectorRange = range;
  }

  function hideAsinInspector() {
    if (el.asinInspectorCard) {
      el.asinInspectorCard.classList.add('hidden');
      el.asinInspectorCard.innerHTML = '';
    }
  }

  // ── 9. FILTERING & SORTING ENGINE ──────────────────────────────────────────
  const PHONE_ACC_ALLOW = /\b(case|cover|back\s*cover|tempered|glass|screen\s*protector|charger|adapter|cable|cord|power\s*bank|holder|mount|stand|dock|earphone|headphone|buds|airpods)\b/i;
  const SMARTPHONE_BLOCK = /\b(smartphone|5g\s*phone|mobile\s*phone|iphone\s*(1[1-9]|[6789]|se|pro|max|plus|air)|galaxy\s*(s[1-9]|z|a[0-9]|m[0-9]|f[0-9]|ultra|fe)|redmi\s*note|realme|poco|iqoo|oneplus\s*(1[0-9]|[6-9]|nord|ce)|pixel\s*[0-9]|vivo\s*[vtyx]|oppo\s*(reno|f|a))\b/i;
  const LAPTOP_BLOCK = /\b(laptop|macbook|notebook|chromebook|thinkpad|ideapad|vivobook|zenbook|pavilion|inspiron|omen|tuf\s*gaming|legion)\b/i;

  function isLowRoiOrZeroCommission(d) {
    const title = (d.title || '').toLowerCase();
    const cat = (d.category || '').toLowerCase();
    const price = d.effective_price || d.list_price || 0;

    // Laptops > ₹35,000 (0.2%-1% commission cap, terrible ROI)
    if (price > 35000 && (cat.includes('laptop') || cat.includes('computing') || LAPTOP_BLOCK.test(title))) {
      return true;
    }

    // 0% commission smartphones
    if (!PHONE_ACC_ALLOW.test(title)) {
      if (cat === 'mobile' || cat === 'mobiles' || cat === 'smartphones' || cat.includes('mobiles & accessories')) {
        return true;
      }
      if (SMARTPHONE_BLOCK.test(title)) {
        return true;
      }
    }

    // Quarantine static fallback/seed items where hotness == 180 and low_price == current_price unless verified live within 12h
    const hotness = d.hotness || d.score;
    if (hotness === 180 && d.historical_min && price === d.historical_min) {
      const verifiedSec = d.last_verified_at_epoch || d.updated_at || 0;
      if (verifiedSec && (Date.now() / 1000 - verifiedSec) > 43200) {
        return true;
      }
    }

    return false;
  }

  function getFilteredDeals() {
    let result = deduplicateDeals(state.allDeals);

    // 0. Filter non-positive deals and prioritize 5%-9% categories on homepage
    result = result.filter(d => (d.effective_price || d.list_price || 0) > 0);
    if (!state.filters.category || state.filters.category === 'all') {
      result = result.filter(d => !isLowRoiOrZeroCommission(d));
    }

    // 1. Hide expired
    if (state.filters.hideExpired) {
      result = result.filter(d => !d.expired && !d.price_spiked);
    }

    // 2. Tab Filter (Drops, Loots, Smart Buckets)
    switch (state.filters.tab) {
      case 'diwali':
      case 'drops':
      case 'price_drops':
        result = result.filter(d => d.is_price_drop || d.is_diwali_steal || (d.savings_inr && d.savings_inr >= 1000) || d.price_context === 'all_time_low' || d.price_context === 'real_drop' || d.is_further_drop);
        break;
      case 'daily_essentials':
        result = result.filter(d => d.is_daily_essential || d.is_cookie_magnet || (d.category && (d.category.includes('Personal Care') || d.category.includes('Grocery') || d.category.includes('Beauty'))) || /dove|nivea|pears|cetaphil|minimalist|derma co|plum|l'oreal|tresemme|vaseline|lakme|beardo|colgate|dettol|savlon|listerine|whisper|surf excel|ariel|vim|comfort|harpic|lizol|presto|cadbury|ferrero|happilo|sampann|nescafe|davidoff/i.test(d.title || ''));
        break;
      case 'under_399':
        result = result.filter(d => (d.effective_price || d.list_price || 999999) <= 399);
        break;
      case 'loot':
        result = result.filter(d => d.is_loot);
        break;
      case 'drops':
        result = result.filter(d => d.price_context === 'all_time_low' || d.price_context === 'real_drop' || d.is_further_drop);
        break;
      case 'coupons':
        result = result.filter(d => (d.coupon_discount && d.coupon_discount > 0) || d.coupon_text || d.promo_code || d.bank_offer);
        break;
      case 'tier1':
        result = result.filter(d => d.brand_tier === 'tier1');
        break;
      case 'watchlist':
        result = result.filter(d => state.watchlist.has(d.asin));
        break;
    }

    // 3. Price Bucket Filter + Voice Max Price Filter
    const pb = state.filters.priceBucket;
    if (pb === '99' || pb === 'under-99') {
      result = result.filter(d => (d.effective_price || d.list_price) <= 99);
    } else if (pb === '199' || pb === 'under-199') {
      result = result.filter(d => (d.effective_price || d.list_price) <= 199);
    } else if (pb === '299' || pb === 'under-299') {
      result = result.filter(d => (d.effective_price || d.list_price) <= 299);
    } else if (pb === 'under-399' || pb === '399') {
      result = result.filter(d => (d.effective_price || d.list_price || 999999) <= 399);
    } else if (pb === '499' || pb === 'under-499') {
      result = result.filter(d => (d.effective_price || d.list_price) <= 499);
    } else if (pb === '999' || pb === 'under-999') {
      result = result.filter(d => (d.effective_price || d.list_price) <= 999);
    } else if (pb === '2499') {
      result = result.filter(d => (d.effective_price || d.list_price) <= 2499);
    } else if (pb === 'electronics') {
      result = result.filter(d => {
        const cat = (d.category || '').toLowerCase();
        return (cat.includes('electronic') || cat.includes('audio') || cat.includes('laptop') || cat.includes('mobile')) && (d.effective_price || 0) >= 1500;
      });
    } else if (pb === 'premium') {
      result = result.filter(d => (d.effective_price || d.list_price) > 2500);
    }

    if (state.filters.maxVoicePrice && Number.isFinite(state.filters.maxVoicePrice) && state.filters.maxVoicePrice > 0) {
      result = result.filter(d => (d.effective_price || d.list_price || 999999) <= state.filters.maxVoicePrice);
    }

    // 4. Category Filter
    if (state.filters.category && state.filters.category !== 'all') {
      result = result.filter(d => dealMatchesCategory(d, state.filters.category));
    }

    // 5. Search Filter
    if (state.filters.search) {
      const q = state.filters.search.toLowerCase();
      result = result.filter(d => {
        return (
          (d.title && d.title.toLowerCase().includes(q)) ||
          (d.brand && d.brand.toLowerCase().includes(q)) ||
          (d.asin && d.asin.toLowerCase().includes(q)) ||
          (d.category && d.category.toLowerCase().includes(q)) ||
          (d.bank_offer && d.bank_offer.toLowerCase().includes(q)) ||
          (d.promo_code && d.promo_code.toLowerCase().includes(q))
        );
      });
    }

    function getDealRecency(d) {
      return d.last_verified_at_epoch || d.posted_at_epoch || d.updated_at || 0;
    }

    // 6. Sorting (Default: Strict Recency / Most Recently Verified First)
    switch (state.filters.sort) {
      case 'newest':
        result.sort((a, b) => getDealRecency(b) - getDealRecency(a));
        break;
      case 'score':
        result.sort((a, b) => {
          // 1. Severe penalty for 0%-commission mobiles and laptops > Rs 35,000 to bottom rows
          const getZeroRoiPenalty = (d) => {
            const cat = (d.category || '').toLowerCase();
            const t = (d.title || '').toLowerCase();
            const price = d.effective_price || d.list_price || 0;
            if (cat.includes('smartphone') || cat.includes('mobile') || /\b(smartphone|mobile phone|iphone|oneplus|realme|redmi|galaxy s|iqoo|poco)\b/i.test(t)) {
              return 10;
            }
            if (price > 35000 && (cat.includes('laptop') || /\b(laptop|macbook|gaming pc|notebook)\b/i.test(t))) {
              return 8;
            }
            return 0;
          };
          const aPenalty = getZeroRoiPenalty(a);
          const bPenalty = getZeroRoiPenalty(b);
          if (aPenalty !== bPenalty) return aPenalty - bPenalty;

          // 2. Weak discounts (<25% off) never steal frontpage slots from real drops
          const aWeak = (a.effective_discount_pct || a.discount_pct || 0) < 25 ? 1 : 0;
          const bWeak = (b.effective_discount_pct || b.discount_pct || 0) < 25 ? 1 : 0;
          if (aWeak !== bWeak) return aWeak - bWeak;

          // 3. Freshness gate (<= 24h verified preferred)
          const aFresh = (a.is_fresh !== false && (a.age_hours === undefined || a.age_hours <= 24.0)) ? 1 : 0;
          const bFresh = (b.is_fresh !== false && (b.age_hours === undefined || b.age_hours <= 24.0)) ? 1 : 0;
          if (bFresh !== aFresh) return bFresh - aFresh;

          // 4. Evaluate BBDecision.heuristic (sales-first decision engine)
          const decA = (window.BBDecision && typeof window.BBDecision.heuristic === 'function')
            ? window.BBDecision.heuristic(a)
            : null;
          const decB = (window.BBDecision && typeof window.BBDecision.heuristic === 'function')
            ? window.BBDecision.heuristic(b)
            : null;
          const aKilled = decA && decA.verdict === 'kill' ? 1 : 0;
          const bKilled = decB && decB.verdict === 'kill' ? 1 : 0;
          if (aKilled !== bKilled) return aKilled - bKilled;

          // 5. Preserve the server's 70/30 Frontpage Merchandising Mix (Top 30 slots:
          // 70% ₹99-₹1,499 impulse cookie magnets + 30% ₹1,500-₹9,999 high-commission anchors, max 2/brand)
          const aIdx = typeof a._feedIdx === 'number' ? a._feedIdx : 99999;
          const bIdx = typeof b._feedIdx === 'number' ? b._feedIdx : 99999;
          const aTopSlot = aIdx < 30 ? 1 : 0;
          const bTopSlot = bIdx < 30 ? 1 : 0;
          if (aTopSlot !== bTopSlot) return bTopSlot - aTopSlot;
          if (aTopSlot && bTopSlot) return aIdx - bIdx;

          // 6. Below top 30 slots: BBDecision verdict > Conversion-First EPC > High-Commission Impulse
          const verdictRanks = { frontpage: 4, test: 3, hold: 2, kill: 1 };
          const aVerdict = decA ? (verdictRanks[decA.verdict] || 1) : 2;
          const bVerdict = decB ? (verdictRanks[decB.verdict] || 1) : 2;
          if (bVerdict !== aVerdict) return bVerdict - aVerdict;

          const aEpc = Number(a.epc_score || 0);
          const bEpc = Number(b.epc_score || 0);
          if (Math.abs(bEpc - aEpc) > 0.5) return bEpc - aEpc;

          // 7. Priority Boost for High-Commission (5%-9%) Impulse Categories & sweet-spot impulse deals (Rs 99-999)
          const isHighCommissionImpulse = (d) => {
            const cat = (d.category || '').toLowerCase();
            const t = (d.title || '').toLowerCase();
            const price = d.effective_price || d.list_price || 999999;
            let score = 0;
            if (cat.includes('home') || cat.includes('kitchen') || cat.includes('beauty') || cat.includes('personal care') || cat.includes('grocery')) {
              score += 3;
            }
            if (/\b(geyser|kettle|air fryer|mixer|grinder|cooker|pan|blender|iron|toaster|purifier|skincare|shampoo|serum|sunscreen|facewash|moisturizer|cream|detergent|dry fruit|chocolate|dove|nivea|colgate|surf excel|ariel|vim|comfort|harpic|lizol)\b/i.test(t)) {
              score += 3;
            }
            if (price >= 99 && price <= 999) {
              score += 2;
            }
            return score;
          };

          const aImpulse = isHighCommissionImpulse(a);
          const bImpulse = isHighCommissionImpulse(b);
          if (bImpulse !== aImpulse) return bImpulse - aImpulse;

          const aScore = decA ? (decA.reasons?.score || decA.confidence || 0) : (a.trending_score || a.score || 0);
          const bScore = decB ? (decB.reasons?.score || decB.confidence || 0) : (b.trending_score || b.score || 0);
          if (Math.abs(bScore - aScore) > 0.05) return bScore - aScore;

          return (getDealRecency(b) - getDealRecency(a)) || ((b.trending_score || b.score || 0) - (a.trending_score || a.score || 0));
        });
        break;
      case 'discount':
        result.sort((a, b) => (b.effective_discount_pct || b.discount_pct || 0) - (a.effective_discount_pct || a.discount_pct || 0));
        break;
      case 'price_asc':
        result.sort((a, b) => (a.effective_price || a.list_price || 0) - (b.effective_price || b.list_price || 0));
        break;
      case 'savings':
        result.sort((a, b) => (b.savings_inr || 0) - (a.savings_inr || 0));
        break;
      case 'payout':
        result.sort((a, b) => {
          const decA = (window.BBDecision && typeof window.BBDecision.heuristic === 'function') ? window.BBDecision.heuristic(a) : { est_payout_inr: 0, epc_inr: 0 };
          const decB = (window.BBDecision && typeof window.BBDecision.heuristic === 'function') ? window.BBDecision.heuristic(b) : { est_payout_inr: 0, epc_inr: 0 };
          return (decB.est_payout_inr - decA.est_payout_inr) || (decB.epc_inr - decA.epc_inr);
        });
        break;
      case 'rating':
        result.sort((a, b) => (b.rating || 0) - (a.rating || 0) || (b.review_count || 0) - (a.review_count || 0));
        break;
    }

    // High conversion rule: always keep genuine products with real names & images on top rows
    result.sort((a, b) => {
      const aGen = (!a.title || a.title.startsWith('Amazon Deal (') || a.title.length < 10) ? 1 : 0;
      const bGen = (!b.title || b.title.startsWith('Amazon Deal (') || b.title.length < 10) ? 1 : 0;
      return aGen - bGen;
    });

    return result;
  }

  // ── 10. DEAL CARD RENDERING & AMAZON CATALOG UNLOCKER ──────────────────────
  function createAmazonUnlockerCard(query) {
    const qEnc = encodeURIComponent(query);
    const tag = 'dammaiprasad-21';
    const allUrl = `https://www.amazon.in/s?k=${qEnc}&rh=p_72%3A1318476031%2Cp_n_pct-off-with-tax%3A2665399031&s=review-rank&tag=${tag}&linkCode=ll1&ascsubtag=bb-search`;
    const u499Url = `https://www.amazon.in/s?k=${qEnc}&rh=p_36%3A-49900%2Cp_72%3A1318476031&s=review-rank&tag=${tag}&linkCode=ll1&ascsubtag=bb-search`;
    const u999Url = `https://www.amazon.in/s?k=${qEnc}&rh=p_36%3A-99900%2Cp_72%3A1318476031&s=review-rank&tag=${tag}&linkCode=ll1&ascsubtag=bb-search`;
    const halfOffUrl = `https://www.amazon.in/s?k=${qEnc}&rh=p_n_pct-off-with-tax%3A2665401031%2Cp_72%3A1318476031&s=review-rank&tag=${tag}&linkCode=ll1&ascsubtag=bb-search`;

    return `
      <div class="amazon-catalog-unlocker">
        <div class="unlocker-header">
          <span class="unlocker-icon">🎯</span>
          <div>
            <h3 class="unlocker-title">Live Amazon.in 4★+ Deal Unlocker for "${escapeHtml(query)}"</h3>
            <p class="unlocker-subtitle">Search entire 20-Crore+ Amazon catalog with verified 4★+ ratings & instant discount filters</p>
          </div>
        </div>
        <div class="unlocker-actions">
          <a href="${allUrl}" target="_blank" rel="sponsored nofollow noopener" class="amazon-unlocker-btn unlocker-btn-all">
            <span>🛒 All 4★+ "${escapeHtml(query)}" Deals ↗</span>
          </a>
          <a href="${u499Url}" target="_blank" rel="sponsored nofollow noopener" class="amazon-unlocker-btn unlocker-btn-499">
            <span>🪙 "${escapeHtml(query)}" Under ₹499 ↗</span>
          </a>
          <a href="${u999Url}" target="_blank" rel="sponsored nofollow noopener" class="amazon-unlocker-btn unlocker-btn-999">
            <span>💰 "${escapeHtml(query)}" Under ₹999 ↗</span>
          </a>
          <a href="${halfOffUrl}" target="_blank" rel="sponsored nofollow noopener" class="amazon-unlocker-btn unlocker-btn-50">
            <span>🔥 50%+ OFF "${escapeHtml(query)}" Loots ↗</span>
          </a>
        </div>
      </div>
    `;
  }

  function dealMatchesCategory(d, activeCat) {
    if (!activeCat || activeCat === 'all') return true;
    if (!d || !d.category) return false;
    const filterCat = String(activeCat).toLowerCase().trim();
    const dCat = String(d.category).toLowerCase().trim();
    const title = String(d.title || '').toLowerCase();
    if (filterCat === 'audio' || filterCat === 'audio & headphones') {
      return dCat.includes('audio') || /\b(earbuds?|headphones?|neckband|speaker|soundbar|airdopes|tws)\b/i.test(title);
    }
    if (filterCat === 'electronics' || filterCat === 'electronics & audio') {
      return dCat.includes('electronic') || dCat.includes('audio') || dCat.includes('laptop');
    }
    if (filterCat === 'mobiles' || filterCat === 'mobiles & accessories') {
      return dCat.includes('mobile');
    }
    if (filterCat === 'home' || filterCat === 'home & kitchen') {
      return dCat.includes('home') || dCat.includes('kitchen');
    }
    if (filterCat === 'fashion' || filterCat === 'fashion & footwear') {
      return dCat.includes('fashion') || dCat.includes('footwear');
    }
    if (filterCat === 'grocery' || filterCat === 'personal care & grocery' || filterCat === 'beauty') {
      return dCat.includes('grocery') || dCat.includes('personal care') || dCat.includes('beauty');
    }
    return dCat === filterCat || dCat.includes(filterCat);
  }

  function renderTop3Spotlight(deals) {
    state.top3Asins = new Set();
    if (!el.top3SpotlightStrip) return;
    const isSpotlightEligible = state.filters.tab === 'all' &&
      state.filters.priceBucket === 'all' &&
      !state.filters.maxVoicePrice &&
      (!state.filters.search || state.filters.search.trim().length === 0);

    if (!isSpotlightEligible || !deals || !deals.length) {
      el.top3SpotlightStrip.style.display = 'none';
      return;
    }

    const activeCat = state.filters.category || 'all';
    const scopedPool = deduplicateDeals(deals).filter(d => {
      const eff = d.effective_price || d.list_price || 0;
      if (eff <= 0 || isPlaceholderTitle(d.title)) return false;
      if (!d.image_url || String(d.image_url).includes('/images/P/')) return false;
      if (activeCat === 'all' && isLowRoiOrZeroCommission(d)) return false;
      return dealMatchesCategory(d, activeCat);
    });

    if (scopedPool.length < 3) {
      el.top3SpotlightStrip.style.display = 'none';
      return;
    }
    el.top3SpotlightStrip.style.display = 'block';

    const pick1Candidates = [...scopedPool].sort((a, b) => {
      const aTier = a.brand_tier === 'tier1' ? 1 : 0;
      const bTier = b.brand_tier === 'tier1' ? 1 : 0;
      if (aTier !== bTier) return bTier - aTier;
      return (b.trending_score || b.score || 0) - (a.trending_score || a.score || 0);
    });
    const pick1 = pick1Candidates[0] || scopedPool[0];

    const under300 = scopedPool.filter(d => (d.effective_price || 999999) <= 299 && d.asin !== pick1.asin);
    let pick2 = null;
    if (under300.length) {
      pick2 = under300.sort((a, b) => (b.effective_discount_pct || 0) - (a.effective_discount_pct || 0))[0];
    } else {
      const rem = scopedPool.filter(d => d.asin !== pick1.asin);
      pick2 = rem.sort((a, b) => (a.effective_price || 999999) - (b.effective_price || 999999))[0] || scopedPool[1];
    }

    const couponDeals = scopedPool.filter(d => ((d.coupon_discount || 0) > 0 || d.coupon_text) && d.asin !== pick1.asin && d.asin !== pick2.asin);
    let pick3 = null;
    if (couponDeals.length) {
      pick3 = couponDeals[0];
    } else {
      const rem2 = scopedPool.filter(d => d.asin !== pick1.asin && d.asin !== pick2.asin);
      pick3 = rem2.sort((a, b) => (b.effective_discount_pct || 0) - (a.effective_discount_pct || 0))[0] || scopedPool[2];
    }

    const p2Price = pick2 ? (pick2.effective_price || pick2.list_price || 0) : 0;
    const p2Ribbon = p2Price <= 199 ? '🪙 #1 STEAL UNDER ₹199' : (p2Price <= 499 ? '🪙 #1 STEAL UNDER ₹499' : '🔥 #1 SMART VALUE PICK');
    const p3HasCoupon = pick3 && ((pick3.coupon_discount || 0) > 0 || pick3.coupon_text);
    const p3Ribbon = p3HasCoupon ? '🎟️ #1 HIDDEN COUPON PICK' : '📉 #1 BIGGEST % DROP';

    const picks = [
      { ribbon: '🏆 #1 TOP VALUE DEAL', deal: pick1 },
      { ribbon: p2Ribbon, deal: pick2 },
      { ribbon: p3Ribbon, deal: pick3 },
    ].filter(x => x && x.deal);

    picks.forEach(({ deal }) => {
      if (deal && deal.asin) state.top3Asins.add(String(deal.asin).toUpperCase());
    });

    const catHeading = (activeCat && activeCat !== 'all')
      ? `⚡ TOP 3 MUST-BUY PICKS — ${escapeHtml(activeCat.toUpperCase())}`
      : `⚡ TODAY'S TOP 3 MUST-BUY PICKS`;

    const cardsHtml = picks.map(({ ribbon, deal }) => {
      const effPrice = deal.effective_price || deal.list_price || 0;
      const mrp = (deal.mrp_verified !== false && deal.mrp > effPrice) ? deal.mrp : 0;
      const disc = mrp > effPrice ? (deal.effective_discount_pct || deal.discount_pct || 0) : 0;
      const affUrl = getAffiliateUrlWithSubtag(deal, 'bb-top3');

      return `
        <div class="spotlight-mini-card" data-asin="${escapeHtml(deal.asin)}">
          <div class="spotlight-ribbon">${ribbon}</div>
          <div style="display:flex; gap:12px; align-items:center; margin-bottom:10px;">
            <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener" style="flex-shrink:0; width:70px; height:70px; display:flex; align-items:center; justify-content:center; background:#ffffff; border-radius:8px; overflow:hidden; border:1px solid var(--border-card);">
              <img src="${escapeHtml(deal.image_url)}" alt="${escapeHtml(deal.title)}" style="max-height:60px; max-width:60px; object-fit:contain;" loading="lazy" onload="if(this.naturalWidth<=1||this.naturalHeight<=1){this.onload=null;this.src='${SVG_FALLBACK_DATA_URI}';}" onerror="this.onerror=null;this.src='${SVG_FALLBACK_DATA_URI}';">
            </a>
            <div style="flex:1; min-width:0;">
              <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener" style="font-size:0.86rem; font-weight:700; color:var(--text-main); text-decoration:none; display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; line-height:1.3; margin-bottom:4px;">
                ${escapeHtml(deal.title)}
              </a>
              ${isPriceFresh(deal) ? `<div style="display:flex; align-items:baseline; gap:6px; flex-wrap:wrap;">
                <span style="font-size:1.1rem; font-weight:800; color:#10b981;">₹${formatNumber(effPrice)}</span>
                ${mrp && mrp > effPrice ? `<span style="font-size:0.78rem; text-decoration:line-through; color:var(--text-muted);">₹${formatNumber(mrp)}</span>` : ''}
                ${disc > 0 ? `<span style="font-size:0.75rem; font-weight:700; color:#ef4444; background:rgba(239,68,68,0.12); padding:2px 6px; border-radius:4px;">${disc}% OFF</span>` : ''}
              </div>${priceAsOfHtml(deal)}` : checkPriceCtaHtml(affUrl)}
            </div>
          </div>
          <div style="display:flex; gap:8px;">
            <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener" class="btn btn-primary" style="flex:1; text-align:center; padding:7px 10px; font-size:0.82rem; font-weight:700; border-radius:var(--radius-full); text-decoration:none;">View Deal on Amazon ↗</a>
            <button type="button" class="btn-card-share" data-asin="${escapeHtml(deal.asin)}" title="1-Tap Share to WhatsApp" style="border-radius:var(--radius-full); padding:7px 10px; background:rgba(34,197,94,0.16); color:#22c55e; border:1px solid rgba(34,197,94,0.4); font-weight:700; cursor:pointer;">📲</button>
            <button type="button" class="btn-price-alert" data-asin="${escapeHtml(deal.asin)}" title="Set Target-Price Drop Alert" style="border-radius:var(--radius-full); padding:7px 10px;">🔔</button>
            <button type="button" class="btn-chart-deal btn-open-modal" data-asin="${escapeHtml(deal.asin)}" style="padding:7px 10px; font-size:0.82rem; font-weight:600; border-radius:var(--radius-full); background:var(--bg-input); color:var(--text-main); border:1px solid var(--border-card); cursor:pointer;">📈</button>
          </div>
        </div>
      `;
    }).join('');

    el.top3SpotlightStrip.innerHTML = `
      <div class="spotlight-header">
        <h2 class="spotlight-title">
          <span>${catHeading}</span>
        </h2>
        <span style="font-size:0.8rem; color:var(--text-secondary); font-weight:600;">Updated Live from 24/7 AI Radar</span>
      </div>
      <div class="spotlight-cards-grid">
        ${cardsHtml}
      </div>
    `;
  }

  // Dynamic Category Pill Hiding (Requirement 1: Never show empty category pill)
  function updateCategoryPillsVisibility() {
    if (!el.catPills) return;
    const allDeals = state.allDeals || [];
    el.catPills.forEach(pill => {
      const cat = pill.getAttribute('data-category');
      if (!cat || cat === 'all') {
        pill.style.display = '';
        return;
      }
      const matchCount = allDeals.filter(d => dealMatchesCategory(d, cat)).length;
      if (matchCount < 3) {
        pill.style.display = 'none';
      } else {
        pill.style.display = '';
      }
    });
  }

  function renderInstantSearchPanel(searchQuery, matchingDeals) {
    const panel = el.instantSearchPanel || document.getElementById('instantSearchPanel');
    if (!panel) return;

    const q = (searchQuery || '').trim();
    if (q.length < 2) {
      panel.classList.add('hidden');
      panel.innerHTML = '';
      return;
    }

    const qEnc = encodeURIComponent(q);
    const tag = 'dammaiprasad-21';
    const maxP = state.filters.maxVoicePrice;
    const allUrl = `https://www.amazon.in/s?k=${qEnc}&rh=p_72%3A1318476031&s=review-rank&tag=${tag}&linkCode=ll2&ascsubtag=bb-instant-search`;
    const u499Url = `https://www.amazon.in/s?k=${qEnc}&rh=p_36%3A-49900%2Cp_72%3A1318476031&s=review-rank&tag=${tag}&linkCode=ll2&ascsubtag=bb-instant-499`;
    const u999Url = `https://www.amazon.in/s?k=${qEnc}&rh=p_36%3A-99900%2Cp_72%3A1318476031&s=review-rank&tag=${tag}&linkCode=ll2&ascsubtag=bb-instant-999`;
    const halfOffUrl = `https://www.amazon.in/s?k=${qEnc}&rh=p_n_pct-off-with-tax%3A2665401031%2Cp_72%3A1318476031&s=review-rank&tag=${tag}&linkCode=ll2&ascsubtag=bb-instant-50off`;

    const budgetNote = maxP ? ` (Under ₹${formatNumber(maxP)})` : '';
    const previewDeals = (matchingDeals || []).slice(0, 4);

    const previewCardsHtml = previewDeals.length > 0
      ? `
        <div class="instant-deals-grid">
          ${previewDeals.map(d => {
            const effPrice = d.effective_price || d.list_price || 0;
            const mrp = (d.mrp_verified !== false && d.mrp > effPrice) ? d.mrp : 0;
            const disc = mrp > effPrice ? (d.effective_discount_pct || d.discount_pct || 0) : 0;
            const affUrl = getAffiliateUrlWithSubtag(d, 'bb-instant-card');
            return `
              <div class="instant-deal-card">
                <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener" class="instant-deal-img-wrap">
                  <img src="${escapeHtml(d.image_url)}" alt="${escapeHtml(d.title)}" class="instant-deal-img" loading="lazy" onload="if(this.naturalWidth<=1||this.naturalHeight<=1){this.onload=null;this.src='${SVG_FALLBACK_DATA_URI}';}" onerror="this.onerror=null;this.src='${SVG_FALLBACK_DATA_URI}';">
                </a>
                <div class="instant-deal-body">
                  <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener" class="instant-deal-title">${escapeHtml(d.title)}</a>
                  ${isPriceFresh(d) ? `<div class="instant-deal-price-row">
                    <span class="instant-deal-price">₹${formatNumber(effPrice)}</span>
                    ${mrp > effPrice ? `<span class="instant-deal-mrp">₹${formatNumber(mrp)}</span>` : ''}
                    ${disc > 0 ? `<span class="instant-deal-disc">${disc}% OFF</span>` : ''}
                  </div>${priceAsOfHtml(d)}` : ''}
                  <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener" class="instant-deal-cta">View Deal on Amazon ↗</a>
                </div>
              </div>
            `;
          }).join('')}
        </div>
      `
      : `
        <div class="instant-no-local-box">
          <span>No exact match in our live radar for <b>"${escapeHtml(q)}${escapeHtml(budgetNote)}"</b> — unlock verified 4★+ deals directly on Amazon.in below:</span>
        </div>
      `;

    panel.innerHTML = `
      <div class="instant-search-header">
        <div class="instant-search-title-wrap">
          <span class="instant-search-badge">⚡ LIVE SEARCH</span>
          <span class="instant-search-summary">
            ${matchingDeals.length > 0
              ? `Found <b>${matchingDeals.length}</b> verified deals for <b>"${escapeHtml(q)}${escapeHtml(budgetNote)}"</b>`
              : `Direct Amazon.in 4★+ Search for <b>"${escapeHtml(q)}${escapeHtml(budgetNote)}"</b>`}
          </span>
        </div>
        <div class="instant-search-header-actions">
          ${matchingDeals.length > 4 ? `<button type="button" id="instantScrollToGridBtn" class="btn-instant-scroll">View All ${matchingDeals.length} Deals ↓</button>` : ''}
          <button type="button" id="instantClearSearchBtn" class="btn-instant-clear" aria-label="Close search results">Clear ✕</button>
        </div>
      </div>

      ${previewCardsHtml}

      <div class="instant-amazon-bar">
        <div class="instant-amazon-label">
          <span>🎯 <b>Search Full Amazon.in 20-Crore Catalog</b> (4★+ Rated &amp; Verified Discounts):</span>
        </div>
        <div class="instant-amazon-btns">
          <a href="${allUrl}" target="_blank" rel="sponsored nofollow noopener" class="instant-amz-btn instant-amz-primary">
            🛒 All 4★+ "${escapeHtml(q)}" on Amazon.in ↗
          </a>
          <a href="${u499Url}" target="_blank" rel="sponsored nofollow noopener" class="instant-amz-btn">
            🪙 "${escapeHtml(q)}" Under ₹499 ↗
          </a>
          <a href="${u999Url}" target="_blank" rel="sponsored nofollow noopener" class="instant-amz-btn">
            💰 "${escapeHtml(q)}" Under ₹999 ↗
          </a>
          <a href="${halfOffUrl}" target="_blank" rel="sponsored nofollow noopener" class="instant-amz-btn instant-amz-hot">
            🔥 50%+ OFF "${escapeHtml(q)}" Loots ↗
          </a>
        </div>
      </div>
    `;

    panel.classList.remove('hidden');

    const scrollBtn = panel.querySelector('#instantScrollToGridBtn');
    if (scrollBtn) {
      scrollBtn.onclick = () => {
        if (el.dealsGrid) el.dealsGrid.scrollIntoView({ behavior: 'smooth', block: 'start' });
      };
    }
    const clearBtn = panel.querySelector('#instantClearSearchBtn');
    if (clearBtn) {
      clearBtn.onclick = () => {
        if (el.searchInput) el.searchInput.value = '';
        handleSearchInput('');
      };
    }
  }

  function hydrateStudioHeroAndCategories(dealsPool) {
    const valid = (dealsPool || []).filter(d => {
      if (!d || d.expired || d.price_spiked) return false;
      const eff = Number(d.effective_price || d.list_price) || 0;
      if (eff <= 0 || isPlaceholderTitle(d.title)) return false;
      if (!d.image_url || String(d.image_url).includes('/images/P/')) return false;
      return true;
    });
    if (!valid.length) return;

    // 1. Update live Hero Featured Deal Card with #1 highest-value verified drop
    const heroCard = document.getElementById('heroFeaturedDealCard');
    if (heroCard) {
      const ranked = [...valid].sort((a, b) => {
        const scoreA = computeDynamicDealScore(a) + (a.brand_tier === 'tier1' ? 8 : 0);
        const scoreB = computeDynamicDealScore(b) + (b.brand_tier === 'tier1' ? 8 : 0);
        return scoreB - scoreA;
      });
      const best = ranked[0];
      if (best) {
        const effPrice = Number(best.effective_price || best.list_price) || 0;
        const mrpVerified = best.mrp_verified !== false && best.mrp && best.mrp > effPrice;
        const mrp = mrpVerified ? Number(best.mrp) : 0;
        const disc = mrp > effPrice ? Math.round(best.effective_discount_pct || best.discount_pct || ((mrp - effPrice) / mrp) * 100) : 0;
        const savings = mrp > effPrice ? Math.max(0, mrp - effPrice) : 0;
        const cardNet = Math.round(effPrice * 0.95);
        const affUrl = getAffiliateUrlWithSubtag(best, 'bb-hero-loot');

        heroCard.setAttribute('data-asin', best.asin);
        const imgLink = document.getElementById('heroDealImgLink');
        const imgEl = document.getElementById('heroDealImg');
        const brandEl = document.getElementById('heroDealBrand');
        const titleEl = document.getElementById('heroDealTitle');
        const priceEl = document.getElementById('heroDealPrice');
        const mrpEl = document.getElementById('heroDealMrp');
        const discEl = document.getElementById('heroDealDisc');
        const savEl = document.getElementById('heroDealSavings');
        const buyBtn = document.getElementById('heroDealBuyBtn');
        const chartBtn = document.getElementById('heroDealChartBtn');

        if (imgLink) imgLink.href = affUrl;
        if (imgEl) {
          imgEl.src = best.image_url;
          imgEl.alt = best.title || 'Featured Amazon India Deal';
          imgEl.onerror = function () { this.onerror = null; this.src = SVG_FALLBACK_DATA_URI; };
        }
        if (brandEl) {
          const parts = [best.brand || 'Amazon India', best.category || 'Verified Drop'].filter(Boolean);
          brandEl.textContent = parts.join(' · ');
        }
        if (titleEl) {
          titleEl.textContent = String(best.title || '').split('|')[0].trim().slice(0, 96);
          titleEl.href = affUrl;
        }
        const heroFresh = isPriceFresh(best);
        if (priceEl) priceEl.textContent = heroFresh ? `₹${formatNumber(effPrice)}` : 'Check price on Amazon';
        if (mrpEl) {
          mrpEl.textContent = heroFresh && mrp > effPrice ? `₹${formatNumber(mrp)}` : '';
          mrpEl.style.display = heroFresh && mrp > effPrice ? '' : 'none';
        }
        if (discEl) {
          discEl.textContent = heroFresh && disc > 0 ? `${disc}% OFF` : 'AMAZON DEAL';
        }
        if (savEl) {
          savEl.textContent = heroFresh
            ? `Price as of ${priceAsOfLabel(best)}. ${BB_PRICE_NOTE}`
            : 'Prices on Amazon change often; see the current price there.';
        }
        if (buyBtn) buyBtn.href = affUrl;
        if (chartBtn) chartBtn.setAttribute('data-asin', best.asin);
        const roomBtn = document.getElementById('heroDealRoomBtn');
        if (roomBtn) roomBtn.setAttribute('data-asin', best.asin);
      }
    }

    // 2. Update Curated Category Showcase metadata (live deal counts & top discount)
    const catConfigs = [
      { id: 'catMetaHome', category: 'Home & Kitchen', fallback: 'Appliances & Cookware' },
      { id: 'catMetaElec', category: 'Electronics & Audio', fallback: 'Audio & Tech' },
      { id: 'catMetaBeauty', category: 'Personal Care & Grocery', fallback: 'Beauty & Daily Steals' },
    ];
    catConfigs.forEach(({ id, category, fallback }) => {
      const metaEl = document.getElementById(id);
      if (!metaEl) return;
      const matches = valid.filter(d => dealMatchesCategory(d, category));
      if (matches.length > 0) {
        const topDisc = Math.max(...matches.map(d => Number(d.effective_discount_pct || d.discount_pct || 0)));
        metaEl.textContent = topDisc > 0
          ? `${matches.length} live drops · Up to ${Math.round(topDisc)}% off`
          : `${matches.length} verified drops live`;
      } else {
        metaEl.textContent = `${fallback} · Verified on Amazon`;
      }
    });

    // Bind 1-click category jump cards once
    const showcase = document.getElementById('editorialCategoryShowcase');
    if (showcase && !showcase.dataset.bound) {
      showcase.dataset.bound = '1';
      showcase.querySelectorAll('[data-jump-category]').forEach(btn => {
        btn.addEventListener('click', () => {
          const targetCat = btn.getAttribute('data-jump-category') || 'all';
          state.filters.category = targetCat;
          if (el.catPills) {
            el.catPills.forEach(p => {
              p.classList.toggle('active', p.getAttribute('data-category') === targetCat);
            });
          }
          renderDeals();
          const grid = document.getElementById('dealsGrid') || document.getElementById('top3SpotlightStrip');
          if (grid) grid.scrollIntoView({ behavior: 'smooth', block: 'start' });
        });
      });
    }
  }

  function renderDeals() {
    updateCategoryPillsVisibility();
    if (!el.dealsGrid) return;
    const allFiltered = getFilteredDeals();
    const searchQuery = (state.filters.search || '').trim();
    const hasSearch = searchQuery.length >= 2;

    renderInstantSearchPanel(searchQuery, allFiltered);
    hydrateStudioHeroAndCategories(state.allDeals);
    renderTop3Spotlight(state.allDeals);

    // Deduplicate ASINs shown in Top 3 Must-Buy Picks so they never repeat in the main grid
    const deals = (state.top3Asins && state.top3Asins.size > 0 && allFiltered.length > state.top3Asins.size)
      ? allFiltered.filter(d => !state.top3Asins.has(String(d.asin || '').toUpperCase()))
      : allFiltered;

    if (!deals.length) {
      if (el.visibleCount) el.visibleCount.textContent = '0';
      if (hasSearch) {
        if (el.emptyState) el.emptyState.classList.add('hidden');
        el.dealsGrid.innerHTML = createAmazonUnlockerCard(searchQuery);
        updateWatchlistBanner();
        return;
      }
      el.dealsGrid.innerHTML = '';
      if (el.emptyState) el.emptyState.classList.remove('hidden');
      const olderContainer = document.getElementById('olderDealsContainer');
      if (olderContainer) {
        olderContainer.classList.add('hidden');
        olderContainer.innerHTML = '';
      }
      updateWatchlistBanner();
      return;
    }

    if (el.emptyState) el.emptyState.classList.add('hidden');

    const freshDeals = deals.filter(d => (d.is_fresh !== false && (d.age_hours === undefined || d.age_hours <= 24.0)));
    const olderDeals = deals.filter(d => !(d.is_fresh !== false && (d.age_hours === undefined || d.age_hours <= 24.0)));

    if (freshDeals.length > 0) {
      if (el.visibleCount) el.visibleCount.textContent = freshDeals.length;
      let html = hasSearch ? createAmazonUnlockerCard(searchQuery) : '';
      html += freshDeals.map((deal, idx) => createDealCardHtml(deal, idx, false)).join('');
      el.dealsGrid.innerHTML = html;
    } else {
      if (el.visibleCount) el.visibleCount.textContent = olderDeals.length;
      let html = hasSearch ? createAmazonUnlockerCard(searchQuery) : '';
      html += olderDeals.map((deal, idx) => createDealCardHtml(deal, idx, true)).join('');
      el.dealsGrid.innerHTML = html;
    }

    const olderContainer = document.getElementById('olderDealsContainer');
    if (olderContainer) {
      if (freshDeals.length > 0 && olderDeals.length > 0) {
        olderContainer.classList.remove('hidden');
        olderContainer.innerHTML = `
          <div class="older-deals-header" id="olderDealsToggle" role="button" tabindex="0" title="Click to toggle older deals">
            <div class="older-deals-title-wrap">
              <span class="older-deals-icon">⚠️</span>
              <div class="older-deals-text">
                <h3 class="older-deals-heading">Older Deals (Prices May Have Changed)</h3>
                <span class="older-deals-subtext">Verified &gt; 24h ago. Amazon prices fluctuate frequently.</span>
              </div>
              <span class="older-deals-badge">${olderDeals.length} Deals</span>
            </div>
            <button class="older-deals-toggle-btn" type="button" aria-expanded="false">
              <span class="older-toggle-text">Show Older Deals</span>
              <span class="older-toggle-arrow">▼</span>
            </button>
          </div>
          <div class="older-deals-grid hidden" id="olderDealsGrid">
            ${olderDeals.map((deal, idx) => createDealCardHtml(deal, idx + freshDeals.length, true)).join('')}
          </div>
        `;
        const toggleBtn = olderContainer.querySelector('#olderDealsToggle');
        if (toggleBtn) {
          toggleBtn.addEventListener('click', () => {
            const grid = document.getElementById('olderDealsGrid');
            const btnText = olderContainer.querySelector('.older-toggle-text');
            const arrow = olderContainer.querySelector('.older-toggle-arrow');
            if (grid) {
              const isHidden = grid.classList.contains('hidden');
              grid.classList.toggle('hidden', !isHidden);
              if (btnText) btnText.textContent = isHidden ? 'Hide Older Deals' : 'Show Older Deals';
              if (arrow) arrow.textContent = isHidden ? '▲' : '▼';
            }
          });
        }
      } else {
        olderContainer.classList.add('hidden');
        olderContainer.innerHTML = '';
      }
    }

    updateWatchlistBanner();
    if (window.BBShopperStudio && typeof window.BBShopperStudio.syncButtons === 'function') {
      window.BBShopperStudio.syncButtons();
    }
  }

  function isStrictAllTimeLow(d) {
    const effPrice = Number(d.effective_price || d.list_price || d.price) || 0;
    const histLow = Number(d.historical_min || effPrice);
    if (effPrice <= 0 || histLow <= 0) return false;
    return effPrice <= (histLow * 1.03);
  }

  function computeDynamicDealScore(d) {
    const effPrice = Number(d.effective_price || d.list_price || d.price) || 0;
    const mrp = Number(d.mrp) || effPrice || 1;
    const discPct = Math.min(100, Math.max(0, Number(d.effective_discount_pct || d.discount_pct || ((mrp - effPrice) / mrp) * 100)));
    const histLow = Number(d.historical_min || effPrice);
    const histAvg = Number(d.historical_avg || 0);
    const rating = Number(d.rating) || 4.0;
    const reviews = Number(d.reviews || d.review_count) || 0;
    const brandTier = String(d.brand_tier || '').toLowerCase();
    const category = String(d.category || '').toLowerCase();
    const title = String(d.title || '').toLowerCase();

    // 1. Discount Percentage (0 - 40 pts, heavy weight on >=40%)
    let scoreDisc = 0;
    if (discPct >= 60) scoreDisc = 40;
    else if (discPct >= 45) scoreDisc = 34;
    else if (discPct >= 40) scoreDisc = 28;
    else if (discPct >= 25) scoreDisc = 16;
    else scoreDisc = Math.max(0, (discPct / 25) * 10);

    // 2. Historical Low Proximity (0 - 25 pts)
    let scoreHist = 0;
    if (effPrice > 0 && effPrice <= histLow * 1.03) scoreHist = 25;
    else if (effPrice > 0 && effPrice <= histLow * 1.10) scoreHist = 16;
    else if (histAvg > 0 && effPrice < histAvg * 0.90) scoreHist = 10;

    // 3. Rating & Reviews (0 - 15 pts)
    let scoreRating = 0;
    if (rating >= 4.2 && reviews >= 500) scoreRating = 15;
    else if (rating >= 4.0 && reviews >= 100) scoreRating = 10;
    else if (rating >= 3.8) scoreRating = 6;
    else if (rating > 0 && rating < 3.6) scoreRating = -10;

    // 4. Brand Tier & Reliability (0 - 10 pts)
    let scoreBrand = 4;
    if (brandTier === 'tier1' || brandTier === 'top') scoreBrand = 10;
    else if (brandTier === 'tier2' || brandTier === 'standard') scoreBrand = 7;

    // 5. WhatsApp Conversion Boost (Sweet spot impulse buys: Home, Kitchen, Beauty, Personal Care, Under Rs 499/999) (0 - 10 pts)
    let scoreWa = 0;
    if (effPrice > 0 && effPrice <= 499) scoreWa += 6;
    else if (effPrice > 0 && effPrice <= 999) scoreWa += 4;
    const isHighComm = /kitchen|home|cookware|appliance|beauty|grooming|personal|skincare|hair|fashion|footwear|essential|grocery|snack|stationery|cable|charger|tool/.test(category + ' ' + title);
    if (isHighComm) scoreWa += 4;
    if (category.includes('smartphone') || category.includes('mobile') || title.includes('smartphone')) scoreWa -= 35;
    else if (effPrice > 35000 && category.includes('laptop')) scoreWa -= 25;

    const couponBonus = (d.coupon_text || d.promo_code || d.coupon_discount) ? 4 : 0;
    return Math.max(5, Math.min(99, Math.round(scoreDisc + scoreHist + scoreRating + scoreBrand + scoreWa + couponBonus)));
  }

  function createDealCardHtml(d, cardIndex = 0, isOlder = false) {
    if (!d || isPlaceholderTitle(d.title)) return '';
    const isSaved = state.watchlist.has(d.asin);
    const effPrice = d.effective_price || d.list_price || 0;
    if (effPrice <= 0) return '';
    const mrpVerified = d.mrp_verified !== false && d.mrp && d.mrp > effPrice;
    const mrp = mrpVerified ? d.mrp : null;
    const discPct = mrpVerified ? (d.effective_discount_pct || d.discount_pct || 0) : 0;
    const savingsInr = mrpVerified ? (d.savings_inr || Math.max(0, mrp - effPrice)) : 0;
    const ratingVerified = d.rating_verified !== false && d.rating && d.rating > 0;
    const priceFresh = isPriceFresh(d);

    const realDealScore = computeDynamicDealScore(d);
    const strictATL = isStrictAllTimeLow(d);

    // Affiliate link tracking with ascsubtag placement
    const affBtnUrl = getAffiliateUrlWithSubtag(d, 'bb-grid');
    const affImgUrl = getAffiliateUrlWithSubtag(d, 'bb-card-img');
    const affTitleUrl = getAffiliateUrlWithSubtag(d, 'bb-card-title');
    const affPriceUrl = getAffiliateUrlWithSubtag(d, 'bb-card-price');
    const affCouponUrl = getAffiliateUrlWithSubtag(d, 'bb-coupon-pill');

    // Decluttered Badges: Reel # + max 1 Primary Badge
    const badgesHtml = [];
    const reelsNum = cardIndex + 1;
    badgesHtml.push(`<span class="deal-reels-num" data-reels-num="${reelsNum}" title="Reel #${reelsNum}">#${reelsNum}</span>`);

    let matchedKw = false;
    if (state.keywordAlerts && state.keywordAlerts.length > 0) {
      const textToMatch = `${d.title || ''} ${d.brand || ''} ${d.category || ''}`.toLowerCase();
      matchedKw = state.keywordAlerts.some(kw => kw && textToMatch.includes(kw.toLowerCase().trim()));
    }

    if (matchedKw) {
      badgesHtml.push('<span class="badge-tag badge-keyword-match">🔔 MATCHES YOUR ALERT</span>');
    } else if (strictATL && discPct >= 40) {
      badgesHtml.push('<span class="badge-tag badge-loot" style="background: linear-gradient(135deg, #ef4444, #f97316); color: #fff; font-weight: 800;">🔥 ALL-TIME LOW LOOT</span>');
    } else if (d.is_loot || discPct >= 50) {
      badgesHtml.push('<span class="badge-tag badge-loot">🚨 LOOT ALERT</span>');
    } else if ((d.coupon_discount && d.coupon_discount > 0) || d.coupon_text) {
      badgesHtml.push('<span class="badge-tag badge-coupon">🎟️ COUPON DEAL</span>');
    } else if (d.brand_tier === 'tier1') {
      badgesHtml.push('<span class="badge-tag badge-tier1">🏆 TIER-1 BRAND</span>');
    } else {
      badgesHtml.push('<span class="badge-tag badge-drop">⚡ VERIFIED DROP</span>');
    }

    // Coupon Claim Checklist Banner
    let couponClaimBanner = '';
    const couponLabel = d.coupon_text || (d.coupon_discount ? `Apply ₹${formatNumber(d.coupon_discount)} coupon` : '');
    if (d.coupon_discount || d.coupon_text) {
      couponClaimBanner = `
        <div class="coupon-claim-banner clickable-coupon-pill" data-aff="${escapeHtml(affCouponUrl)}" data-promo="${escapeHtml(d.promo_code || '')}" title="Click to copy promo code and open Amazon deal">
          <span class="coupon-tick-icon">☑️</span>
          <span class="coupon-claim-text">Tick <b>"${escapeHtml(couponLabel)}"</b> on Amazon page ${d.coupon_discount ? `<span class="coupon-discount-tag">(-₹${formatNumber(d.coupon_discount)})</span>` : ''}</span>
        </div>
      `;
    }

    // Callouts (Max 1 primary callout to keep card decluttered)
    const calloutsHtml = [];
    if (d.promo_code) {
      calloutsHtml.push(`
        <div class="callout-pill callout-promo btn-copy-promo" data-promo="${escapeHtml(d.promo_code)}" title="Click to copy promo code">
          <span>🎟️ Code: <code style="font-weight:700;">${escapeHtml(d.promo_code)}</code></span>
          <span class="promo-copy-action">📋 Tap to Copy</span>
        </div>
      `);
    } else if (d.bank_offer) {
      calloutsHtml.push(`
        <div class="callout-pill callout-bank" title="${escapeHtml(d.bank_offer)}">
          <span>💳 ${escapeHtml(d.bank_offer.substring(0, 48))}...</span>
        </div>
      `);
    }

    // Card Cashback Mode (Amazon Pay ICICI 5% Off)
    let cardPriceHtml = '';
    if (state.cardDiscount) {
      const cardPrice = Math.round(effPrice * 0.95);
      const extraSavings = effPrice - cardPrice;
      cardPriceHtml = `
        <div class="card-cashback-badge">
          <span class="cashback-icon">💳</span>
          <span class="cashback-text"><b>₹${formatNumber(cardPrice)}</b> with 5% Amazon Pay (Extra ₹${formatNumber(extraSavings)} saved)</span>
        </div>
      `;
    }

    // BuyHatke Price Range Slider Bar (Only rendered when verified MRP > effPrice)
    let buyhatkeBarHtml = '';
    if (mrpVerified && mrp > effPrice) {
      const lowRef = Math.min(effPrice, d.historical_min || effPrice);
      const highRef = Math.max(mrp, d.historical_max || mrp);
      const spread = Math.max(1, highRef - lowRef);
      const posPct = Math.min(92, Math.max(4, Math.round(((effPrice - lowRef) / spread) * 100)));
      buyhatkeBarHtml = `
        <div class="buyhatke-range-box" title="Current Price vs Historical Low & MRP">
          <div class="range-labels-row">
            <span class="range-lbl range-low">Low: ₹${formatNumber(lowRef)}</span>
            <span class="range-lbl range-now">Now: ₹${formatNumber(effPrice)} ✅</span>
            <span class="range-lbl range-high">MRP: ₹${formatNumber(highRef)}</span>
          </div>
          <div class="range-track">
            <div class="range-marker" style="left: ${posPct}%;" title="Now: ₹${formatNumber(effPrice)} (${posPct}% of range)">●</div>
          </div>
        </div>
      `;
    }

    // HotUKDeals Degree Meter
    const baseDegrees = Math.round((d.score || 70) * 2.4 + (d.is_loot ? 45 : 0) + ((d.coupon_discount || 0) > 0 ? 25 : 0));
    const isUpvoted = state.upvotedDeals && state.upvotedDeals.has(d.asin);
    const currentDegrees = baseDegrees + (isUpvoted ? 1 : 0);

    // GrabOn Trust Line
    let whyBuySummary = "Lowest tracked price + verified seller";
    if (d.coupon_discount && d.coupon_discount > 0) {
      whyBuySummary = `Extra ₹${formatNumber(d.coupon_discount)} Amazon Coupon`;
    } else if (priceFresh && mrpVerified && savingsInr >= 500) {
      whyBuySummary = `Save ₹${formatNumber(savingsInr)} below MRP (${discPct}% OFF)`;
    } else if (d.brand_tier === 'tier1') {
      whyBuySummary = `Genuine Tier-1 ${d.brand || 'brand'} at verified low`;
    }
    const trustBadgeHtml = `<span class="trust-check">Price subject to change on Amazon</span>`;

    const grabonTrustHtml = `
      <div class="grabon-trust-line">
        ${trustBadgeHtml}
        <span class="trust-sep">•</span>
        <span class="trust-reason">💡 <b>Why Buy:</b> ${escapeHtml(whyBuySummary)}</span>
      </div>
    `;


    const activeAlert = state.priceAlerts && state.priceAlerts[d.asin];
    const alertBtnClass = activeAlert ? 'btn-price-alert has-active-alert' : 'btn-price-alert';
    const alertBtnLabel = activeAlert ? `🔔 Alert: ₹${formatNumber(activeAlert.target_price)}` : '🔔 Set Price Alert';

    // Core Web Vitals Image Tag
    const imgAttr = (cardIndex < 4)
      ? 'fetchpriority="high" decoding="async" width="220" height="220"'
      : (cardIndex < 12)
        ? 'decoding="async" width="220" height="220"'
        : 'loading="lazy" decoding="async" width="220" height="220"';

    return `
      <article class="deal-card ${d.is_loot ? 'is-loot' : ''}" data-asin="${escapeHtml(d.asin)}" id="deal-${reelsNum}" data-reels-num="${reelsNum}">
        <div class="card-top">
          <div class="card-badges">
            ${badgesHtml.join('')}
          </div>
          <div class="card-top-actions">
            <button class="btn-hotness-degree ${isUpvoted ? 'voted' : ''}" data-asin="${escapeHtml(d.asin)}" data-base="${baseDegrees}" title="Upvote deal hotness">
              🔥 <span class="degree-count">${currentDegrees}°</span>
            </button>
            <button class="btn-watchlist ${isSaved ? 'saved' : ''}" data-asin="${escapeHtml(d.asin)}" title="${isSaved ? 'Remove from Watchlist' : 'Save to Watchlist'}">
              ${isSaved ? '❤️' : '🤍'}
            </button>
          </div>
        </div>

        <div class="card-media">
          <div class="card-image-wrap">
            <a href="${escapeHtml(affImgUrl)}" target="_blank" rel="sponsored nofollow noopener" class="card-img-anchor" title="View Deal on Amazon.in">
              <img src="${escapeHtml(d.image_url)}" alt="${escapeHtml(d.title)}" class="card-img" ${imgAttr} onload="if(this.naturalWidth<=1||this.naturalHeight<=1){this.onload=null;this.src='${SVG_FALLBACK_DATA_URI}';}" onerror="this.onerror=null;this.src='${SVG_FALLBACK_DATA_URI}';">
            </a>
          </div>
          <div class="card-meta-bar">
            <span class="brand-chip">${escapeHtml(d.brand || d.category || 'Amazon')}</span>
            ${ratingVerified ? `
              <div class="rating-chip">
                <span>⭐ ${d.rating}</span>
                ${d.review_count ? `<span class="reviews-count">(${formatReviewCount(d.review_count)})</span>` : ''}
              </div>
            ` : ''}
          </div>
        </div>

        <div class="card-content">
          <a href="${escapeHtml(affTitleUrl)}" target="_blank" rel="sponsored nofollow noopener" class="card-title" title="${escapeHtml(d.title)}">
            ${escapeHtml(d.title)}
          </a>

          <!-- Price Waterfall (only with a <24h "as of" time; else neutral CTA) -->
          ${priceFresh ? `<div class="price-waterfall-box">
            <a href="${escapeHtml(affPriceUrl)}" target="_blank" rel="sponsored nofollow noopener" class="price-main-row-link" title="View Deal on Amazon" style="text-decoration:none; color:inherit; display:flex; align-items:baseline; gap:8px;">
              <span class="effective-price">₹${formatNumber(effPrice)}</span>
              ${mrpVerified && mrp > effPrice ? `<span class="original-mrp">₹${formatNumber(mrp)}</span>` : ''}
              ${mrpVerified && discPct > 0 ? `<span class="discount-badge">${discPct}% OFF</span>` : ''}
            </a>
            ${mrpVerified && savingsInr > 0 ? `<div class="savings-line">You save ₹${formatNumber(savingsInr)}</div>` : ''}
            ${cardPriceHtml}
            ${priceAsOfHtml(d)}
          </div>
          ${buyhatkeBarHtml}` : `<div class="price-waterfall-box">${checkPriceCtaHtml(affPriceUrl)}</div>`}
          ${couponClaimBanner}
          ${calloutsHtml.length ? `<div class="callouts-list">${calloutsHtml.join('')}</div>` : ''}
          ${grabonTrustHtml}
        </div>

        <div class="card-footer">
          <a href="${escapeHtml(affBtnUrl)}" target="_blank" rel="sponsored nofollow noopener" class="btn-buy-deal">
            <span>View Deal on Amazon ↗</span>
          </a>
          <button type="button" class="btn-card-share" data-asin="${escapeHtml(d.asin)}" title="1-Tap Share to WhatsApp with Direct Amazon Link" style="padding:8px 10px; border-radius:8px; background:rgba(34,197,94,0.14); color:#22c55e; border:1px solid rgba(34,197,94,0.38); font-size:0.8rem; font-weight:700; cursor:pointer;">
            <span>📲 WA</span>
          </button>
          <button type="button" class="${alertBtnClass}" data-asin="${escapeHtml(d.asin)}" title="Set Target-Price Drop Alert">
            <span>${escapeHtml(alertBtnLabel)}</span>
          </button>
          <button type="button" class="btn-chart-deal btn-open-modal" data-asin="${escapeHtml(d.asin)}" title="View 90-Day Price History Chart">
            <span>📈 Chart</span>
          </button>
        </div>
        <div class="card-studio-row">
          <button type="button" class="card-studio-btn btn-open-studio" data-asin="${escapeHtml(d.asin)}" data-studio-mode="room" title="Preview this product in a room or your own photo">
            Preview in Room
          </button>
          <span class="card-studio-sep" aria-hidden="true">·</span>
          <button type="button" class="card-studio-btn btn-open-studio" data-asin="${escapeHtml(d.asin)}" data-studio-mode="card" title="Generate a branded 1:1 deal card image for WhatsApp or Instagram">
            Share Card
          </button>
          <span class="card-studio-sep" aria-hidden="true">·</span>
          <button type="button" class="card-studio-btn btn-toggle-compare" data-asin="${escapeHtml(d.asin)}" title="Compare side-by-side with another deal">
            + Compare
          </button>
        </div>
      </article>
    `;
  }

  // ── 11. LAZY-RENDERED MODAL & CHART LOGIC ──────────────────────────────────
  function parseRupeeText(text) {
    const num = Number(String(text || '').replace(/[^\d.]/g, ''));
    return Number.isFinite(num) && num > 0 ? Math.round(num) : null;
  }

  function openDealModal(asin) {
    if (!asin) return;
    asin = String(asin).trim().toUpperCase();
    let deal = state.allDeals.find(d => d && String(d.asin || '').toUpperCase() === asin);
    if (!deal) {
      const cached = state.imageCache[asin] || {};
      const heroCard = document.getElementById('heroFeaturedDealCard');
      const matchesHero = heroCard && String(heroCard.getAttribute('data-asin') || '').trim().toUpperCase() === asin;
      const heroTitleEl = matchesHero ? document.getElementById('heroDealTitle') : null;
      const heroPriceEl = matchesHero ? document.getElementById('heroDealPrice') : null;
      const heroMrpEl = matchesHero ? document.getElementById('heroDealMrp') : null;
      const heroImgEl = matchesHero ? document.getElementById('heroDealImg') : null;
      const fallbackPrice = cached.price || (heroPriceEl ? parseRupeeText(heroPriceEl.textContent) : null);
      const fallbackMrp = cached.mrp || (heroMrpEl ? parseRupeeText(heroMrpEl.textContent) : null);
      deal = {
        asin: asin,
        title: cached.title || (heroTitleEl && heroTitleEl.textContent.trim()) || `Amazon India Product (${asin})`,
        effective_price: fallbackPrice,
        list_price: fallbackPrice,
        mrp: fallbackMrp,
        mrp_verified: Boolean(fallbackMrp && fallbackPrice && fallbackMrp > fallbackPrice),
        affiliate_url: `https://www.amazon.in/dp/${asin}?tag=${AMAZON_TAG}&linkCode=ll1&ascsubtag=bb-modal`,
        image_url: cached.image_url || (heroImgEl && heroImgEl.getAttribute('src')) || SVG_FALLBACK_DATA_URI,
        price_context: 'normal',
        buy_confidence: 85,
        claim_steps: [
          "Click 'View Deal on Amazon ↗' to open the official Amazon India product page.",
          "Complete checkout at the verified price on Amazon!"
        ]
      };
    }

    state.activeModalDeal = deal;
    const effPrice = deal.effective_price || deal.list_price || 0;
    const mrpVerified = deal.mrp_verified !== false && deal.mrp && deal.mrp > effPrice;
    let modalContainer = el.chartModal || document.getElementById('chartModal');
    if (!modalContainer && document.body) {
      modalContainer = document.createElement('div');
      modalContainer.id = 'chartModal';
      modalContainer.setAttribute('data-nosnippet', '');
      modalContainer.className = 'modal-overlay hidden';
      modalContainer.setAttribute('role', 'dialog');
      modalContainer.setAttribute('aria-modal', 'true');
      modalContainer.setAttribute('aria-labelledby', 'modalTitle');
      modalContainer.addEventListener('click', e => {
        if (e.target === modalContainer) closeModal();
      });
      document.body.appendChild(modalContainer);
      el.chartModal = modalContainer;
    }
    if (!modalContainer) return;

    const steps = deal.claim_steps && deal.claim_steps.length > 0 ? deal.claim_steps : [
      "Click 'View Deal on Amazon ↗' to open the official Amazon India product page.",
      'Complete checkout on Amazon (the price shown on Amazon at time of purchase applies).'
    ];

    modalContainer.innerHTML = `
      <div class="modal-card bb-modal-card-wide">
        <div class="modal-header">
          <div class="modal-title-wrap">
            <div class="bb-modal-kicker">Price Intelligence · ASIN ${escapeHtml(asin)}</div>
            <h2 id="modalTitle" class="modal-title">${escapeHtml(deal.title)}</h2>
          </div>
          <button id="closeModalBtn" class="btn-close-modal" aria-label="Close Modal">✕</button>
        </div>

        <div class="modal-body">
          <div class="modal-metrics-grid">
            <div class="metric-card">
              <span class="metric-label">${isPriceFresh(deal) ? `Price as of ${escapeHtml(priceAsOfLabel(deal))}` : 'Current Price'}</span>
              <span data-nosnippet id="modalCurrentPrice" class="metric-value font-emerald">${effPrice && isPriceFresh(deal) ? `₹${formatNumber(effPrice)}` : 'Check on Amazon'}</span>
            </div>
            <div class="metric-card">
              <span class="metric-label">Tracked Historical Min</span>
              <span data-nosnippet id="modalMinPrice" class="metric-value">${deal.historical_min ? `₹${formatNumber(deal.historical_min)}` : 'Tracking'}</span>
            </div>
            <div class="metric-card">
              <span class="metric-label">Tracked Average Price</span>
              <span data-nosnippet id="modalAvgPrice" class="metric-value">${deal.historical_avg ? `₹${formatNumber(deal.historical_avg)}` : 'Tracking'}</span>
            </div>
            <div class="metric-card">
              <span class="metric-label">MRP (List Price)</span>
              <span data-nosnippet id="modalMrpPrice" class="metric-value text-muted">${mrpVerified && isPriceFresh(deal) ? `₹${formatNumber(deal.mrp)}` : 'See Amazon'}</span>
            </div>
          </div>
          <div style="font-size:0.74rem;color:var(--text-muted);margin:6px 0 10px;">${BB_PRICE_NOTE}</div>

          <!-- Interactive Hoverable Price History Chart + Verdict + Bank Calculator + Drop Alert -->
          <div id="modalInteractiveChartHost"></div>

          <div class="modal-claim-box" id="modalClaimBox">
            <div class="claim-box-header">
              <span class="claim-box-title" id="modalClaimTitle">How to Get This Price</span>
            </div>
            <ol class="claim-steps-list" id="modalClaimStepsList">
              ${steps.map((step, idx) => `
                <li class="claim-step-item">
                  <span class="step-num">${idx + 1}</span>
                  <span class="step-desc">${escapeHtml(step)}</span>
                </li>
              `).join('')}
            </ol>
          </div>
        </div>

        <div class="modal-footer">
          <button id="modalShareBtn" type="button" class="btn btn-outline">
            <span>Share Deal</span>
          </button>
          <a id="modalBuyBtn" href="${escapeHtml(toSafeAffiliateUrl(deal.asin || deal.affiliate_url, 'bb-modal'))}" target="_blank" rel="sponsored nofollow noopener" class="btn btn-primary btn-lg">
            <span>View Deal on Amazon ↗</span>
          </a>
        </div>
      </div>
    `;

    const closeBtn = modalContainer.querySelector('#closeModalBtn');
    if (closeBtn) closeBtn.addEventListener('click', closeModal);

    const shareBtn = modalContainer.querySelector('#modalShareBtn');
    if (shareBtn) shareBtn.addEventListener('click', () => shareDeal(deal));

    const chartHost = modalContainer.querySelector('#modalInteractiveChartHost');
    if (chartHost && window.BharatBazaroPriceChart) {
      window.BharatBazaroPriceChart.mount(chartHost, {
        asin,
        days: state.activeModalRange || 90,
        price: effPrice,
        mrp: mrpVerified ? deal.mrp : 0,
        historicalMin: deal.historical_min || 0,
        historicalAvg: deal.historical_avg || 0,
        historicalMax: deal.historical_max || 0,
        couponDiscount: deal.coupon_discount || 0,
        title: deal.title || '',
        compact: false,
        showExtras: true,
      });
    }

    // Broken/unverified ASINs and non-Amazon deals get the search/Cuelinks-safe URL.
    const modalBuyBtn = modalContainer.querySelector('#modalBuyBtn');
    if (modalBuyBtn) {
      modalBuyBtn.href = getAffiliateUrlWithSubtag(deal, 'bb-modal');
      modalBuyBtn.setAttribute('rel', 'sponsored noopener');
    }

    modalContainer.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
  }
  window.openDealModal = openDealModal;

  function updateModalChart(_asin, range) {
    state.activeModalRange = range;
  }

  function renderModalAiVerdict(deal, effPrice) {
    const modalVerdictBox = document.getElementById('modalVerdictBox');
    const modalVerdictText = document.getElementById('modalVerdictText');
    const modalVerdictPill = document.getElementById('modalVerdictPill');
    if (!modalVerdictBox || !modalVerdictText) return;
    const mrpVerified = deal.mrp_verified !== false && deal.mrp && deal.mrp > effPrice;
    const discPct = mrpVerified ? (deal.effective_discount_pct || deal.discount_pct || 0) : 0;
    const rawConf = deal.buy_confidence || 75;
    const buyConf = (discPct < 25 && rawConf >= 90) ? 84 : rawConf;
    const isAllTimeLow = deal.price_context === 'all_time_low' || (deal.historical_min && effPrice <= deal.historical_min);
    const belowAvg = deal.historical_avg && effPrice < deal.historical_avg;

    if (modalVerdictPill) {
      if (isAllTimeLow || deal.is_loot) {
        modalVerdictPill.textContent = 'ALL-TIME LOW (PRIME BUY)';
        modalVerdictPill.style.color = '#10b981';
      } else if (buyConf >= 85) {
        modalVerdictPill.textContent = 'HIGH CONFIDENCE BUY';
        modalVerdictPill.style.color = '#38bdf8';
      } else {
        modalVerdictPill.textContent = 'STRONG VALUE';
        modalVerdictPill.style.color = '#f59e0b';
      }
    }

    let verdictStr = '';
    if (isAllTimeLow) {
      verdictStr = `🎯 <b>UNMATCHED DEAL: ALL-TIME LOW!</b> Current price (₹${formatNumber(effPrice)}) matches or beats the lowest recorded price in tracking history. Buy confidence is rated at <b>${buyConf}%</b>.`;
    } else if (belowAvg) {
      const diff = deal.historical_avg - effPrice;
      const pctDrop = Math.round((diff / deal.historical_avg) * 100);
      verdictStr = `📉 <b>PRICED BELOW HISTORICAL AVERAGE:</b> Trading <b>₹${formatNumber(diff)}</b> below its tracked average of ₹${formatNumber(deal.historical_avg)} (${pctDrop}% extra discount). Strong buying window.`;
    } else if (deal.coupon_discount) {
      verdictStr = `🎟️ <b>STACKABLE COUPON SAVINGS:</b> Includes a ₹${formatNumber(deal.coupon_discount)} on-page discount bringing effective price to ₹${formatNumber(effPrice)}.`;
    } else if (mrpVerified) {
      verdictStr = `✅ <b>VERIFIED VALUE:</b> Priced at ₹${formatNumber(effPrice)} with ${discPct}% discount from verified MRP (₹${formatNumber(deal.mrp)}). AI value score rated at ${deal.score || 70}/100.`;
    } else {
      verdictStr = `✅ <b>VERIFIED LIVE PRICE:</b> Currently available at ₹${formatNumber(effPrice)} on Amazon India.`;
    }

    if (!isPriceFresh(deal)) {
      verdictStr = `ℹ️ <b>CHECK TODAY'S PRICE ON AMAZON:</b> our last price check is older than 24 hours. Compare the live Amazon price with the tracked average${deal.historical_avg ? ` (₹${formatNumber(deal.historical_avg)})` : ''} before buying.`;
    }
    modalVerdictText.innerHTML = verdictStr;
  }

  function closeModal() {
    const modalContainer = el.chartModal || document.getElementById('chartModal');
    if (modalContainer) {
      modalContainer.classList.add('hidden');
      modalContainer.innerHTML = '';
    }
    document.body.style.overflow = '';
    state.activeModalDeal = null;
  }

  // ── 11B. CUSTOMER TARGET-PRICE DROP ALERT MODAL & VOICE SEARCH ─────────────
  function openPriceAlertModal(dealOrAsin) {
    let deal = typeof dealOrAsin === 'object' ? dealOrAsin : state.allDeals.find(d => d.asin === String(dealOrAsin).toUpperCase());
    if (!deal) return;
    state.activePriceAlertDeal = deal;

    const modal = document.getElementById('priceAlertModal');
    if (!modal) return;

    const effPrice = deal.effective_price || deal.list_price || 1000;
    const existing = state.priceAlerts[deal.asin] || {};
    const defaultTarget = existing.target_price || Math.max(49, Math.round(effPrice * 0.90));
    const defaultChannel = existing.channel || 'browser';
    const defaultContact = existing.contact && existing.contact !== 'local-browser' ? existing.contact : '';
    const p10 = Math.max(49, Math.round(effPrice * 0.90));
    const p20 = Math.max(49, Math.round(effPrice * 0.80));
    const pAtl = Math.max(49, Math.round(Math.min(deal.historical_min || effPrice, effPrice * 0.85)));

    modal.innerHTML = `
      <div class="modal-card price-alert-modal-card">
        <div class="modal-header">
          <div class="modal-title-wrap">
            <span class="modal-badge">🔔 TARGET-PRICE DROP ALERT</span>
            <h2 id="priceAlertModalTitle" class="modal-title">Get Notified When Price Drops</h2>
          </div>
          <button id="closePriceAlertModalBtn" type="button" class="btn-close-modal" aria-label="Close Price Alert Modal">✕</button>
        </div>

        <div class="modal-body">
          <div class="price-alert-product-summary">
            <img src="${escapeHtml(deal.image_url || SVG_FALLBACK_DATA_URI)}" alt="${escapeHtml(deal.title)}" class="price-alert-product-img" onload="if(this.naturalWidth<=1||this.naturalHeight<=1){this.onload=null;this.src='${SVG_FALLBACK_DATA_URI}';}" onerror="this.onerror=null;this.src='${SVG_FALLBACK_DATA_URI}';">
            <div style="min-width:0; flex:1;">
              <div style="font-size:0.86rem; font-weight:700; color:var(--text-main); display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden;">${escapeHtml(deal.title)}</div>
              <div style="margin-top:4px; font-size:0.84rem; color:var(--text-secondary);">
                ${isPriceFresh(deal) ? `Price as of ${escapeHtml(priceAsOfLabel(deal))}: <strong style="color:#10b981; font-size:0.98rem;">₹${formatNumber(effPrice)}</strong>` : 'Check the current price on Amazon'}
              </div>
            </div>
          </div>

          <form id="priceAlertForm" novalidate>
            <div class="price-alert-form-group">
              <label class="price-alert-label" for="priceAlertTargetInput">Your Target Buy Price (₹)</label>
              <input type="number" id="priceAlertTargetInput" class="price-alert-input" min="1" max="10000000" step="1" value="${defaultTarget}" required>
              <div class="price-alert-presets">
                <button type="button" class="btn-price-preset" data-target="${p10}">-10% (₹${formatNumber(p10)})</button>
                <button type="button" class="btn-price-preset" data-target="${p20}">-20% (₹${formatNumber(p20)})</button>
                <button type="button" class="btn-price-preset" data-target="${pAtl}">Target Low (₹${formatNumber(pAtl)})</button>
              </div>
            </div>

            <div class="price-alert-form-group">
              <span class="price-alert-label">Alert Delivery Channel</span>
              <div class="price-alert-channels" id="priceAlertChannels">
                <button type="button" class="btn-alert-channel ${defaultChannel === 'browser' ? 'active' : ''}" data-channel="browser">🌐 Browser</button>
                <button type="button" class="btn-alert-channel ${defaultChannel === 'email' ? 'active' : ''}" data-channel="email">✉️ Email</button>
                <button type="button" class="btn-alert-channel ${defaultChannel === 'telegram' ? 'active' : ''}" data-channel="telegram">📲 Telegram</button>
              </div>
            </div>

            <div class="price-alert-form-group ${defaultChannel === 'browser' ? 'hidden' : ''}" id="priceAlertContactGroup">
              <label class="price-alert-label" id="priceAlertContactLabel" for="priceAlertContactInput">
                ${defaultChannel === 'telegram' ? 'Telegram @username or Chat ID' : 'Your Email Address'}
              </label>
              <input type="text" id="priceAlertContactInput" class="price-alert-input" value="${escapeHtml(defaultContact)}"
                placeholder="${defaultChannel === 'telegram' ? '@username or numeric chat ID' : 'you@example.com'}">
            </div>

            <div id="priceAlertStatusMsg" class="price-alert-status-msg hidden" role="status"></div>

            <p style="font-size:0.74rem; color:var(--text-muted); margin:12px 0 0; line-height:1.45;">
              We only send 1 deduplicated alert when the verified Amazon price drops to or below your target. Every alert includes a 1-click unsubscribe link. As an Amazon Associate I earn from qualifying purchases.
            </p>

            <div class="modal-footer" style="padding:14px 0 0; margin-top:14px;">
              ${existing.target_price ? `<button type="button" id="deletePriceAlertBtn" class="btn btn-outline" style="color:#ef4444; border-color:rgba(239,68,68,0.4);">🗑️ Remove Alert</button>` : ''}
              <button type="submit" id="savePriceAlertBtn" class="btn btn-primary" style="flex:1;">🔔 Activate Target-Price Alert</button>
            </div>
          </form>
        </div>
      </div>
    `;

    let selectedChannel = defaultChannel;
    const targetInput = modal.querySelector('#priceAlertTargetInput');
    const contactGroup = modal.querySelector('#priceAlertContactGroup');
    const contactLabel = modal.querySelector('#priceAlertContactLabel');
    const contactInput = modal.querySelector('#priceAlertContactInput');
    const statusMsg = modal.querySelector('#priceAlertStatusMsg');

    const closeBtn = modal.querySelector('#closePriceAlertModalBtn');
    if (closeBtn) closeBtn.addEventListener('click', closePriceAlertModal);

    modal.querySelectorAll('.btn-price-preset').forEach(btn => {
      btn.addEventListener('click', () => {
        if (targetInput) targetInput.value = btn.getAttribute('data-target');
      });
    });

    modal.querySelectorAll('.btn-alert-channel').forEach(btn => {
      btn.addEventListener('click', () => {
        selectedChannel = btn.getAttribute('data-channel') || 'browser';
        modal.querySelectorAll('.btn-alert-channel').forEach(b => b.classList.toggle('active', b === btn));
        if (selectedChannel === 'browser') {
          contactGroup.classList.add('hidden');
        } else {
          contactGroup.classList.remove('hidden');
          if (selectedChannel === 'telegram') {
            contactLabel.textContent = 'Telegram @username or Chat ID';
            contactInput.placeholder = '@username or numeric chat ID';
          } else {
            contactLabel.textContent = 'Your Email Address';
            contactInput.placeholder = 'you@example.com';
          }
        }
      });
    });

    const deleteBtn = modal.querySelector('#deletePriceAlertBtn');
    if (deleteBtn) {
      deleteBtn.addEventListener('click', async () => {
        const saved = state.priceAlerts[deal.asin];
        delete state.priceAlerts[deal.asin];
        localStorage.setItem('bb_price_alerts', JSON.stringify(state.priceAlerts));
        if (saved && saved.id) {
          try {
            if (hasBackendApi()) await fetch(apiUrl(`/api/price-alerts?id=${encodeURIComponent(saved.id)}`), { method: 'DELETE' });
          } catch (_e) {}
        }
        closePriceAlertModal();
        renderDeals();
        showToast('🔕 Removed target-price alert.');
      });
    }

    const form = modal.querySelector('#priceAlertForm');
    if (form && !hasBackendApi()) {
      // Static hosting default: lead with the channels that really deliver alerts.
      form.insertAdjacentHTML('afterbegin', alertChannelsHtml());
    }
    if (form) {
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const targetVal = Number(targetInput ? targetInput.value : 0);
        const contactVal = (contactInput ? contactInput.value : '').trim();

        if (!Number.isFinite(targetVal) || targetVal <= 0) {
          statusMsg.textContent = 'Please enter a valid positive ₹ target price.';
          statusMsg.className = 'price-alert-status-msg error';
          return;
        }
        if (selectedChannel === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(contactVal)) {
          statusMsg.textContent = 'Please enter a valid email address.';
          statusMsg.className = 'price-alert-status-msg error';
          return;
        }
        if (selectedChannel === 'telegram' && !/^(?:@[a-zA-Z0-9_]{4,32}|-?\d{5,15})$/.test(contactVal)) {
          statusMsg.textContent = 'Please enter a valid Telegram @username or numeric Chat ID.';
          statusMsg.className = 'price-alert-status-msg error';
          return;
        }

        if (selectedChannel === 'browser' && 'Notification' in window && Notification.permission === 'default') {
          try {
            await Notification.requestPermission();
          } catch (_e) {}
        }

        const payload = {
          asin: deal.asin,
          title: deal.title,
          targetPrice: Math.round(targetVal),
          currentPrice: effPrice,
          channel: selectedChannel,
          contact: selectedChannel === 'browser' ? 'local-browser' : contactVal,
        };

        const saveLocally = (msgHtml) => {
          state.priceAlerts[deal.asin] = {
            id: `local_${deal.asin}`,
            asin: deal.asin,
            title: deal.title,
            target_price: Math.round(targetVal),
            current_price: effPrice,
            channel: 'browser',
            contact: 'local-browser',
          };
          localStorage.setItem('bb_price_alerts', JSON.stringify(state.priceAlerts));
          statusMsg.innerHTML = msgHtml;
          statusMsg.className = 'price-alert-status-msg success';
          renderDeals();
        };

        // Static hosting (no server): email/Telegram-DM alerts cannot be sent from
        // here, so say so and offer the channels instead of a fake "saved".
        if (!hasBackendApi()) {
          if (selectedChannel === 'browser') {
            saveLocally(`✓ Saved in this browser only (target ₹${formatNumber(Math.round(targetVal))}). For instant drops, join us:${alertChannelsHtml()}`);
            showToast(`🔔 Target saved in this browser: ₹${formatNumber(Math.round(targetVal))}`);
          } else {
            statusMsg.innerHTML = `${selectedChannel === 'email' ? 'Email' : 'Telegram DM'} alerts are not available yet.${alertChannelsHtml()}`;
            statusMsg.className = 'price-alert-status-msg error';
          }
          return;
        }

        try {
          const resp = await fetch(apiUrl('/api/price-alerts'), {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
          });
          const data = await resp.json().catch(() => null);
          if (!resp.ok || !data || !data.ok) {
            statusMsg.innerHTML = `${escapeHtml((data && data.error) || 'Could not save price alert.')}${alertChannelsHtml()}`;
            statusMsg.className = 'price-alert-status-msg error';
            return;
          }

          state.priceAlerts[deal.asin] = {
            id: data.alert.id,
            asin: deal.asin,
            title: deal.title,
            target_price: Math.round(targetVal),
            current_price: effPrice,
            channel: selectedChannel,
            contact: payload.contact,
            unsubscribe_url: data.alert.unsubscribe_url,
          };
          localStorage.setItem('bb_price_alerts', JSON.stringify(state.priceAlerts));

          statusMsg.textContent = `✓ Price alert active at ₹${formatNumber(Math.round(targetVal))} via ${selectedChannel.toUpperCase()}!`;
          statusMsg.className = 'price-alert-status-msg success';
          renderDeals();
          showToast(`🔔 Target-Price Alert set for ₹${formatNumber(Math.round(targetVal))}!`);
          setTimeout(() => {
            closePriceAlertModal();
          }, 950);
        } catch (err) {
          console.warn('Price alert save failed:', err);
          saveLocally(`Could not reach the alert server. Saved in this browser only.${alertChannelsHtml()}`);
        }
      });
    }

    modal.onclick = (ev) => {
      if (ev.target === modal) closePriceAlertModal();
    };
    modal.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
  }

  function closePriceAlertModal() {
    const modal = document.getElementById('priceAlertModal');
    if (modal) {
      modal.classList.add('hidden');
      modal.innerHTML = '';
    }
    document.body.style.overflow = '';
    state.activePriceAlertDeal = null;
  }

  function checkLocalBrowserPriceAlerts(dealsList) {
    if (!state.priceAlerts || !Array.isArray(dealsList)) return;
    let updated = false;
    dealsList.forEach(d => {
      const alertObj = state.priceAlerts[d.asin];
      if (!alertObj) return;
      const eff = d.effective_price || d.list_price || 0;
      if (eff > 0 && eff <= alertObj.target_price && alertObj.last_notified_price !== eff) {
        alertObj.last_notified_price = eff;
        updated = true;
        showToast(`🔔 Price Drop Hit! ${d.title.substring(0, 38)}... is now ₹${formatNumber(eff)} (Target: ₹${formatNumber(alertObj.target_price)})`);
        if ('Notification' in window && Notification.permission === 'granted') {
          try {
            new Notification('BharatBazaro Target-Price Drop Alert!', {
              body: `${d.title} dropped to ₹${formatNumber(eff)} (Your target: ₹${formatNumber(alertObj.target_price)}). As an Amazon Associate I earn from qualifying purchases.`,
            });
          } catch (_e) {}
        }
      }
    });
    if (updated) {
      localStorage.setItem('bb_price_alerts', JSON.stringify(state.priceAlerts));
    }
  }

  window.addEventListener('bb:price-alerts-updated', (ev) => {
    try {
      const detail = ev && ev.detail;
      if (detail && detail.asin && detail.alert) {
        state.priceAlerts[detail.asin] = detail.alert;
      } else {
        state.priceAlerts = JSON.parse(localStorage.getItem('bb_price_alerts') || '{}');
      }
      renderDeals();
    } catch (_e) {}
  });

  // ── 11C. WEB SPEECH API VOICE SEARCH (en-IN & hi-IN + Spoken Budget Intents)
  function applyVoiceTranscript(transcript) {
    const raw = String(transcript || '').trim();
    if (!raw) return;

    const parsed = (window.BBDealHelpers && typeof window.BBDealHelpers.parseVoiceBudgetIntent === 'function')
      ? window.BBDealHelpers.parseVoiceBudgetIntent(raw)
      : { rawTranscript: raw, query: raw, maxPrice: null, priceBucket: null, category: null };

    const cleanQuery = parsed.query || '';
    if (el.searchInput) {
      el.searchInput.value = cleanQuery;
    }
    state.filters.search = cleanQuery;
    state.filters.maxVoicePrice = parsed.maxPrice || null;

    if (parsed.priceBucket) {
      const bucketVal = parsed.priceBucket.replace('under-', '');
      state.filters.priceBucket = bucketVal;
      if (el.pricePills) {
        el.pricePills.forEach(p => {
          const dp = p.getAttribute('data-price');
          p.classList.toggle('active', dp === bucketVal || dp === parsed.priceBucket);
        });
      }
    } else if (parsed.maxPrice) {
      state.filters.priceBucket = 'all';
      if (el.pricePills) {
        el.pricePills.forEach(p => p.classList.toggle('active', p.getAttribute('data-price') === 'all'));
      }
    }

    if (parsed.category) {
      state.filters.category = parsed.category;
      if (el.catPills) {
        el.catPills.forEach(p => {
          p.classList.toggle('active', p.getAttribute('data-category') === parsed.category);
        });
      }
    }

    const banner = document.getElementById('voiceStatusBanner');
    if (banner) {
      const parts = [];
      if (cleanQuery) parts.push(`Search: "${escapeHtml(cleanQuery)}"`);
      if (parsed.maxPrice) parts.push(`Max Budget: ≤ ₹${formatNumber(parsed.maxPrice)}`);
      if (parsed.category) parts.push(`Category: ${escapeHtml(parsed.category)}`);
      banner.innerHTML = `
        <span>🎤 Heard (${escapeHtml(state.voiceLang)}): <b>"${escapeHtml(raw)}"</b> ${parts.length ? `→ ${parts.join(' • ')}` : ''}</span>
        <div style="display:flex; gap:8px; align-items:center;">
          <button type="button" id="voiceAskBazarAiBtn" class="btn-voice-lang" title="Send spoken query to BazarAI">⚡ Ask BazarAI</button>
          <button type="button" id="voiceClearIntentBtn" class="btn-voice-lang" title="Clear voice filter">✕</button>
        </div>
      `;
      banner.classList.remove('hidden');

      const askAiBtn = banner.querySelector('#voiceAskBazarAiBtn');
      if (askAiBtn) {
        askAiBtn.onclick = () => {
          const launcher = document.getElementById('bazaroAiLauncher');
          const drawer = document.getElementById('bazaroAiDrawer');
          const aiInput = document.getElementById('bazaroAiInput');
          const aiForm = document.getElementById('bazaroAiForm');
          if (drawer && drawer.classList.contains('hidden') && launcher) launcher.click();
          if (aiInput) {
            aiInput.value = raw;
            if (aiForm) aiForm.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
          }
        };
      }
      const clearBtn = banner.querySelector('#voiceClearIntentBtn');
      if (clearBtn) {
        clearBtn.onclick = () => {
          state.filters.maxVoicePrice = null;
          state.filters.search = '';
          if (el.searchInput) el.searchInput.value = '';
          banner.classList.add('hidden');
          renderDeals();
        };
      }
    }

    renderDeals();
  }

  window.triggerVoiceSearchQuery = applyVoiceTranscript;

  function initVoiceSearch() {
    const controls = document.getElementById('voiceSearchControls');
    const langBtn = document.getElementById('voiceLangToggle');
    const micBtn = document.getElementById('voiceSearchBtn');
    if (!controls || !langBtn || !micBtn) return;

    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec && !window.__BB_FORCE_VOICE_UI) {
      controls.classList.add('hidden');
      return;
    }

    const updateLangBtn = () => {
      const isHindi = state.voiceLang === 'hi-IN';
      langBtn.textContent = isHindi ? 'HI' : 'EN';
      langBtn.setAttribute('data-lang', state.voiceLang);
      langBtn.setAttribute('aria-label', isHindi ? 'Voice Search Language: Hindi (hi-IN)' : 'Voice Search Language: English (en-IN)');
    };
    updateLangBtn();

    langBtn.addEventListener('click', () => {
      state.voiceLang = state.voiceLang === 'en-IN' ? 'hi-IN' : 'en-IN';
      localStorage.setItem('bb_voice_lang', state.voiceLang);
      updateLangBtn();
      showToast(`🎤 Voice Search language set to ${state.voiceLang === 'hi-IN' ? 'Hindi (hi-IN)' : 'English India (en-IN)'}`);
    });

    let recognition = null;
    micBtn.addEventListener('click', () => {
      const RecClass = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!RecClass) return;

      if (state.voiceListening && recognition) {
        try { recognition.stop(); } catch (_e) {}
        return;
      }

      try {
        recognition = new RecClass();
        recognition.lang = state.voiceLang || 'en-IN';
        recognition.interimResults = false;
        recognition.maxAlternatives = 1;

        recognition.onstart = () => {
          state.voiceListening = true;
          micBtn.classList.add('listening');
          const banner = document.getElementById('voiceStatusBanner');
          if (banner) {
            banner.innerHTML = `<span>🎙️ Listening (${escapeHtml(recognition.lang)})... Speak product & budget (e.g. "earbuds under 1500")</span>`;
            banner.classList.remove('hidden');
          }
        };

        recognition.onresult = (event) => {
          const transcript = event.results?.[0]?.[0]?.transcript || '';
          if (transcript) {
            applyVoiceTranscript(transcript);
          }
        };

        recognition.onerror = (event) => {
          state.voiceListening = false;
          micBtn.classList.remove('listening');
          const banner = document.getElementById('voiceStatusBanner');
          if (banner) {
            banner.innerHTML = `<span>⚠️ Voice recognition (${escapeHtml(event.error || 'stopped')}). You can also type budget queries like "earbuds under 1500".</span>`;
            banner.classList.remove('hidden');
          }
        };

        recognition.onend = () => {
          state.voiceListening = false;
          micBtn.classList.remove('listening');
        };

        recognition.start();
      } catch (_err) {
        state.voiceListening = false;
        micBtn.classList.remove('listening');
      }
    });
  }

  // ── 12. VIRAL SHARE (Requirement 5: WhatsApp / Telegram / Clipboard) ───────
  function shareDeal(deal) {
    if (!deal) return;
    const effPrice = deal.effective_price || deal.list_price || 0;
    const mrp = (deal.mrp_verified !== false && deal.mrp > effPrice) ? deal.mrp : 0;
    const discPct = deal.effective_discount_pct || deal.discount_pct || 0;
    const shortTitle = String(deal.title || 'Amazon India Deal').trim().slice(0, 78);
    const dealPageUrl = deal.asin
      ? `https://bharatbazaro.com/deal/${encodeURIComponent(deal.asin)}`
      : 'https://bharatbazaro.com';
    const mrpPart = mrp > effPrice ? ` (MRP ~₹${formatNumber(mrp)}~)` : '';
    const discPart = discPct > 0 ? ` · ${discPct}% OFF` : '';
    const couponPart = (deal.coupon_text || deal.promo_code) ? ` + ${deal.coupon_text || deal.promo_code}` : '';

    // Crisp 3-line Indian WhatsApp forward: scannable, Amazon-policy safe, drives repeat traffic to BharatBazaro
    const shareText = [
      isPriceFresh(deal)
        ? `🔥 *${shortTitle}* — *₹${formatNumber(effPrice)}*${discPart}${mrpPart}${couponPart} (price as of ${priceAsOfLabel(deal)}; may change)`
        : `🔥 *${shortTitle}*${couponPart} — check today's price on Amazon`,
      `📉 Live Deal & Price History: ${dealPageUrl}`,
      `⚡ Today's top Amazon India steals: https://bharatbazaro.com`,
    ].join('\n');

    if (navigator.sendBeacon) {
      try {
        hasBackendApi() && navigator.sendBeacon(apiUrl('/api/track-click'), JSON.stringify({
          asin: deal.asin || '',
          subtag: 'bb-wa-share',
          channel: 'whatsapp',
          action: 'share_whatsapp',
          price: effPrice,
          category: deal.category || '',
          timestamp: new Date().toISOString()
        }));
      } catch (_) {}
    }

    const openWhatsApp = () => {
      const waUrl = `https://wa.me/?text=${encodeURIComponent(shareText)}`;
      const a = document.createElement('a');
      a.href = waUrl;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      document.body.appendChild(a);
      a.click();
      a.remove();
    };

    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      navigator.clipboard.writeText(shareText).then(() => {
        showToast('📋 3-line WhatsApp deal copied! Opening WhatsApp...');
        openWhatsApp();
      }).catch(() => {
        openWhatsApp();
      });
    } else {
      openWhatsApp();
    }
  }

  // ── 13. WATCHLIST & PROMO COPY ─────────────────────────────────────────────
  function switchFilterTab(tabName) {
    state.filters.tab = tabName;
    if (el.filterTabs) {
      el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === tabName));
    }
    updateActiveMobileNav(tabName);
    updateTabCounts();
    renderDeals();
    updateWatchlistBanner();
  }

  function updateWatchlistBanner() {
    const banner = document.getElementById('watchlistBanner');
    if (!banner) return;
    if (state.filters.tab === 'watchlist') {
      banner.classList.remove('hidden');
      const countEl = document.getElementById('watchlistBannerCount');
      if (countEl) countEl.textContent = state.watchlist.size;
      const totalEl = document.getElementById('watchlistTotalCount');
      if (totalEl) totalEl.textContent = state.allDeals ? state.allDeals.length : 59;
    } else {
      banner.classList.add('hidden');
    }
  }

  function toggleWatchlist(asin) {
    if (state.watchlist.has(asin)) {
      state.watchlist.delete(asin);
      showToast('Removed deal from Watchlist');
    } else {
      state.watchlist.add(asin);
      showToast('❤️ Deal saved to Watchlist! <span class="toast-link" id="toast-view-watchlist" role="button" tabindex="0">View Watchlist →</span>', true);
    }
    localStorage.setItem('bb_watchlist', JSON.stringify([...state.watchlist]));
    updateTabCounts();
    renderDeals();
  }

  function copyPromoCode(code) {
    if (!code) return;
    navigator.clipboard.writeText(code).then(() => {
      showToast(`🎟️ Promo code "${code}" copied to clipboard!`);
    }).catch(() => {
      showToast(`Promo code: ${code}`);
    });
  }

  function scrollToDeals() {
    const target = el.dealsGrid || document.getElementById('dealsGrid');
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  // ── 14. EVENT LISTENERS ────────────────────────────────────────────────────
  function setupEventListeners() {
    // Theme toggle
    if (el.themeToggleBtn) {
      el.themeToggleBtn.addEventListener('click', toggleTheme);
    }

    // Alerts toggle
    if (el.alertsToggleBtn) {
      el.alertsToggleBtn.addEventListener('click', toggleAlerts);
    }

    // Navbar Watchlist Button
    const navWatchlistBtn = document.getElementById('navWatchlistBtn');
    if (navWatchlistBtn) {
      navWatchlistBtn.addEventListener('click', () => {
        if (state.filters.tab === 'watchlist') {
          switchFilterTab('all');
        } else {
          switchFilterTab('watchlist');
        }
        scrollToDeals();
      });
    }

    // Watchlist Banner Back and Clear buttons + Clickable Toast
    document.addEventListener('click', (e) => {
      if (e.target.closest('#watchlistBackBtn')) {
        switchFilterTab('all');
        scrollToDeals();
      } else if (e.target.closest('#watchlistClearBtn')) {
        if (confirm('Clear all deals from your saved Watchlist?')) {
          state.watchlist.clear();
          localStorage.setItem('bb_watchlist', JSON.stringify([]));
          updateTabCounts();
          renderDeals();
          showToast('🗑️ Watchlist cleared');
        }
      } else if (e.target.closest('#toast-view-watchlist, .toast-link')) {
        e.preventDefault();
        switchFilterTab('watchlist');
        scrollToDeals();
      }
    });

    // Card Discount Mode Selector (Amazon Pay 5% Off)
    if (el.btnPriceModeStd) {
      el.btnPriceModeStd.addEventListener('click', () => {
        state.cardDiscount = false;
        el.btnPriceModeStd.classList.add('active');
        if (el.btnPriceModeCard) el.btnPriceModeCard.classList.remove('active');
        renderDeals();
      });
    }
    if (el.btnPriceModeCard) {
      el.btnPriceModeCard.addEventListener('click', () => {
        state.cardDiscount = true;
        el.btnPriceModeCard.classList.add('active');
        if (el.btnPriceModeStd) el.btnPriceModeStd.classList.remove('active');
        renderDeals();
        showToast('💳 Amazon Pay 5% Cashback applied to all deal prices!');
      });
    }

    // Modal Timeframe Switcher
    document.querySelectorAll('.modal-timeframe-btns .timeframe-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const range = parseInt(btn.getAttribute('data-range'), 10) || 90;
        if (state.activeModalDeal) {
          updateModalChart(state.activeModalDeal.asin, range);
        }
      });
    });

    // Inspector Timeframe Switcher
    document.querySelectorAll('.inspector-timeframes .timeframe-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const range = parseInt(btn.getAttribute('data-range'), 10) || 90;
        const asin = el.inspectorAsin ? el.inspectorAsin.textContent.trim() : '';
        if (asin && asin !== 'B0XXXXXXXX') {
          updateInspectorChart(asin, range);
        }
      });
    });

    // Mobile Bottom Navigation (Requirement 6)
    if (el.mNavAll) {
      el.mNavAll.addEventListener('click', () => {
        updateActiveMobileNav('all');
        state.filters.tab = 'all';
        state.filters.priceBucket = 'all';
        state.filters.category = 'all';
        el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === 'all'));
        renderDeals();
        scrollToDeals();
      });
    }
    if (el.mNavLoot) {
      el.mNavLoot.addEventListener('click', () => {
        updateActiveMobileNav('loot');
        state.filters.tab = 'loot';
        el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === 'loot'));
        renderDeals();
        scrollToDeals();
      });
    }
    if (el.mNavCoupons) {
      el.mNavCoupons.addEventListener('click', () => {
        updateActiveMobileNav('coupons');
        state.filters.tab = 'coupons';
        el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === 'coupons'));
        renderDeals();
        scrollToDeals();
      });
    }
    if (el.mNavAsin) {
      el.mNavAsin.addEventListener('click', () => {
        if (el.searchInput) {
          el.searchInput.focus();
          el.searchInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
      });
    }

    function updateActiveMobileNav(tabName) {
      document.querySelectorAll('.mobile-bottom-nav .mobile-nav-btn').forEach(b => {
        if (b.getAttribute('data-tab')) {
          b.classList.toggle('active', b.getAttribute('data-tab') === tabName);
        }
      });
    }

    // Hero KPI Stat Cards & Live Radar Status Badge Click Handlers
    function handleViewAllDeals() {
      state.filters.tab = 'all';
      state.filters.priceBucket = 'all';
      state.filters.category = 'all';
      el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === 'all'));
      el.pricePills.forEach(p => p.classList.toggle('active', p.getAttribute('data-price') === 'all'));
      el.catPills.forEach(c => c.classList.toggle('active', c.getAttribute('data-category') === 'all'));
      renderDeals();
      scrollToDeals();
    }

    if (el.statCardLiveDeals) {
      el.statCardLiveDeals.addEventListener('click', handleViewAllDeals);
      el.statCardLiveDeals.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') handleViewAllDeals(); });
    }
    if (el.radarStatusBadge) {
      el.radarStatusBadge.addEventListener('click', handleViewAllDeals);
      el.radarStatusBadge.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') handleViewAllDeals(); });
    }

    function handleViewLootDeals() {
      state.filters.tab = 'loot';
      el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === 'loot'));
      renderDeals();
      scrollToDeals();
    }
    if (el.statCardLoot) {
      el.statCardLoot.addEventListener('click', handleViewLootDeals);
      el.statCardLoot.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') handleViewLootDeals(); });
    }

    function handleSortByDiscount() {
      state.filters.tab = 'all';
      state.filters.sort = 'discount';
      if (el.sortSelect) el.sortSelect.value = 'discount';
      el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === 'all'));
      renderDeals();
      scrollToDeals();
    }
    if (el.statCardMaxDiscount) {
      el.statCardMaxDiscount.addEventListener('click', handleSortByDiscount);
      el.statCardMaxDiscount.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') handleSortByDiscount(); });
    }

    function handleSortBySavings() {
      state.filters.tab = 'all';
      state.filters.sort = 'savings';
      if (el.sortSelect) el.sortSelect.value = 'savings';
      el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === 'all'));
      renderDeals();
      scrollToDeals();
    }
    if (el.statCardSavings) {
      el.statCardSavings.addEventListener('click', handleSortBySavings);
      el.statCardSavings.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') handleSortBySavings(); });
    }

    // Search input, Search button, and Quick Search Chips
    if (el.searchInput) {
      el.searchInput.addEventListener('input', e => handleSearchInput(e.target.value, false));
      el.searchInput.addEventListener('keydown', e => {
        if (e.key === 'Enter') {
          e.preventDefault();
          handleSearchInput(el.searchInput.value, true);
        }
      });
    }
    if (el.searchSubmitBtn) {
      el.searchSubmitBtn.addEventListener('click', () => {
        const val = el.searchInput ? el.searchInput.value : '';
        if (!val.trim() && el.searchInput) {
          el.searchInput.focus();
          return;
        }
        handleSearchInput(val, true);
      });
    }
    if (el.clearSearchBtn) {
      el.clearSearchBtn.addEventListener('click', () => {
        if (el.searchInput) el.searchInput.value = '';
        state.filters.maxVoicePrice = null;
        handleSearchInput('', false);
        if (el.searchInput) el.searchInput.focus();
      });
    }
    if (el.quickSearchChips) {
      el.quickSearchChips.addEventListener('click', e => {
        const chip = e.target.closest('.quick-search-chip[data-query]');
        if (!chip) return;
        e.preventDefault();
        const q = chip.getAttribute('data-query') || '';
        const maxP = chip.getAttribute('data-max-price');
        const fullQuery = maxP ? `${q} under ${maxP}` : q;
        if (el.searchInput) el.searchInput.value = fullQuery;
        handleSearchInput(fullQuery, false);
      });
    }

    // Close Inspector
    if (el.closeInspectorBtn) {
      el.closeInspectorBtn.addEventListener('click', hideAsinInspector);
    }

    // Toggle Mobile Filters Drawer
    if (el.btnToggleFilters && el.filtersDrawer) {
      el.btnToggleFilters.addEventListener('click', () => {
        const isCollapsed = el.filtersDrawer.classList.contains('collapsed');
        if (isCollapsed) {
          el.filtersDrawer.classList.remove('collapsed');
          el.filtersDrawer.classList.add('expanded');
          el.btnToggleFilters.classList.add('is-expanded');
          el.btnToggleFilters.setAttribute('aria-expanded', 'true');
        } else {
          el.filtersDrawer.classList.remove('expanded');
          el.filtersDrawer.classList.add('collapsed');
          el.btnToggleFilters.classList.remove('is-expanded');
          el.btnToggleFilters.setAttribute('aria-expanded', 'false');
        }
      });
    }

    // Filter Tabs
    el.filterTabs.forEach(tab => {
      tab.addEventListener('click', () => {
        el.filterTabs.forEach(t => t.classList.remove('active'));
        tab.classList.add('active');
        state.filters.tab = tab.getAttribute('data-tab');
        updateActiveMobileNav(state.filters.tab);
        renderDeals();
        scrollToDeals();
      });
    });

    // Price Store Pills
    el.pricePills.forEach(pill => {
      pill.addEventListener('click', () => {
        el.pricePills.forEach(p => p.classList.remove('active'));
        pill.classList.add('active');
        state.filters.priceBucket = pill.getAttribute('data-price');
        renderDeals();
        scrollToDeals();
      });
    });

    // Category Pills
    el.catPills.forEach(pill => {
      pill.addEventListener('click', () => {
        el.catPills.forEach(p => p.classList.remove('active'));
        pill.classList.add('active');
        state.filters.category = pill.getAttribute('data-category');
        renderDeals();
        scrollToDeals();
      });
    });

    // Hide Expired Checkbox
    if (el.hideExpiredCheck) {
      el.hideExpiredCheck.addEventListener('change', e => {
        state.filters.hideExpired = e.target.checked;
        renderDeals();
      });
    }

    // Sort Dropdown
    if (el.sortSelect) {
      el.sortSelect.addEventListener('change', e => {
        state.filters.sort = e.target.value;
        renderDeals();
      });
    }

    // Refresh Button
    if (el.refreshBtn) {
      el.refreshBtn.addEventListener('click', () => fetchData(false));
    }

    // Reset Filters Button
    if (el.resetFiltersBtn) {
      el.resetFiltersBtn.addEventListener('click', () => {
        state.filters.search = '';
        state.filters.tab = 'all';
        state.filters.priceBucket = 'all';
        state.filters.category = 'all';
        if (el.searchInput) el.searchInput.value = '';
        el.filterTabs.forEach(t => t.classList.toggle('active', t.getAttribute('data-tab') === 'all'));
        el.pricePills.forEach(p => p.classList.toggle('active', p.getAttribute('data-price') === 'all'));
        el.catPills.forEach(c => c.classList.toggle('active', c.getAttribute('data-category') === 'all'));
        updateActiveMobileNav('all');
        hideAsinInspector();
        renderDeals();
      });
    }

    // Modal Close
    if (el.closeModalBtn) el.closeModalBtn.addEventListener('click', closeModal);
    if (el.chartModal) {
      el.chartModal.addEventListener('click', e => {
        if (e.target === el.chartModal) closeModal();
      });
    }

    // Modal Share
    if (el.modalShareBtn) {
      el.modalShareBtn.addEventListener('click', () => shareDeal(state.activeModalDeal));
    }

    // Delegated clicks inside Deals Grid
    if (el.dealsGrid) {
      el.dealsGrid.addEventListener('click', e => {
        // Clickable coupon banner
        const couponPill = e.target.closest('.clickable-coupon-pill');
        if (couponPill) {
          e.preventDefault();
          const affUrl = couponPill.getAttribute('data-aff');
          const promo = couponPill.getAttribute('data-promo');
          if (promo) copyPromoCode(promo);
          showToast('☑️ Coupon instruction noted! Tick the checkbox on Amazon page — Opening deal...', 'success', 3500);
          if (affUrl) window.open(affUrl, '_blank', 'noopener');
          return;
        }

        // HotUKDeals Degree Meter
        const heatBtn = e.target.closest('.btn-hotness-degree');
        if (heatBtn) {
          e.preventDefault();
          const asin = heatBtn.getAttribute('data-asin');
          const base = parseInt(heatBtn.getAttribute('data-base') || '150', 10);
          if (!state.upvotedDeals.has(asin)) {
            state.upvotedDeals.add(asin);
            localStorage.setItem('bb_upvoted_deals', JSON.stringify([...state.upvotedDeals]));
            heatBtn.classList.add('voted');
            const countEl = heatBtn.querySelector('.degree-count');
            if (countEl) countEl.textContent = `${base + 1}°`;
            showToast('🔥 Voted Hot! Added +1° to deal heat score', 'success', 2500);
          } else {
            showToast('🔥 You already upvoted this hot deal!', 'info', 2000);
          }
          return;
        }

        // Watchlist heart
        const watchBtn = e.target.closest('.btn-watchlist');
        if (watchBtn) {
          e.preventDefault();
          const asin = watchBtn.getAttribute('data-asin');
          toggleWatchlist(asin);
          return;
        }

        // Promo code copy
        const promoBtn = e.target.closest('.btn-copy-promo');
        if (promoBtn) {
          e.preventDefault();
          const code = promoBtn.getAttribute('data-promo');
          copyPromoCode(code);
          return;
        }

        // Share button click
        const shareBtn = e.target.closest('.btn-card-share');
        if (shareBtn) {
          e.preventDefault();
          const asin = shareBtn.getAttribute('data-asin');
          const deal = state.allDeals.find(d => d.asin === asin);
          if (deal) shareDeal(deal);
          return;
        }

        // Set Price Alert button click
        const alertBtn = e.target.closest('.btn-price-alert');
        if (alertBtn) {
          e.preventDefault();
          const asin = alertBtn.getAttribute('data-asin');
          openPriceAlertModal(asin);
          return;
        }

        // Open Modal
        const modalBtn = e.target.closest('.btn-open-modal');
        if (modalBtn) {
          e.preventDefault();
          const asin = modalBtn.getAttribute('data-asin');
          openDealModal(asin);
          return;
        }
      });
    }

    // Delegated clicks inside Top 3 Spotlight Strip
    if (el.top3SpotlightStrip) {
      el.top3SpotlightStrip.addEventListener('click', e => {
        const shareBtn = e.target.closest('.btn-card-share');
        if (shareBtn) {
          e.preventDefault();
          const asin = shareBtn.getAttribute('data-asin');
          const deal = state.allDeals.find(d => d.asin === asin);
          if (deal) shareDeal(deal);
          return;
        }
        const alertBtn = e.target.closest('.btn-price-alert');
        if (alertBtn) {
          e.preventDefault();
          openPriceAlertModal(alertBtn.getAttribute('data-asin'));
          return;
        }
        const modalBtn = e.target.closest('.btn-open-modal');
        if (modalBtn) {
          e.preventDefault();
          openDealModal(modalBtn.getAttribute('data-asin'));
        }
      });
    }

    // Global delegated clicks for Hero Featured Deal Card "Chart" button & any .btn-open-modal outside dealsGrid/top3SpotlightStrip
    document.addEventListener('click', e => {
      if (e.defaultPrevented) return;
      const modalBtn = e.target.closest('.btn-open-modal, #heroDealChartBtn');
      if (!modalBtn) return;
      if (el.dealsGrid && el.dealsGrid.contains(modalBtn)) return;
      if (el.top3SpotlightStrip && el.top3SpotlightStrip.contains(modalBtn)) return;
      const asinOwner = modalBtn.getAttribute('data-asin')
        ? modalBtn
        : modalBtn.closest('[data-asin]');
      const asin = asinOwner ? String(asinOwner.getAttribute('data-asin') || '').trim() : '';
      if (!asin) return;
      e.preventDefault();
      openDealModal(asin);
    });

    // View Mode Toggle
    if (el.btnViewGrid) el.btnViewGrid.addEventListener('click', () => setViewMode('grid'));
    if (el.btnViewCompact) el.btnViewCompact.addEventListener('click', () => setViewMode('compact'));

    // Keyword Alerts UI
    if (el.btnKeywordAlerts) {
      el.btnKeywordAlerts.addEventListener('click', (e) => {
        e.stopPropagation();
        if (el.keywordAlertsPopover) el.keywordAlertsPopover.classList.toggle('hidden');
      });
    }
    if (el.keywordAlertsClose) {
      el.keywordAlertsClose.addEventListener('click', () => {
        if (el.keywordAlertsPopover) el.keywordAlertsPopover.classList.add('hidden');
      });
    }
    if (el.keywordAlertAddBtn && el.keywordAlertInput) {
      el.keywordAlertAddBtn.addEventListener('click', () => addKeywordAlert(el.keywordAlertInput.value));
      el.keywordAlertInput.addEventListener('keydown', e => {
        if (e.key === 'Enter') {
          e.preventDefault();
          addKeywordAlert(el.keywordAlertInput.value);
        }
      });
    }
    if (el.keywordTagsContainer) {
      el.keywordTagsContainer.addEventListener('click', e => {
        const remBtn = e.target.closest('.remove-tag');
        if (remBtn) {
          removeKeywordAlert(remBtn.getAttribute('data-kw'));
        }
      });
    }

    // Ticker Item Clicks
    if (el.tickerContent) {
      el.tickerContent.addEventListener('click', e => {
        const item = e.target.closest('.ticker-item');
        if (item) {
          const asin = item.getAttribute('data-asin');
          openDealModal(asin);
        }
      });
    }

    // Keyboard Shortcuts (/ or Ctrl+K to search, Esc to close modal)
    document.addEventListener('keydown', e => {
      if ((e.key === '/' || (e.ctrlKey && e.key === 'k')) && document.activeElement !== el.searchInput) {
        e.preventDefault();
        if (el.searchInput) {
          el.searchInput.focus();
          el.searchInput.select();
        }
      }
      if (e.key === 'Escape') {
        closeModal();
      }
    });
  }

  // ── 15. AUTO REFRESH COUNTDOWN ─────────────────────────────────────────────
  function startAutoRefreshTimer() {
    clearInterval(state.countdownTimer);
    state.countdownTimer = setInterval(() => {
      state.countdownSeconds -= 1;
      if (el.syncTime) {
        el.syncTime.textContent = `Auto-refreshing in ${state.countdownSeconds}s`;
      }
      if (state.countdownSeconds <= 0) {
        state.countdownSeconds = state.refreshIntervalSeconds;
        fetchData(true);
      }
    }, 1000);
  }

  // ── 16. ROUTING & DEEP LINKING ─────────────────────────────────────────────
  const CATEGORY_SLUG_MAP = {
    'mobiles': 'Mobiles & Accessories',
    'mobile': 'Mobiles & Accessories',
    'electronics': 'Electronics & Audio',
    'laptops': 'Laptops & Computing',
    'audio': 'Audio & Headphones',
    'home': 'Home & Kitchen',
    'fashion': 'Fashion & Footwear',
    'grocery': 'Personal Care & Grocery',
  };

  function detectInitialRoute() {
    let cat = (typeof window !== 'undefined' && window.INITIAL_CATEGORY) || null;
    let filter = (typeof window !== 'undefined' && window.INITIAL_FILTER) || null;
    let maxPrice = (typeof window !== 'undefined' && window.INITIAL_MAX_PRICE) ? String(window.INITIAL_MAX_PRICE) : null;

    const path = (typeof window !== 'undefined' && window.location.pathname ? window.location.pathname : '').toLowerCase();
    if (!cat && !filter && !maxPrice) {
      if (path.includes('mobiles')) cat = 'mobiles';
      else if (path.includes('electronics')) cat = 'electronics';
      else if (path.includes('home')) cat = 'home';
      else if (path.includes('fashion')) cat = 'fashion';
      else if (path.includes('grocery')) cat = 'grocery';
      else if (path.includes('deals') || path.includes('loot-of-the-day')) filter = 'loot';
      else if (path.includes('coupons')) filter = 'coupons';
      else if (path.includes('under-99')) maxPrice = '99';
      else if (path.includes('under-199')) maxPrice = '199';
      else if (path.includes('under-299')) maxPrice = '299';
      else if (path.includes('under-499')) maxPrice = '499';
      else if (path.includes('under-999')) maxPrice = '999';
    }

    if (typeof window !== 'undefined' && window.location.search) {
      const params = new URLSearchParams(window.location.search);
      const qCat = params.get('category');
      if (qCat) cat = qCat;
      const qTab = params.get('tab') || params.get('filter');
      if (qTab) filter = qTab;
      const qPrice = params.get('price') || params.get('max_price');
      if (qPrice) maxPrice = qPrice;
      const qSearch = (params.get('q') || params.get('search') || '').trim();
      return { category: cat, filter: filter, maxPrice: maxPrice, q: qSearch, asin: params.get('asin') };
    }

    return { category: cat, filter: filter, maxPrice: maxPrice, q: '', asin: null };
  }

  function handleUrlRouting() {
    const route = detectInitialRoute();

    if (route.category) {
      const mapped = CATEGORY_SLUG_MAP[route.category.toLowerCase()] || route.category;
      state.filters.category = mapped;
      if (el.catPills) {
        el.catPills.forEach(p => {
          const pCat = p.getAttribute('data-category');
          const isActive = pCat && (
            pCat.toLowerCase() === mapped.toLowerCase() ||
            pCat.toLowerCase() === route.category.toLowerCase()
          );
          p.classList.toggle('active', !!isActive);
        });
      }
    }

    if (route.filter) {
      state.filters.tab = route.filter;
      if (el.filterTabs) {
        el.filterTabs.forEach(t => {
          const tTab = t.getAttribute('data-tab');
          t.classList.toggle('active', tTab === route.filter);
        });
      }
      if (route.filter === 'loot' && el.mNavLoot && el.mNavAll) {
        el.mNavLoot.classList.add('active');
        el.mNavAll.classList.remove('active');
      } else if (route.filter === 'coupons' && el.mNavCoupons && el.mNavAll) {
        el.mNavCoupons.classList.add('active');
        el.mNavAll.classList.remove('active');
      }
    }

    if (route.maxPrice) {
      state.filters.priceBucket = String(route.maxPrice);
      if (el.pricePills) {
        el.pricePills.forEach(p => {
          const pPrice = p.getAttribute('data-price');
          p.classList.toggle('active', pPrice === String(route.maxPrice));
        });
      }
    }

    if (route.q) {
      state.filters.search = route.q;
      if (el.searchInput) el.searchInput.value = route.q;
    }

    if (route.asin) {
      setTimeout(() => {
        openDealModal(route.asin.toUpperCase());
      }, 600);
    }
  }


  // ── 15. EXIT INTENT & SPOTLIGHT LOOT MODAL ────────────────────────────────
  const sessionStartTime = Date.now();

  function triggerExitModal() {
    if (sessionStorage.getItem('bb_exit_offer_shown')) return;
    if (sessionStorage.getItem('bb_clicked_deal')) return;
    if (Date.now() - sessionStartTime < 15000) return;
    if (!state.allDeals || !state.allDeals.length) return;

    const validDeals = state.allDeals.filter(d => {
      const t = d.title || '';
      return !t.startsWith('Amazon Deal (') && t.length >= 10;
    });

    const under999 = validDeals.filter(d => (d.effective_price || d.list_price || 999999) <= 999);
    const candidateList = under999.length ? under999 : (validDeals.length ? validDeals : state.allDeals);
    candidateList.sort((a, b) => {
      const aScore = (a.trending_score || a.score || 0) + (a.effective_discount_pct || 0);
      const bScore = (b.trending_score || b.score || 0) + (b.effective_discount_pct || 0);
      return bScore - aScore;
    });

    const topDeal = candidateList[0];
    if (!topDeal) return;

    const modal = document.getElementById('exitIntentModal');
    const container = document.getElementById('exitModalDealContent');
    if (!modal || !container) return;

    const p = topDeal.effective_price || topDeal.list_price || 0;
    const mrp = topDeal.mrp || topDeal.original_price;
    const disc = topDeal.effective_discount_pct || topDeal.discount_pct || 0;
    const affUrl = getAffiliateUrlWithSubtag(topDeal, 'bb-exit-modal');
    const svgPlaceholder = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMDAiIGhlaWdodD0iMzAwIiB2aWV3Qm94PSIwIDAgMzAwIDMwMCI+PGRlZnM+PGxpbmVhckdyYWRpZW50IGlkPSJiZyIgeDE9IjAlIiB5MT0iMCUiIHgyPSIxMDAlIiB5Mj0iMTAwJSI+PHN0b3Agb2Zmc2V0PSIwJSIgc3RvcC1jb2xvcj0iI2Y4ZmFmYyIvPjxzdG9wIG9mZnNldD0iMTAwJSIgc3RvcC1jb2xvcj0iI2UyZThmMCIvPjwvbGluZWFyR3JhZGllbnQ+PC9kZWZzPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbGw9InVybCgjYmcpIiByeD0iMTYiLz48Y2lyY2xlIGN4PSIxNTAiIGN5PSIxMjAiIHI9IjUwIiBmaWxsPSIjZmVmM2M3Ii8+PHRleHQgeD0iMTUwIiB5PSIxMzIiIGZvbnQtc2l6ZT0iNTIiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGRvbWluYW50LWJhc2VsaW5lPSJtaWRkbGUiPvKaITwvdGV4dD48dGV4dCB4PSIxNTAiIHk9IjIwMCIgZm9udC1zaXplPSIxNSIgZm9udC13ZWlnaHQ9IjcwMCIgZmlsbD0iIzBmMTcyYSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZm9udC1mYW1pbHk9InNhbnMtc2VyaWYiPkFtYXpvbiBWZXJpZmllZCBEZWFsPC90ZXh0Pjx0ZXh0IHg9IjE1MCIgeT0iMjIyIiBmb250LXNpemU9IjEyIiBmb250LXdlaWdodD0iNjAwIiBmaWxsPSIjNjQ3NDhiIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBmb250LWZhbWlseT0ic2Fucy1zZXJpZiI+Q2xpY2sgdG8gZmluZCBvbiBBbWF6b24g4oaXPC90ZXh0Pjwvc3ZnPg==";

    container.innerHTML = `
      <div class="exit-deal-card">
        <div class="exit-deal-media">
          <img src="${escapeHtml(topDeal.image_url)}" alt="${escapeHtml(topDeal.title)}" class="exit-deal-img" loading="lazy" onload="if(this.naturalWidth<=1||this.naturalHeight<=1){this.src='${svgPlaceholder}';}" onerror="this.src='${svgPlaceholder}';">
        </div>
        <div class="exit-deal-info">
          <div class="exit-deal-brand">${escapeHtml(topDeal.brand || 'Amazon')}</div>
          <h4 class="exit-deal-title">${escapeHtml(topDeal.title)}</h4>
          <div class="exit-deal-prices">
            <span class="exit-deal-effective">₹${formatNumber(p)}</span>
            ${mrp && mrp > p ? `<span class="exit-deal-mrp">₹${formatNumber(mrp)}</span>` : ''}
            ${disc > 0 ? `<span class="exit-deal-disc">${disc}% OFF</span>` : ''}
          </div>
          ${topDeal.coupon_discount ? `<div class="exit-deal-coupon">🎟️ Includes ₹${formatNumber(topDeal.coupon_discount)} Amazon Checkbox Coupon</div>` : ''}
        </div>
      </div>
      <div class="exit-modal-ctas">
        <a href="${affUrl}" target="_blank" rel="sponsored nofollow noopener" class="btn-exit-buy" id="exitModalBuyBtn">
          <span>🛒 Grab This Deal on Amazon @ ₹${formatNumber(p)} ↗</span>
        </a>
        <a href="https://t.me/Flash_Deals_Flipkart_Amazon" target="_blank" rel="noopener noreferrer" class="btn-exit-tg">
          <span>📲 Join Instant Telegram Loot Channel</span>
        </a>
      </div>
    `;

    modal.classList.remove('hidden');
    sessionStorage.setItem('bb_exit_offer_shown', '1');
  }

  function setupExitIntentListeners() {
    // Desktop mouseleave near top
    document.addEventListener('mouseleave', (e) => {
      if (e.clientY <= 25) {
        triggerExitModal();
      }
    });

    // Mobile / browsing timer (38 seconds)
    setTimeout(() => {
      triggerExitModal();
    }, 38000);

    // Modal controls and click tracker
    document.addEventListener('click', (e) => {
      if (e.target.closest('#exitModalCloseBtn')) {
        const modal = document.getElementById('exitIntentModal');
        if (modal) modal.classList.add('hidden');
      } else if (e.target.id === 'exitIntentModal') {
        e.target.classList.add('hidden');
      } else if (e.target.closest('.btn-buy-deal, .btn-chart-deal, .amazon-unlocker-btn, #exitModalBuyBtn')) {
        sessionStorage.setItem('bb_clicked_deal', '1');
        const link = e.target.closest('a');
        if (link && navigator.sendBeacon) {
          const href = link.getAttribute('href') || '';
          let m = href.match(/\/(?:dp|a|go)\/([A-Z0-9]{10})(?:[/?#]|$)/i);
          if (!m && /(?:linksredirect\.com|clnk\.in)/i.test(href)) {
            try {
              const u = new URL(href, window.location.origin);
              const target = u.searchParams.get('url') || '';
              m = target.match(/\/(?:dp|a|go)\/([A-Z0-9]{10})(?:[/?#]|$)/i);
            } catch (_) {}
          }
          const asin = m ? m[1].toUpperCase() : '';
          const matchedDeal = asin ? state.allDeals.find(d => d.asin === asin) : null;
          const subMatch = href.match(/(?:ascsubtag|subtag|subid)=([a-zA-Z0-9_\-]+)/i);
          const subtag = subMatch ? subMatch[1] : 'bb-grid';
          try {
            hasBackendApi() && navigator.sendBeacon(apiUrl('/api/track-click'), JSON.stringify({
              asin,
              subtag,
              channel: 'web',
              action: 'click_deal',
              price: matchedDeal ? (matchedDeal.effective_price || matchedDeal.list_price || 0) : 0,
              category: matchedDeal ? (matchedDeal.category || '') : '',
              source: 'web_grid',
              timestamp: new Date().toISOString()
            }));
          } catch (_) {}
          if (typeof window.gtag === 'function') {
            try {
              window.gtag('event', 'affiliate_click', {
                event_category: 'outbound',
                event_label: href,
                asin,
                subtag
              });
            } catch (_) {}
          }
        }
      }
    });
  }

  // ── 17. UTILITIES ──────────────────────────────────────────────────────────
  function formatNumber(num) {
    if (num == null || isNaN(num)) return '0';
    return Number(num).toLocaleString('en-IN');
  }

  function formatCurrencyShort(num) {
    if (!num) return '₹0';
    if (num >= 100000) {
      return `₹${(num / 100000).toFixed(2)}L`;
    }
    if (num >= 1000) {
      return `₹${(num / 1000).toFixed(1)}k`;
    }
    return `₹${num.toLocaleString('en-IN')}`;
  }

  function formatReviewCount(num) {
    if (!num) return '';
    if (num >= 1000) {
      return `${(num / 1000).toFixed(1)}k`;
    }
    return String(num);
  }

  // ── Amazon Associates price compliance ────────────────────────────────────
  // Prices are scraped (no PA-API): show one only with its "as of" IST time and
  // only when fetched within the last 24h; otherwise a neutral CTA.
  const BB_PRICE_MAX_AGE_SEC = 86400;
  const BB_PRICE_NOTE = 'Prices may change; the price on Amazon at time of purchase applies.';
  function parseEpochSec(raw) {
    if (raw === null || raw === undefined || raw === '') return 0;
    let n = Number(raw);
    if (!Number.isFinite(n) || n <= 0) {
      const m = String(raw).trim().match(/^(\d{4})-(\d{2})-(\d{2})[T\s](\d{2}):(\d{2})(?::(\d{2}))?\s*IST$/i);
      if (m) {
        n = Math.floor((Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0)) - 5.5 * 3600 * 1000) / 1000);
      } else {
        const parsed = Date.parse(String(raw));
        n = Number.isFinite(parsed) ? Math.floor(parsed / 1000) : 0;
      }
    }
    if (n > 1e11) n = Math.floor(n / 1000);
    return n > 0 ? n : 0;
  }
  function priceEpoch(d) {
    if (!d) return 0;
    const keys = ['price_fetched_at_epoch', 'last_verified_at_epoch', 'updated_at_epoch', 'last_verified_at_ist', 'updated_at'];
    for (const k of keys) {
      const ep = parseEpochSec(d[k]);
      if (ep > 0) return ep;
    }
    return 0;
  }
  function isPriceFresh(d) {
    const ep = priceEpoch(d);
    if (!ep) return false;
    const age = Date.now() / 1000 - ep;
    return age >= -600 && age <= BB_PRICE_MAX_AGE_SEC;
  }
  function priceAsOfLabel(d) {
    const ep = priceEpoch(d);
    if (!ep) return '';
    const ist = new Date((ep + 5.5 * 3600) * 1000);
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const dd = String(ist.getUTCDate()).padStart(2, '0');
    const hh = String(ist.getUTCHours()).padStart(2, '0');
    const mm = String(ist.getUTCMinutes()).padStart(2, '0');
    return `${dd} ${months[ist.getUTCMonth()]}, ${hh}:${mm} IST`;
  }
  function priceAsOfHtml(d) {
    if (!isPriceFresh(d)) return '';
    return `<div class="bb-price-asof" style="font-size:0.72rem;color:var(--text-muted,#94a3b8);margin-top:4px;line-height:1.35;">Price as of ${escapeHtml(priceAsOfLabel(d))}. ${BB_PRICE_NOTE}</div>`;
  }
  function checkPriceCtaHtml(url) {
    return `<a href="${escapeHtml(url || `https://www.amazon.in/?tag=${AMAZON_TAG}&linkCode=ll2&ascsubtag=bb-fallback`)}" target="_blank" rel="sponsored nofollow noopener" class="bb-check-price" style="display:inline-block;font-weight:700;color:#38bdf8;text-decoration:none;">Check price on Amazon &#8599;</a>`;
  }
  window.BBPriceCompliance = { isPriceFresh, priceEpoch, priceAsOfLabel, priceAsOfHtml, checkPriceCtaHtml, note: BB_PRICE_NOTE };

  function getTimeAgo(rawInput) {
    if (window.BBDealHelpers && typeof window.BBDealHelpers.formatTimeAgo === 'function') {
      return window.BBDealHelpers.formatTimeAgo(rawInput);
    }
    if (!rawInput) return 'Recently checked';
    let epochSec = Number(rawInput);
    if (!Number.isFinite(epochSec) || epochSec <= 0) {
      const m = String(rawInput).trim().match(/^(\d{4})-(\d{2})-(\d{2})[T\s](\d{2}):(\d{2})(?::(\d{2}))?\s*(?:IST)?$/i);
      if (m) {
        const utcMs = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0)) - (5.5 * 3600 * 1000);
        epochSec = Math.floor(utcMs / 1000);
      } else {
        const parsed = Date.parse(String(rawInput));
        if (Number.isFinite(parsed)) epochSec = Math.floor(parsed / 1000);
      }
    }
    if (!Number.isFinite(epochSec) || epochSec <= 0) return 'Recently checked';
    if (epochSec > 1e11) epochSec = Math.floor(epochSec / 1000);
    const elapsed = Math.floor(Date.now() / 1000) - epochSec;
    if (!Number.isFinite(elapsed)) return 'Recently checked';
    if (elapsed < 300) return 'Just now';
    if (elapsed < 3600) return `${Math.floor(elapsed / 60)}m ago`;
    if (elapsed < 86400) return `${Math.floor(elapsed / 3600)}h ago`;
    const days = Math.floor(elapsed / 86400);
    if (days > 365) return 'Recently checked';
    return `${days}d ago`;
  }

  function decodeHtmlEntities(str) {
    if (!str) return '';
    return String(str)
      .replace(/&amp;/g, '&')
      .replace(/&quot;/g, '"')
      .replace(/&#39;/g, "'")
      .replace(/&apos;/g, "'")
      .replace(/&lt;/g, '<')
      .replace(/&gt;/g, '>')
      .replace(/&#(\d+);/g, (match, dec) => String.fromCharCode(dec));
  }

  function cleanDisplayTitle(rawTitle) {
    if (!rawTitle) return '';
    let t = decodeHtmlEntities(rawTitle).trim();
    t = t
      .replace(/\b(?:Rs\.?|INR|₹)\s*\d[\d,]*(?:\.\d+)?\s*(?:@\s*|-\s*|\|\s*)?(?:Amazon(?:\.in)?|Flipkart)\b/gi, '')
      .replace(/\b(?:Rs\.?|INR|₹)\s*\d[\d,]*(?:\.\d+)?\s*$/gi, '')
      .replace(/\s*@\s*Amazon(?:\.in)?\b/gi, '')
      .replace(/^\s*(?:\[[^\]]+\]\s*)+/, '')
      .replace(/\s*-\s*Amazon(?:\.in)?\s*$/i, '')
      .replace(/\s+(?:Buy\s+)?Online\s*$/i, '')
      .replace(/\s{2,}/g, ' ')
      .replace(/^[\s\-|:,]+|[\s\-|:,]+$/g, '');
    return t || decodeHtmlEntities(rawTitle).trim();
  }

  let floatingStealBound = false;
  function initFloatingStealBar(deals) {
    if (!deals || !deals.length || typeof document === 'undefined' || !document.body) return;
    try {
      if (sessionStorage.getItem('bb_float_steal_dismissed') === '1') return;
    } catch (_) {}

    const eligible = deals.filter(d => {
      if (!d || d.expired || d.price_spiked) return false;
      const p = Number(d.effective_price || d.list_price) || 0;
      const disc = Number(d.effective_discount_pct || d.discount_pct) || 0;
      return p >= 99 && disc >= 35 && d.mrp_verified !== false && d.image_url && !String(d.image_url).includes('/images/P/');
    });
    if (!eligible.length) return;

    const topDeal = [...eligible].sort((a, b) => {
      const sA = (a.is_loot ? 25 : 0) + (a.brand_tier === 'tier1' ? 12 : 0) + (Number(a.effective_discount_pct || a.discount_pct) || 0);
      const sB = (b.is_loot ? 25 : 0) + (b.brand_tier === 'tier1' ? 12 : 0) + (Number(b.effective_discount_pct || b.discount_pct) || 0);
      return sB - sA;
    })[0];
    if (!topDeal) return;

    const effPrice = Math.round(Number(topDeal.effective_price || topDeal.list_price) || 0);
    const iciciNet = Math.max(1, Math.round(effPrice * 0.95));
    const discPct = Math.round(Number(topDeal.effective_discount_pct || topDeal.discount_pct) || 0);
    const affUrl = toSafeAffiliateUrl(topDeal.asin || topDeal.affiliate_url, 'bb-float-steal');
    const shortTitle = cleanDisplayTitle(topDeal.title || '').split('|')[0].trim().slice(0, 48);

    let bar = document.getElementById('bbFloatStealBar');
    if (!bar) {
      bar = document.createElement('aside');
      bar.id = 'bbFloatStealBar';
      bar.className = 'bb-float-steal-bar';
      bar.setAttribute('aria-label', "Today's Steepest Verified Price Drop");
      bar.setAttribute('data-nosnippet', '');
      document.body.appendChild(bar);
    }

    bar.innerHTML = `
      <img src="${escapeHtml(topDeal.image_url)}" alt="${escapeHtml(shortTitle)}" class="bb-fs-img" loading="lazy" onerror="this.onerror=null;this.src='${SVG_FALLBACK_DATA_URI}';">
      <div class="bb-fs-info">
        <div class="bb-fs-kicker">🔥 Today's Steepest Drop · ${discPct}% OFF</div>
        <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener" class="bb-fs-title">${escapeHtml(shortTitle)}</a>
        <div class="bb-fs-price"><strong>₹${formatNumber(effPrice)}</strong> <span>· ₹${formatNumber(iciciNet)} net w/ ICICI</span></div>
      </div>
      <div class="bb-fs-actions">
        <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener" class="bb-fs-buy">Grab ↗</a>
        <button type="button" class="bb-fs-chart btn-open-modal" data-asin="${escapeHtml(topDeal.asin)}" title="Inspect 90-Day Price History">📈</button>
        <button type="button" class="bb-fs-close" id="bbFloatStealClose" aria-label="Dismiss deal spotlight">&times;</button>
      </div>
    `;

    const closeBtn = bar.querySelector('#bbFloatStealClose');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => {
        bar.classList.remove('visible');
        bar.remove();
        try { sessionStorage.setItem('bb_float_steal_dismissed', '1'); } catch (_) {}
      });
    }

    if (!floatingStealBound) {
      floatingStealBound = true;
      window.addEventListener('scroll', () => {
        const node = document.getElementById('bbFloatStealBar');
        if (!node) return;
        const shouldShow = window.scrollY > 850;
        node.classList.toggle('visible', shouldShow);
      }, { passive: true });
    }
  }

  function escapeHtml(str) {
    if (!str) return '';
    const decoded = decodeHtmlEntities(str);
    return decoded
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function showToast(message, isHtml = false) {
    if (!el.toastContainer) return;
    const toast = document.createElement('div');
    toast.className = 'toast';
    if (isHtml) {
      toast.innerHTML = message;
    } else {
      toast.textContent = message;
    }
    el.toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(12px)';
      toast.style.transition = 'all 250ms ease';
      setTimeout(() => toast.remove(), 250);
    }, 3200);
  }

  // Run on DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();

/* === TELEGRAM DEEP-LINK HANDLER === */
window.addEventListener("DOMContentLoaded", function () {
  try {
    var params = new URLSearchParams(window.location.search);
    var dealAsin = params.get("deal");
    if (dealAsin) {
      setTimeout(function () {
        var cards = document.querySelectorAll(".deal-card, [data-asin], [data-id]");
        for (var i = 0; i < cards.length; i++) {
          if (cards[i].innerHTML.indexOf(dealAsin) !== -1) {
            cards[i].scrollIntoView({ behavior: "smooth", block: "center" });
            cards[i].style.outline = "3px solid #ff9900";
            cards[i].style.boxShadow = "0 0 25px rgba(255, 153, 0, 0.5)";
            break;
          }
        }
      }, 900);
    }
  } catch (e) {}
});

/* === PROGRESSIVE SERVICE WORKER REGISTRATION (isolated on feat/sw-offline-shell; kill-switch enabled) === */
if ('serviceWorker' in navigator && location.hostname !== 'localhost') {
  window.addEventListener('load', () => {
    let disabled = window.BB_SW_ENABLED === false;
    try {
      if (localStorage.getItem('bb_sw_disable') === '1') disabled = true;
    } catch (_) {}
    if (disabled) {
      navigator.serviceWorker.getRegistrations()
        .then((regs) => Promise.all(regs.map((r) => r.unregister())))
        .catch(() => {});
      if (window.caches && typeof caches.keys === 'function') {
        caches.keys()
          .then((keys) => Promise.all(keys.filter((k) => k.startsWith('bb-')).map((k) => caches.delete(k))))
          .catch(() => {});
      }
      return;
    }
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {});
  });
}