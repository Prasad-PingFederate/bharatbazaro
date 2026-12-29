"""Targeted regression tests for the BharatBazaro code/SEO/affiliate audit fixes."""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

from dealbot.monetizer import (
    SHORTENER_DOMAINS,
    cache_unshortened_url,
    get_approved_cuelinks_domains,
    get_cached_unshortened_url,
    monetize_url,
)
from dealbot.ssg_engine import (
    PAGE_CONFIGS,
    _replace_ascsubtag,
    filter_deals_for_page,
    render_product_page_html,
    update_sitemap_xml,
)
from dealbot.web_exporter import (
    process_remote_deals_feed,
    sync_price_sightings_cache,
)
from scripts import verify_cuelinks_daily


def test_shortener_domains_and_cidless_clnk_rejected(monkeypatch):
    for host in ("amzn.to", "amzn.in", "amzn.eu", "a.co", "clnk.in"):
        assert host in SHORTENER_DOMAINS

    monkeypatch.delenv("CUELINKS_API_KEY", raising=False)
    res = monetize_url("https://clnk.in/random", allow_unshorten=False)
    assert res.is_monetized is False


def test_keyless_cuelinks_approved_vs_unapproved(monkeypatch):
    monkeypatch.delenv("CUELINKS_API_KEY", raising=False)
    monkeypatch.delenv("CUELINKS_PUB_ID", raising=False)
    monkeypatch.delenv("CUELINKS_APPROVED_DOMAINS", raising=False)

    domains = get_approved_cuelinks_domains()
    assert "tatacliq.com" in domains
    assert "plumgoodness.com" in domains

    ok = monetize_url("https://www.tatacliq.com/p-mp001", allow_unshorten=False)
    assert ok.is_monetized is True
    assert "linksredirect.com/?cid=343988" in ok.monetized_url

    blocked = monetize_url("https://www.flipkart.com/p/itm123", allow_unshorten=False)
    assert blocked.is_monetized is False

    # Env var extends approved list cleanly without needing CUELINKS_API_KEY.
    monkeypatch.setenv("CUELINKS_APPROVED_DOMAINS", "acer.com, agarolifestyle.com")
    ok_env = monetize_url("https://www.acer.com/in-en/laptops", allow_unshorten=False)
    assert ok_env.is_monetized is True
    assert "linksredirect.com/?cid=343988" in ok_env.monetized_url


def test_unshorten_cache_ttl_expiry(tmp_path):
    from dealbot import monetizer as mon

    db_path = tmp_path / "cache.db"
    test_url = "https://amzn.to/ttltest"
    mon._MEMORY_URL_CACHE.pop(test_url, None)
    cache_unshortened_url(test_url, "https://www.amazon.in/dp/B0BS1QCFHX", ttl_seconds=3600, db_path=str(db_path))
    assert get_cached_unshortened_url(test_url, db_path=str(db_path)) == "https://www.amazon.in/dp/B0BS1QCFHX"

    # Evict memory cache and age SQLite created_at past TTL.
    mon._MEMORY_URL_CACHE.pop(test_url, None)
    with sqlite3.connect(db_path) as conn:
        conn.execute("UPDATE unshortened_url_cache SET created_at = datetime('now', '-2 hours')")
        conn.commit()
    assert get_cached_unshortened_url(test_url, db_path=str(db_path)) is None


def test_sync_price_sightings_uses_product_id():
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE price_seen (id INTEGER PRIMARY KEY, product_id TEXT, price INTEGER, seen_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE posted_deals (deal_id TEXT, canonical_product_id TEXT, price INTEGER, posted_at TEXT)"
    )
    conn.execute(
        "CREATE TABLE price_sightings (canonical_id TEXT PRIMARY KEY, min_price REAL, max_price REAL, "
        "avg_price REAL, last_price REAL, sighting_count INTEGER, first_seen_at TEXT, last_seen_at TEXT)"
    )
    conn.execute("INSERT INTO price_seen (product_id, price, seen_at) VALUES ('amz-B0BS1QCFHX', 1999, '2026-12-01')")
    conn.execute("INSERT INTO price_seen (product_id, price, seen_at) VALUES ('amz-B0BS1QCFHX', 2499, '2026-12-05')")
    conn.commit()

    sync_price_sightings_cache(conn)
    row = conn.execute(
        "SELECT canonical_id, min_price, max_price, sighting_count FROM price_sightings"
    ).fetchone()
    assert row == ("amazon:B0BS1QCFHX", 1999.0, 2499.0, 2)
    conn.close()


def test_pocket_store_strict_max_price_no_backfill():
    cfg_99 = next(c for c in PAGE_CONFIGS if c["filename"] == "under-99.html")
    deals = [
        {"asin": "B00000010A", "title": "Cable One", "effective_price": 79, "mrp": 199},
        {"asin": "B00000010B", "title": "Mixer Two", "effective_price": 1499, "mrp": 2999},
        {"asin": "B00000010C", "title": "Jacket Three", "effective_price": 2499, "mrp": 4999},
    ]
    matched = filter_deals_for_page(cfg_99, deals)
    assert [d["asin"] for d in matched] == ["B00000010A"]


def test_replace_ascsubtag_no_double_ampersand():
    url = "https://www.amazon.in/dp/B0BS1QCFHX?tag=dammaiprasad-21&ascsubtag=old&linkCode=ll1"
    updated = _replace_ascsubtag(url, "bb-seo")
    assert "&&" not in updated
    assert "?&" not in updated
    assert "ascsubtag=bb-seo" in updated
    assert "ascsubtag=old" not in updated
    assert "tag=dammaiprasad-21" in updated


def test_product_page_schema_honesty_fresh_vs_stale():
    now_ep = int(time.time())
    fresh_deal = {
        "asin": "B0BS1QCFHX",
        "title": "Sony WH-1000XM5 Wireless Headphones",
        "effective_price": 22990,
        "mrp": 34990,
        "mrp_verified": True,
        "discount_pct": 34,
        "brand": "Sony",
        "category": "Audio & Headphones",
        "image_url": "https://m.media-amazon.com/images/I/test.jpg",
        "tracked_days": 10,
        "historical_min": 22990,
        "historical_avg": 26500,
        "price_verified_at_epoch": now_ep,
    }
    html_fresh = render_product_page_html(fresh_deal, [], {"total_live_deals": 1})
    assert '<html lang="en-IN"' in html_fresh
    assert "bb-ssr-disclosure" in html_fresh
    assert "/privacy-policy.html" in html_fresh
    assert "/terms-of-service.html" in html_fresh
    assert '"reviewRating"' not in html_fresh
    assert '"@type": "Offer"' in html_fresh
    assert '"priceCurrency": "INR"' in html_fresh
    assert "90-Day Amazon Price History" not in html_fresh
    assert "10-Day" in html_fresh
    assert 'href="/style.css"' in html_fresh

    stale_deal = dict(fresh_deal, price_verified_at_epoch=now_ep - (48 * 3600))
    html_stale = render_product_page_html(stale_deal, [], {"total_live_deals": 1})
    assert '"@type": "Offer"' not in html_stale
    assert '"reviewRating"' not in html_stale


def test_remote_feed_allows_new_asin_and_no_fake_avg(tmp_path):
    feed = [
        {
            "asin": "B0NEWDEAL9",
            "title": "Brand New Verified Electric Kettle 1.5L",
            "image_url": "https://m.media-amazon.com/images/I/newkettle.jpg",
            "effective_price": 699,
            "mrp": 1995,
            "mrp_verified": False,
            "category": "Home & Kitchen",
        }
    ]
    out = process_remote_deals_feed(feed, root_dir=tmp_path)
    assert len(out) == 1
    d = out[0]
    assert d["asin"] == "B0NEWDEAL9"
    assert d["mrp_verified"] is False
    assert d["historical_avg"] is None


def test_verify_cuelinks_local_assets_and_keyless_mode(tmp_path, monkeypatch):
    monkeypatch.delenv("CUELINKS_API_KEY", raising=False)
    api = verify_cuelinks_daily.check_api_v3()
    assert api["mode"] == "keyless_cid_only"
    assert api["ok"] is None

    (tmp_path / "style.css").write_text("body{}", encoding="utf-8")
    col = tmp_path / "collections"
    col.mkdir()
    (col / "bad.html").write_text('<link rel="stylesheet" href="style.css">', encoding="utf-8")
    res_bad = verify_cuelinks_daily.check_local_assets(tmp_path)
    assert res_bad["broken_count"] == 1

    (col / "bad.html").write_text('<link rel="stylesheet" href="/style.css">', encoding="utf-8")
    res_ok = verify_cuelinks_daily.check_local_assets(tmp_path)
    assert res_ok["broken_count"] == 0


def test_sitemap_includes_all_indexable_deals_and_trust_pages(tmp_path):
    for p in ("index.html", "under-199.html", "privacy-policy.html", "terms-of-service.html"):
        (tmp_path / p).write_text("<html><head></head></html>", encoding="utf-8")
    deal_dir = tmp_path / "deal"
    deal_dir.mkdir()
    (deal_dir / "B0IDX00001.html").write_text(
        '<meta name="robots" content="index, follow">', encoding="utf-8"
    )
    (deal_dir / "B0NOIDX002.html").write_text(
        '<meta name="robots" content="noindex, follow">', encoding="utf-8"
    )
    update_sitemap_xml(tmp_path, deal_asins=["B0IDX00001", "B0NOIDX002"])
    xml = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://bharatbazaro.com/under-199.html" in xml
    assert "https://bharatbazaro.com/privacy-policy.html" in xml
    assert "https://bharatbazaro.com/terms-of-service.html" in xml
    assert "B0IDX00001.html" in xml
    assert "B0NOIDX002.html" not in xml
    assert "</url>\n  <url>" in xml


def test_upsert_accepts_x_internal_sync_secret():
    content = Path(r"C:\B4igoAnti\bharatbazaro\api_handlers\internal\deals\upsert.js").read_text(encoding="utf-8")
    assert "x-internal-sync-secret" in content
