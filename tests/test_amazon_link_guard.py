"""Tests for Upgrade 1: Amazon.in Link Guard, LLM ASIN prevention, and dataset repair."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from unittest.mock import MagicMock, patch

from dealbot.ai_copywriter import validate_critic
from dealbot.ai_web_search import search_gemini_grounded
from dealbot.amazon_link_guard import (
    build_amazon_search_url,
    guard_amazon_link,
    is_valid_asin,
    resolve_deal_affiliate_url,
    scan_and_repair_datasets,
    validate_amazon_dp_url,
)
from dealbot.models import Deal
from dealbot.ssg_engine import render_deal_card_html, render_product_page_html
from dealbot.web_exporter import deal_to_web_json


def _resp(status: int = 200, text: str = "<html><body>Add to Cart</body></html>"):
    r = MagicMock()
    r.status_code = status
    r.text = text
    return r


def test_is_valid_asin_rejects_placeholders_and_words():
    assert is_valid_asin("B09K7RLCPL") is True
    assert is_valid_asin("0143452126") is True
    assert is_valid_asin("B0UNKNOWN0") is False
    assert is_valid_asin("SMARTWATCH") is False
    assert is_valid_asin("") is False
    assert is_valid_asin(None) is False


def test_validate_amazon_dp_url_200_and_broken_cases():
    sess = MagicMock()
    sess.get.return_value = _resp(200, "<html><span id='productTitle'>Philips Air Fryer</span></html>")
    ok = validate_amazon_dp_url("B09K7RLCPL", session=sess, use_global_cache=False)
    assert ok.valid is True
    assert ok.status_code == 200
    assert ok.reason == "ok"

    # HTTP 404
    sess404 = MagicMock()
    sess404.get.return_value = _resp(404, "Not Found")
    bad404 = validate_amazon_dp_url("B0C46DW3KH", session=sess404, use_global_cache=False)
    assert bad404.valid is False
    assert bad404.status_code == 404
    assert bad404.reason == "http_404"

    # Soft-404: HTTP 200 with "not a functioning page"
    sess_nfp = MagicMock()
    sess_nfp.get.return_value = _resp(200, "<html>Sorry! We couldn't find that page. It's not a functioning page on our site.</html>")
    bad_nfp = validate_amazon_dp_url("B0BAD12345", session=sess_nfp, use_global_cache=False)
    assert bad_nfp.valid is False
    assert bad_nfp.reason == "soft_404"

    # Soft-404: HTTP 200 with "Looking for something?"
    sess_lfs = MagicMock()
    sess_lfs.get.return_value = _resp(200, "<html><b>Looking for something?</b> We're sorry.</html>")
    bad_lfs = validate_amazon_dp_url("B0BAD99999", session=sess_lfs, use_global_cache=False)
    assert bad_lfs.valid is False
    assert bad_lfs.reason == "soft_404"


def test_validate_amazon_dp_url_captcha_falls_back_to_mobile_probe():
    sess = MagicMock()
    sess.get.side_effect = [
        _resp(200, "<html>validateCaptcha Type the characters</html>"),
        _resp(404, "<html>Looking for something?</html>"),
    ]
    res = validate_amazon_dp_url("B0C46DW3KH", session=sess, allow_mobile_fallback=True, use_global_cache=False)
    assert res.valid is False
    assert res.reason == "http_404"


def test_guard_amazon_link_search_fallback_format():
    sess = MagicMock()
    sess.get.return_value = _resp(404, "Looking for something?")
    guarded = guard_amazon_link(
        url_or_asin="https://www.amazon.in/dp/B0C46DW3KH",
        title="OnePlus 12R 5G Smartphone",
        subtag="bb-grid",
        session=sess,
    )
    assert guarded["is_fallback"] is True
    assert guarded["is_valid_dp"] is False
    assert guarded["url"] == (
        "https://www.amazon.in/s?k=OnePlus+12R+5G+Smartphone"
        "&tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-grid"
    )

    missing = guard_amazon_link(url_or_asin=None, title="Sony WH-1000XM5", subtag="bb-shorts", verify_live=False)
    assert missing["is_fallback"] is True
    assert missing["url"] == (
        "https://www.amazon.in/s?k=Sony+WH-1000XM5"
        "&tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-shorts"
    )


def test_llm_cannot_invent_or_guess_asins(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    # LLM tries to invent ASIN B0HALLUCIN1 in JSON output, while groundingChunks has no such ASIN
    fake_api_resp = {
        "candidates": [
            {
                "groundingMetadata": {
                    "groundingChunks": [
                        {"web": {"uri": "https://www.amazon.in/dp/B09K7RLCPL?tag=other-21"}}
                    ]
                },
                "content": {
                    "parts": [
                        {
                            "text": json.dumps([
                                {
                                    "product_name": "Hallucinated Earbuds",
                                    "amazon_url_or_asin": "https://www.amazon.in/dp/B0HALLUCIN1",
                                    "deal_price": 999,
                                    "mrp": 2999,
                                }
                            ])
                        }
                    ]
                },
            }
        ]
    }
    mock_http_resp = MagicMock()
    mock_http_resp.read.return_value = json.dumps(fake_api_resp).encode("utf-8")
    mock_http_resp.__enter__.return_value = mock_http_resp

    with patch("urllib.request.urlopen", return_value=mock_http_resp):
        cands = search_gemini_grounded(timeout=2.0)

    assert len(cands) == 1
    # Hallucinated ASIN must NOT survive; only grounded chunk URI ASIN may be used
    assert cands[0].asin != "B0HALLUCIN1"


def test_validate_critic_blocks_hallucinated_asin_and_url():
    deal = Deal(
        id="amz-B09K7RLCPL",
        retailer="Amazon",
        title="Philips Air Fryer",
        url="https://www.amazon.in/dp/B09K7RLCPL",
        current_price="₹5,999",
        original_price="₹9,999",
        discount_percent=40,
    )
    assert validate_critic("Grab Philips Air Fryer at ₹5,999 now!", deal) is True
    assert validate_critic("Grab it at ₹5,999: https://www.amazon.in/dp/B0FAKE1234", deal) is False
    assert validate_critic("Grab ASIN B0FAKE1234 at ₹5,999 today!", deal) is False


def test_exporter_and_ssg_preserve_search_fallback_and_avoid_b0unknown0():
    deal = Deal(
        id="deal-no-asin",
        retailer="Amazon",
        title="Havells Ambrose Ceiling Fan",
        url=build_amazon_search_url("Havells Ambrose Ceiling Fan", subtag="bb-grid"),
        current_price="₹1,999",
        original_price="₹3,499",
        discount_percent=43,
    )
    w_json = deal_to_web_json(deal, score=80)
    assert "B0UNKNOWN0" not in w_json["affiliate_url"]
    assert "https://www.amazon.in/s?k=Havells+Ambrose+Ceiling+Fan&tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-grid" == w_json["affiliate_url"]
    assert w_json["link_status"] == "fallback_search"

    card_html = render_deal_card_html(w_json, card_index=0, subtag="bb-seo")
    assert "https://www.amazon.in/s?k=Havells+Ambrose+Ceiling+Fan&amp;tag=dammaiprasad-21&amp;linkCode=ll1&amp;ascsubtag=bb-seo" in card_html
    assert "/dp/B0UNKNOWN0" not in card_html

    page_html = render_product_page_html(w_json, [], {})
    assert "/dp/B0UNKNOWN0" not in page_html
    assert "amazon.in/s?k=Havells+Ambrose+Ceiling+Fan" in page_html


def test_scan_and_repair_datasets_non_destructive(tmp_path: Path):
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True)

    deals_json = [
        {
            "id": "amz-B0VALID001",
            "title": "Valid Product",
            "url": "https://www.amazon.in/dp/B0VALID001?tag=dammaiprasad-21&linkCode=ll1",
        },
        {
            "id": "amz-B0BROKEN01",
            "title": "Broken Product 404",
            "url": "https://www.amazon.in/dp/B0BROKEN01?tag=dammaiprasad-21&linkCode=ll1",
        },
    ]
    (data_dir / "deals.json").write_text(json.dumps(deals_json), encoding="utf-8")

    live_deals = [
        {
            "id": "amazon:B0VALID001",
            "asin": "B0VALID001",
            "title": "Valid Product",
            "affiliate_url": "https://www.amazon.in/dp/B0VALID001?tag=dammaiprasad-21&ascsubtag=bb-grid",
        },
        {
            "id": "amazon:B0SOFT4041",
            "asin": "B0SOFT4041",
            "title": "Soft 404 Earbuds",
            "base_affiliate_url": "https://www.amazon.in/dp/B0SOFT4041?tag=dammaiprasad-21",
            "affiliate_url": "https://www.amazon.in/dp/B0SOFT4041?tag=dammaiprasad-21&ascsubtag=bb-grid",
            "affiliate_url_shorts": "https://www.amazon.in/dp/B0SOFT4041?tag=dammaiprasad-21&ascsubtag=bb-shorts",
        },
    ]
    (data_dir / "live_deals.json").write_text(json.dumps(live_deals), encoding="utf-8")

    db_path = data_dir / "state.sqlite3"
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "CREATE TABLE posted_deals (deal_id TEXT PRIMARY KEY, canonical_product_id TEXT, caption TEXT)"
        )
        conn.execute(
            "INSERT INTO posted_deals VALUES (?, ?, ?)",
            (
                "amz-B0BROKEN01",
                "amazon:B0BROKEN01",
                '<b>Broken Product 404</b>\n<a href="https://www.amazon.in/dp/B0BROKEN01?tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-telegram">Buy</a>',
            ),
        )
        conn.execute(
            "INSERT INTO posted_deals VALUES (?, ?, ?)",
            (
                "amz-B0VALID001",
                "amazon:B0VALID001",
                '<b>Valid Product</b>\n<a href="https://www.amazon.in/dp/B0VALID001?tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-telegram">Buy</a>',
            ),
        )
        conn.commit()

    def _fake_get(url, **kwargs):
        if "B0VALID001" in url:
            return _resp(200, "<html><div>Add to Cart</div></html>")
        if "B0SOFT4041" in url:
            return _resp(200, "<html>Looking for something?</html>")
        return _resp(404, "Not Found")

    mock_sess = MagicMock()
    mock_sess.get.side_effect = _fake_get

    summary = scan_and_repair_datasets(root_dir=tmp_path, pace_seconds=0.0, apply_changes=True, session=mock_sess)
    assert summary["verified_200_count"] == 1
    assert summary["broken_asins_count"] == 2
    assert summary["deals_json_fixed"] == 1
    assert summary["live_deals_fixed"] == 1
    assert summary["db_rows_fixed"]["state.sqlite3"] == 1

    repaired_deals = json.loads((data_dir / "deals.json").read_text(encoding="utf-8"))
    assert len(repaired_deals) == 2  # Non-destructive: same row count
    assert repaired_deals[0]["url"].startswith("https://www.amazon.in/dp/B0VALID001")
    assert repaired_deals[1]["url"] == (
        "https://www.amazon.in/s?k=Broken+Product+404&tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-grid"
    )

    repaired_live = json.loads((data_dir / "live_deals.json").read_text(encoding="utf-8"))
    assert len(repaired_live) == 2
    assert repaired_live[1]["affiliate_url_shorts"] == (
        "https://www.amazon.in/s?k=Soft+404+Earbuds&tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-shorts"
    )

    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT deal_id, caption FROM posted_deals ORDER BY deal_id").fetchall()
        assert len(rows) == 2  # Zero rows deleted
        broken_cap = dict(rows)["amz-B0BROKEN01"]
        assert "https://www.amazon.in/s?k=Broken+Product+404&tag=dammaiprasad-21&linkCode=ll1&ascsubtag=bb-telegram" in broken_cap
        valid_cap = dict(rows)["amz-B0VALID001"]
        assert "https://www.amazon.in/dp/B0VALID001" in valid_cap
