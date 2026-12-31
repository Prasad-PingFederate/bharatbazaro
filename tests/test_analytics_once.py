"""The tracking code may stand on a page only once; twice counts every Amazon click double."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_each_page_loads_the_tracking_code_at_most_once():
    pages = [p for folder in (".", "compare", "guides", "sales", "brand", "deal", "tools") for p in (ROOT / folder).glob("*.html")]
    double = [p.name for p in pages if p.read_text(encoding="utf-8").count("<!-- BB-ANALYTICS-START -->") > 1]
    assert pages and double == []


def test_guide_generator_adds_the_tracking_code_once():
    source = (ROOT / "dealbot" / "high_commission_guides.py").read_text(encoding="utf-8")
    assert source.count("analytics_tags()}") == 1


def test_amazon_clicks_are_reported_to_google_ads_without_touching_the_link():
    from dealbot.ssg_engine import analytics_tags

    for ga in ("G-TEST12345", ""):
        with pytest.MonkeyPatch.context() as env:
            env.setenv("GA_MEASUREMENT_ID", ga)
            tags = analytics_tags()
        assert tags.count("'conversion'") == 1 and "a.hostname" in tags
        assert "preventDefault" not in tags and "location" not in tags
    page = (ROOT / "compare" / "best-ro-water-purifiers-india-2026.html").read_text(encoding="utf-8")
    assert page.count("'send_to': 'AW-953303116/supUCMyz-9gdEMyAycYD'") == 1
