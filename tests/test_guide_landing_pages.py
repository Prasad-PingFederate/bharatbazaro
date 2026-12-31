"""Ads send visitors to these guides: products and buttons come first, and links are direct with our tag."""
import json
import re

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
