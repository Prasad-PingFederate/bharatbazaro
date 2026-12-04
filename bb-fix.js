/* BB-THEME-AND-NAV-HELPER (Theme-Aware Night Owl + Daylight) */
(function () {
  if (window.__bbThemeHelperLoaded) return;
  window.__bbThemeHelperLoaded = true;

  // 1. Apply saved theme immediately in <head> before paint to prevent theme flash
  var savedTheme = 'dark';
  try {
    var stored = localStorage.getItem('bb_theme');
    if (stored === 'light' || stored === 'dark') {
      savedTheme = stored;
    }
  } catch (_) {}

  document.documentElement.setAttribute('data-theme', savedTheme);
  document.documentElement.style.colorScheme = savedTheme;

  var metaTheme = document.querySelector('meta[name="theme-color"]');
  if (metaTheme) {
    metaTheme.setAttribute('content', savedTheme === 'light' ? '#f8fafc' : '#0b1120');
  }

  // 2. Inject theme-aware CSS for the affiliate disclosure strip & subpage quick nav bar
  var st = document.createElement('style');
  st.id = 'bb-helper-styles';
  st.textContent = [
    '#bb-disc {',
    '  width: 100%;',
    '  text-align: center;',
    '  padding: 6px 14px;',
    '  font-size: 12px;',
    '  font-weight: 500;',
    '  line-height: 1.4;',
    '  font-family: var(--font-sans, system-ui, -apple-system, sans-serif);',
    '  background: #0b1120;',
    '  border-bottom: 1px solid rgba(148, 163, 184, 0.16);',
    '  color: #94a3b8;',
    '}',
    '[data-theme="light"] #bb-disc {',
    '  background: #f8fafc;',
    '  border-bottom: 1px solid #e2e8f0;',
    '  color: #475569;',
    '}',
    '#bb-bar {',
    '  display: flex;',
    '  align-items: center;',
    '  flex-wrap: wrap;',
    '  gap: 8px;',
    '  padding: 8px 20px;',
    '  position: sticky;',
    '  top: 0;',
    '  z-index: 9999;',
    '  background: rgba(17, 24, 39, 0.94);',
    '  backdrop-filter: blur(12px);',
    '  border-bottom: 1px solid rgba(148, 163, 184, 0.18);',
    '}',
    '#bb-bar a {',
    '  padding: 6px 13px;',
    '  border-radius: 999px;',
    '  font-weight: 600;',
    '  font-size: 13px;',
    '  text-decoration: none;',
    '  border: 1px solid rgba(148, 163, 184, 0.24);',
    '  background: #151f32;',
    '  color: #f1f5f9;',
    '  transition: border-color 150ms ease, background-color 150ms ease;',
    '}',
    '#bb-bar a:hover {',
    '  border-color: #34d399;',
    '  background: #1b2840;',
    '}',
    '#bb-bar a.bb-p {',
    '  background: #059669;',
    '  color: #ffffff;',
    '  border-color: #10b981;',
    '}',
    '#bb-bar a.bb-p:hover {',
    '  background: #047857;',
    '}',
    '[data-theme="light"] #bb-bar {',
    '  background: rgba(255, 255, 255, 0.95);',
    '  border-bottom: 1px solid #e2e8f0;',
    '}',
    '[data-theme="light"] #bb-bar a {',
    '  border-color: #cbd5e1;',
    '  background: #f8fafc;',
    '  color: #0f172a;',
    '}',
    '[data-theme="light"] #bb-bar a:hover {',
    '  background: #e2e8f0;',
    '  border-color: #94a3b8;',
    '}',
    '[data-theme="light"] #bb-bar a.bb-p {',
    '  background: #059669;',
    '  color: #ffffff;',
    '  border-color: #059669;',
    '}'
  ].join('\n');
  (document.head || document.documentElement).appendChild(st);

  function ensureHelperChrome() {
    if (!document.body) return;

    // Ensure Promote CTA exists in header/mobile nav on subpages
    if (!document.querySelector('a[href="/promote"]')) {
      var host = document.querySelector('.header-actions') || document.querySelector('.header-right');
      if (host) {
        var pa = document.createElement('a');
        pa.href = '/promote';
        pa.className = 'btn btn-promote';
        pa.title = 'Post a live deal';
        pa.innerHTML = '<span>Promote</span>';
        var tg = host.querySelector('a.btn-telegram');
        if (tg) host.insertBefore(pa, tg);
        else host.appendChild(pa);
      }
      var mob = document.getElementById('mobileBottomNav');
      if (mob) {
        var ml = document.createElement('a');
        ml.href = '/promote';
        ml.className = 'mobile-nav-btn';
        ml.innerHTML = '<span class="nav-icon">📣</span><span class="nav-label">Promote</span>';
        var mt = document.getElementById('mNavTelegram');
        if (mt) mob.insertBefore(ml, mt);
        else mob.appendChild(ml);
      }
    }

    // Subpage quick bar (only on non-home pages)
    var p = location.pathname || '';
    if (p !== '/' && !p.endsWith('/index.html') && !document.getElementById('bb-bar')) {
      var b = document.createElement('div');
      b.id = 'bb-bar';
      b.innerHTML =
        '<a href="javascript:history.back()" class="bb-p">&#8592; Back</a>' +
        '<a href="/index.html">&#127968; Home</a>' +
        '<a href="/promote" class="bb-p">Promote</a>' +
        '<a href="/beauty.html">&#10024; Beauty Deals</a>' +
        '<a href="/fashion.html">&#8986; Fashion &amp; Watches</a>' +
        '<a href="/home.html">&#127969; Home &amp; Kitchen</a>';
      document.body.prepend(b);
    }

    // Affiliate disclosure strip at the very top
    if (!document.getElementById('bb-disc')) {
      var dc = document.createElement('div');
      dc.id = 'bb-disc';
      dc.textContent =
        'Disclosure: As an Amazon Associate and multi-store affiliate partner, BharatBazaro may earn a commission from qualifying purchases at no extra cost to you.';
      document.body.prepend(dc);
    }

    // Load Multi-Affiliate Autopilot (Auto-Affiliation + Partner Store Strip + Cross-Store Compare + CueWords)
    if (!window.__bbAffiliateAutopilotLoaded && !document.getElementById('bb-affiliate-autopilot-script')) {
      var ap = document.createElement('script');
      ap.id = 'bb-affiliate-autopilot-script';
      ap.src = '/affiliate_autopilot.js';
      ap.defer = true;
      document.body.appendChild(ap);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', ensureHelperChrome);
  } else {
    ensureHelperChrome();
  }
})();