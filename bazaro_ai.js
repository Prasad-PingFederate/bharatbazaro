/**
 * BazarAI — World-Class Zero-API-Ready Autonomous Shopping Agent for BharatBazaro.com
 * Brand: ⚡ BazarAI • AI Shopping Agent & Affiliate Deal Finder
 *
 * Conversion & Agent Suite (100% Functional with Zero API Key Required):
 * 1. Strict Relevance Search + Live Amazon India Discovery + 4★+ Filtered Affiliate Portals
 * 2. Free Voice Search (English + Hinglish via Browser Web Speech API)
 * 3. Inline 1-Tap Price Drop Alerts on Every Product Card (Browser / Email / Telegram)
 * 4. Smart Gift & Bundle Builder ("Gift for mom under 1500", "Winter essentials")
 * 5. India Bank Offer & No-Cost EMI Calculator (3/6/9M EMI + ICICI 5% + Sale Bank 10%)
 * 6. Cross-Store Monetized Compare Strip (Flipkart / Croma / Myntra / Nykaa)
 * 7. 1-Tap Affiliate Link & Viral WhatsApp/Telegram Post Converter
 * 8. Side-by-Side Comparison Table & Interactive 90-Day SVG Price History Chart
 */

(function () {
  'use strict';

  const AFFILIATE_TAG = 'dammaiprasad-21';
  const TELEGRAM_URL = 'https://t.me/Flash_Deals_Flipkart_Amazon';
  const WHATSAPP_URL = 'https://chat.whatsapp.com/GspHsCGTRm29orUszbuvh3?s=cl&p=a&mlu=4&ilr=4&iam=2';
  const ASK_TELEGRAM_MD = `\n\n💬 Not what you need? [Ask on Telegram](${TELEGRAM_URL})`;

  // The live site is static (GitHub Pages): /api/* does not exist there.
  function hasBackendApi() {
    if (window.BB_API_BASE) return true;
    const h = (window.location && window.location.hostname) || '';
    return h === 'localhost' || h === '127.0.0.1';
  }
  function apiUrl(path) {
    return (window.BB_API_BASE ? String(window.BB_API_BASE).replace(/\/$/, '') : '') + path;
  }

  // Amazon Associates: show a scraped price only with its "as of" IST time and
  // only when fetched within 24h; otherwise a neutral "Check price on Amazon".
  const PRICE_NOTE = 'Prices may change; the price on Amazon at time of purchase applies.';
  function priceEpoch(d) {
    if (!d) return 0;
    const keys = ['price_fetched_at_epoch', 'last_verified_at_epoch', 'updated_at_epoch', 'last_verified_at_ist', 'updated_at'];
    for (const k of keys) {
      const raw = d[k];
      if (raw === null || raw === undefined || raw === '') continue;
      let n = Number(raw);
      if (!Number.isFinite(n) || n <= 0) {
        const m = String(raw).trim().match(/^(\d{4})-(\d{2})-(\d{2})[T\s](\d{2}):(\d{2})(?::(\d{2}))?\s*IST$/i);
        if (m) n = Math.floor((Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0)) - 5.5 * 3600 * 1000) / 1000);
        else {
          const p = Date.parse(String(raw));
          n = Number.isFinite(p) ? Math.floor(p / 1000) : 0;
        }
      }
      if (n > 1e11) n = Math.floor(n / 1000);
      if (n > 0) return n;
    }
    return 0;
  }
  function isPriceFresh(d) {
    const ep = priceEpoch(d);
    if (!ep) return false;
    const age = Date.now() / 1000 - ep;
    return age >= -600 && age <= 86400;
  }
  function priceAsOfLabel(d) {
    const ep = priceEpoch(d);
    if (!ep) return '';
    const ist = new Date((ep + 5.5 * 3600) * 1000);
    const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return `${String(ist.getUTCDate()).padStart(2, '0')} ${months[ist.getUTCMonth()]}, ${String(ist.getUTCHours()).padStart(2, '0')}:${String(ist.getUTCMinutes()).padStart(2, '0')} IST`;
  }

  const FALLBACK_IMG_SVG =
    "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='200' height='200' viewBox='0 0 200 200'><rect width='100%' height='100%' fill='%23f1f5f9'/><text x='50%' y='44%' font-size='44' text-anchor='middle' dominant-baseline='middle'>⚡</text><text x='50%' y='72%' font-size='13' font-weight='bold' fill='%2364748b' text-anchor='middle' font-family='sans-serif'>Amazon Verified</text></svg>";

  const STOP_WORDS = new Set([
    'a', 'an', 'the', 'is', 'are', 'to', 'of', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'and', 'or',
    'my', 'your', 'me', 'i', 'we', 'you', 'please', 'pls', 'plz', 'can', 'could', 'want', 'need', 'looking',
    'search', 'find', 'show', 'give', 'get', 'suggest', 'recommend', 'buy', 'best', 'top', 'good', 'great',
    'cheap', 'cheapest', 'sasta', 'budget', 'deal', 'deals', 'offer', 'offers', 'loot', 'loots', 'discount',
    'discounts', 'price', 'drop', 'drops', 'sale', 'amazon', 'india', 'link', 'links', 'affiliate', 'product',
    'products', 'item', 'items', 'under', 'below', 'less', 'than', 'within', 'above', 'over', 'between',
    'upto', 'up', 'rs', 'inr', 'rupees', 'bucks', 'only', 'today', 'ke', 'liye', 'ka', 'ki', 'chahiye', 'dikhao',
  ]);

  const SYNONYM_GROUPS = [
    ['earbuds', 'earbud', 'earphones', 'earphone', 'tws', 'buds', 'airdopes', 'airpods'],
    ['headphones', 'headphone', 'headset', 'neckband'],
    ['speaker', 'speakers', 'soundbar'],
    ['watch', 'watches', 'smartwatch', 'smartwatches'],
    ['phone', 'phones', 'mobile', 'mobiles', 'smartphone', 'smartphones'],
    ['laptop', 'laptops', 'notebook', 'chromebook'],
    ['mouse', 'mice'],
    ['keyboard', 'keyboards'],
    ['geyser', 'geysers', 'water heater'],
    ['mixer', 'mixie', 'grinder', 'blender'],
    ['cooker', 'cookware', 'kadhai', 'tawa', 'pan'],
    ['bottle', 'bottles', 'flask', 'shaker', 'sipper'],
    ['purifier', 'ro', 'water purifier'],
    ['fan', 'fans', 'bldc'],
    ['iron', 'steam iron', 'dry iron'],
    ['fryer', 'air fryer', 'airfryer'],
    ['trimmer', 'trimmers', 'shaver', 'grooming'],
    ['shoe', 'shoes', 'sneaker', 'sneakers', 'slipper', 'slippers', 'sandal'],
    ['bag', 'bags', 'backpack', 'sling', 'trolley'],
    ['tv', 'television', 'smart tv', 'qled'],
    ['powerbank', 'power bank', 'charger', 'cable'],
  ];

  function toSafeSearchUrl(title, subtag = 'bb-bazarai') {
    const cleanTitle = String(title || '').replace(/^Amazon Deal\s*\(?[A-Z0-9]{10}\)?$/i, '').trim() || 'Amazon India Deals';
    return `https://www.amazon.in/s?k=${encodeURIComponent(cleanTitle)}&tag=${AFFILIATE_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(subtag)}`;
  }

  function toSafeAffiliateUrl(urlOrAsin, subtag = 'bb-bazarai', fallbackTitle = '') {
    const safeSub = String(subtag || 'bb-bazarai').replace(/[^a-zA-Z0-9_-]/g, '').slice(0, 40) || 'bb-bazarai';
    if (!urlOrAsin) return toSafeSearchUrl(fallbackTitle, safeSub);
    const raw = String(urlOrAsin).trim();
    // Preserve non-Amazon merchant URLs and Cuelinks links instead of overwriting them to Amazon
    if (/^https?:\/\//i.test(raw) && !/(amazon\.(in|com|co\.uk|ae)|amzn\.(to|in|eu))/i.test(raw)) {
      if (typeof window.bbMonetizeNonAmazonUrl === 'function') {
        return window.bbMonetizeNonAmazonUrl(raw, subtag);
      }
      return raw;
    }
    if (/amazon\.in\/s\b/i.test(raw)) {
      try {
        const u = new URL(raw.startsWith('http') ? raw : `https://www.amazon.in/${raw}`);
        return toSafeSearchUrl(u.searchParams.get('k') || fallbackTitle, subtag);
      } catch {
        return toSafeSearchUrl(fallbackTitle, subtag);
      }
    }
    const exactAsin = raw.match(/^[A-Z0-9]{10}$/i);
    const pathAsin = raw.match(/(?:\/dp\/|\/gp\/product\/|\/gp\/aw\/d\/)([A-Z0-9]{10})/i);
    const rawAsin = exactAsin ? exactAsin[0].toUpperCase() : (pathAsin ? pathAsin[1].toUpperCase() : null);
    const asin = (rawAsin && /\d/.test(rawAsin) && rawAsin !== 'B0UNKNOWN0') ? rawAsin : null;
    if (asin) {
      return `https://www.amazon.in/dp/${asin}?tag=${AFFILIATE_TAG}&linkCode=ll1&ascsubtag=${encodeURIComponent(safeSub)}`;
    }
    try {
      const u = new URL(raw.startsWith('http') ? raw : `https://www.amazon.in/${raw}`);
      ['tag', 'ascsubtag', 'linkCode', 'ref', 'ref_'].forEach((p) => u.searchParams.delete(p));
      u.searchParams.set('tag', AFFILIATE_TAG);
      u.searchParams.set('linkCode', u.pathname.includes('/s') ? 'll2' : 'll1');
      u.searchParams.set('ascsubtag', safeSub);
      return u.toString();
    } catch {
      return toSafeSearchUrl(fallbackTitle, safeSub);
    }
  }

  // ── State ──────────────────────────────────────────────────────────────────
  let chatHistory = [];
  let liveDealsCache = [];
  let isExpanded = false;
  let isTyping = false;
  let speechRecognition = null;
  let isListening = false;

  // ── DOM References ─────────────────────────────────────────────────────────
  let el = {};

  function initElements() {
    el = {
      widget: document.getElementById('bazaroAiWidget'),
      launcher: document.getElementById('bazaroAiLauncher'),
      tooltip: document.getElementById('bazaroAiTooltip'),
      tooltipClose: document.getElementById('bazaroAiTooltipClose'),
      unreadBadge: document.getElementById('bazaroAiUnreadBadge'),
      drawer: document.getElementById('bazaroAiDrawer'),
      closeBtn: document.getElementById('bazaroAiCloseBtn'),
      clearBtn: document.getElementById('bazaroAiClearBtn'),
      expandBtn: document.getElementById('bazaroAiExpandBtn'),
      chipsTray: document.getElementById('bazaroAiChips'),
      messagesContainer: document.getElementById('bazaroAiMessages'),
      typingIndicator: document.getElementById('bazaroAiTyping'),
      form: document.getElementById('bazaroAiForm'),
      input: document.getElementById('bazaroAiInput'),
      voiceBtn: document.getElementById('bazaroAiVoiceBtn'),
    };

    // Ensure voice button exists on every page (even static category/deal pages)
    if (el.form && !el.voiceBtn) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.id = 'bazaroAiVoiceBtn';
      btn.className = 'drawer-voice-btn';
      btn.title = 'Voice Search (English & Hindi)';
      btn.setAttribute('aria-label', 'Voice search');
      btn.textContent = '🎤';
      el.form.insertBefore(btn, el.form.firstChild);
      el.voiceBtn = btn;
    }
  }

  // ── 1. INITIALIZATION ──────────────────────────────────────────────────────
  async function init() {
    initElements();
    if (!el.widget) return;

    loadChatHistory();
    setupEventListeners();
    setupVoiceSearch();
    setupWelcomeTooltip();
    loadLiveDeals();
    checkPageContextGreeting();
  }

  function setupVoiceSearch() {
    const SpeechRec = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);
    if (!el.voiceBtn) return;
    if (!SpeechRec) {
      el.voiceBtn.style.display = 'none';
      return;
    }

    el.voiceBtn.addEventListener('click', () => {
      if (isListening && speechRecognition) {
        try { speechRecognition.stop(); } catch (_) {}
        return;
      }
      try {
        speechRecognition = new SpeechRec();
        speechRecognition.lang = 'en-IN';
        speechRecognition.interimResults = false;
        speechRecognition.maxAlternatives = 1;

        speechRecognition.onstart = () => {
          isListening = true;
          el.voiceBtn.classList.add('listening');
          if (el.input) el.input.placeholder = 'Listening... speak product or budget (e.g. earbuds under 1500)';
        };

        speechRecognition.onresult = (event) => {
          const transcript = event?.results?.[0]?.[0]?.transcript?.trim();
          if (transcript) {
            sendPromptDirectly(transcript);
          }
        };

        speechRecognition.onerror = () => {
          stopVoiceUi();
        };

        speechRecognition.onend = () => {
          stopVoiceUi();
        };

        speechRecognition.start();
      } catch {
        stopVoiceUi();
      }
    });
  }

  function stopVoiceUi() {
    isListening = false;
    if (el.voiceBtn) el.voiceBtn.classList.remove('listening');
    if (el.input) el.input.placeholder = 'Speak or type product, gift bundle, EMI, or paste Amazon link...';
  }

  function setupEventListeners() {
    if (el.launcher) el.launcher.addEventListener('click', toggleDrawer);
    if (el.closeBtn) el.closeBtn.addEventListener('click', closeDrawer);
    if (el.clearBtn) el.clearBtn.addEventListener('click', clearChatHistory);
    if (el.expandBtn) el.expandBtn.addEventListener('click', toggleExpand);
    if (el.form) el.form.addEventListener('submit', handleFormSubmit);
    if (el.chipsTray) el.chipsTray.addEventListener('click', handleChipClick);
    if (el.tooltipClose) el.tooltipClose.addEventListener('click', dismissTooltip);

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && el.drawer && !el.drawer.classList.contains('hidden')) {
        closeDrawer();
      }
    });

    // Channel select toggle inside inline alert boxes
    document.addEventListener('change', (e) => {
      const sel = e.target.closest('.bazar-alert-select');
      if (!sel) return;
      const box = sel.closest('.bazar-inline-alert-box');
      if (!box) return;
      const contactInput = box.querySelector('.bazar-alert-contact');
      if (!contactInput) return;
      if (sel.value === 'browser') {
        contactInput.classList.add('hidden');
      } else {
        contactInput.classList.remove('hidden');
        contactInput.placeholder = sel.value === 'email' ? 'you@email.com' : '@telegram_username';
      }
    });

    // Delegated clicks inside chat widget
    document.addEventListener('click', (e) => {
      // 1. Follow-up suggestion chip
      const followBtn = e.target.closest('.bazar-followup-chip');
      if (followBtn && el.widget && el.widget.contains(followBtn)) {
        const prompt = followBtn.getAttribute('data-prompt');
        if (prompt && !isTyping) sendPromptDirectly(prompt);
        return;
      }

      // 2. 1-Tap Copy (Affiliate Link OR Viral WhatsApp/Telegram Post)
      const copyBtn = e.target.closest('.bazar-btn-copy');
      if (copyBtn) {
        e.preventDefault();
        const textToCopy = copyBtn.getAttribute('data-copy-text') || copyBtn.getAttribute('data-url') || '';
        if (!textToCopy) return;
        copyTextToClipboard(textToCopy).then((ok) => {
          const orig = copyBtn.dataset.origLabel || copyBtn.innerHTML;
          copyBtn.dataset.origLabel = orig;
          copyBtn.innerHTML = ok ? '<span>✅ Copied!</span>' : '<span>🔗 Copy</span>';
          copyBtn.classList.add('copied');
          setTimeout(() => {
            copyBtn.innerHTML = orig;
            copyBtn.classList.remove('copied');
          }, 1800);
        });
        return;
      }

      // 3. Toggle Inline 1-Tap Alert Drawer on Mini Card
      const alertToggleBtn = e.target.closest('.bazar-btn-alert');
      if (alertToggleBtn) {
        e.preventDefault();
        const card = alertToggleBtn.closest('.bazar-mini-card');
        const box = card ? card.querySelector('.bazar-inline-alert-box') : null;
        if (box) {
          box.classList.toggle('hidden');
          const inp = box.querySelector('.bazar-alert-target');
          if (inp && !box.classList.contains('hidden')) inp.focus();
        }
        return;
      }

      // 4. Save Inline Price Drop Alert (works on server AND static/mobile hosts!)
      const alertSaveBtn = e.target.closest('.bazar-alert-save-btn');
      if (alertSaveBtn) {
        e.preventDefault();
        handleInlineAlertSave(alertSaveBtn);
        return;
      }

      // 5. Inline Chart Inspect Button
      const inspectBtn = e.target.closest('.bazar-btn-inspect');
      if (inspectBtn) {
        e.preventDefault();
        const asin = inspectBtn.getAttribute('data-asin');
        if (asin && !isTyping) sendPromptDirectly(`Check price history for ${asin}`);
        return;
      }

      // 6. Outbound Affiliate Click Telemetry
      const buyBtn = e.target.closest('.bazar-btn-buy, .mini-card-img-link, .mini-card-title, .bazar-cmp-buy, .bazar-cross-btn');
      if (buyBtn && navigator.sendBeacon) {
        const href = buyBtn.getAttribute('href') || '';
        let m = href.match(/\/(?:a|go|dp)\/([A-Z0-9]{10})(?:[/?#]|$)/i);
        if (!m && /(?:linksredirect\.com|clnk\.in)/i.test(href)) {
          try {
            const u = new URL(href, window.location.origin);
            const target = u.searchParams.get('url') || '';
            m = target.match(/\/(?:a|go|dp)\/([A-Z0-9]{10})(?:[/?#]|$)/i);
          } catch (_) {}
        }
        const asin = m ? m[1].toUpperCase() : '';
        const subMatch = href.match(/(?:ascsubtag|subtag|subid)=([a-zA-Z0-9_\-]+)/i);
        const subtag = subMatch ? subMatch[1] : 'bb-bazarai';
        try {
          if (hasBackendApi()) navigator.sendBeacon(
            apiUrl('/api/track-click'),
            JSON.stringify({
              asin,
              subtag,
              channel: 'bazarai',
              action: 'click_buy',
              source: buyBtn.classList.contains('bazar-cross-btn') ? 'bazarai_cross_store' : 'bazarai_agent',
              timestamp: new Date().toISOString(),
            })
          );
        } catch (_) {}
        if (typeof window.gtag === 'function') {
          try {
            window.gtag('event', 'affiliate_click', {
              event_category: 'outbound',
              event_label: href,
              asin,
              subtag,
            });
          } catch (_) {}
        }
      }

      // 7. WhatsApp Share Telemetry
      const waBtn = e.target.closest('.bazar-btn-share-wa');
      if (waBtn && navigator.sendBeacon) {
        try {
          if (hasBackendApi()) navigator.sendBeacon(
            apiUrl('/api/track-click'),
            JSON.stringify({
              subtag: 'bb-wa',
              channel: 'whatsapp',
              action: 'share_whatsapp',
              source: 'bazarai_share',
              timestamp: new Date().toISOString(),
            })
          );
        } catch (_) {}
      }
    });
  }

  async function handleInlineAlertSave(saveBtn) {
    const box = saveBtn.closest('.bazar-inline-alert-box');
    if (!box) return;
    const asin = box.getAttribute('data-asin') || '';
    const title = box.getAttribute('data-title') || `Amazon Product (${asin})`;
    const currentPrice = Number(box.getAttribute('data-current-price') || 0);
    const targetInput = box.querySelector('.bazar-alert-target');
    const channelSel = box.querySelector('.bazar-alert-select');
    const contactInput = box.querySelector('.bazar-alert-contact');
    const msgEl = box.querySelector('.bazar-alert-msg');

    const targetPrice = Math.round(Number(targetInput ? targetInput.value : 0));
    const channel = channelSel ? channelSel.value : 'browser';
    const contact = contactInput ? contactInput.value.trim() : '';

    if (!Number.isFinite(targetPrice) || targetPrice <= 0) {
      if (msgEl) {
        msgEl.className = 'bazar-alert-msg error';
        msgEl.textContent = 'Enter a valid ₹ target price.';
      }
      return;
    }
    if (channel === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(contact)) {
      if (msgEl) {
        msgEl.className = 'bazar-alert-msg error';
        msgEl.textContent = 'Enter a valid email address.';
      }
      return;
    }
    if (channel === 'telegram' && !/^(?:@[a-zA-Z0-9_]{4,32}|-?\d{5,15})$/.test(contact)) {
      if (msgEl) {
        msgEl.className = 'bazar-alert-msg error';
        msgEl.textContent = 'Enter @username or Telegram Chat ID.';
      }
      return;
    }

    saveBtn.disabled = true;
    saveBtn.textContent = 'Saving...';

    // Always persist locally for instant mobile/offline reliability
    try {
      const existing = JSON.parse(localStorage.getItem('bb_price_alerts') || '[]');
      const filtered = Array.isArray(existing) ? existing.filter((a) => a.asin !== asin) : [];
      filtered.unshift({ asin, title, targetPrice, currentPrice, channel, contact, createdAt: Date.now() });
      localStorage.setItem('bb_price_alerts', JSON.stringify(filtered.slice(0, 50)));
    } catch (_) {}

    let savedOnServer = false;
    let serverError = '';
    if (hasBackendApi()) {
      try {
        const resp = await fetch(apiUrl('/api/price-alerts'), {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asin, title, targetPrice, currentPrice, channel, contact }),
        });
        if (resp.ok) savedOnServer = true;
        else serverError = `Alert server error (${resp.status}).`;
      } catch (err) {
        serverError = 'Could not reach the alert server.';
        console.warn('BazarAI: price alert save failed', err);
      }
    }

    saveBtn.disabled = false;
    saveBtn.textContent = savedOnServer ? '✅ Saved' : '✅ Saved here';
    if (msgEl) {
      msgEl.className = 'bazar-alert-msg';
      if (savedOnServer) {
        msgEl.textContent = `✅ Alert active! We'll notify you below ₹${targetPrice.toLocaleString('en-IN')}.`;
      } else {
        // Static hosting: nothing can send email/Telegram DMs, so be honest and
        // point to the channels that really post price drops.
        msgEl.innerHTML = `${serverError ? escapeHtml(serverError) + ' ' : ''}Saved in this browser only. ` +
          `Get price drop alerts on <a href="${TELEGRAM_URL}" target="_blank" rel="noopener noreferrer">Telegram</a> / ` +
          `<a href="${WHATSAPP_URL}" target="_blank" rel="noopener noreferrer">WhatsApp</a>.`;
      }
    }
  }

  async function copyTextToClipboard(text) {
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch (_) {}
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.focus();
      ta.select();
      const ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch {
      return false;
    }
  }

  // ── 2. TOOLTIP & DRAWER CONTROLS ───────────────────────────────────────────
  function setupWelcomeTooltip() {
    if (el.tooltip) el.tooltip.classList.add('hidden');
    const sInput = document.getElementById('searchInput');
    if (sInput) {
      sInput.addEventListener('focus', () => dismissTooltip());
      sInput.addEventListener('input', () => dismissTooltip());
    }
  }

  function dismissTooltip(e) {
    if (e) e.stopPropagation();
    if (el.tooltip) el.tooltip.classList.add('hidden');
    try { localStorage.setItem('bb_bazar_ai_tooltip_seen', '1'); } catch (_) {}
  }

  function toggleDrawer() {
    if (!el.drawer) return;
    if (el.drawer.classList.contains('hidden')) openDrawer();
    else closeDrawer();
  }

  function openDrawer() {
    if (!el.drawer) return;
    dismissTooltip();
    el.drawer.classList.remove('hidden');
    if (el.unreadBadge) el.unreadBadge.classList.add('hidden');
    if (el.launcher) el.launcher.classList.add('active');
    scrollToBottom();
    setTimeout(() => { if (el.input) el.input.focus(); }, 180);
  }

  function closeDrawer() {
    if (!el.drawer) return;
    el.drawer.classList.add('hidden');
    if (el.launcher) el.launcher.classList.remove('active');
  }

  function toggleExpand() {
    if (!el.drawer) return;
    isExpanded = !isExpanded;
    el.drawer.classList.toggle('expanded', isExpanded);
    if (el.expandBtn) {
      el.expandBtn.textContent = isExpanded ? '🗗' : '⛶';
      el.expandBtn.title = isExpanded ? 'Shrink Window' : 'Expand Window';
    }
  }

  // ── 3. DATA FETCHING ───────────────────────────────────────────────────────
  async function loadLiveDeals() {
    if (typeof window !== 'undefined' && Array.isArray(window.__LIVE_DEALS__) && window.__LIVE_DEALS__.length > 0) {
      liveDealsCache = window.__LIVE_DEALS__;
      return;
    }
    try {
      const res = await fetch('/data/live_deals.json');
      if (res.ok) liveDealsCache = await res.json();
    } catch (err) {
      console.warn('BazarAI: could not fetch live_deals.json', err);
    }
    offerTodayBest();
  }

  function offerTodayBest() {
    if (!liveDealsCache.length) return;
    if (chatHistory.filter((m) => m.cards && m.cards.length).length) return;
    const strongDeals = liveDealsCache.filter((d) => {
      const dec = getDealDecision(d);
      return (dec.verdict === 'frontpage' || dec.verdict === 'test') && isStrongOffer(d);
    });
    const top = rankDeals(strongDeals).slice(0, 3);
    if (!top.length) return;
    addBotMessage(
      "🔥 **Today's Highest-Saving Verified Drops**\nSpeak (`🎤`) or type **any product**, ask for a **Gift Bundle**, calculate **Bank/EMI savings**, or paste an **Amazon link** for a 90-day chart + instant affiliate share post!",
      {
        cards: top,
        sourceSummary: '✅ Verified Deal Radar • Live Drops',
        followUps: ['🎁 Gift for mom under ₹1500', '⚖️ Compare top 2', '💳 EMI for ₹15000'],
      }
    );
  }

  // ── 4. CHAT HISTORY & MESSAGING ────────────────────────────────────────────
  function loadChatHistory() {
    try {
      const saved = sessionStorage.getItem('bb_bazar_ai_chat_v3');
      if (saved) {
        chatHistory = JSON.parse(saved);
        renderAllMessages();
        return;
      }
    } catch (_) {}

    addBotMessage(
      "👋 I'm **BazarAI**, your zero-fluff Amazon India Shopping Agent.\n\nTry speaking (`🎤`) or typing any product + budget, building a **Gift Bundle**, calculating **No-Cost EMI**, or pasting any **Amazon/amzn.in link**!",
      {
        isGreeting: true,
        followUps: ['🎁 Gift for mom under ₹1500', '🔥 Havells geyser', '💳 EMI for ₹15000'],
      }
    );
  }

  function saveChatHistory() {
    try {
      sessionStorage.setItem('bb_bazar_ai_chat_v3', JSON.stringify(chatHistory.slice(-30)));
    } catch (_) {}
  }

  function clearChatHistory() {
    chatHistory = [];
    try { sessionStorage.removeItem('bb_bazar_ai_chat_v3'); } catch (_) {}
    if (el.messagesContainer) el.messagesContainer.innerHTML = '';
    addBotMessage('👋 Fresh session started! Speak (`🎤`) or type any product, gift bundle, EMI query, or paste an Amazon link.', {
      followUps: ['🚨 Top loot deals under ₹499', '🎁 Winter essentials under ₹3000', '📅 Amazon 2027 sales'],
    });
  }

  function renderAllMessages() {
    if (!el.messagesContainer) return;
    el.messagesContainer.innerHTML = '';
    chatHistory.forEach((msg) => renderSingleMessageDom(msg));
    scrollToBottom();
  }

  function formatTime(epoch) {
    const d = epoch ? new Date(epoch) : new Date();
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  }

  function renderSingleMessageDom(msg) {
    if (!el.messagesContainer) return;
    const isBot = msg.sender === 'bot';

    const row = document.createElement('div');
    row.className = `bazar-msg-row ${isBot ? 'bot-row' : 'user-row'}`;

    const bubble = document.createElement('div');
    bubble.className = `bazar-bubble ${isBot ? 'bot-bubble' : 'user-bubble'}`;

    if (isBot) {
      const header = document.createElement('div');
      header.className = 'bazar-bubble-header';
      header.innerHTML =
        '<span class="bazar-avatar-mini">⚡</span> <span class="bazar-author">BazarAI Agent</span>' +
        (msg.sourceSummary ? `<span class="bazar-agent-meta">${escapeHtml(msg.sourceSummary)}</span>` : '');
      bubble.appendChild(header);
    }

    const textContent = document.createElement('div');
    textContent.className = 'bazar-bubble-text';
    textContent.innerHTML = formatMarkdown(msg.text);
    bubble.appendChild(textContent);

    // 1. Smart Gift / Essentials Bundle Card
    if (msg.bundle && Array.isArray(msg.bundle.items) && msg.bundle.items.length >= 2) {
      bubble.appendChild(renderBundleCard(msg.bundle));
    }

    // 2. Bank Offer & No-Cost EMI Calculator Card
    if (msg.emiCard) {
      bubble.appendChild(renderEmiCard(msg.emiCard));
    }

    // 3. Dedicated 1-Tap Alert Preset Card
    if (msg.alertPreset) {
      bubble.appendChild(renderAlertPresetCard(msg.alertPreset));
    }

    // 4. Side-by-Side Comparison Table
    if (msg.comparison && Array.isArray(msg.comparison.items) && msg.comparison.items.length >= 2) {
      bubble.appendChild(renderComparisonCard(msg.comparison));
    }

    // 5. Mini Product Cards (skip if already shown inside bundle or comparison)
    if (msg.cards && msg.cards.length > 0 && !msg.comparison && !msg.bundle) {
      const cardsWrap = document.createElement('div');
      cardsWrap.className = 'bazar-cards-tray';
      msg.cards.forEach((card) => cardsWrap.appendChild(renderMiniCard(card)));
      bubble.appendChild(cardsWrap);
    }

    // 6. Interactive 90-Day Price Chart / ASIN Inspector Card
    if (msg.inspection || msg.keepaChart) {
      bubble.appendChild(renderInspectionCard(msg.inspection || msg.keepaChart));
    }

    // 7. 1-Tap Affiliate Link & Viral Post Kit
    if (msg.linkKit) {
      bubble.appendChild(renderLinkKitCard(msg.linkKit));
    }

    // 8. Amazon 4★+ Filtered Affiliate Portal Card
    if (msg.customFilter) {
      bubble.appendChild(renderCustomFilterCard(msg.customFilter));
    }

    // 9. Cross-Store Monetized Compare Strip (Flipkart / Croma / Myntra)
    if (Array.isArray(msg.crossStoreLinks) && msg.crossStoreLinks.length > 0) {
      bubble.appendChild(renderCrossStoreStrip(msg.crossStoreLinks));
    }

    // 10. Follow-Up Suggestion Chips
    if (isBot && Array.isArray(msg.followUps) && msg.followUps.length > 0) {
      const followWrap = document.createElement('div');
      followWrap.className = 'bazar-followups';
      msg.followUps.forEach((prompt) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'bazar-followup-chip';
        btn.setAttribute('data-prompt', prompt.replace(/^[\u{1F300}-\u{1FAFF}\u2600-\u27BF\s]+/u, '').trim() || prompt);
        btn.textContent = prompt;
        followWrap.appendChild(btn);
      });
      bubble.appendChild(followWrap);
    }

    const time = document.createElement('div');
    time.className = 'bazar-msg-time';
    time.textContent = formatTime(msg.timestamp);
    bubble.appendChild(time);

    row.appendChild(bubble);
    el.messagesContainer.appendChild(row);
  }

  function addUserMessage(text) {
    const msg = { sender: 'user', text, timestamp: Date.now() };
    chatHistory.push(msg);
    renderSingleMessageDom(msg);
    saveChatHistory();
    scrollToBottom();
  }

  function addBotMessage(text, options = {}) {
    const msg = {
      sender: 'bot',
      text,
      cards: options.cards || null,
      comparison: options.comparison || null,
      inspection: options.inspection || null,
      keepaChart: options.keepaChart || null,
      bundle: options.bundle || null,
      emiCard: options.emiCard || null,
      linkKit: options.linkKit || null,
      alertPreset: options.alertPreset || null,
      customFilter: options.customFilter || null,
      crossStoreLinks: options.crossStoreLinks || null,
      sourceSummary: options.sourceSummary || null,
      followUps: options.followUps || null,
      timestamp: Date.now(),
    };
    chatHistory.push(msg);
    renderSingleMessageDom(msg);
    saveChatHistory();
    scrollToBottom();
  }

  function showTyping(statusText) {
    isTyping = true;
    if (el.typingIndicator) {
      const txt = el.typingIndicator.querySelector('.typing-text');
      if (txt) txt.textContent = statusText || 'BazarAI is searching verified deals & live Amazon.in...';
      el.typingIndicator.classList.remove('hidden');
      scrollToBottom();
    }
  }

  function hideTyping() {
    isTyping = false;
    if (el.typingIndicator) el.typingIndicator.classList.add('hidden');
  }

  function scrollToBottom() {
    if (el.messagesContainer) {
      setTimeout(() => {
        el.messagesContainer.scrollTop = el.messagesContainer.scrollHeight;
      }, 60);
    }
  }

  // ── 5. RICH CRO & AGENT CARDS INSIDE CHAT ──────────────────────────────────
  function formatMarkdown(text) {
    if (!text) return '';
    let out = String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');

    out = out.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    out = out.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    out = out.replace(/`([^`]+)`/g, '<code class="bazar-code">$1</code>');
    out = out.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, rawHref) => {
      const href = String(rawHref || '').trim();
      const safe = /^(https?:\/\/|\/)/i.test(href) ? href : '#';
      const external = safe.startsWith('http');
      return `<a href="${escapeHtml(safe)}"${external ? ' target="_blank" rel="sponsored nofollow noopener noreferrer"' : ''} class="bazar-link">${label}</a>`;
    });
    out = out.replace(/\n/g, '<br>');
    return out;
  }

  function buildInlineAlertBoxHtml(asin, title, currentPrice, suggestedTarget, openByDefault = false) {
    const defaultTarget = suggestedTarget || (currentPrice > 0 ? Math.max(99, Math.round((currentPrice * 0.9) / 10) * 10) : 999);
    return `
      <div class="bazar-inline-alert-box${openByDefault ? '' : ' hidden'}" data-asin="${escapeHtml(asin)}" data-title="${escapeHtml(title)}" data-current-price="${currentPrice}">
        <div class="bazar-alert-title">🔔 Notify me when ${escapeHtml(asin)} drops below:</div>
        <div class="bazar-alert-row">
          <input type="number" class="bazar-alert-input bazar-alert-target" value="${defaultTarget}" min="1" step="10" aria-label="Target price in INR" placeholder="Target ₹">
          <select class="bazar-alert-select" aria-label="Alert channel">
            <option value="browser">Browser</option>
            <option value="email">Email</option>
            <option value="telegram">Telegram</option>
          </select>
          <button type="button" class="bazar-alert-save-btn">Save</button>
        </div>
        <input type="text" class="bazar-alert-input bazar-alert-contact hidden" placeholder="you@email.com">
        <div class="bazar-alert-msg"></div>
      </div>
    `;
  }

  function renderMiniCard(deal) {
    const asin = String(deal.asin || '').trim().toUpperCase();
    const title = deal.title || 'Amazon India Product';
    const effPrice = Math.round(Number(deal.effective_price || deal.price || deal.list_price || 0));
    const mrp = Math.round(Number(deal.mrp || 0));
    const savings = mrp > effPrice && effPrice > 0 ? mrp - effPrice : 0;
    const discPct = Math.round(Number(deal.effective_discount_pct || deal.discount_pct || 0));
    const priceFresh = effPrice > 0 && isPriceFresh(deal);
    const iciciNet = priceFresh ? Math.round(effPrice * 0.95) : 0;
    const emi6m = priceFresh && effPrice >= 3000 ? Math.round(effPrice / 6) : 0;
    const rawImg = deal.image_url || '';
    const imgUrl = rawImg && !rawImg.includes('/images/P/') ? rawImg : FALLBACK_IMG_SVG;
    // Unverified/broken ASINs go to a tagged Amazon search (never a dead /dp/ page).
    const isBroken = deal.link_status === 'fallback_search' || deal.asin_verified === false || (deal.affiliate_url && /amazon\.in\/s\b/i.test(deal.affiliate_url));
    const directAffUrl = isBroken
      ? toSafeSearchUrl(title, 'bb-bazarai')
      : (deal.affiliate_url ? toSafeAffiliateUrl(deal.affiliate_url, 'bb-bazarai', title) : toSafeAffiliateUrl(asin, 'bb-bazarai', title));
    const waAffUrl = isBroken ? toSafeSearchUrl(title, 'bb-wa') : toSafeAffiliateUrl(asin || deal.affiliate_url, 'bb-wa', title);
    const dealPageUrl = deal.deal_page || '';
    const isLiveFetch = deal.source === 'amazon_live' || deal.source === 'amazon_catalog_discovery';

    const waPricePart =
      priceFresh
        ? `💰 *₹${effPrice.toLocaleString('en-IN')}*${mrp > effPrice ? ` (MRP ~₹${mrp.toLocaleString('en-IN')}~${discPct > 0 ? `, ${discPct}% OFF` : ''})` : ''}`
        : '💰 Check today\'s price on Amazon';
    const waShareText = encodeURIComponent(`🔥 *${title.slice(0, 90)}*\n${waPricePart}\n🛒 ${waAffUrl}`);
    const waUrl = `https://api.whatsapp.com/send?text=${waShareText}`;

    const badgeHtml = isLiveFetch
      ? '<span class="bazar-source-tag live">⚡ Live Amazon.in</span>'
      : '<span class="bazar-source-tag radar">✅ Verified Radar</span>';
    const savePill = priceFresh && savings >= 150 ? `<span class="bazar-save-tag">🔥 Save ₹${savings.toLocaleString('en-IN')}</span>` : '';
    const ratingHtml = deal.rating ? `<span class="bazar-rating-tag">⭐ ${Number(deal.rating).toFixed(1)}</span>` : '';

    const card = document.createElement('div');
    card.className = 'bazar-mini-card';
    card.innerHTML = `
      <div class="mini-card-badges">
        ${badgeHtml}
        ${savePill || ratingHtml}
      </div>
      <div class="mini-card-top">
        <a href="${escapeHtml(directAffUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="mini-card-img-link" title="Open on Amazon.in">
          <img src="${escapeHtml(imgUrl)}" alt="${escapeHtml(title)}" class="mini-card-img" loading="lazy" onerror="this.onerror=null;this.src='${FALLBACK_IMG_SVG}';">
        </a>
        <div class="mini-card-details">
          <a href="${escapeHtml(directAffUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="mini-card-title" title="${escapeHtml(title)}">${escapeHtml(title)}</a>
          <div class="mini-card-price-row">
            ${priceFresh ? `<span class="mini-card-price">₹${effPrice.toLocaleString('en-IN')}</span>` : `<a href="${escapeHtml(directAffUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="mini-card-price live-check">Check price on Amazon ↗</a>`}
            ${priceFresh && mrp > effPrice ? `<span class="mini-card-mrp">₹${mrp.toLocaleString('en-IN')}</span>` : ''}
            ${priceFresh && discPct > 0 ? `<span class="mini-card-disc">${discPct}% OFF</span>` : ''}
          </div>
          ${priceFresh ? `<div class="mini-card-asof" style="font-size:0.7rem;opacity:0.75;">Price as of ${escapeHtml(priceAsOfLabel(deal))}. ${PRICE_NOTE}</div>` : ''}
          ${iciciNet > 0 ? `<div class="mini-card-icici">💳 ₹${iciciNet.toLocaleString('en-IN')} w/ ICICI 5%</div>` : ''}
          ${emi6m > 0 ? `<div class="mini-card-emi">📅 No-Cost EMI ~₹${emi6m.toLocaleString('en-IN')}/mo</div>` : ''}
          ${deal.coupon_text ? `<div class="mini-card-coupon">🎟️ ${escapeHtml(deal.coupon_text)}</div>` : ''}
          ${!isLiveFetch ? reasonLine(deal) : ''}
        </div>
      </div>
      <div class="mini-card-actions">
        <a href="${escapeHtml(directAffUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="bazar-btn-buy" title="Open verified Amazon affiliate link">
          <span>🛒 Buy on Amazon ↗</span>
        </a>
        <button type="button" class="bazar-btn-alert" title="Set 1-tap price drop alert">
          <span>🔔 Alert</span>
        </button>
        <button type="button" class="bazar-btn-copy" data-url="${escapeHtml(directAffUrl)}" title="Copy affiliate link">
          <span>🔗 Copy</span>
        </button>
        ${dealPageUrl
          ? `<a href="${escapeHtml(dealPageUrl)}" class="bazar-btn-chart" title="Open 90-day interactive price chart"><span>📈 Chart</span></a>`
          : `<button type="button" class="bazar-btn-chart bazar-btn-inspect" data-asin="${escapeHtml(asin)}" title="Inspect ASIN price chart"><span>📈 Chart</span></button>`}
        <a href="${escapeHtml(waUrl)}" target="_blank" rel="noopener noreferrer" class="bazar-btn-share-wa" title="Share on WhatsApp">
          <span>💬 WA</span>
        </a>
      </div>
      ${buildInlineAlertBoxHtml(asin, title, effPrice, 0, false)}
    `;
    return card;
  }

  function renderBundleCard(bundle) {
    const card = document.createElement('div');
    card.className = 'bazar-bundle-card';
    const itemsHtml = bundle.items
      .map((item, idx) => {
        const aff = item.affiliate_url || toSafeAffiliateUrl(item.asin, 'bb-bazarai-bundle');
        return `
          <div class="bazar-bundle-item">
            <div class="bazar-bundle-item-info">
              <div class="bazar-bundle-item-name">#${idx + 1} ${escapeHtml(item.title)}</div>
              <div class="bazar-bundle-item-price">${isPriceFresh(item) ? `₹${Number(item.price || 0).toLocaleString('en-IN')}${item.discount_pct ? ` · ${item.discount_pct}% OFF` : ''} (as of ${escapeHtml(priceAsOfLabel(item))})` : 'Check price on Amazon'}</div>
            </div>
            <a href="${escapeHtml(aff)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="bazar-cmp-buy">Buy ↗</a>
          </div>
        `;
      })
      .join('');

    const bundleFresh = (bundle.items || []).every((it) => isPriceFresh(it));
    card.innerHTML = `
      <div class="bazar-bundle-head">
        <span class="bazar-bundle-title">🎁 ${escapeHtml(bundle.title)}</span>
        ${bundleFresh && bundle.totalSavings > 0 ? `<span class="bazar-bundle-save">Save ₹${Number(bundle.totalSavings).toLocaleString('en-IN')}</span>` : ''}
      </div>
      <div class="bazar-bundle-list">${itemsHtml}</div>
      ${bundleFresh ? `<div class="bazar-bundle-footer">
        <span>Total: <strong>₹${Number(bundle.totalPrice).toLocaleString('en-IN')}</strong></span>
        <span>ICICI 5%: <strong>₹${Number(bundle.iciciNetTotal).toLocaleString('en-IN')}</strong></span>
      </div><div style="font-size:0.7rem;opacity:0.75;">${PRICE_NOTE}</div>` : ''}
    `;
    return card;
  }

  function renderEmiCard(emi) {
    const card = document.createElement('div');
    card.className = 'bazar-emi-card';
    const plansHtml = (emi.plans || [])
      .map(
        (p) => `
        <div class="bazar-emi-box">
          <span>${escapeHtml(p.label)}</span>
          <strong>₹${Number(p.monthly).toLocaleString('en-IN')}/mo</strong>
        </div>
      `
      )
      .join('');

    card.innerHTML = `
      <div class="bazar-emi-head">💳 NO-COST EMI &amp; BANK SAVINGS — ₹${Number(emi.amount).toLocaleString('en-IN')}</div>
      <div class="bazar-emi-grid">${plansHtml}</div>
      <div class="bazar-bank-rows">
        <div class="bazar-bank-row">
          <span>Amazon Pay ICICI Card (5% Cashback)</span>
          <strong>₹${Number(emi.icici.netPrice).toLocaleString('en-IN')} (-₹${Number(emi.icici.cashback).toLocaleString('en-IN')})</strong>
        </div>
        ${emi.saleBank && emi.saleBank.eligible
          ? `<div class="bazar-bank-row">
              <span>Sale Instant Bank 10% (SBI/HDFC/ICICI)</span>
              <strong>₹${Number(emi.saleBank.netPrice).toLocaleString('en-IN')} (-₹${Number(emi.saleBank.discount).toLocaleString('en-IN')})</strong>
            </div>`
          : ''}
      </div>
    `;
    return card;
  }

  function renderAlertPresetCard(preset) {
    const wrap = document.createElement('div');
    wrap.innerHTML = buildInlineAlertBoxHtml(preset.asin, preset.title, preset.currentPrice, preset.targetPrice, true);
    return wrap.firstElementChild;
  }

  function renderLinkKitCard(kit) {
    const card = document.createElement('div');
    card.className = 'bazar-linkkit-card';
    const waShareUrl = `https://api.whatsapp.com/send?text=${encodeURIComponent(kit.whatsappPost || kit.affiliateUrl)}`;
    card.innerHTML = `
      <div class="bazar-linkkit-head">⚡ 1-TAP AFFILIATE LINK &amp; VIRAL POST KIT</div>
      <div class="bazar-linkkit-url">${escapeHtml(kit.affiliateUrl)}</div>
      <div class="bazar-linkkit-actions">
        <button type="button" class="bazar-btn-copy" data-copy-text="${escapeHtml(kit.affiliateUrl)}"><span>🔗 Copy Link</span></button>
        <button type="button" class="bazar-btn-copy" data-copy-text="${escapeHtml(kit.whatsappPost || kit.affiliateUrl)}"><span>📋 WA Post</span></button>
        <button type="button" class="bazar-btn-copy" data-copy-text="${escapeHtml(kit.telegramPost || kit.affiliateUrl)}"><span>✈️ TG Post</span></button>
        <a href="${escapeHtml(waShareUrl)}" target="_blank" rel="noopener noreferrer" class="bazar-btn-share-wa"><span>💬 Share WA</span></a>
      </div>
    `;
    return card;
  }

  function renderCrossStoreStrip(links) {
    const wrap = document.createElement('div');
    wrap.className = 'bazar-cross-store';
    const btns = links
      .map(
        (item) => `
        <a href="${escapeHtml(item.trackUrl || item.rawUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="bazar-cross-btn">
          <span>${escapeHtml(item.icon || '🛒')} ${escapeHtml(item.shortName || item.name)} ↗</span>
        </a>
      `
      )
      .join('');
    wrap.innerHTML = `
      <div class="bazar-cross-label">🔄 Compare Live Price Across Other Stores</div>
      <div class="bazar-cross-btns">${btns}</div>
    `;
    return wrap;
  }

  function renderComparisonCard(comparison) {
    const wrap = document.createElement('div');
    wrap.className = 'bazar-compare-card';

    const rowsHtml = comparison.items
      .map((item, idx) => {
        const fresh = item.price > 0 && isPriceFresh(item);
        const priceTxt = fresh ? `₹${item.price.toLocaleString('en-IN')}<div class="bazar-cmp-mrp" style="text-decoration:none;">as of ${escapeHtml(priceAsOfLabel(item))}</div>` : 'See Amazon';
        const iciciTxt = fresh && item.icici_net_price > 0 ? `₹${item.icici_net_price.toLocaleString('en-IN')}` : '—';
        const discTxt = fresh && item.discount_pct > 0 ? `${item.discount_pct}%` : '—';
        const badges = (item.badges || [])
          .slice(0, 2)
          .map((b) => `<span class="bazar-cmp-badge">${escapeHtml(b)}</span>`)
          .join('');
        const affUrl = item.affiliate_url || toSafeAffiliateUrl(item.asin, 'bb-bazarai-compare');

        return `
          <tr>
            <td class="bazar-cmp-prod">
              <div class="bazar-cmp-title">#${idx + 1} ${escapeHtml(item.shortTitle || item.title)}</div>
              ${badges ? `<div class="bazar-cmp-badges">${badges}</div>` : ''}
            </td>
            <td class="bazar-cmp-num"><strong>${priceTxt}</strong>${fresh && item.mrp > item.price ? `<div class="bazar-cmp-mrp">₹${item.mrp.toLocaleString('en-IN')}</div>` : ''}</td>
            <td class="bazar-cmp-num">${discTxt}</td>
            <td class="bazar-cmp-num bazar-cmp-icici">${iciciTxt}</td>
            <td class="bazar-cmp-act">
              <a href="${escapeHtml(affUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="bazar-cmp-buy">Buy ↗</a>
            </td>
          </tr>
        `;
      })
      .join('');

    wrap.innerHTML = `
      <div class="bazar-compare-header">⚖️ AGENT SIDE-BY-SIDE COMPARISON</div>
      <div class="bazar-compare-scroll">
        <table class="bazar-compare-table">
          <thead>
            <tr><th>Product</th><th>Price</th><th>Off</th><th>ICICI 5%</th><th>Link</th></tr>
          </thead>
          <tbody>${rowsHtml}</tbody>
        </table>
      </div>
    `;
    return wrap;
  }

  function renderInspectionCard(data) {
    const deal = data.deal || data;
    const hist = data.history || data;
    const asin = String(deal.asin || hist.asin || '').trim().toUpperCase();
    const title = deal.title || `Amazon Product (${asin})`;
    const inspectFresh = isPriceFresh(deal) || isPriceFresh(hist);
    const price = inspectFresh ? Math.round(Number(deal.price || hist.price || 0)) : 0;
    const mrp = Math.round(Number(deal.mrp || hist.mrp || 0));
    const histMin = Math.round(Number(hist.historical_min || price || 0));
    const histAvg = Math.round(Number(hist.historical_avg || mrp || price || 0));
    const histMax = Math.round(Number(hist.historical_max || mrp || price || 0));
    const iciciNet = Math.round(Number(hist.icici_net_price || (price > 0 ? price * 0.95 : 0)));
    const directAffUrl = deal.affiliate_url || toSafeAffiliateUrl(asin, 'bb-bazarai-inspect');
    const dealPageUrl = deal.deal_page || '';

    const card = document.createElement('div');
    card.className = 'bazar-keepa-card';
    card.innerHTML = `
      <div class="keepa-card-header">
        <span class="keepa-badge">📈 INTERACTIVE 90-DAY PRICE HISTORY</span>
        <span class="keepa-asin">ASIN: ${escapeHtml(asin)}</span>
      </div>
      <div class="bazar-inspect-stats">
        <div class="bazar-stat-box"><span>${price > 0 ? `As of ${escapeHtml(priceAsOfLabel(isPriceFresh(deal) ? deal : hist))}` : 'Today'}</span><strong>${price > 0 ? `₹${price.toLocaleString('en-IN')}` : 'Check on Amazon'}</strong></div>
        <div class="bazar-stat-box"><span>90D Low</span><strong>${histMin > 0 ? `₹${histMin.toLocaleString('en-IN')}` : '—'}</strong></div>
        <div class="bazar-stat-box"><span>90D Avg</span><strong>${histAvg > 0 ? `₹${histAvg.toLocaleString('en-IN')}` : '—'}</strong></div>
        <div class="bazar-stat-box highlight"><span>ICICI 5%</span><strong>${iciciNet > 0 ? `₹${iciciNet.toLocaleString('en-IN')}` : '—'}</strong></div>
      </div>
      <div class="bazar-inline-chart-host"></div>
      <div class="keepa-verdict">
        <div class="verdict-title">${escapeHtml(hist.verdictTitle || '🟢 Verified Price Inspection')}</div>
        <div class="verdict-desc">${escapeHtml(hist.verdictText || 'Hover or tap the chart above to inspect historical pricing before buying.')}</div>
      </div>
      <div class="keepa-actions">
        <a href="${escapeHtml(directAffUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="bazar-btn-buy">
          <span>🛒 Check Live on Amazon ↗</span>
        </a>
        <button type="button" class="bazar-btn-copy" data-url="${escapeHtml(directAffUrl)}" title="Copy affiliate link">
          <span>🔗 Copy</span>
        </button>
        ${dealPageUrl ? `<a href="${escapeHtml(dealPageUrl)}" class="bazar-btn-chart"><span>📄 Deal Page</span></a>` : ''}
      </div>
    `;

    const chartHost = card.querySelector('.bazar-inline-chart-host');
    if (chartHost && typeof window !== 'undefined' && window.BharatBazaroPriceChart && typeof window.BharatBazaroPriceChart.mount === 'function') {
      try {
        window.BharatBazaroPriceChart.mount(chartHost, {
          asin,
          days: 90,
          price,
          mrp,
          historicalMin: histMin,
          historicalAvg: histAvg,
          historicalMax: histMax,
          title,
          compact: true,
          showExtras: false,
        });
      } catch (_) {
        chartHost.innerHTML = `<div class="bazar-chart-fallback">Interactive chart available on <a href="${escapeHtml(directAffUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer">Amazon.in</a>.</div>`;
      }
    } else if (chartHost) {
      chartHost.innerHTML = `<div class="bazar-chart-fallback">Live 90-day tracking active for <strong>${escapeHtml(asin)}</strong>.</div>`;
    }

    return card;
  }

  function renderCustomFilterCard(filterData) {
    const card = document.createElement('div');
    card.className = 'bazar-custom-filter-card';
    card.innerHTML = `
      <div class="filter-card-header">
        <span class="filter-badge">🎯 LIVE AMAZON.IN FILTERED AFFILIATE PORTAL</span>
      </div>
      <div class="filter-card-body">
        <div class="filter-query">Keyword: <b>"${escapeHtml(filterData.query)}"</b></div>
        <div class="filter-specs">
          ${filterData.maxPrice ? `<span class="spec-pill">Under ₹${Number(filterData.maxPrice).toLocaleString('en-IN')}</span>` : '<span class="spec-pill">All Budgets</span>'}
          <span class="spec-pill">⭐ 4★+ Rated</span>
          <span class="spec-pill">📉 25%+ Off</span>
        </div>
      </div>
      <div class="filter-card-actions">
        <a href="${escapeHtml(filterData.amazonUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="bazar-filter-btn primary">
          <span>🛒 Open All "${escapeHtml(filterData.query)}" Deals on Amazon.in ↗</span>
        </a>
        <div class="filter-secondary-row">
          <a href="${escapeHtml(filterData.steepDiscountUrl)}" target="_blank" rel="sponsored nofollow noopener noreferrer" class="bazar-filter-btn secondary">
            <span>🔥 50%+ Off Only ↗</span>
          </a>
          <button type="button" class="bazar-btn-copy filter-copy-btn" data-url="${escapeHtml(filterData.amazonUrl)}">
            <span>🔗 Copy Link</span>
          </button>
        </div>
      </div>
    `;
    return card;
  }

  // ── 6. DECISION / SCORING HELPERS ──────────────────────────────────────────
  function getDealDecision(deal) {
    if (typeof window !== 'undefined' && window.BBDecision && typeof window.BBDecision.heuristic === 'function') {
      try { return window.BBDecision.heuristic(deal); } catch (_) {}
    }
    const price = Number(deal.effective_price || deal.price || deal.list_price) || 0;
    const mrp = Number(deal.mrp) || price || 1;
    const disc = Number(deal.effective_discount_pct || deal.discount_pct) || 0;
    const discount = Math.max(0, (mrp - price) / mrp) || disc / 100;
    const isATL = deal.price_context === 'all_time_low';
    const score = Math.min(discount / 0.4, 1.2) * 0.5 + (isATL ? 0.3 : 0.1);
    const verdict = score >= 0.8 ? 'frontpage' : score >= 0.55 ? 'test' : 'hold';
    return { verdict, confidence: Math.min(score, 0.95), best_channel: verdict === 'frontpage' ? 'whatsapp' : 'telegram' };
  }

  function reasonLine(deal) {
    const bits = [];
    if (deal.price_context === 'all_time_low') bits.push('All-time low');
    else if (deal.price_context === 'real_drop') bits.push('Real drop');
    if (deal.is_loot) bits.push('Loot');
    if (deal.coupon_text || deal.promo_code) bits.push('Coupon');
    const disc = Number(deal.effective_discount_pct || deal.discount_pct || 0);
    if (disc >= 40) bits.push(`${disc}% off`);
    const price = Number(deal.effective_price || deal.price || deal.list_price || 0);
    if (price > 0 && price <= 499) bits.push('Under ₹499');
    if (!bits.length) return '';
    return `<div class="mini-card-conf"><span class="conf-dot">🟢</span><span>${escapeHtml(bits.join(' · '))}</span></div>`;
  }

  function dealScore(d) {
    if (!d || d.expired || d.price_spiked) return -1;
    const price = Number(d.effective_price || d.list_price || 0);
    if (!price || price <= 0) return -1;
    const disc = Number(d.effective_discount_pct || d.discount_pct || 0);
    let s = disc + (d.price_context === 'all_time_low' ? 30 : 0) + (d.coupon_text ? 18 : 0) + (d.is_loot ? 15 : 0);
    if (price <= 499) s += 18;
    else if (price <= 999) s += 12;
    return s;
  }

  function isStrongOffer(d) {
    if (!d || d.expired || d.price_spiked) return false;
    const price = Number(d.effective_price || d.list_price || 0);
    if (!price || price <= 0) return false;
    const disc = Number(d.effective_discount_pct || d.discount_pct || 0);
    return disc >= 35 || d.price_context === 'all_time_low' || !!(d.coupon_text || d.promo_code) || !!d.is_loot;
  }

  function rankDeals(list) {
    return (list || []).filter((d) => dealScore(d) > 0).sort((a, b) => dealScore(b) - dealScore(a));
  }

  function escapeHtml(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  // ── 7. PAGE CONTEXT GREETING ───────────────────────────────────────────────
  function getPageContext() {
    const pathname = typeof window !== 'undefined' && window.location.pathname ? window.location.pathname : '/';
    const matchAsin = pathname.match(/\/deal\/([A-Z0-9]{10})/i);
    return {
      path: pathname,
      asin: matchAsin ? matchAsin[1].toUpperCase() : '',
      title: typeof document !== 'undefined' ? (document.title || '').split('—')[0].trim() : '',
    };
  }

  function checkPageContextGreeting() {
    const ctx = getPageContext();
    if (ctx.asin) {
      setTimeout(() => {
        if (chatHistory.some((m) => m.text && m.text.includes(ctx.asin))) return;
        const deal = liveDealsCache.find((d) => String(d.asin || '').toUpperCase() === ctx.asin);
        const title = (deal && deal.title) || ctx.title || `Product (${ctx.asin})`;
        const price = deal ? Number(deal.effective_price || deal.list_price || 0) : 0;
        const aff = toSafeAffiliateUrl(ctx.asin, 'bb-bazarai-page');
        addBotMessage(
          `👋 Viewing **${title}** (\`${ctx.asin}\`)!\nInspect its **90-day chart**, set a **1-tap drop alert**, or grab its **viral share post** below.`,
          {
            inspection: {
              deal: {
                asin: ctx.asin,
                title,
                price,
                mrp: deal ? Number(deal.mrp || 0) : 0,
                affiliate_url: aff,
                deal_page: `/deal/${ctx.asin}.html`,
              },
              history: {
                asin: ctx.asin,
                price,
                mrp: deal ? Number(deal.mrp || 0) : 0,
                historical_min: deal ? Number(deal.historical_min || price) : price,
                historical_avg: deal ? Number(deal.historical_avg || price) : price,
                verdictTitle: '🟢 Live Deal Page Companion',
                verdictText: 'Interactive 90-day trend chart & ICICI 5% net calculation ready.',
              },
            },
            followUps: [
              `🔔 Alert me when ${ctx.asin} drops below ₹${Math.max(99, Math.round((price * 0.9) / 10) * 10 || 999)}`,
              price >= 3000 ? `💳 EMI for ₹${price}` : `🔍 Alternatives to ${title.split(' ')[0]}`,
            ],
          }
        );
      }, 450);
    }
  }

  // ── 8. AUTONOMOUS AGENT SUBMISSION PIPELINE ────────────────────────────────
  function sendPromptDirectly(promptText) {
    const clean = String(promptText || '').trim();
    if (!clean || isTyping) return;
    if (el.input) el.input.value = '';
    addUserMessage(clean);
    runAgentTurn(clean);
  }

  function handleFormSubmit(e) {
    e.preventDefault();
    if (isTyping) return;
    const rawInput = el.input ? el.input.value.trim() : '';
    if (!rawInput) return;
    if (el.input) el.input.value = '';
    addUserMessage(rawInput);
    runAgentTurn(rawInput);
  }

  function handleChipClick(e) {
    const chip = e.target.closest('.ai-chip');
    if (!chip) return;
    const prompt = chip.getAttribute('data-prompt');
    if (!prompt) return;
    sendPromptDirectly(prompt);
  }

  function getTypingStatusForPrompt(text) {
    const lower = text.toLowerCase();
    if (/(amazon\.in|amzn\.in|amzn\.to|\bb0[a-z0-9]{8}\b)/i.test(text)) return '🔍 Resolving link, 90D chart & affiliate kit...';
    if (/\b(compare|vs|versus|better)\b/i.test(lower)) return '⚖️ Building side-by-side comparison table...';
    if (/\b(gift|bundle|combo|kit|essentials)\b/i.test(lower)) return '🎁 Curating best-value product bundle...';
    if (/\b(emi|installment|icici|bank)\b/i.test(lower)) return '💳 Calculating EMI & bank card savings...';
    return '⚡ Searching verified radar & live Amazon.in products...';
  }

  function buildCompactHistoryForApi() {
    return chatHistory.slice(0, -1).slice(-6).map((m) => ({
      role: m.sender === 'bot' ? 'model' : 'user',
      text: String(m.text || '').slice(0, 320),
      deals: Array.isArray(m.cards)
        ? m.cards.slice(0, 4).map((d) => ({
            asin: d.asin,
            title: d.title,
            price: d.price || d.effective_price || 0,
            mrp: d.mrp || 0,
            discount_pct: d.discount_pct || d.effective_discount_pct || 0,
            affiliate_url: d.affiliate_url || toSafeAffiliateUrl(d.asin, 'bb-bazarai'),
            source: d.source || 'verified_radar',
          }))
        : undefined,
    }));
  }

  async function ensureLiveDealsLoaded() {
    if (liveDealsCache.length > 0) return;
    if (Array.isArray(window.__LIVE_DEALS__) && window.__LIVE_DEALS__.length > 0) {
      liveDealsCache = window.__LIVE_DEALS__;
      return;
    }
    try {
      const res = await fetch('/data/live_deals.json');
      if (res.ok) {
        const data = await res.json();
        if (Array.isArray(data)) liveDealsCache = data;
      } else {
        console.warn('BazarAI: live_deals.json HTTP', res.status);
      }
    } catch (err) {
      console.warn('BazarAI: could not fetch live_deals.json', err);
    }
  }

  async function runAgentTurn(userInput) {
    showTyping(getTypingStatusForPrompt(userInput));

    // Static hosting: no /api/chat. Answer from the local deal feed straight away.
    if (!hasBackendApi()) {
      try {
        await ensureLiveDealsLoaded();
        runStrictOfflineFallback(userInput);
      } catch (err) {
        console.warn('BazarAI: offline answer failed', err);
        addBotMessage(`Sorry, I could not search deals right now.${ASK_TELEGRAM_MD}`, {});
      } finally {
        hideTyping();
      }
      return;
    }

    try {
      const controller = typeof AbortController !== 'undefined' ? new AbortController() : null;
      const timer = controller ? setTimeout(() => controller.abort(), 14000) : null;

      const resp = await fetch(apiUrl('/api/chat'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        signal: controller ? controller.signal : undefined,
        body: JSON.stringify({
          message: userInput,
          history: buildCompactHistoryForApi(),
          pageContext: getPageContext(),
        }),
      });

      if (timer) clearTimeout(timer);

      if (resp.ok) {
        const data = await resp.json();
        if (data && data.ok && data.reply) {
          addBotMessage(data.reply, {
            cards: Array.isArray(data.deals) && data.deals.length > 0 ? data.deals : null,
            comparison: data.comparison || null,
            inspection: data.inspection || null,
            bundle: data.bundle || null,
            emiCard: data.emiCard || null,
            linkKit: data.linkKit || null,
            alertPreset: data.alertPreset || null,
            customFilter: data.customFilter || null,
            crossStoreLinks: Array.isArray(data.crossStoreLinks) ? data.crossStoreLinks : null,
            sourceSummary: data.sourceSummary || null,
            followUps: Array.isArray(data.followUps) ? data.followUps : null,
          });
          return;
        }
      }

      console.warn('BazarAI: /api/chat unavailable (HTTP ' + resp.status + '), using local deal search');
      await ensureLiveDealsLoaded();
      runStrictOfflineFallback(userInput);
    } catch (err) {
      console.warn('BazarAI: /api/chat failed, using local deal search', err);
      await ensureLiveDealsLoaded();
      runStrictOfflineFallback(userInput);
    } finally {
      hideTyping();
    }
  }

  // ── 9. STRICT OFFLINE FALLBACK (Static Host Only — Zero Random Padding!) ───
  function parseBudgetOffline(lower) {
    const clean = lower.replace(/,/g, '');
    let maxPrice = null;
    let minPrice = null;
    const underK = clean.match(/(?:under|below|less\s+than|within|upto|max|around)\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*k\b/i);
    if (underK) maxPrice = Math.round(parseFloat(underK[1]) * 1000);
    if (!maxPrice) {
      const under = clean.match(/(?:under|below|less\s+than|within|upto|max|<=?)\s*(?:rs\.?|inr|₹)?\s*(\d{2,6})(?!\s*k\b)/i);
      if (under) maxPrice = parseInt(under[1], 10);
    }
    const above = clean.match(/(?:above|over|more\s+than|min|>=?)\s*(?:rs\.?|inr|₹)?\s*(\d{2,6})(?!\s*k\b)/i);
    if (above) minPrice = parseInt(above[1], 10);
    return { minPrice, maxPrice };
  }

  function extractTokensOffline(raw) {
    const cleaned = String(raw || '')
      .toLowerCase()
      .replace(/(?:under|below|less\s+than|within|upto|above|over|around|max|min)\s*(?:rs\.?|inr|₹)?\s*\d[\d,]*(?:\.\d+)?k?/gi, ' ')
      .replace(/(?:₹|rs\.?)\s*\d[\d,]*/gi, ' ')
      .replace(/[^\w\s-]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();

    const tokens = [
      ...new Set(
        cleaned
          .split(/\s+/)
          .map((t) => t.replace(/^-+|-+$/g, ''))
          .filter((t) => t.length >= 2 && !STOP_WORDS.has(t) && !/^\d+$/.test(t))
      ),
    ];
    return { cleanQuery: tokens.join(' '), tokens };
  }

  function expandOfflineToken(tok) {
    const out = new Set([tok]);
    if (tok.endsWith('s') && tok.length > 3) out.add(tok.slice(0, -1));
    if (!tok.endsWith('s') && tok.length > 2) out.add(`${tok}s`);
    SYNONYM_GROUPS.forEach((g) => {
      if (g.includes(tok)) g.forEach((x) => out.add(x));
    });
    return [...out];
  }

  function hasWordHit(hay, word) {
    if (!word) return false;
    if (word.includes(' ') || word.includes('-')) return hay.includes(word);
    const esc = word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    return new RegExp(`\\b${esc}`, 'i').test(hay);
  }

  function buildCustomAmazonFilter(query, maxPrice) {
    const cleanQuery = String(query || '').replace(/[^\w\s-]/g, ' ').replace(/\s+/g, ' ').trim() || 'amazon deals';
    const baseUrl = 'https://www.amazon.in/s';
    const rhParts = ['p_72:1318476031', 'p_n_pct-off-with-tax:2665399031'];
    if (maxPrice && maxPrice > 0) rhParts.push(`p_36:-${maxPrice * 100}`);
    const amazonUrl = `${baseUrl}?k=${encodeURIComponent(cleanQuery)}&rh=${encodeURIComponent(rhParts.join(','))}&s=review-rank&tag=${AFFILIATE_TAG}&linkCode=ll2&ascsubtag=bb-bazarai`;

    const steepRh = ['p_72:1318476031', 'p_n_pct-off-with-tax:2665401031'];
    if (maxPrice && maxPrice > 0) steepRh.push(`p_36:-${maxPrice * 100}`);
    const steepDiscountUrl = `${baseUrl}?k=${encodeURIComponent(cleanQuery)}&rh=${encodeURIComponent(steepRh.join(','))}&s=review-rank&tag=${AFFILIATE_TAG}&linkCode=ll2&ascsubtag=bb-bazarai-50off`;

    return { query: cleanQuery, maxPrice, amazonUrl, steepDiscountUrl };
  }

  function runStrictOfflineFallback(rawInput) {
    const text = String(rawInput || '').trim();
    const lower = text.toLowerCase();

    // 1. Offline EMI calculator
    if (/\b(emi|installment|icici\s+cashback|bank\s+calculator)\b/i.test(lower)) {
      const cleanNum = text.replace(/,/g, '');
      const kMatch = cleanNum.match(/(\d+(?:\.\d+)?)\s*k\b/i);
      const amount = kMatch ? Math.round(parseFloat(kMatch[1]) * 1000) : Number((cleanNum.match(/\b(\d{3,6})\b/) || [])[1] || 0);
      if (amount >= 300) {
        const iciciCashback = Math.round(amount * 0.05);
        const saleOff = amount >= 5000 ? Math.min(1500, Math.round(amount * 0.1)) : amount >= 1500 ? Math.min(750, Math.round(amount * 0.1)) : 0;
        addBotMessage(`💳 **No-Cost EMI & Bank Card Savings for ₹${amount.toLocaleString('en-IN')}**`, {
          emiCard: {
            amount,
            plans: [
              { months: 3, monthly: Math.round(amount / 3), label: '3M No-Cost' },
              { months: 6, monthly: Math.round(amount / 6), label: '6M No-Cost' },
              { months: 9, monthly: Math.round(amount / 9), label: '9M No-Cost' },
            ],
            icici: { cashback: iciciCashback, netPrice: amount - iciciCashback },
            saleBank: { discount: saleOff, netPrice: amount - saleOff, eligible: saleOff > 0 },
          },
          sourceSummary: '💳 Bank & EMI Calculator',
        });
        return;
      }
    }

    // 2. Direct ASIN / URL inspection + 1-Tap Link Kit
    const asinMatch =
      text.match(/(?:\/dp\/|\/gp\/product\/|\/gp\/aw\/d\/)([A-Z0-9]{10})/i) ||
      text.match(/\b(B0[A-Z0-9]{8})\b/i);
    if (asinMatch) {
      const asin = asinMatch[1].toUpperCase();
      const found = liveDealsCache.find((d) => String(d.asin || '').toUpperCase() === asin);
      const price = found && isPriceFresh(found) ? Math.round(Number(found.effective_price || found.list_price || 0)) : 0;
      const title = found ? found.title : `Amazon India Product (${asin})`;
      const aff = toSafeAffiliateUrl(asin, 'bb-bazarai-inspect');
      const waPost = `🔥 *${title}*\n${price > 0 ? `💰 Price: ₹${price.toLocaleString('en-IN')} (as of ${priceAsOfLabel(found)}; may change)\n` : ''}🛒 Grab Offer: ${aff}\n#ad · BharatBazaro.com`;

      addBotMessage(`🔍 **Analyzed Amazon ASIN: \`${asin}\`**\nInspect the interactive 90-day chart and 1-tap affiliate share kit below:`, {
        inspection: {
          deal: { asin, title, price, mrp: found ? Math.round(Number(found.mrp || 0)) : 0, last_verified_at_epoch: found ? priceEpoch(found) : 0, affiliate_url: aff, deal_page: found ? `/deal/${asin}.html` : '' },
          history: {
            asin,
            price,
            mrp: found ? Math.round(Number(found.mrp || 0)) : 0,
            historical_min: found ? Number(found.historical_min || price) : price,
            historical_avg: found ? Number(found.historical_avg || price) : price,
            verdictTitle: found ? '🟢 Verified in Live Radar' : '📊 90-Day Price Trend Analysis',
            verdictText: 'Compare live price against tracked lows and check for clip-on coupons on Amazon.',
          },
        },
        linkKit: { asin, title, affiliateUrl: aff, whatsappPost: waPost, telegramPost: waPost },
        sourceSummary: '📈 ASIN Inspector & Link Kit',
      });
      return;
    }

    // 3. Sales calendar
    if (/sale\s+calendar|republic\s+day|sankranti|pongal|prime\s+day|card\s+discount|stack|bank\s+offer/i.test(lower)) {
      addBotMessage(
        `📅 **Upcoming Amazon India Mega Sales (Dec 2026 – Jan 2027):**\n` +
          `1. **[Year-End & Winter Clearance](/sales/new-year-winter-clearance-sale-2027.html)** — *Dec 25 – Jan 5*\n` +
          `2. **[Sankranti / Pongal / Lohri Deals](/sales/sankranti-pongal-lohri-deals-2027.html)** — *Jan 10 – Jan 15*\n` +
          `3. **[Great Republic Day Sale 2027](/sales/amazon-great-republic-day-sale-2027.html)** — *Jan 15 – Jan 20*\n\n` +
          `💳 Tip: Stack on-page clip-on coupons + **Amazon Pay ICICI 5% unlimited cashback**!`,
        { sourceSummary: '📅 India Sale Calendar' }
      );
      return;
    }

    // 4. Strict relevance filtering over liveDealsCache
    const budget = parseBudgetOffline(lower);
    const { cleanQuery, tokens } = extractTokensOffline(text);
    const onlyCoupons = /\b(coupon|coupons|promo|voucher)\b/i.test(lower);

    let pool = liveDealsCache.filter((d) => {
      if (!d || d.expired || d.price_spiked) return false;
      const price = Number(d.effective_price || d.list_price || 0);
      if (price <= 0) return false;
      if (budget.maxPrice && price > budget.maxPrice) return false;
      if (budget.minPrice && price < budget.minPrice) return false;
      if (onlyCoupons && !(d.coupon_text || d.promo_code)) return false;
      return true;
    });

    if (tokens.length > 0) {
      pool = pool.filter((d) => {
        const title = String(d.title || '').toLowerCase();
        const brand = String(d.brand || '').toLowerCase();
        const cat = String(d.category || '').toLowerCase();
        let matched = 0;
        let titleBrandHits = 0;
        tokens.forEach((tok) => {
          const variants = expandOfflineToken(tok);
          if (variants.some((v) => hasWordHit(title, v) || hasWordHit(brand, v))) {
            matched += 1;
            titleBrandHits += 1;
          } else if (variants.some((v) => hasWordHit(cat, v))) {
            matched += 0.6;
          }
        });
        return tokens.length === 1 ? titleBrandHits >= 1 : tokens.length === 2 ? titleBrandHits >= 2 : matched / tokens.length >= 0.65 && titleBrandHits >= 2;
      });
    }

    const show = rankDeals(pool).slice(0, 4).map((d) => ({
      ...d,
      price: Math.round(Number(d.effective_price || d.list_price || 0)),
      affiliate_url: toSafeAffiliateUrl(d.asin, 'bb-bazarai'),
      deal_page: `/deal/${d.asin}.html`,
      source: 'verified_radar',
    }));

    const customFilter = cleanQuery ? buildCustomAmazonFilter(cleanQuery, budget.maxPrice) : null;

    if (show.length > 0) {
      addBotMessage(
        `Found **${show.length} relevant verified match${show.length > 1 ? 'es' : ''}**${cleanQuery ? ` for **"${cleanQuery}"**` : ''}${budget.maxPrice ? ` under ₹${budget.maxPrice.toLocaleString('en-IN')}` : ''}:${ASK_TELEGRAM_MD}`,
        {
          cards: show,
          customFilter,
          sourceSummary: `✅ Verified Deal Radar • ${show.length} match${show.length > 1 ? 'es' : ''}`,
          followUps: ['🔥 Top deals under ₹499', '💳 EMI for ₹15000'],
        }
      );
      return;
    }

    addBotMessage(
      `No exact local drop cached for **"${cleanQuery || text}"** right now — I never pad results with unrelated random items. Open this **4★+ 25%+ Off Amazon India Affiliate Portal** for live matching products:${ASK_TELEGRAM_MD}`,
      {
        customFilter: buildCustomAmazonFilter(cleanQuery || text, budget.maxPrice),
        sourceSummary: '🎯 Filtered Amazon.in Affiliate Portal',
        followUps: ['🔥 Today\'s top loots', '🎁 Gift for mom under ₹1500'],
      }
    );
  }

  // ── Auto-initialize on DOM ready ───────────────────────────────────────────
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();