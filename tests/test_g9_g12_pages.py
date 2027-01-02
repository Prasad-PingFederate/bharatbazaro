from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

from dealbot.compliance import to_bharatbazaro_schema
from dealbot.festival_pages import _render_festival_deal_card
from dealbot.sanitizers import IST, get_active_campaign

ROOT = Path(__file__).resolve().parents[1]

G12_TARGETS = {
    "best-water-heaters-geysers-india-2026.html": {
        "subtag": "bb-cmp-best-water-heaters-find",
        "query": "geyser",
        "budgets": [5000, 8000, 12000],
    },
    "best-winter-room-heaters-blankets-india-2026.html": {
        "subtag": "bb-cmp-best-winter-room-h-find",
        "query": "room heater",
        "budgets": [1500, 3000, 5000],
    },
    "best-mixer-grinders-kitchen-appliances-india.html": {
        "subtag": "bb-cmp-best-mixer-grinder-find",
        "query": "mixer grinder",
        "budgets": [2000, 3500, 5000],
    },
}


def test_g9_no_verified_drop_badge_when_stale_or_no_discount():
    stale_deal = {
        "asin": "B0TEST0001",
        "title": "Test Appliance Item",
        "brand": "TestBrand",
        "effective_price": 1999,
        "mrp": 3999,
        "discount_pct": 50,
        "verified_at": "2020-01-01T00:00:00+00:00",
    }
    html = _render_festival_deal_card(stale_deal, 0, "bb-fest-test")
    assert "VERIFIED DROP" not in html
    assert "% OFF" not in html


def test_g9_no_verified_drop_defaults():
    item = to_bharatbazaro_schema({"asin": "B0TEST0002", "title": "Test Product", "effective_price": 500})
    assert "verified drop" not in (item.get("campaign_badge") or "").lower()

    evergreen = get_active_campaign(datetime(2026, 12, 15, 12, 0, tzinfo=IST))
    assert "verified drop" not in (evergreen.get("badge") or "").lower()


def test_g9_sales_html_has_zero_verified_drop():
    sales_dir = ROOT / "sales"
    html_files = sorted(sales_dir.glob("*.html"))
    assert html_files, "Expected generated sales/*.html files"
    offenders = [
        p.name for p in html_files if "VERIFIED DROP" in p.read_text(encoding="utf-8")
    ]
    assert offenders == [], f"Found VERIFIED DROP in sales pages: {offenders}"


def test_g12_quick_find_buttons_on_target_pages():
    for filename, spec in G12_TARGETS.items():
        path = ROOT / "compare" / filename
        assert path.exists(), f"Missing {path}"
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        bar = soup.select_one("section.cmp-find-bar")
        assert bar is not None, f"Missing .cmp-find-bar in {filename}"

        heading = bar.select_one(".cmp-find-title")
        assert heading is not None
        assert "opens amazon" in heading.get_text(" ", strip=True).lower()

        chips = bar.select("a.cmp-find-chip")
        budget_chips = bar.select("a.cmp-find-budget")
        brand_chips = [a for a in chips if "cmp-find-budget" not in (a.get("class") or [])]

        assert len(budget_chips) == 3, f"Expected 3 budget chips in {filename}, got {len(budget_chips)}"
        assert 1 <= len(brand_chips) <= 6, f"Expected 1-6 brand chips in {filename}, got {len(brand_chips)}"

        seen_budgets = []
        for a in chips:
            rel = set(a.get("rel") or [])
            assert {"sponsored", "nofollow", "noopener"}.issubset(rel), f"Bad rel={rel} in {filename}"
            parsed = urlparse(a["href"])
            assert parsed.scheme == "https"
            assert parsed.netloc == "www.amazon.in"
            assert parsed.path == "/s"
            qs = parse_qs(parsed.query)
            assert qs.get("tag") == ["dammaiprasad-21"]
            assert qs.get("linkCode") == ["ll2"]
            assert qs.get("ascsubtag") == [spec["subtag"]]
            assert spec["query"] in (qs.get("k") or [""])[0].lower()

            if "cmp-find-budget" in (a.get("class") or []):
                hp = qs.get("high-price")
                assert hp and hp[0].isdigit(), f"Missing high-price in {a['href']}"
                seen_budgets.append(int(hp[0]))
                label_digits = re.sub(r"[^\d]", "", a.get_text())
                assert label_digits == hp[0], f"Label {a.get_text()!r} != high-price={hp[0]}"
            else:
                assert "high-price" not in qs, f"Brand chip must not set high-price: {a['href']}"

        assert seen_budgets == spec["budgets"]
