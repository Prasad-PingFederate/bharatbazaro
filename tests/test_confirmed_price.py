"""A price may only be shown when it was read on Amazon in the last 24 hours."""
import re
import json
import time
from unittest.mock import MagicMock, patch

import pytest

from dealbot.expiry_checker import enrich_amazon_deal, reverify_active_deals
from dealbot.main import verify_and_enrich_deal
from dealbot.models import Deal
from dealbot.price_freshness import finalize_price_claims
from dealbot.publisher import StateStore, format_hinglish_whatsapp_top5, send_telegram_deal
from dealbot.self_hosted_keepa import record_observation
from dealbot.ssg_engine import render_deal_card_html, render_product_page_html
from scripts.check_price_alerts import evaluate_price_alerts
from scripts.seo_promoter import _normalize_agent_deals, generate_llms_txt, generate_promo_pack

ASIN = "B08X3Q32H6"
BLOCKED = {"stock_status": "unknown", "live_price": None}


def _page(price, **extra):
    return {"stock_status": "in_stock", "live_price": price, "effective_price": None, "mrp": None, **extra}


def _deal(**extra):
    base = dict(
        id=f"amz-{ASIN}", retailer="Amazon", title="Timex Fria Watch Rs.3,382 @ Amazon",
        url=f"https://www.amazon.in/dp/{ASIN}", current_price="₹3,382", original_price="₹6,995",
        discount_percent=52, coupon_discount=200, coupon_text="Apply ₹200 coupon", bank_offer="10% off on SBI",
        price_note="Lowest price", is_loot=True, canonical_product_id=f"amazon:{ASIN}",
    )
    return Deal(**{**base, **extra})


@pytest.fixture
def store(tmp_path):
    return StateStore(str(tmp_path / "state.sqlite3"))


def _row(store):
    with store._connect() as conn:
        return conn.execute("SELECT price, posted_price, price_verified_at, status FROM posted_deals").fetchone()


def _post(store, price=3382, verified=False):
    store.mark_posted(f"amz-{ASIN}", "Amazon", chat_id="-100", message_id=5, caption="<b>Timex Fria Watch</b>",
                      canonical_product_id=f"amazon:{ASIN}", price=price, discount=52, price_verified=verified)


def test_unconfirmed_deal_is_posted_without_any_price(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:fake")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "-100")
    resp = MagicMock(status_code=200)
    resp.json.return_value = {"result": {"message_id": 7}}
    with patch("dealbot.publisher.safe_telegram_post", return_value=resp) as post:
        ok, _, caption = send_telegram_deal(_deal(), dry_run=False)
    assert ok is True
    sent = json.dumps(post.call_args[1]["payload"], ensure_ascii=False)
    for claim in ("₹", "3,382", "3382", "6,995", "% OFF", "52%", "coupon", "SBI", "Lowest", "LOOT ALERT", "accurate as of", "%E2%82%B9"):
        assert claim not in sent, claim
    assert "Check today's price on Amazon" in caption
    assert "<b>Timex Fria Watch</b>" in caption
    assert "As an Amazon Associate I earn from qualifying purchases." in caption


def test_live_price_replaces_the_feed_price_and_is_marked_confirmed(store):
    deal = _deal(current_price="₹4,000")
    with patch("dealbot.main.inspect_stock", return_value="in_stock"), \
         patch("dealbot.main.enrich_amazon_deal", return_value=_page(3500, mrp=6995, rating=4.2, review_count=900)):
        assert verify_and_enrich_deal(deal, store) is True
    assert deal.current_price == "₹3,500" and deal.price_verified is True
    # Amazon's page shows no coupon, so the feed's coupon must not lower the price
    assert deal.coupon_discount is None and deal.effective_price is None


def test_blocked_check_never_confirms_a_price(store):
    deal = _deal()
    with patch("dealbot.main.inspect_stock", return_value="unknown"):
        assert verify_and_enrich_deal(deal, store) is True
    assert deal.price_verified is False


def test_recheck_saves_the_real_price_and_time(store):
    _post(store)
    assert _row(store)[2] is None
    with patch("dealbot.expiry_checker.enrich_amazon_deal", return_value=_page(3600, mrp=4000)):
        assert reverify_active_deals(store, sleep_sec=0)["verified"] == 1
    price, posted_price, verified_at, _ = _row(store)
    assert (price, posted_price) == (3600, 3382) and verified_at


def test_blocked_recheck_keeps_price_unconfirmed(store):
    _post(store)
    with patch("dealbot.expiry_checker.enrich_amazon_deal", return_value=dict(BLOCKED)):
        summary = reverify_active_deals(store, sleep_sec=0)
    assert summary["checked"] == 1 and summary["verified"] == 0
    assert _row(store)[2] is None


def test_price_rise_is_still_measured_from_the_posted_price(store):
    _post(store, verified=True)
    with patch("dealbot.expiry_checker.enrich_amazon_deal", return_value=_page(4516)):
        assert reverify_active_deals(store, sleep_sec=0)["price_spiked"] == 1
    assert _row(store)[:2] == (4516, 3382) and _row(store)[3] == "expired"
    # The old feed price must not look like a new price drop
    assert store.is_posted(f"amz-{ASIN}", current_price=3382) is True


def _amazon_html(own_price_block):
    return (
        '<div>Sponsored <span class="a-price"><span class="a-price-whole">3,625</span></span></div>'
        '<span id="productTitle">Milton Pro Cook Cookware Set</span>'
        + own_price_block + '<div id="other_feature_div"></div><input id="add-to-cart-button" value="Add to Cart">'
    )


@pytest.mark.parametrize("block, price, mrp", [
    ('<div id="corePriceDisplay_desktop_feature_div"><span class="a-price"><span class="a-price-whole">1,749</span></span>'
     '<span class="a-price a-text-price"><span class="a-offscreen">₹349.80</span></span> / count '
     'M.R.P.: <span class="a-price a-text-price"><span class="a-offscreen">₹1,767</span></span></div>', 1749, 1767),
    # Own price box missing and more than one price on the page: no price at all
    ('<span class="a-price"><span class="a-price-whole">1,749</span></span>', None, None),
])
def test_sponsored_product_price_is_never_used(block, price, mrp):
    page = MagicMock(status_code=200, text=_amazon_html(block))
    with patch("dealbot.expiry_checker.requests.get", return_value=page):
        out = enrich_amazon_deal("https://www.amazon.in/dp/B0CSYYQ82J")
    assert (out["live_price"], out["mrp"]) == (price, mrp)


def test_digest_lists_unconfirmed_deals_without_price(store):
    _post(store)
    deal = store.get_top_live_deals_today()[0]
    assert deal["price"] is None and deal["discount"] is None
    text = format_hinglish_whatsapp_top5([deal])
    assert "₹" not in text and "%" not in text


# ── Website ──────────────────────────────────────────────────────────────────

DAY = 86400


def _site_deal(age_sec=None, **extra):
    """Milton set as the site showed it; age_sec=None means the price was never read on Amazon."""
    base = dict(
        id="amazon:B0CSYYQ82J", asin="B0CSYYQ82J", title="Milton Pro Cook Cookware Set", brand="Milton",
        category="Home & Kitchen", list_price=1435, effective_price=1435, mrp=3878, mrp_verified=True,
        discount_pct=63, effective_discount_pct=63, savings_inr=2443, coupon_discount=100, is_loot=True,
        price_context="all_time_low", historical_min=1435, historical_avg=2000, tracked_days=28,
        affiliate_url="https://www.amazon.in/dp/B0CSYYQ82J?tag=dammaiprasad-21",
        image_url="https://m.media-amazon.com/images/I/milton.jpg",
        posted_at_epoch=int(time.time()), last_verified_at_epoch=int(time.time()), updated_at=int(time.time()),
        price_verified_at_epoch=0 if age_sec is None else int(time.time() - age_sec),
    )
    return {**base, **extra}


def _ledger(prices, mrp=0, newest_age=60):
    ledger = {"series": {}}
    now = time.time() - newest_age
    for back, price in enumerate(reversed(prices)):
        assert record_observation(ledger, "B0CSYYQ82J", price, now - back * DAY, mrp=mrp)
    return ledger["series"]


@pytest.mark.parametrize("age", [None, 25 * 3600])
def test_site_shows_no_price_without_a_recent_check(age):
    deal = finalize_price_claims([_site_deal(age)], {})[0]
    assert (deal["mrp"], deal["discount_pct"], deal["is_loot"], deal["price_context"]) == (0, 0, False, "normal")
    for html in (render_deal_card_html(deal), render_product_page_html(deal, related_deals=[], stats={})):
        for claim in ("1,435", "3,878", "63%", "LOWEST PRICE", "Price as of"):
            assert claim not in html, claim
        assert re.search("(Check|See today.s) price on Amazon", html) and "tag=dammaiprasad-21" in html


def test_site_uses_price_and_mrp_from_the_newest_check():
    deal = finalize_price_claims([_site_deal(5 * 3600)], _ledger([1749], mrp=1767))[0]
    assert (deal["effective_price"], deal["mrp"], deal["discount_pct"]) == (1749, 1767, 1)
    assert deal["coupon_discount"] is None and deal["is_loot"] is False
    html = render_deal_card_html(deal)
    assert "1,749" in html and "Price as of" in html and "1,435" not in html


@pytest.mark.parametrize("prices, expected", [
    ([1500] * 13 + [1400], "all_time_low"),
    ([1400] * 14, "normal"),              # never changed, so not a "low"
    ([1500] * 5 + [1400], "normal"),      # too few days for "lowest"
    ([2000, 2000, 1400], "real_drop"),
])
def test_low_price_claim_needs_enough_confirmed_days(prices, expected):
    assert finalize_price_claims([_site_deal()], _ledger(prices))[0]["price_context"] == expected


def test_confirmed_deals_come_first():
    deals = [_site_deal(asin="B0AAAAAAA1"), _site_deal(60, asin="B0AAAAAAA2")]
    assert [d["asin"] for d in finalize_price_claims(deals, {})] == ["B0AAAAAAA2", "B0AAAAAAA1"]


def test_guides_that_are_not_rebuilt_daily_show_no_price(tmp_path):
    from dealbot.high_commission_guides import _build_guide_configs, generate_high_commission_guides
    (tmp_path / "data").mkdir()
    deals = [_site_deal(60, asin=p["asin"]) for cfg in _build_guide_configs() for p in cfg["products"]]
    (tmp_path / "data" / "live_deals.json").write_text(json.dumps(deals), encoding="utf-8")
    assert len(generate_high_commission_guides(tmp_path)) == 3
    for page in (tmp_path / "compare").glob("*.html"):
        text = page.read_text(encoding="utf-8")
        assert "1,435" not in text and "63% OFF" not in text


def test_customer_alert_only_for_a_confirmed_price():
    def alerts():
        return {"alerts": [{"id": "a1", "asin": "B0CSYYQ82J", "target_price": 1500, "status": "active"}]}
    assert evaluate_price_alerts(alerts(), [_site_deal()], dry_run=True)["triggered_count"] == 0
    assert evaluate_price_alerts(alerts(), [_site_deal(25 * 3600)], dry_run=True)["triggered_count"] == 0
    sent = evaluate_price_alerts(alerts(), [_site_deal(60)], dry_run=True)
    assert sent["triggered_count"] == 1 and "1,435" in sent["triggered"][0]["message"]


def test_ai_feed_and_promo_texts_list_only_confirmed_prices(tmp_path):
    assert _normalize_agent_deals([_site_deal()]) == []
    assert _normalize_agent_deals([_site_deal(60)])[0]["price_inr"] == 1435
    for path in (generate_llms_txt(tmp_path, [_site_deal()]), generate_promo_pack(tmp_path, [_site_deal()])):
        assert "1,435" not in path.read_text(encoding="utf-8")
