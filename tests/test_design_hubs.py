from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]

LOCKED_COMPARE = {
    "best-ro-water-purifiers-india-2026.html",
    "best-sofas-home-furniture-india-2026.html",
    "best-plum-skincare-beauty-india-2026.html",
    "index.html",
}

G15_PLUM_GUIDE_PAGES = [
    ROOT / "compare" / "best-secret-santa-christmas-gifts-under-500-1000-india.html",
    ROOT / "sales" / "index.html",
    ROOT / "sales" / "valentines-day-gifts-india-2027.html",
    ROOT / "sales" / "holi-sale-offers-india-2027.html",
    ROOT / "sales" / "raksha-bandhan-rakhi-gifts-india-2027.html",
    ROOT / "sales" / "christmas-secret-santa-gifts-india-2026.html",
    ROOT / "sales" / "wedding-season-black-friday-year-end-2027.html",
    ROOT / "sales" / "diwali-dhanteras-festive-sale-2027.html",
]


def _hub_pages() -> list[Path]:
    cmp_pages = [
        p for p in sorted((ROOT / "compare").glob("*.html")) if p.name not in LOCKED_COMPARE
    ]
    sales_pages = sorted((ROOT / "sales").glob("*.html"))
    assert len(cmp_pages) == 14, f"Expected 14 compare hubs, got {len(cmp_pages)}"
    assert len(sales_pages) == 16, f"Expected 16 sales hubs, got {len(sales_pages)}"
    return cmp_pages + sales_pages


def test_g21_design_assets_and_clean_markup():
    for path in _hub_pages():
        raw = path.read_text(encoding="utf-8")
        soup = BeautifulSoup(raw, "html.parser")
        rel_name = path.relative_to(ROOT).as_posix()

        assert "verified drop" not in raw.lower(), f"G13: found 'verified drop' in {rel_name}"
        assert "/style.css" not in raw, f"Old /style.css found in {rel_name}"
        assert "/app.js" not in raw, f"Old /app.js found in {rel_name}"
        assert "/affiliate_autopilot.js" not in raw, f"Old affiliate_autopilot.js found in {rel_name}"
        assert raw.count("/cuelinks_loader.js") == 1, f"Expected cuelinks_loader.js once in {rel_name}"

        head = soup.head
        assert head is not None
        assert not head.find("style"), f"Inline <style> in head of {rel_name}"
        hrefs = [l.get("href") for l in head.find_all("link", rel="stylesheet")]
        assert "/shop.css" in hrefs, f"Missing /shop.css in {rel_name}"
        assert "/shop-hub.css" in hrefs, f"Missing /shop-hub.css in {rel_name}"
        assert any(s.get("src") == "/shop.js" for s in head.find_all("script")), f"Missing /shop.js in {rel_name}"

        body = soup.body
        assert body is not None
        assert not body.find(attrs={"style": True}), f"Inline style= in body of {rel_name}"
        assert not body.find(attrs={"onclick": True}), f"Inline onclick= in body of {rel_name}"

        assert len(body.find_all("main")) == 1, f"Expected exactly 1 <main> in {rel_name}"
        assert len(body.find_all("h1")) == 1, f"Expected exactly 1 <h1> in {rel_name}"

        ids = [el.get("id") for el in body.find_all(id=True)]
        assert len(ids) == len(set(ids)), f"Duplicate id(s) in {rel_name}: {[x for x in ids if ids.count(x) > 1]}"

        # Headings never skip levels (e.g. h1 -> h3)
        levels = [int(h.name[1]) for h in body.find_all(re.compile(r"^h[1-6]$"))]
        for prev, cur in zip(levels, levels[1:]):
            assert cur <= prev + 1, f"Skipped heading level h{prev} -> h{cur} in {rel_name}"


def test_g21_amazon_links_and_disclosure_order():
    for path in _hub_pages():
        raw = path.read_text(encoding="utf-8")
        soup = BeautifulSoup(raw, "html.parser")
        rel_name = path.relative_to(ROOT).as_posix()

        amz_pos = raw.find('href="https://www.amazon.in/')
        disc_pos = raw.find("As an Amazon Associate I earn from qualifying purchases.")
        assert disc_pos != -1, f"Missing disclosure in {rel_name}"
        if amz_pos != -1:
            assert disc_pos < amz_pos, f"Disclosure must come before first Amazon link in {rel_name}"

        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "amazon." not in href:
                continue
            parsed = urlparse(href)
            assert parsed.scheme == "https" and "amazon.in" in parsed.netloc, f"Bad Amazon link {href} in {rel_name}"
            qs = parse_qs(parsed.query)
            assert qs.get("tag") == ["dammaiprasad-21"], f"Missing/wrong tag in {href} ({rel_name})"
            assert qs.get("ascsubtag") and qs["ascsubtag"][0].strip(), f"Missing ascsubtag in {href} ({rel_name})"
            rel = set(a.get("rel") or [])
            assert {"sponsored", "nofollow", "noopener"}.issubset(rel), f"Bad rel={rel} in {href} ({rel_name})"

        for price_el in soup.select(".card .price"):
            assert "bb-fresh-only" in (price_el.get("class") or []), f"Unscoped price in {rel_name}"
            assert "price as of" in price_el.get_text(" ", strip=True).lower(), f"Missing 'Price as of' in {rel_name}"


def test_g15_plum_skincare_guide_links():
    for path in G15_PLUM_GUIDE_PAGES:
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        box = soup.select_one("aside.hub-plum-box")
        assert box is not None, f"Missing G15 skincare guide box in {path.name}"
        link = box.select_one('a[href="/compare/best-plum-skincare-beauty-india-2026.html"]')
        assert link is not None, f"Wrong Plum guide link in {path.name}"
        txt = box.get_text(" ", strip=True).lower()
        assert "skincare guide" in txt, f"Must call it a skincare guide in {path.name}"
        assert "deal" not in txt, f"Must not call it a deal in {path.name}"
