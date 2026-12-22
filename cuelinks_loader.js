/**
 * BharatBazaro Global Cuelinks Auto-Converter (Option A — Site-Wide)
 *
 * Runs across ALL pages (index.html, home.html, deals.html, electronics.html,
 * fashion.html, beauty.html, grocery.html, coupons.html, /deal/*, /brand/*, /collections/*).
 *
 * Hybrid Commission Protection:
 * - Amazon India (`amazon.in`, `amzn.to`, `amzn.in`, `tag=dammaiprasad-21`) stays DIRECT so
 *   BharatBazaro keeps 100% Amazon Associates commission.
 * - ALL other Indian merchants (Flipkart, Myntra, Ajio, Croma, Nykaa, TataCliq,
 *   Reliance Digital, Vijay Sales, Meesho, Snapdeal, Shopsy, FirstCry, Pepperfry,
 *   Lenskart, JioMart, BigBasket, Mamaearth, boAt, Puma, Nike, Adidas, Decathlon, etc.)
 *   are auto-converted to Cuelinks affiliate links (`linksredirect.com/?cid=...&subid=...&url=...`)
 *   and also hooked into Cuelinks official `cuelinksv2.js` when `window.BB_CUELINKS_CID` is set.
 * - Automatically attaches Google Ads / UTM attribution into `subid` (e.g. `bb_gads_home`).
 */
(function () {
  'use strict';

  var DEFAULT_CID = '343988'; // Official Cuelinks cId / Channel ID for BharatBazaro
  var DEFAULT_CHANNEL_ID = '343988'; // Verified BharatBazaro channel on cuelinks.com

  var AMAZON_HOST_RE = /(^|\.)(amazon\.(in|com|co\.uk|ae)|amzn\.(to|in|eu)|a\.co)$/i;
  var CUELINKS_HOST_RE = /(^|\.)(linksredirect\.com|clnk\.in)$/i;
  // Verified live-tracking Cuelinks merchants on cid=343988 (aligned with affiliate_autopilot.js & data/cuelinks_health.json).
  // Do NOT wrap unapproved Rs.0 stores (Flipkart, Myntra, Ajio main, Croma, Nykaa, Reliance Digital, Meesho) until approved.
  var VERIFIED_CUELINKS_DOMAINS = [
    'tatacliq.com',
    'plumgoodness.com',
    'oppo.com',
    'realme.com',
    'ajiogram.ajio.com',
    'bigrock.in',
    'boat-lifestyle.com',
    'pepperfry.com',
    'firstcry.com',
    'mycard.bobcard.tech',
    'web.axis.bank.in',
    'applyonline.hdfc.bank.in',
    'sbicard.com',
    'apply.scapia.cards',
    'promo.worldofwarships.asia',
  ];
  // Campaigns with deeplink_allowed: false on Cuelinks — only monetize homepage URLs, never deep product paths.
  var NO_DEEPLINK_DOMAINS = ['ajiogram.ajio.com'];
  var TRACKING_PARAMS_TO_STRIP = ['affid', 'affextparam1', 'affextparam2', 'cid', 'subid', 'subid2', 'subid3', 'subid4', 'subid5', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'fbclid', 'gclid', 'igshid'];

  function getApprovedDomains() {
    var list = VERIFIED_CUELINKS_DOMAINS.slice();
    if (Array.isArray(window.BB_CUELINKS_EXTRA_DOMAINS)) {
      for (var i = 0; i < window.BB_CUELINKS_EXTRA_DOMAINS.length; i++) {
        var d = String(window.BB_CUELINKS_EXTRA_DOMAINS[i] || '').trim().toLowerCase().replace(/^www\./, '');
        if (d && list.indexOf(d) === -1) list.push(d);
      }
    }
    return list;
  }

  function hostMatchesList(hostname, list) {
    var h = String(hostname || '').toLowerCase().replace(/^www\./, '');
    for (var i = 0; i < list.length; i++) {
      var d = list[i];
      if (h === d || h.endsWith('.' + d)) return true;
    }
    return false;
  }

  function stripTrackingParams(urlObj) {
    var toDel = [];
    urlObj.searchParams.forEach(function (_v, k) {
      if (TRACKING_PARAMS_TO_STRIP.indexOf(k.toLowerCase()) !== -1) toDel.push(k);
    });
    for (var i = 0; i < toDel.length; i++) urlObj.searchParams.delete(toDel[i]);
    return urlObj;
  }

  // 343988 is the only approved channel; foreign window.cId / BB_CUELINKS_CID values are ignored.
  function getCid() {
    return DEFAULT_CID;
  }

  // Rewrite a foreign cid= on an existing Cuelinks wrapper to ours (idempotent; keeps subid/url).
  function enforceCid(rawUrl) {
    var u = safeParseUrl(rawUrl);
    if (!u || !/(^|\.)linksredirect\.com$/i.test(u.hostname)) return rawUrl;
    if (u.searchParams.getAll('cid').join(',') === DEFAULT_CID) return rawUrl;
    var keys = [];
    u.searchParams.forEach(function (_v, k) { if (k.toLowerCase() === 'cid') keys.push(k); });
    keys.forEach(function (k) { u.searchParams.delete(k); });
    u.searchParams.set('cid', DEFAULT_CID);
    return u.toString();
  }

  function getChannelId() {
    return String(window.BB_CUELINKS_CHANNEL_ID || DEFAULT_CHANNEL_ID).trim();
  }

  function safeParseUrl(raw) {
    if (!raw) return null;
    try {
      return new URL(String(raw).trim(), window.location.href);
    } catch (_) {
      return null;
    }
  }

  function isAmazonUrl(raw) {
    var u = safeParseUrl(raw);
    return Boolean(u && AMAZON_HOST_RE.test(u.hostname));
  }

  function isCuelinksUrl(raw) {
    var u = safeParseUrl(raw);
    return Boolean(u && CUELINKS_HOST_RE.test(u.hostname));
  }

  function isCuelinksDomain(raw) {
    var u = safeParseUrl(raw);
    if (!u || (u.protocol !== 'https:' && u.protocol !== 'http:')) return false;
    if (AMAZON_HOST_RE.test(u.hostname) || CUELINKS_HOST_RE.test(u.hostname)) return false;
    if (!hostMatchesList(u.hostname, getApprovedDomains())) return false;
    if (hostMatchesList(u.hostname, NO_DEEPLINK_DOMAINS) && u.pathname && u.pathname !== '/') {
      return false;
    }
    return true;
  }

  function buildSubId(overrideSubId) {
    if (overrideSubId) {
      return String(overrideSubId).replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 40) || 'bb_web';
    }
    var params = new URLSearchParams(window.location.search || '');
    var hasGclid = Boolean(params.get('gclid'));
    var utmSource = (params.get('utm_source') || '').toLowerCase();
    var utmCampaign = (params.get('utm_campaign') || '').replace(/[^a-zA-Z0-9_]/g, '').slice(0, 14);
    var pageSlug = (window.location.pathname || 'home')
      .replace(/^\//, '')
      .replace(/\.html$/i, '')
      .replace(/[^a-zA-Z0-9]/g, '_')
      .replace(/_+/g, '_')
      .slice(0, 12) || 'home';

    var prefix = (hasGclid || utmSource === 'google' || utmSource === 'gads') ? 'bb_gads_' : 'bb_web_';
    var combined = utmCampaign ? (prefix + utmCampaign) : (prefix + pageSlug);
    return combined.replace(/[^a-zA-Z0-9_\-]/g, '').slice(0, 40) || 'bb_web';
  }

  function monetizeNonAmazonUrl(rawUrl, overrideSubId) {
    var u = safeParseUrl(rawUrl);
    if (!u || (u.protocol !== 'https:' && u.protocol !== 'http:')) return rawUrl;
    if (AMAZON_HOST_RE.test(u.hostname) || CUELINKS_HOST_RE.test(u.hostname)) {
      return u.toString();
    }
    var cid = getCid();
    if (!cid || !hostMatchesList(u.hostname, getApprovedDomains())) {
      return u.toString();
    }
    if (hostMatchesList(u.hostname, NO_DEEPLINK_DOMAINS) && u.pathname && u.pathname !== '/') {
      return u.toString();
    }
    stripTrackingParams(u);
    var subid = buildSubId(overrideSubId);
    return 'https://linksredirect.com/?cid=' + encodeURIComponent(cid) +
      '&subid=' + encodeURIComponent(subid) +
      '&url=' + encodeURIComponent(u.toString());
  }

  // Expose helpers for app.js & conversion_engine.js
  window.BB_CUELINKS_CHANNEL_ID = getChannelId();
  window.bbIsAmazonUrl = isAmazonUrl;
  window.bbIsCuelinksDomain = isCuelinksDomain;
  window.bbMonetizeNonAmazonUrl = monetizeNonAmazonUrl;

  function convertAnchor(anchor) {
    if (!anchor || !anchor.getAttribute) return;
    if (anchor.getAttribute('data-bb-cuelinks') === '1' || anchor.getAttribute('data-cuelinks') === 'skip') {
      return;
    }
    var href = anchor.getAttribute('href') || '';
    if (!href || href.startsWith('#') || href.startsWith('/') || href.startsWith('javascript:')) {
      return;
    }
    // Keep direct Amazon Associates links untouched (100% commission)
    if (isAmazonUrl(href)) {
      return;
    }
    // Already wrapped: never wrap again, only fix a foreign cid.
    if (isCuelinksUrl(href)) {
      var fixed = enforceCid(href);
      if (fixed !== href) anchor.setAttribute('href', fixed);
      anchor.setAttribute('data-bb-cuelinks', '1');
      return;
    }
    if (!isCuelinksDomain(href)) return;

    var subid = buildSubId();
    var converted = monetizeNonAmazonUrl(href, subid);
    if (converted && converted !== href) {
      anchor.setAttribute('href', converted);
      anchor.setAttribute('data-bb-cuelinks', '1');
      anchor.setAttribute('data-cue', subid);
      anchor.setAttribute('rel', 'sponsored nofollow noopener');
      if (!anchor.getAttribute('target')) {
        anchor.setAttribute('target', '_blank');
      }
    }
  }

  function scanLinks(root) {
    if (!getCid()) return;
    var scope = root && root.querySelectorAll ? root : document;
    var anchors = scope.querySelectorAll('a[href]');
    for (var i = 0; i < anchors.length; i++) {
      convertAnchor(anchors[i]);
    }
  }

  function loadOfficialCuelinksScript(cid) {
    if (window.__bbCuelinksScriptLoaded || !cid) return;
    window.__bbCuelinksScriptLoaded = true;
    window.cId = cid;
    if (!window.subID) {
      window.subID = buildSubId();
    }
    var s = document.createElement('script');
    s.type = 'text/javascript';
    s.async = true;
    s.src = (document.location.protocol === 'http:' ? 'http://cdn0.cuelinks.com/js/' : 'https://cdn0.cuelinks.com/js/') + 'cuelinksv2.js';
    (document.body || document.head || document.documentElement).appendChild(s);
  }

  function init() {
    var cid = getCid();
    if (!cid) return;

    // 1. Convert all existing non-Amazon merchant links immediately
    scanLinks(document);

    // 2. Watch for dynamically rendered deal cards from app.js / BazarAI
    if (typeof MutationObserver === 'function' && document.body) {
      var obs = new MutationObserver(function (mutations) {
        for (var i = 0; i < mutations.length; i++) {
          var added = mutations[i].addedNodes;
          for (var j = 0; j < added.length; j++) {
            var node = added[j];
            if (node.nodeType !== 1) continue;
            if (node.tagName === 'A') {
              convertAnchor(node);
            } else if (node.querySelectorAll) {
              scanLinks(node);
            }
          }
        }
      });
      obs.observe(document.body, { childList: true, subtree: true });
    }

    // 3. Keep window.cId & window.subID set cleanly without auto-loading cuelinksv2.js.
    //    Official cuelinksv2.js ignores Amazon exclusions and rewrites initial-DOM Amazon
    //    links through linksredirect.com on mousedown/click. Enable explicitly only when
    //    window.BB_ENABLE_CUELINKS_V2 === true.
    window.cId = cid;
    window.subID = buildSubId();
    if (window.BB_ENABLE_CUELINKS_V2 === true) {
      loadOfficialCuelinksScript(cid);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
