"""Ads send visitors to these guides: products and buttons come first, and links are direct with our tag."""
import html
import json
import re
from urllib.parse import parse_qs, urlparse

import pytest

from dealbot.high_commission_guides import _build_guide_configs, generate_high_commission_guides

GUIDES = _build_guide_configs()


def _page(tmp_path, cfg, deals=()):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "live_deals.json").write_text(json.dumps(list(deals)), encoding="utf-8")
    generate_high_commission_guides(tmp_path)
    return (tmp_path / "compare" / f"{cfg['slug']}.html").read_text(encoding="utf-8")


@pytest.mark.parametrize("cfg", GUIDES, ids=lambda c: c["subtag"])
def test_products_with_buttons_come_first(tmp_path, cfg):
    page = _page(tmp_path, cfg)
    buttons = [m.start() for m in re.finditer("See price on Amazon", page)]
    assert len(buttons) == len(cfg["products"]) and max(buttons) < page.index(cfg["guide_title"]) < page.index("Before you buy")
    links = re.findall(r'<a href="(https://www[.]amazon[.]in[^"]*)"([^>]*)>', page)
    assert links and all("tag=dammaiprasad-21" in url and "sponsored" in attrs for url, attrs in links)


@pytest.mark.parametrize("cfg", GUIDES, ids=lambda c: c["subtag"])
def test_an_extra_product_without_a_photo_is_left_out(tmp_path, cfg):
    first, *others = [g for g in cfg["goes_with"] if g.get("asin")]
    page = _page(tmp_path, cfg, [{"asin": first["asin"], "title": "x", "image_url": "https://m.media-amazon.com/images/I/abc.jpg"}])
    assert first["short_name"] in page and not any(g["short_name"] in page for g in others)


def test_only_purifiers_mention_water_facts_and_have_a_table():
    for cfg in GUIDES:
        rows = cfg.get("compare_rows", [])
        assert bool(rows) == (cfg["subtag"] == "bb-guide-ro")
        assert all(len(values) == len(cfg["products"]) == len(cfg["compare_heads"]) for _, values in rows)


@pytest.mark.parametrize("cfg", GUIDES, ids=lambda c: c["subtag"])
def test_photo_and_name_open_the_same_amazon_page_as_the_button(tmp_path, cfg):
    page = html.unescape(_page(tmp_path, cfg))
    for p in cfg["products"]:
        url = f"https://www.amazon.in/dp/{p['asin']}?tag=dammaiprasad-21&linkCode=ll1&ascsubtag={cfg['subtag']}"
        for css in ("pk-img", "pk-name", "pk-btn"):
            assert re.search(rf'<a href="{re.escape(url)}" target="_blank" rel="sponsored nofollow noopener" class="{css}"', page)
    assert page.count('class="pk-img" tabindex="-1" aria-hidden="true"') == len(cfg["products"])


def test_purifier_page_offers_budgets_and_brands_before_the_products(tmp_path):
    cfg = next(c for c in GUIDES if c.get("find"))
    page = html.unescape(_page(tmp_path, cfg))
    links = re.findall(r'<a href="([^"]*)"[^>]*class="(pk-find-budget|pk-find-brand)">([^<]*)</a>', page)
    assert len(links) == len(cfg["find"]["budgets"]) + len(cfg["find"]["brands"])
    for url, css, label in links:
        query = parse_qs(urlparse(url).query)
        assert query["tag"] == ["dammaiprasad-21"] and query["ascsubtag"] == ["bb-guide-ro-find"]
        limit = re.sub(r"[^0-9]", "", label) if css == "pk-find-budget" else None
        assert query.get("high-price") == ([limit] if limit else None)
    assert page.index("Find yours on Amazon") < page.index('class="pk-card"')
    assert page.count('class="bar pk-bar"') == 1


def test_only_ad_visitors_get_the_ads_subtag(tmp_path):
    page = _page(tmp_path, GUIDES[0])
    script = page[page.index("if (/[?&](gclid"):]
    script = script[:script.index("</script>")]
    assert "'ascsubtag=bb-guide-', 'ascsubtag=bb-gads-'" in script
    assert "innerHTML" not in script and "tag=dammaiprasad" not in script
    assert "ascsubtag=bb-gads-" not in page.replace(script, "")
