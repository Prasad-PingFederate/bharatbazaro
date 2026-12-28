"""End-to-end automated test suite for BharatBazaro's hybrid Amazon + Cuelinks integration.

Offline tests always run (fast, deterministic, zero live file mutation).
Live network tests run when RUN_LIVE_CUELINKS_TESTS=1 (enabled automatically in GitHub Actions daily workflow).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests

from dealbot.cuelinks_client import (
    CUELINKS_API_BASE,
    DEFAULT_CUELINKS_CHANNEL_ID,
    convert_url_via_api,
    map_cuelinks_offers_to_deals,
    sync_cuelinks_campaigns_file,
)
from dealbot.monetizer import monetize_url
from dealbot.ssg_engine import pre_render_all_pages

ROOT_DIR = Path(__file__).resolve().parent.parent
EXPECTED_CID = "343988"

EXPECTED_ROOT_HTML = (
    "404.html",
    "beauty.html",
    "coupons.html",
    "credit-cards.html",
    "deals.html",
    "electronics.html",
    "fashion.html",
    "grocery.html",
    "home.html",
    "index.html",
    "mobiles.html",
    "privacy-policy.html",
    "promote.html",
    "terms-of-service.html",
    "under-99.html",
    "under-299.html",
    "under-499.html",
    "under-999.html",
)

LIVE_REQUIRED_MERCHANTS = (
    ("Tata Cliq", "https://www.tatacliq.com/p-mp000000012345"),
    ("Plum Goodness", "https://plumgoodness.com/collections/serums"),
    ("Oppo India", "https://www.oppo.com/in/smartphones/"),
    ("RealMe", "https://www.realme.com/in/realme-phones"),
    ("Ajio Gram", "https://ajiogram.ajio.com/"),
)

NODE_AVAILABLE = shutil.which("node") is not None
RUN_LIVE = os.getenv("RUN_LIVE_CUELINKS_TESTS", "").strip().lower() in ("1", "true", "yes")


NON_ROOT_HTML_DIRS = ("deal", "brand", "collections", "deals", "guides")

TRACKING_MARKERS = (
    EXPECTED_CID.lower(),
    "cuelink",
    "subid",
    "sharedid",
    "utm_medium=cuelink",
    "ajio.business",
)


_META_REFRESH_RE = re.compile(
    r'<meta[^>]+http-equiv=["\']?refresh["\']?[^>]+content=["\']?\s*0\s*;\s*url=', re.IGNORECASE
)


def _is_redirect_only_page(html_txt: str) -> bool:
    """True for instant-redirect stubs (meta refresh 0s, no merchant links)."""
    if not _META_REFRESH_RE.search(html_txt):
        return False
    body = html_txt.split("<body", 1)[-1]
    outbound = re.findall(r'href=["\']https?://', body, re.IGNORECASE)
    return not outbound


def test_all_root_html_pages_include_cuelinks_loader_exactly_once():
    missing = []
    bad = []
    for name in EXPECTED_ROOT_HTML:
        page = ROOT_DIR / name
        if not page.exists():
            missing.append(name)
            continue
        html_txt = page.read_text(encoding="utf-8")
        if _is_redirect_only_page(html_txt):
            continue  # instant meta-refresh stub: no outbound links to monetize
        loader_count = html_txt.count("cuelinks_loader.js")
        has_cid = f'window.BB_CUELINKS_CID = "{EXPECTED_CID}"' in html_txt
        has_ch = f'window.BB_CUELINKS_CHANNEL_ID = "{EXPECTED_CID}"' in html_txt
        if loader_count != 1 or not has_cid or not has_ch:
            bad.append((name, loader_count, has_cid, has_ch))

    assert not missing, f"Missing expected HTML pages: {missing}"
    assert not bad, f"Invalid Cuelinks snippet on pages (name, count, has_cid, has_ch): {bad}"


def test_all_non_root_html_pages_include_cuelinks_loader_exactly_once():
    checked = 0
    bad = []
    for rel_dir in NON_ROOT_HTML_DIRS:
        dpath = ROOT_DIR / rel_dir
        if not dpath.exists():
            continue
        for page in sorted(dpath.glob("*.html")):
            checked += 1
            html_txt = page.read_text(encoding="utf-8", errors="replace")
            loader_count = html_txt.count("cuelinks_loader.js")
            has_cid = f'window.BB_CUELINKS_CID = "{EXPECTED_CID}"' in html_txt
            has_ch = f'window.BB_CUELINKS_CHANNEL_ID = "{EXPECTED_CID}"' in html_txt
            if loader_count != 1 or not has_cid or not has_ch:
                bad.append((f"{rel_dir}/{page.name}", loader_count, has_cid, has_ch))

    assert checked >= 344, f"Expected all non-root HTML pages to be scanned, got {checked}"
    assert not bad, f"Non-root HTML pages missing/bad Cuelinks snippet ({len(bad)}/{checked}): {bad[:15]}"


@pytest.mark.skipif(not NODE_AVAILABLE, reason="Node.js is not installed")
@pytest.mark.parametrize("script_name", ("cuelinks_loader.js", "conversion_engine.js", "app.js"))
def test_client_js_syntax_valid(script_name: str):
    res = subprocess.run(
        ["node", "--check", str(ROOT_DIR / script_name)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"Syntax error in {script_name}: {res.stderr}"


@pytest.mark.skipif(not NODE_AVAILABLE, reason="Node.js is not installed")
def test_browser_dom_simulation_cuelinks_and_coupon_engine():
    js_test = r"""
const fs = require('fs');
const vm = require('vm');
const assert = require('assert');

function makeAnchor(href, attrs = {}) {
  const m = new Map(Object.entries({ href, ...attrs }));
  return {
    tagName: 'A',
    nodeType: 1,
    getAttribute: (k) => (m.has(k) ? m.get(k) : null),
    setAttribute: (k, v) => m.set(k, String(v)),
    querySelectorAll: () => [],
  };
}

const anchors = [
  makeAnchor('https://www.amazon.in/dp/B0BS1QCFHX?tag=dammaiprasad-21&linkCode=ll1'),
  makeAnchor('https://www.tatacliq.com/p-mp000000012345'),
  makeAnchor('https://plumgoodness.com/collections/serums'),
  makeAnchor('https://www.oppo.com/in/smartphones/'),
  makeAnchor('https://www.realme.com/in/realme-phones'),
  makeAnchor('https://ajiogram.ajio.com/'),
  makeAnchor('https://www.flipkart.com/prestige-mixer/p/itm123'),
  makeAnchor('https://www.myntra.com/shoes/456'),
  makeAnchor('https://www.ajio.com/sneakers/789'),
  makeAnchor('https://www.croma.com/kettle/111'),
  makeAnchor('https://www.nykaa.com/serum/222'),
  makeAnchor('https://clnk.in/already-converted'),
  makeAnchor('https://www.flipkart.com/skipped', { 'data-cuelinks': 'skip' }),
];

const scripts = [];
const openedUrls = [];
const sandbox = {
  URL,
  URLSearchParams,
  console,
  setTimeout: (fn, ms) => { if (ms <= 200) fn(); return 0; },
  setInterval: () => 0,
  navigator: {},
  location: {
    href: 'https://bharatbazaro.com/home.html?gclid=TEST_GCLID&utm_source=google&utm_campaign=dec23_sale',
    protocol: 'https:',
    pathname: '/home.html',
    search: '?gclid=TEST_GCLID&utm_source=google&utm_campaign=dec23_sale',
  },
  open: (u) => openedUrls.push(u),
  document: {
    readyState: 'complete',
    location: { protocol: 'https:' },
    querySelectorAll: (sel) => (sel === 'a[href]' ? anchors : []),
    getElementById: () => null,
    createElement: (tag) => ({ tagName: tag.toUpperCase(), style: {}, innerHTML: '', appendChild() {}, remove() {} }),
    body: { appendChild: (el) => scripts.push(el) },
    head: { appendChild: (el) => scripts.push(el) },
    addEventListener: () => {},
  },
  MutationObserver: function () { this.observe = () => {}; },
};
sandbox.window = sandbox;

vm.runInNewContext(fs.readFileSync('cuelinks_loader.js', 'utf8'), sandbox, { filename: 'cuelinks_loader.js' });
vm.runInNewContext(fs.readFileSync('conversion_engine.js', 'utf8'), sandbox, { filename: 'conversion_engine.js' });

// Amazon direct link MUST stay untouched (no data-bb-cuelinks, no data-cue)
assert.strictEqual(
  anchors[0].getAttribute('href'),
  'https://www.amazon.in/dp/B0BS1QCFHX?tag=dammaiprasad-21&linkCode=ll1'
);
assert.strictEqual(anchors[0].getAttribute('data-bb-cuelinks'), null);
assert.strictEqual(anchors[0].getAttribute('data-cue'), null);

// Verified 5 active Cuelinks stores (anchors 1..5) auto-converted with cid=343988 + subid + sponsored rel
for (let i = 1; i <= 5; i++) {
  const h = anchors[i].getAttribute('href');
  assert.ok(
    h.startsWith('https://linksredirect.com/?cid=343988&subid=bb_gads_dec23_sale&url='),
    `Approved anchor ${i} failed: ${h}`
  );
  assert.strictEqual(anchors[i].getAttribute('rel'), 'sponsored nofollow noopener');
  assert.strictEqual(anchors[i].getAttribute('target'), '_blank');
  assert.strictEqual(anchors[i].getAttribute('data-cue'), 'bb_gads_dec23_sale');
}

// Unapproved Rs.0 stores (anchors 6..10: flipkart, myntra, ajio, croma, nykaa) MUST stay unwrapped
for (let i = 6; i <= 10; i++) {
  const h = anchors[i].getAttribute('href');
  assert.ok(
    !h.includes('linksredirect.com'),
    `Unapproved anchor ${i} was unexpectedly wrapped: ${h}`
  );
}

// clnk.in must not double-wrap; data-cuelinks="skip" must stay untouched
assert.strictEqual(anchors[11].getAttribute('href'), 'https://clnk.in/already-converted');
assert.strictEqual(anchors[12].getAttribute('href'), 'https://www.flipkart.com/skipped');

// cId=343988 and subID set cleanly; cuelinksv2.js NOT loaded by default (prevents Amazon hijack)
assert.strictEqual(sandbox.cId, '343988');
assert.strictEqual(sandbox.subID, 'bb_gads_dec23_sale');
assert.strictEqual(scripts.some((s) => s.src && s.src.includes('cdn0.cuelinks.com/js/cuelinksv2.js')), false);

// Optional opt-in: BB_ENABLE_CUELINKS_V2=true loads official cuelinksv2.js with cId and subID
const v2Scripts = [];
const v2Sandbox = {
  ...sandbox,
  BB_ENABLE_CUELINKS_V2: true,
  __bbCuelinksScriptLoaded: false,
  document: { ...sandbox.document, body: { appendChild: (el) => v2Scripts.push(el) }, head: { appendChild: (el) => v2Scripts.push(el) } },
};
v2Sandbox.window = v2Sandbox;
vm.runInNewContext(fs.readFileSync('cuelinks_loader.js', 'utf8'), v2Sandbox, { filename: 'cuelinks_loader.js' });
assert.strictEqual(v2Sandbox.cId, '343988');
assert.strictEqual(v2Sandbox.subID, 'bb_gads_dec23_sale');
assert.ok(v2Scripts.some((s) => s.src && s.src.includes('cdn0.cuelinks.com/js/cuelinksv2.js')));

// conversion_engine.js coupon copy preserves Cuelinks URL & Amazon direct URL
sandbox.copyCouponAndOpen('SAVE20', 'https://plumgoodness.com/collections/serums', '');
sandbox.copyCouponAndOpen('AMZ10', 'B0BS1QCFHX', 'B0BS1QCFHX');
assert.strictEqual(openedUrls.length, 2);
assert.ok(openedUrls[0].startsWith('https://linksredirect.com/?cid=343988&subid=bb-coupon&url='));
assert.strictEqual(openedUrls[1], 'https://www.amazon.in/dp/B0BS1QCFHX?tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-coupon');
"""
    res = subprocess.run(
        ["node", "-e", js_test],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"Browser DOM simulation failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}"


def test_full_python_pipeline_in_temp_sandbox(monkeypatch):
    monkeypatch.setenv("CUELINKS_PUB_ID", EXPECTED_CID)
    monkeypatch.setenv("CUELINKS_API_KEY", "test-key")
    monkeypatch.setenv("CUELINKS_CHANNEL_ID", DEFAULT_CUELINKS_CHANNEL_ID)
    monkeypatch.setenv("AMAZON_TAG", "dammaiprasad-21")
    monkeypatch.setattr("dealbot.ssg_engine.ping_indexnow", lambda *a, **kw: None, raising=False)

    mock_session = MagicMock()
    mock_get = MagicMock(status_code=200)
    mock_get.json.return_value = {
        "data": [
            {"id": 7771, "name": "Plum Goodness", "category": "beauty", "payout": "15.00% / Sale", "epc_7d": "5.20", "cookie_duration": "30 Days", "deeplink_allowed": True, "social_allowed": True, "validation_rate": 84.0, "tracking_url": "https://plumgoodness.com/"},
            {"id": 2589, "name": "Ajio Gram", "category": "fashion", "payout": "9.00% / Sale", "epc_7d": "2.40", "cookie_duration": "1 Day", "deeplink_allowed": False, "social_allowed": False, "validation_rate": 46.99, "tracking_url": "https://ajiogram.ajio.com/"},
            {"id": 4401, "name": "Tata Cliq", "category": "fashion", "payout": "4.50% / Sale", "epc_7d": "3.80", "cookie_duration": "7 Days", "deeplink_allowed": True, "social_allowed": True, "validation_rate": 78.5, "tracking_url": "https://www.tatacliq.com/"},
            {"id": 4402, "name": "Oppo India", "category": "electronics", "payout": "2.14% / Sale", "epc_7d": "2.95", "cookie_duration": "15 Days", "deeplink_allowed": True, "social_allowed": True, "validation_rate": 81.0, "tracking_url": "https://www.oppo.com/in/"},
            {"id": 4403, "name": "RealMe", "category": "electronics", "payout": "1.05% / Sale", "epc_7d": "2.10", "cookie_duration": "7 Days", "deeplink_allowed": True, "social_allowed": True, "validation_rate": 75.0, "tracking_url": "https://www.realme.com/in/"},
            {"id": 8881, "name": "Amazon India", "category": "deals", "payout": "3.17% / Sale", "epc_7d": "9.90", "tracking_url": "https://www.amazon.in/"},
        ]
    }
    mock_session.get.return_value = mock_get

    mock_post = MagicMock(status_code=200)
    mock_post.json.return_value = {"data": {"short_url": "https://clnk.in/plum-serum", "affiliated": True}}
    mock_session.post.return_value = mock_post

    offers_raw = [
        {"id": 1001, "campaign_id": 7771, "title": "Plum Vitamin C Serum 35% Off", "coupon_code": "GLOW35", "tracking_url": "https://plumgoodness.com/collections/serums"},
        {"id": 1002, "campaign_id": 4401, "title": "Tata Cliq Watch Sale 40% Off", "tracking_url": "https://www.tatacliq.com/p-mp000000012345"},
        {"id": 1003, "campaign_id": 8881, "title": "Amazon Offer Should Skip", "tracking_url": "https://www.amazon.in/deals"},
    ]

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "data").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT_DIR / "index.html", tmp / "index.html")

        campaigns = sync_cuelinks_campaigns_file(
            output_path=tmp / "data" / "cuelinks_campaigns.json",
            session=mock_session,
        )
        assert len(campaigns) == 5
        assert all("amazon" not in c["name"].lower() for c in campaigns)

        cmap = {c["id"]: c for c in campaigns}
        deals = map_cuelinks_offers_to_deals(offers_raw, campaigns_by_id=cmap, pub_id=EXPECTED_CID)
        assert len(deals) == 2
        assert all("amazon" not in d.retailer.lower() for d in deals)

        amz = monetize_url("https://www.amazon.in/dp/B0BS1QCFHX?tag=other-21", source="gads", verdict="daily", allow_unshorten=False)
        plum = monetize_url("https://plumgoodness.com/collections/serums", source="gads", verdict="daily", allow_unshorten=False)
        assert "tag=dammaiprasad-21" in amz.monetized_url
        assert f"linksredirect.com/?cid={EXPECTED_CID}" in plum.monetized_url
        assert convert_url_via_api("https://plumgoodness.com/collections/serums", session=mock_session) == "https://clnk.in/plum-serum"

        sim_deals = [
            {"asin": "B0BS1QCFHX", "retailer": "Amazon", "title": "Sony WH-1000XM5 Headphones", "effective_price": 24990, "mrp": 34990, "discount_pct": 29, "category": "electronics", "affiliate_url": amz.monetized_url},
            {"asin": "cl-plum-1001", "retailer": "Plum Goodness", "title": "Plum Vitamin C Serum 35% Off", "effective_price": 519, "mrp": 799, "discount_pct": 35, "category": "beauty", "affiliate_url": deals[0].url},
            {"asin": "cl-tatacliq-1002", "retailer": "TataCliq", "title": "Tata Cliq Watch Sale 40% Off", "effective_price": 1799, "mrp": 2999, "discount_pct": 40, "category": "fashion", "affiliate_url": deals[1].url},
        ]
        pre_render_all_pages(sim_deals, {"total_deals": len(sim_deals)}, root_dir=tmp)

        for name in ("index.html", "home.html", "beauty.html", "fashion.html", "electronics.html"):
            txt = (tmp / name).read_text(encoding="utf-8")
            assert f'window.BB_CUELINKS_CID = "{EXPECTED_CID}"' in txt
            assert 'id="bbPartnerStores"' in txt
            assert 'src="/cuelinks_loader.js"' in txt

        beauty_txt = (tmp / "beauty.html").read_text(encoding="utf-8")
        assert "Plum Goodness" in beauty_txt
        assert f"linksredirect.com/?cid={EXPECTED_CID}" in beauty_txt
        assert "Homepage only" in (tmp / "home.html").read_text(encoding="utf-8")
        assert "Val: 47%" in (tmp / "home.html").read_text(encoding="utf-8")
        assert "amazon.in/dp/B0BS1QCFHX?tag=dammaiprasad-21" in (tmp / "electronics.html").read_text(encoding="utf-8")


@pytest.mark.skipif(not RUN_LIVE, reason="Set RUN_LIVE_CUELINKS_TESTS=1 to run live network checks")
def test_live_cuelinks_js_and_api_endpoints():
    js_resp = requests.get("https://cdn0.cuelinks.com/js/cuelinksv2.js", timeout=15, headers={"User-Agent": "Mozilla/5.0"})
    assert js_resp.status_code == 200
    assert "cId" in js_resp.text and "linksredirect" in js_resp.text

    api_key = os.getenv("CUELINKS_API_KEY", "").strip()
    if not api_key:
        # Keyless cid=343988 mode: CUELINKS_API_KEY is not issued; skip v3 API assertion cleanly.
        return

    headers = {"Accept": "application/json", "Authorization": f"Token {api_key}"}
    for path in ("/campaigns", "/offers"):
        r = requests.get(f"{CUELINKS_API_BASE}{path}", timeout=15, headers=headers)
        assert r.status_code == 200, f"API {path} failed with key: HTTP {r.status_code} {r.text[:160]}"


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_AMAZON_CUELINKS") != "1",
    reason="Disabled by default to avoid polluting Cuelinks reports with Amazon India bot clicks",
)
def test_live_amazon_direct_tag_not_hijacked_by_cuelinks():
    target = "https://www.amazon.in/dp/B0BS1QCFHX?tag=dammaiprasad-21&linkCode=ll1"
    enc = urllib.parse.quote(target, safe="")
    r = requests.get(
        f"https://linksredirect.com/?cid={EXPECTED_CID}&subid=bb_ci_check&url={enc}",
        allow_redirects=False,
        timeout=15,
        headers={"User-Agent": "Mozilla/5.0 Chrome/120.0.0.0"},
    )
    assert r.status_code in (301, 302, 307, 308)
    loc = r.headers.get("Location", "")
    assert "tag=dammaiprasad-21" in loc, f"Amazon tag was altered or dropped: {loc}"


@pytest.mark.skipif(not RUN_LIVE, reason="Set RUN_LIVE_CUELINKS_TESTS=1 to run live network checks")
@pytest.mark.parametrize("merchant_name,target_url", LIVE_REQUIRED_MERCHANTS)
def test_live_active_cuelinks_merchants_still_tracking(merchant_name: str, target_url: str):
    enc = urllib.parse.quote(target_url, safe="")
    r = requests.get(
        f"https://linksredirect.com/?cid={EXPECTED_CID}&subid=bb_ci_check&url={enc}",
        allow_redirects=False,
        timeout=15,
        headers={"User-Agent": "Mozilla/5.0 Chrome/120.0.0.0"},
    )
    assert r.status_code in (301, 302, 307, 308), f"{merchant_name} returned HTTP {r.status_code}"
    loc = r.headers.get("Location", "")
    assert loc, f"{merchant_name} returned empty Location header"
    # Confirm redirect carries explicit affiliate tracking markers (not merely loc != target)
    loc_low = loc.lower()
    assert any(m in loc_low for m in TRACKING_MARKERS), f"{merchant_name} lacks tracking markers: {loc}"
