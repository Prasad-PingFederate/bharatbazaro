/**
 * BharatBazaro Multi-Affiliate Autopilot (Cuelinks-Class Client Engine)
 *
 * Implements 4 high-converting affiliate features cleanly on every page:
 * 1. Auto-Affiliation JS: Automatically monetizes outbound links for Flipkart, Myntra,
 *    AJIO, Nykaa, Croma, Tata CLiQ, Reliance Digital, Meesho, boAt, Mamaearth & MakeMyTrip
 *    through `/out` while keeping Amazon India 100% direct (`dammaiprasad-21`).
 * 2. Multi-Store Partner Strip: One-tap access to India's highest-converting affiliate stores
 *    so visitors can shop beyond Amazon and plant affiliate cookies across 8+ networks.
 * 3. Cross-Store Price Compare Row (CueWidgets): Adds category-smart "Compare on Flipkart /
 *    Myntra / Nykaa / Croma" chips on deal cards and product detail pages.
 * 4. CueWords Contextual Auto-Linker: Turns first-mention store/brand keywords inside
 *    editorial guide paragraphs into subtle monetized affiliate links (capped per page).
 */
(function () {
  'use strict';
  if (window.__bbAffiliateAutopilotLoaded) return;
  window.__bbAffiliateAutopilotLoaded = true;

  var AMAZON_TAG = 'dammaiprasad-21';
  // 343988 is the ONLY approved BharatBazaro Cuelinks channel (owner decision 2026-12-21).
  // Any other cid (window.BB_CUELINKS_CID, stale 341273, etc.) is ignored on purpose.
  var CUELINKS_CID = '343988';
  // Approved by default; only an explicit window.BB_CUELINKS_APPROVED === false disables it.
  var CUELINKS_CHANNEL_APPROVED = window.BB_CUELINKS_APPROVED !== false;
  function hostOf(href) {
    try { return new URL(href, location.href).hostname.toLowerCase(); } catch (_) { return ''; }
  }
  function isAmazonShortlinkHost(href) {
    return /(^|\.)(amzn\.(to|in|eu)|a\.co)$/.test(hostOf(href));
  }
  function isAmazonHost(href) {
    return /(^|\.)amazon\.in$/.test(hostOf(href)) || isAmazonShortlinkHost(href);
  }
  function isCuelinksHost(href) {
    return /(^|\.)(linksredirect\.com|clnk\.in)$/.test(hostOf(href));
  }

  // Verified live-tracking Cuelinks merchants on cid=343988 (see data/cuelinks_health.json).
  // Unapproved stores (Flipkart, Myntra, AJIO main, Nykaa, Croma, Reliance, Meesho) return plain
  // unmonetized 302s (Rs. 0 commission), so they are strictly excluded until approved.
  var VERIFIED_CUELINKS_STORES = {
    tatacliq: true,
    plumgoodness: true,
    oppo: true,
    realme: true,
    ajiogram: true,
    bigrock: true,
    boat: true,
    pepperfry: true,
    firstcry: true,
    worldofwarships: true,
  };

  var PARTNER_DOMAINS = [
    { id: 'tatacliq', name: 'Tata CLiQ', domains: ['tatacliq.com'] },
    { id: 'plumgoodness', name: 'Plum Goodness', domains: ['plumgoodness.com'] },
    { id: 'oppo', name: 'Oppo India', domains: ['oppo.com'] },
    { id: 'realme', name: 'RealMe', domains: ['realme.com'] },
    { id: 'ajiogram', name: 'Ajio Gram', domains: ['ajiogram.ajio.com'] },
    { id: 'bigrock', name: 'BigRock', domains: ['bigrock.in'] },
    { id: 'boat', name: 'boAt', domains: ['boat-lifestyle.com'] },
    { id: 'pepperfry', name: 'Pepperfry', domains: ['pepperfry.com'] },
    { id: 'firstcry', name: 'Firstcry', domains: ['firstcry.com'] },
    { id: 'worldofwarships', name: 'World of Warships', domains: ['promo.worldofwarships.asia', 'worldofwarships.asia'] },
    { id: 'flipkart', name: 'Flipkart', domains: ['flipkart.com', 'fkrt.it', 'dl.flipkart.com'] },
    { id: 'myntra', name: 'Myntra', domains: ['myntra.com', 'myntr.it'] },
    { id: 'ajio', name: 'AJIO', domains: ['ajio.com', 'ajiio.in'] },
    { id: 'nykaa', name: 'Nykaa', domains: ['nykaa.com', 'nykaafashion.com', 'nykaaman.com'] },
    { id: 'croma', name: 'Croma', domains: ['croma.com'] },
    { id: 'reliancedigital', name: 'Reliance', domains: ['reliancedigital.in'] },
    { id: 'meesho', name: 'Meesho', domains: ['meesho.com'] },
    { id: 'mamaearth', name: 'Mamaearth', domains: ['mamaearth.in'] },
    { id: 'makemytrip', name: 'MakeMyTrip', domains: ['makemytrip.com'] },
  ];

  var PARTNER_STORES_BAR = [
    { id: 'tatacliq', label: 'Tata CLiQ', icon: '🏷️', url: 'https://www.tatacliq.com/' },
    { id: 'plumgoodness', label: 'Plum Goodness', icon: '🌿', url: 'https://plumgoodness.com/collections/serums' },
    { id: 'oppo', label: 'Oppo India', icon: '📱', url: 'https://www.oppo.com/in/smartphones/' },
    { id: 'realme', label: 'RealMe', icon: '⚡', url: 'https://www.realme.com/in/realme-phones' },
    { id: 'ajiogram', label: 'Ajio Gram', icon: '👟', url: 'https://ajiogram.ajio.com/' },
    { id: 'boat', label: 'boAt', icon: '🎧', url: 'https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fwww.boat-lifestyle.com%2F' },
    { id: 'pepperfry', label: 'Pepperfry', icon: '🛋️', url: 'https://www.pepperfry.com/' },
    { id: 'firstcry', label: 'Firstcry', icon: '🧸', url: 'https://www.firstcry.com/' },
    { id: 'bigrock', label: 'BigRock Domains', icon: '🌐', url: 'https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fwww.bigrock.in' },
    { id: 'worldofwarships', label: 'World of Warships', icon: '⚓', url: 'https://linksredirect.com/?cid=343988&source=linkkit&url=https%3A%2F%2Fpromo.worldofwarships.asia%2Fglows-34505%2Fasia-en%2F' },
  ];

  var CUEWORDS = [
    { term: 'Tata CLiQ', url: 'https://www.tatacliq.com/', store: 'tatacliq' },
    { term: 'Plum Goodness', url: 'https://plumgoodness.com/collections/serums', store: 'plumgoodness' },
    { term: 'OPPO', url: 'https://www.oppo.com/in/smartphones/', store: 'oppo' },
    { term: 'realme', url: 'https://www.realme.com/in/realme-phones', store: 'realme' },
    { term: 'Philips', url: 'https://www.amazon.in/s?k=Philips+appliances&tag=' + AMAZON_TAG + '&linkCode=ll1&ascsubtag=bb-cueword-philips', store: 'amazon' },
    { term: 'Prestige', url: 'https://www.amazon.in/s?k=Prestige+kitchen&tag=' + AMAZON_TAG + '&linkCode=ll1&ascsubtag=bb-cueword-prestige', store: 'amazon' },
    { term: 'Havells', url: 'https://www.amazon.in/s?k=Havells+appliances&tag=' + AMAZON_TAG + '&linkCode=ll1&ascsubtag=bb-cueword-havells', store: 'amazon' },
  ];

  var NET_CACHE_KEY = 'bb_linkkit_networks_v1';
  var NET_CACHE_TTL_MS = 5 * 60 * 1000;
  var activeNetworkState = {
    anyMultiStore: false,
    flipkartDirect: false,
    loaded: false,
  };

  function isStoreMonetized(storeId) {
    if (storeId === 'amazon') return true;
    if (storeId === 'flipkart' && activeNetworkState.flipkartDirect) return true;
    return Boolean(activeNetworkState.anyMultiStore && VERIFIED_CUELINKS_STORES[storeId]);
  }

  function applyNetworkPayload(networks) {
    if (!networks || typeof networks !== 'object') return;
    activeNetworkState.anyMultiStore = Boolean(networks.any_multi_store_active);
    activeNetworkState.flipkartDirect = Boolean(networks.flipkart_direct && networks.flipkart_direct.active);
    activeNetworkState.loaded = true;
  }

  function isStaticHosting() {
    var h = String(location.hostname || '').toLowerCase();
    return h === 'bharatbazaro.com' || h === 'www.bharatbazaro.com' || h.endsWith('.github.io');
  }

  function loadNetworkStatus(cb) {
    // On static GitHub Pages (bharatbazaro.com), activate Cuelinks directly via linksredirect.com
    // ONLY once CUELINKS_CHANNEL_APPROVED is true (prevents broken-links redirects while Pending).
    if (isStaticHosting()) {
      if (CUELINKS_CID && CUELINKS_CHANNEL_APPROVED) {
        activeNetworkState.anyMultiStore = true;
      }
      activeNetworkState.loaded = true;
      cb();
      return;
    }

    try {
      var raw = sessionStorage.getItem(NET_CACHE_KEY);
      if (raw) {
        var cached = JSON.parse(raw);
        if (cached && cached.ts && Date.now() - cached.ts < NET_CACHE_TTL_MS && cached.networks) {
          applyNetworkPayload(cached.networks);
          cb();
          return;
        }
      }
    } catch (_) {}

    if (typeof fetch !== 'function') {
      cb();
      return;
    }

    fetch('/api/link-kit', { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (data) {
        if (data && data.networks) {
          applyNetworkPayload(data.networks);
          try {
            sessionStorage.setItem(NET_CACHE_KEY, JSON.stringify({ ts: Date.now(), networks: data.networks }));
          } catch (_) {}
        }
      })
      .catch(function () {})
      .finally(function () {
        activeNetworkState.loaded = true;
        cb();
      });
  }

  function getPageSlug() {
    var p = (location.pathname || '/').replace(/^\/+|\/+$/g, '').replace(/\.html$/i, '');
    return (p || 'home').replace(/[^a-zA-Z0-9_\-]/g, '-').slice(0, 32);
  }

  function matchHost(host, domain) {
    var h = String(host || '').toLowerCase().replace(/^www\./, '');
    var d = String(domain || '').toLowerCase().replace(/^www\./, '');
    return h === d || h.endsWith('.' + d);
  }

  function detectPartner(href) {
    try {
      var u = new URL(href, location.origin);
      if (u.protocol !== 'http:' && u.protocol !== 'https:') return null;
      if (u.origin === location.origin) return null;
      var h = u.hostname.toLowerCase();
      for (var i = 0; i < PARTNER_DOMAINS.length; i++) {
        var m = PARTNER_DOMAINS[i];
        for (var j = 0; j < m.domains.length; j++) {
          if (matchHost(h, m.domains[j])) return m;
        }
      }
    } catch (_) {}
    return null;
  }

  function buildOutUrl(targetUrl, channel, subid) {
    var safeSub = String(subid || ('bb-' + getPageSlug())).replace(/[^a-zA-Z0-9_\-]/g, '-').slice(0, 48);
    var safeCh = String(channel || 'autopilot').replace(/[^a-zA-Z0-9_\-]/g, '-').slice(0, 32);

    // On static GitHub Pages, route non-Amazon partner links directly through Cuelinks LinkKit once approved
    if (isStaticHosting() && CUELINKS_CID && CUELINKS_CHANNEL_APPROVED && !isAmazonHost(String(targetUrl || ''))) {
      return (
        'https://linksredirect.com/?cid=' +
        encodeURIComponent(CUELINKS_CID) +
        '&source=linkkit' +
        '&subid=' +
        encodeURIComponent(safeSub) +
        '&subid2=' +
        encodeURIComponent(safeCh) +
        '&url=' +
        encodeURIComponent(targetUrl)
      );
    }

    return (
      '/out?u=' +
      encodeURIComponent(targetUrl) +
      '&ch=' +
      encodeURIComponent(safeCh) +
      '&subid=' +
      encodeURIComponent(safeSub)
    );
  }

  function buildSearchTarget(storeId, query) {
    var q = encodeURIComponent(query);
    if (storeId === 'tatacliq') return 'https://www.tatacliq.com/search/?searchCategory=all&text=' + q;
    if (storeId === 'plumgoodness') return 'https://plumgoodness.com/search?q=' + q;
    if (storeId === 'oppo') return 'https://www.oppo.com/in/smartphones/';
    if (storeId === 'realme') return 'https://www.realme.com/in/realme-phones';
    // Ajio Gram has Deeplink: No on Cuelinks — homepage only for valid tracking.
    if (storeId === 'ajiogram') return 'https://ajiogram.ajio.com/';
    return 'https://www.tatacliq.com/search/?searchCategory=all&text=' + q;
  }

  function extractShortQuery(title) {
    return String(title || '')
      .replace(/LOOT ALERT:|PRICE DROP:|DEAL:|@ Amazon|Rs\.?\s*\d+/gi, ' ')
      .replace(/[|•\[\](),:+/]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
      .split(' ')
      .filter(function (w) { return w.length > 1; })
      .slice(0, 5)
      .join(' ');
  }

  function pickCompareStores(title) {
    var t = (String(title || '') + ' ' + location.pathname).toLowerCase();
    var candidates;
    if (/shoe|sneaker|shirt|jeans|kurta|dress|watch|bag|sling|fashion|puma|nike|adidas|caprese/.test(t)) {
      candidates = [
        { id: 'tatacliq', label: 'Tata CLiQ' },
        { id: 'ajiogram', label: 'Ajio Gram' },
      ];
    } else if (/serum|cream|shampoo|perfume|beauty|skin|hair|face|groom|makeup|lotion|soap/.test(t)) {
      candidates = [
        { id: 'plumgoodness', label: 'Plum Goodness' },
        { id: 'tatacliq', label: 'Tata CLiQ' },
      ];
    } else if (/phone|smartphone|mobile|earbud|headphone|tablet|smartwatch|oppo|realme/.test(t)) {
      candidates = [
        { id: 'oppo', label: 'Oppo' },
        { id: 'realme', label: 'RealMe' },
        { id: 'tatacliq', label: 'Tata CLiQ' },
      ];
    } else {
      candidates = [
        { id: 'tatacliq', label: 'Tata CLiQ' },
      ];
    }
    return candidates.filter(function (st) {
      return isStoreMonetized(st.id);
    });
  }

  // 1. Auto-Affiliation Scanner (ensures Amazon links have tag + linkCode=ll1; rewrites partner links to /out)
  function scanOutboundLinks(root) {
    var scope = root && root.querySelectorAll ? root : document;
    var anchors = scope.querySelectorAll('a[href]');
    var pageSlug = getPageSlug();

    for (var i = 0; i < anchors.length; i++) {
      var a = anchors[i];
      if (a.dataset.bbMonetized === '1' || a.getAttribute('data-bb-cuelinks') === '1') continue;
      var href = a.getAttribute('href') || '';
      // Already a Cuelinks wrapper (cuelinks_loader.js or server): never wrap twice.
      if (isCuelinksHost(href)) {
        a.dataset.bbMonetized = '1';
        continue;
      }
      if (!href || href.startsWith('#') || href.startsWith('/') || href.startsWith('mailto:') || href.startsWith('javascript:')) {
        continue;
      }

      // Ensure every direct Amazon URL (never shortlinks like amzn.to/amzn.in) carries tag + linkCode + ascsubtag
      if (isAmazonHost(href)) {
        if (isAmazonShortlinkHost(href)) {
          // Do not blindly append ?tag= to shortlinks (does not override embedded tag)
          a.setAttribute('rel', 'sponsored nofollow noopener');
          a.dataset.bbMonetized = 'shortlink';
          continue;
        }
        try {
          var amzU = new URL(href);
          amzU.searchParams.set('tag', AMAZON_TAG);
          if (!amzU.searchParams.get('linkCode')) {
            amzU.searchParams.set('linkCode', 'll1');
          }
          if (!amzU.searchParams.get('ascsubtag')) {
            amzU.searchParams.set('ascsubtag', 'bb-auto-' + pageSlug);
          }
          a.setAttribute('href', amzU.toString());
          a.setAttribute('rel', 'sponsored nofollow noopener');
          a.dataset.bbMonetized = '1';
        } catch (_) {}
        continue;
      }

      if (activeNetworkState.anyMultiStore || activeNetworkState.flipkartDirect) {
        var partner = detectPartner(href);
        if (partner && isStoreMonetized(partner.id)) {
          a.dataset.bbOriginalHref = href;
          a.setAttribute('href', buildOutUrl(href, 'autopilot', 'auto-' + pageSlug + '-' + partner.id));
          a.setAttribute('rel', 'sponsored nofollow noopener');
          a.setAttribute('target', '_blank');
          a.dataset.bbMonetized = '1';
        }
      }
    }
  }

  // 2. Multi-Store Partner Bar (ONLY rendered for stores with an active monetized network ID)
  function injectPartnerStoreBar() {
    if (document.getElementById('bbPartnerStoresStrip')) return;
    if (/^\/(promote|admin|db-explorer|db|privacy|terms)/i.test(location.pathname)) return;

    var monetizedStores = PARTNER_STORES_BAR.filter(function (s) {
      return isStoreMonetized(s.id);
    });
    if (!monetizedStores.length) return;

    var anchorEl = document.querySelector('.bb-brand-loot-section');
    if (!anchorEl || !anchorEl.parentNode) return;

    var sec = document.createElement('section');
    sec.id = 'bbPartnerStoresStrip';
    sec.className = 'bb-partner-strip-section';
    sec.setAttribute('aria-label', 'Compare & Shop Across Indian Partner Stores');

    var linksHtml = monetizedStores.map(function (s) {
      var outHref = buildOutUrl(s.url, 'partner_bar', 'store-' + s.id);
      return (
        '<a href="' + outHref + '" target="_blank" rel="sponsored nofollow noopener" class="bb-partner-chip" data-bb-monetized="1" title="Shop live offers on ' + s.label + '">' +
        '<span>' + s.icon + ' ' + s.label + '</span>' +
        '</a>'
      );
    }).join('');

    sec.innerHTML =
      '<div class="bb-partner-strip-card">' +
      '  <span class="bb-partner-strip-title">🌐 Multi-Store Deals:</span>' +
      '  <div class="bb-partner-strip-links">' + linksHtml + '</div>' +
      '</div>';

    anchorEl.parentNode.insertBefore(sec, anchorEl.nextSibling);
  }

  // 3. Cross-Store Compare Chips (ONLY rendered when at least one compare store is actively monetized)
  function injectCompareRows(root) {
    if (!activeNetworkState.anyMultiStore && !activeNetworkState.flipkartDirect) return;

    var scope = root && root.querySelectorAll ? root : document;
    var pageSlug = getPageSlug();

    // 3a. Storefront Deal Cards
    var cards = scope.querySelectorAll('.deal-card');
    for (var i = 0; i < cards.length; i++) {
      var card = cards[i];
      if (card.querySelector('.bb-compare-row')) continue;
      var footer = card.querySelector('.card-footer');
      var titleEl = card.querySelector('.card-title');
      if (!footer || !titleEl) continue;

      var query = extractShortQuery(titleEl.textContent || titleEl.getAttribute('title') || '');
      if (!query) continue;

      var stores = pickCompareStores(query);
      if (!stores.length) continue;

      var asin = card.getAttribute('data-asin') || 'deal';
      var row = document.createElement('div');
      row.className = 'bb-compare-row';
      row.setAttribute('aria-label', 'Compare prices on other Indian stores');

      var html = '<span class="bb-compare-label">Compare:</span>';
      for (var s = 0; s < stores.length; s++) {
        var st = stores[s];
        var target = buildSearchTarget(st.id, query);
        var href = buildOutUrl(target, 'compare_card', 'cmp-' + st.id + '-' + asin);
        html +=
          '<a href="' + href + '" target="_blank" rel="sponsored nofollow noopener" class="bb-compare-chip" data-bb-monetized="1" title="Check ' + st.label + ' price for ' + query.replace(/"/g, '') + '">' +
          st.label + ' ↗</a>';
      }
      row.innerHTML = html;
      footer.parentNode.insertBefore(row, footer.nextSibling);
    }

    // 3b. Dedicated /deal/*.html Product Detail Page
    if (/^\/deal\//i.test(location.pathname) && !document.getElementById('bbDetailCompareBox')) {
      var infoCol = document.querySelector('.product-info-col');
      var h1 = infoCol ? infoCol.querySelector('h1') : null;
      if (infoCol && h1) {
        var detailQuery = extractShortQuery(h1.textContent || '');
        if (detailQuery) {
          var detailStores = pickCompareStores(detailQuery);
          if (detailStores.length) {
            var box = document.createElement('div');
            box.id = 'bbDetailCompareBox';
            box.className = 'bb-detail-compare-box';
            var chips = detailStores.map(function (st) {
              var target = buildSearchTarget(st.id, detailQuery);
              var href = buildOutUrl(target, 'compare_detail', 'cmp-' + st.id + '-' + pageSlug);
              return '<a href="' + href + '" target="_blank" rel="sponsored nofollow noopener" class="bb-compare-chip" data-bb-monetized="1">Check on ' + st.label + ' ↗</a>';
            }).join('');
            box.innerHTML =
              '<span class="bb-compare-label">Compare Price Across Stores:</span>' +
              '<div class="bb-detail-compare-links">' + chips + '</div>';
            infoCol.appendChild(box);
          }
        }
      }
    }
  }

  // 4. CueWords Contextual Auto-Linker (editorial paragraphs only, strictly monetized stores only)
  function applyCueWords() {
    if (/^\/(promote|admin|db-explorer|db)/i.test(location.pathname)) return;
    if (document.body.dataset.bbCuewordsApplied === '1') return;
    document.body.dataset.bbCuewordsApplied = '1';

    var activeCuewords = CUEWORDS.filter(function (cw) {
      return isStoreMonetized(cw.store);
    });
    if (!activeCuewords.length) return;

    var containers = document.querySelectorAll('.seo-content p, article.guide-content p, .guide-article p, .seo-text-block p');
    if (!containers.length) return;

    var usedTerms = {};
    var linksInserted = 0;
    var MAX_LINKS = 5;
    var pageSlug = getPageSlug();

    for (var i = 0; i < containers.length && linksInserted < MAX_LINKS; i++) {
      var p = containers[i];
      if (p.closest('a, button, header, nav, footer, .deal-card')) continue;

      var walker = document.createTreeWalker(p, NodeFilter.SHOW_TEXT, null);
      var textNodes = [];
      var node;
      while ((node = walker.nextNode())) {
        if (node.parentNode && !node.parentNode.closest('a, script, style, code')) {
          textNodes.push(node);
        }
      }

      for (var t = 0; t < textNodes.length && linksInserted < MAX_LINKS; t++) {
        var tn = textNodes[t];
        var val = tn.nodeValue;
        if (!val || val.trim().length < 4) continue;

        for (var c = 0; c < activeCuewords.length && linksInserted < MAX_LINKS; c++) {
          var cw = activeCuewords[c];
          if (usedTerms[cw.term]) continue;
          var rx = new RegExp('\\b(' + cw.term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')\\b', 'i');
          var m = val.match(rx);
          if (!m) continue;

          var idx = m.index;
          var matchedText = m[1];
          var before = document.createTextNode(val.slice(0, idx));
          var after = document.createTextNode(val.slice(idx + matchedText.length));
          var link = document.createElement('a');
          link.className = 'bb-cueword-link';
          link.textContent = matchedText;
          link.target = '_blank';
          link.rel = 'sponsored nofollow noopener';
          link.dataset.bbMonetized = '1';
          link.title = 'Shop verified ' + cw.term + ' deals';
          link.href =
            cw.store === 'amazon'
              ? cw.url
              : buildOutUrl(cw.url, 'cuewords', 'cw-' + pageSlug + '-' + cw.store);

          var frag = document.createDocumentFragment();
          frag.appendChild(before);
          frag.appendChild(link);
          frag.appendChild(after);
          tn.parentNode.replaceChild(frag, tn);

          usedTerms[cw.term] = true;
          linksInserted++;
          break;
        }
      }
    }
  }

  function bindUniversalAffiliateTracking() {
    if (window.__bbUniversalClickBound) return;
    window.__bbUniversalClickBound = true;
    document.addEventListener('click', function (ev) {
      var anchor = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
      if (!anchor) return;
      var href = anchor.getAttribute('href') || '';
      if (!/amazon\.in/i.test(href)) return;
      try {
        var u = new URL(href, location.origin);
        var asinMatch = u.pathname.match(/\/dp\/([A-Z0-9]{10})/i);
        var asin = asinMatch ? asinMatch[1].toUpperCase() : '';
        var subtag = u.searchParams.get('ascsubtag') || 'bb-web';
        if (typeof window.gtag === 'function') {
          window.gtag('event', 'amazon_outbound_click', {
            event_category: 'affiliate',
            event_label: asin || u.pathname,
            asin: asin,
            subtag: subtag,
            page_path: location.pathname || '/',
            transport_type: 'beacon',
          });
        }
      } catch (_) {}
    }, { passive: true });
  }

  function injectInAppEscapeBanner() {
    if (document.getElementById('bbUniversalWebViewBar')) return;
    var existing = document.getElementById('inAppBrowserBanner');
    if (existing && !existing.classList.contains('hidden')) return;

    var ua = navigator.userAgent || '';
    var isInApp = /Instagram|FBAN|FBAV|FB_IAB|Snapchat|Line\//i.test(ua);
    if (!isInApp) return;

    var isAndroid = /Android/i.test(ua);
    var cleanUrl = location.href.replace(/^https?:\/\//i, '');
    var chromeIntent = 'intent://' + cleanUrl + '#Intent;scheme=https;package=com.android.chrome;end';

    var bar = document.createElement('div');
    bar.id = 'bbUniversalWebViewBar';
    bar.setAttribute('data-nosnippet', '');
    bar.style.cssText = 'position:sticky;top:0;z-index:9999;background:#0f172a;border-bottom:2px solid #f59e0b;color:#f8fafc;padding:9px 12px;display:flex;align-items:center;justify-content:space-between;gap:10px;font-family:system-ui,-apple-system,sans-serif;font-size:12.5px;line-height:1.35;';

    var msg = isAndroid
      ? '<span>⚡ <strong>Open in Chrome</strong> so deals launch logged-in inside the Amazon App.</span>'
      : '<span>⚡ Tap <strong>⋯ (top right) → Open in Safari</strong> so deals open inside your Amazon App.</span>';

    var action = isAndroid
      ? '<a href="' + chromeIntent + '" style="background:#16a34a;color:#fff;padding:6px 11px;border-radius:7px;font-weight:700;text-decoration:none;white-space:nowrap;flex-shrink:0;">Open Chrome ↗</a>'
      : '';

    bar.innerHTML =
      msg +
      '<div style="display:flex;align-items:center;gap:6px;flex-shrink:0;">' +
      action +
      '<button type="button" aria-label="Dismiss" style="background:transparent;border:none;color:#94a3b8;font-size:16px;padding:2px 6px;cursor:pointer;">✕</button>' +
      '</div>';

    var closeBtn = bar.querySelector('button');
    if (closeBtn) {
      closeBtn.addEventListener('click', function () {
        bar.remove();
      });
    }
    document.body.insertBefore(bar, document.body.firstChild);
  }

  function bindCreditCardsDrawer() {
    var btn = document.getElementById('btnToggleCreditCards');
    var panel = document.getElementById('bbCreditCardsPanel');
    if (btn && panel && !btn.dataset.bbCcBound) {
      btn.dataset.bbCcBound = '1';
      btn.addEventListener('click', function () {
        var expanded = btn.getAttribute('aria-expanded') === 'true';
        btn.setAttribute('aria-expanded', expanded ? 'false' : 'true');
        btn.classList.toggle('active', !expanded);
        panel.hidden = expanded;
      });
    }
    var iciciBtns = document.querySelectorAll('.bb-cc-toggle-icici');
    for (var i = 0; i < iciciBtns.length; i++) {
      (function (b) {
        if (b.dataset.bbCcBound) return;
        b.dataset.bbCcBound = '1';
        b.addEventListener('click', function () {
          var modeBtn = document.getElementById('btnPriceModeCard');
          if (modeBtn) {
            modeBtn.click();
            modeBtn.scrollIntoView({ behavior: 'smooth', block: 'center' });
          }
        });
      })(iciciBtns[i]);
    }
  }

  function runAll() {
    if (!document.body) return;
    bindCreditCardsDrawer();
    injectInAppEscapeBanner();
    bindUniversalAffiliateTracking();
    // Immediately ensure Amazon direct links carry tag + linkCode=ll1
    scanOutboundLinks(document);

    // Check which multi-store affiliate networks are genuinely configured before injecting partner UI
    loadNetworkStatus(function () {
      injectPartnerStoreBar();
      scanOutboundLinks(document);
      injectCompareRows(document);
      applyCueWords();

      // Watch dynamic deal re-renders (#dealsGrid, #instantSearchPanel, #bazaroAiMessages)
      var watchIds = ['dealsGrid', 'olderDealsGrid', 'instantSearchPanel', 'bazaroAiMessages'];
      var observer = new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
          var target = mutations[i].target;
          if (target && target.nodeType === 1) {
            scanOutboundLinks(target);
            injectCompareRows(target);
          }
        }
      });
      for (var j = 0; j < watchIds.length; j++) {
        var el = document.getElementById(watchIds[j]);
        if (el) observer.observe(el, { childList: true, subtree: true });
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', runAll);
  } else {
    runAll();
  }
})();
