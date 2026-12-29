import json
from pathlib import Path
from unittest.mock import MagicMock

from dealbot.cuelinks_client import (
    DEFAULT_CUELINKS_CHANNEL_ID,
    build_cuelinks_redirect_url,
    convert_url_via_api,
    detect_cuelinks_merchant,
    fetch_cuelinks_deals,
    get_cuelinks_config,
    load_or_seed_campaigns,
    map_cuelinks_offers_to_deals,
    normalize_cuelinks_campaigns,
)
from dealbot.monetizer import detect_store, monetize_url
from dealbot.sources import expand_and_convert_url
from dealbot.ssg_engine import (
    cuelinks_tags,
    render_deal_card_html,
    render_partner_stores_strip_html,
)
from scripts import verify_cuelinks_daily


def test_build_cuelinks_redirect_skips_amazon_and_wraps_non_amazon():
    assert build_cuelinks_redirect_url("https://www.amazon.in/dp/B0BS1QCFHX", cid="12345") is None
    assert build_cuelinks_redirect_url("https://amzn.to/abc", cid="12345") is None
    assert build_cuelinks_redirect_url("https://www.flipkart.com/p/itm123", cid="") is None

    wrapped = build_cuelinks_redirect_url(
        "https://www.myntra.com/shoes/123",
        cid="12345",
        subid="bb_gads_home",
    )
    assert wrapped is not None
    assert wrapped.startswith("https://linksredirect.com/?cid=12345&subid=bb_gads_home&url=")
    assert "myntra.com" in wrapped

    already = "https://clnk.in/abc123"
    assert build_cuelinks_redirect_url(already, cid="12345") == already


def test_convert_url_via_api_uses_token_header_and_skips_amazon():
    mock_session = MagicMock()
    mock_resp = MagicMock(status_code=200)
    mock_resp.json.return_value = {
        "data": {
            "url": "https://www.myntra.com/shoes/123",
            "short_url": "https://clnk.in/xyz99",
            "aff_url": "https://linksredirect.com/?cid=12345",
            "affiliated": True,
        }
    }
    mock_session.post.return_value = mock_resp

    # Never hijacks Amazon
    assert convert_url_via_api("https://www.amazon.in/dp/B0BS1QCFHX", api_key="secret", session=mock_session) is None
    mock_session.post.assert_not_called()

    result = convert_url_via_api(
        "https://www.myntra.com/shoes/123",
        subid="bb_gads_fashion",
        api_key="my-api-key",
        channel_id=DEFAULT_CUELINKS_CHANNEL_ID,
        session=mock_session,
    )
    assert result == "https://clnk.in/xyz99"
    call_kwargs = mock_session.post.call_args.kwargs
    assert call_kwargs["headers"]["Authorization"] == "Token my-api-key"
    assert call_kwargs["json"]["channel_id"] == int(DEFAULT_CUELINKS_CHANNEL_ID)


def test_map_cuelinks_offers_to_deals_filters_amazon_and_maps_multi_merchant():
    offers = [
        {
            "id": 101,
            "campaign_id": 1,
            "title": "Flat 50% Off Running Shoes",
            "description": "End of reason sale",
            "coupon_code": "MYNTRA50",
            "tracking_url": "https://www.myntra.com/shoes",
        },
        {
            "id": 102,
            "campaign_id": 2,
            "title": "Amazon Great Indian Festival",
            "tracking_url": "https://www.amazon.in/deals",
        },
        {
            "id": 103,
            "campaign_id": 3,
            "title": "Up to 40% Off Kitchen Appliances",
            "tracking_url": "https://clnk.in/fkkitchen",
        },
    ]
    campaigns_by_id = {
        1: {"id": 1, "name": "Myntra"},
        2: {"id": 2, "name": "Amazon India"},
        3: {"id": 3, "name": "Flipkart"},
    }
    deals = map_cuelinks_offers_to_deals(offers, campaigns_by_id=campaigns_by_id, pub_id="99999")
    assert len(deals) == 2

    myntra_deal = deals[0]
    assert myntra_deal.retailer == "Myntra"
    assert myntra_deal.category == "fashion"
    assert myntra_deal.discount_percent == 50
    assert myntra_deal.coupon_code == "MYNTRA50"
    assert "linksredirect.com/?cid=99999" in myntra_deal.url

    fk_deal = deals[1]
    assert fk_deal.retailer == "Flipkart"
    assert fk_deal.category == "home"
    assert fk_deal.url == "https://clnk.in/fkkitchen"


def test_fetch_cuelinks_deals_no_key_returns_empty(monkeypatch):
    monkeypatch.delenv("CUELINKS_API_KEY", raising=False)
    assert fetch_cuelinks_deals() == []


def test_monetizer_recognizes_extended_indian_stores(monkeypatch):
    monkeypatch.setenv("CUELINKS_PUB_ID", "77777")
    monkeypatch.delenv("CUELINKS_APPROVED_DOMAINS", raising=False)
    assert detect_store("https://www.reliancedigital.in/tv") == "reliancedigital"
    assert detect_store("https://www.meesho.com/kurta") == "meesho"
    assert detect_store("https://www.lenskart.com/frames") == "lenskart"
    assert detect_store("https://plumgoodness.com/collections/serums") == "plumgoodness"
    assert detect_store("https://www.oppo.com/in/smartphones/") == "oppo"
    assert detect_store("https://ajiogram.ajio.com/") == "ajiogram"
    assert detect_store("https://www.realme.com/in/realme-phones") == "realme"
    assert detect_cuelinks_merchant("https://www.croma.com/ac") == "Croma"
    assert detect_cuelinks_merchant("https://plumgoodness.com/collections/serums") == "Plum Goodness"
    assert detect_cuelinks_merchant("https://www.oppo.com/in/smartphones/") == "Oppo India"
    assert detect_cuelinks_merchant("https://ajiogram.ajio.com/") == "Ajio Gram"

    # Unapproved store (croma.com) stays unmonetized unless explicitly enabled via CUELINKS_APPROVED_DOMAINS.
    res_unapproved = monetize_url("https://www.croma.com/ac", source="web", verdict="deal", allow_unshorten=False)
    assert res_unapproved.store == "croma"
    assert res_unapproved.is_monetized is False

    # Approved store (plumgoodness.com) and env-approved store (croma.com) monetize with cid=77777.
    res_approved = monetize_url("https://plumgoodness.com/collections/serums", source="web", verdict="deal", allow_unshorten=False)
    assert res_approved.store == "plumgoodness"
    assert res_approved.is_monetized is True
    assert "linksredirect.com/?cid=77777" in res_approved.monetized_url

    monkeypatch.setenv("CUELINKS_APPROVED_DOMAINS", "croma.com")
    res = monetize_url("https://www.croma.com/ac", source="web", verdict="deal", allow_unshorten=False)
    assert res.store == "croma"
    assert res.is_monetized is True
    assert "linksredirect.com/?cid=77777" in res.monetized_url


def test_ssg_cuelinks_tags_and_non_amazon_card_url(monkeypatch):
    monkeypatch.setenv("CUELINKS_PUB_ID", "55555")
    monkeypatch.setenv("CUELINKS_CHANNEL_ID", "343988")
    tags = cuelinks_tags()
    assert 'window.BB_CUELINKS_CHANNEL_ID = "343988"' in tags
    assert 'window.BB_CUELINKS_CID = "55555"' in tags
    assert '/cuelinks_loader.js' in tags

    card_html = render_deal_card_html(
        {
            "asin": "cl-myntra-101",
            "retailer": "Myntra",
            "title": "Flat 50% Off Running Shoes",
            "affiliate_url": "https://linksredirect.com/?cid=55555&subid=bb_web&url=https%3A%2F%2Fwww.myntra.com",
            "effective_price": 1499,
            "mrp": 2999,
            "discount_pct": 50,
            "category": "fashion",
        }
    )
    assert "linksredirect.com" in card_html
    assert "amazon.in/s?" not in card_html


def test_normalize_campaigns_and_partner_strip_transparency():
    raw_campaigns = [
        {"id": 2589, "name": "Ajio Gram", "payout": "9.00% / Sale", "epc_7d": "2.40", "cookie_duration": "1 Day", "deeplink_allowed": False, "social_allowed": False, "validation_rate": 46.99, "tracking_url": "https://ajiogram.ajio.com/"},
        {"id": 9568, "name": "Ajio", "payout": "9.00% / Sale", "epc_7d": "4.10", "cookie_duration": "1 Day", "deeplink_allowed": True, "social_allowed": True, "validation_rate": 72.0, "tracking_url": "https://clnk.in/ajio9568"},
        {"id": 7771, "name": "Plum Goodness", "payout": "15.00% / Sale", "epc_7d": "5.20", "category": "beauty", "tracking_url": "https://www.plumgoodness.com/"},
        {"id": 8881, "name": "Amazon India", "payout": "3.17% / Sale", "epc_7d": "9.90", "tracking_url": "https://www.amazon.in/"},
    ]
    normalized = normalize_cuelinks_campaigns(raw_campaigns, pub_id="SIM_CID_999")
    # Amazon excluded so direct Amazon Associates tag stays untouched
    assert len(normalized) == 3
    assert all("amazon" not in c["name"].lower() for c in normalized)
    # Highest EPC sorts first
    assert normalized[0]["name"] == "Plum Goodness"

    strip_beauty = render_partner_stores_strip_html(normalized, page_category="beauty")
    assert "Plum Goodness" in strip_beauty
    assert "15.00% / Sale" in strip_beauty
    assert "linksredirect.com/?cid=SIM_CID_999" in strip_beauty
    assert "Homepage only" in strip_beauty
    assert "Web only" in strip_beauty
    assert "Val: 47%" in strip_beauty
    assert 'rel="sponsored nofollow noopener"' in strip_beauty


def test_keyless_defaults_and_seeded_campaigns_file(monkeypatch, tmp_path):
    monkeypatch.delenv("CUELINKS_PUB_ID", raising=False)
    monkeypatch.delenv("CUELINKS_CHANNEL_ID", raising=False)
    cfg = get_cuelinks_config()
    assert cfg["pub_id"] == "343988"
    assert cfg["channel_id"] == "343988"

    # Missing file falls back safely to 10 verified live-tracking seeds (zero Amazon, zero Flipkart)
    seeded = load_or_seed_campaigns(campaigns_path=tmp_path / "missing.json")
    assert len(seeded) == 10
    assert all("amazon" not in c["name"].lower() for c in seeded)
    assert all("flipkart" not in c["name"].lower() for c in seeded)
    assert all("linksredirect.com/?cid=343988" in c["tracking_url"] for c in seeded)

    # Checked-in data/cuelinks_campaigns.json exists, is valid, has 11 verified stores (incl. promoted Nykaa) & zero Amazon/Flipkart
    live_path = Path(__file__).resolve().parent.parent / "data" / "cuelinks_campaigns.json"
    assert live_path.exists()
    live = json.loads(live_path.read_text(encoding="utf-8"))
    assert len(live) == 11
    names = {c["name"] for c in live}
    assert names == {
        "Tata Cliq",
        "Plum Goodness",
        "Oppo India",
        "RealMe",
        "Ajio Gram",
        "BigRock",
        "boAt",
        "Pepperfry",
        "Firstcry",
        "World of Warships",
        "Nykaa",
    }
    assert all("amazon" not in c["name"].lower() for c in live)
    assert all("flipkart" not in c["name"].lower() for c in live)
    ajio_gram = next(c for c in live if c["name"] == "Ajio Gram")
    assert ajio_gram["deeplink_allowed"] is False
    assert ajio_gram["social_allowed"] is False
    assert ajio_gram["validation_rate"] == 46.99


def test_monetizer_preserves_existing_cuelinks_links_and_unwraps_amazon_wrapper(monkeypatch):
    monkeypatch.delenv("CUELINKS_PUB_ID", raising=False)
    monkeypatch.setenv("AMAZON_TAG", "dammaiprasad-21")

    cl_url = "https://linksredirect.com/?cid=343988&subid=bb_store_plum_7771&url=https%3A%2F%2Fplumgoodness.com%2F"
    res = monetize_url(cl_url, allow_unshorten=True)
    assert res.is_monetized is True
    assert res.monetized_url == cl_url
    assert res.subid == "bb_store_plum_7771"
    assert res.store == "plumgoodness"

    wrapped_amz = "https://linksredirect.com/?cid=343988&subid=bad&url=https%3A%2F%2Fwww.amazon.in%2Fdp%2FB0BS1QCFHX%3Ftag%3Dother-21"
    amz_res = monetize_url(wrapped_amz, allow_unshorten=True)
    assert amz_res.store == "amazon"
    assert amz_res.is_monetized is True
    assert "tag=dammaiprasad-21" in amz_res.monetized_url
    assert "linksredirect.com" not in amz_res.monetized_url

    # Foreign or missing cid= is rewritten to CUELINKS_PUB_ID (default 343988) while keeping subid= and url=
    foreign_url = "https://linksredirect.com/?cid=99999&subid=keep_me&url=https%3A%2F%2Fwww.tatacliq.com%2F"
    fixed_foreign = monetize_url(foreign_url, allow_unshorten=False)
    assert fixed_foreign.is_monetized is True
    assert "cid=343988" in fixed_foreign.monetized_url
    assert "cid=99999" not in fixed_foreign.monetized_url
    assert "subid=keep_me" in fixed_foreign.monetized_url
    assert "tatacliq.com" in fixed_foreign.monetized_url

    missing_cid_url = "https://linksredirect.com/?subid=keep_sub&url=https%3A%2F%2Fplumgoodness.com%2F"
    monkeypatch.setenv("CUELINKS_PUB_ID", "343988")
    fixed_missing = monetize_url(missing_cid_url, allow_unshorten=False)
    assert "cid=343988" in fixed_missing.monetized_url
    assert "subid=keep_sub" in fixed_missing.monetized_url
    assert "plumgoodness.com" in fixed_missing.monetized_url


def test_enforce_cuelinks_cid_rewrites_foreign_and_is_idempotent(monkeypatch):
    from urllib.parse import parse_qsl, urlparse
    from dealbot.monetizer import enforce_cuelinks_cid

    monkeypatch.delenv("CUELINKS_PUB_ID", raising=False)

    def q(u):
        return parse_qsl(urlparse(u).query, keep_blank_values=True)

    # duplicate + case-variant foreign cids collapse to exactly one cid=343988
    dup = "https://www.linksredirect.com/?CID=1&cid=2&subid=hp_hero&url=https%3A%2F%2Fwww.myntra.com%2F"
    fixed = enforce_cuelinks_cid(dup)
    cids = [v for k, v in q(fixed) if k.lower() == "cid"]
    assert cids == ["343988"]
    assert ("subid", "hp_hero") in q(fixed)
    assert ("url", "https://www.myntra.com/") in q(fixed)
    # idempotent
    assert enforce_cuelinks_cid(fixed) == fixed
    ok = "https://linksredirect.com/?cid=343988&subid=x&url=https%3A%2F%2Fa.com%2F"
    assert enforce_cuelinks_cid(ok) == ok
    # non-Cuelinks URLs and cid-less clnk.in short links are untouched
    amz = "https://www.amazon.in/dp/B0BS1QCFHX?tag=dammaiprasad-21&cid=5"
    assert enforce_cuelinks_cid(amz) == amz
    assert enforce_cuelinks_cid("https://clnk.in/abc1") == "https://clnk.in/abc1"
    # wrapper with no url= still gets our cid via monetize_url
    res = monetize_url("https://linksredirect.com/?cid=777&subid=s1", allow_unshorten=False)
    assert "cid=343988" in res.monetized_url and "cid=777" not in res.monetized_url
    assert res.subid == "s1"
    # env override wins
    monkeypatch.setenv("CUELINKS_PUB_ID", "111")
    assert "cid=111" in enforce_cuelinks_cid(ok)


def test_sources_detects_non_amazon_retailers():
    cases = [
        ("https://www.ajio.com/sneakers/789", "Ajio"),
        ("https://ajiogram.ajio.com/", "Ajio Gram"),
        ("https://www.tatacliq.com/p-mp000000012345", "TataCliq"),
        ("https://plumgoodness.com/collections/serums", "Plum Goodness"),
        ("https://www.oppo.com/in/smartphones/", "Oppo India"),
        ("https://www.realme.com/in/realme-phones", "Realme"),
        ("https://www.myntra.com/shoes/456", "Myntra"),
        ("https://www.croma.com/kettle/111", "Croma"),
        ("https://www.nykaa.com/serum/222", "Nykaa"),
    ]
    for url, expected_retailer in cases:
        _, _, retailer = expand_and_convert_url(url)
        assert retailer == expected_retailer, f"{url} -> got {retailer!r}, expected {expected_retailer!r}"


def test_verify_script_markers_keyless_mode_and_promotion(monkeypatch, tmp_path):
    monkeypatch.delenv("CUELINKS_API_KEY", raising=False)
    api = verify_cuelinks_daily.check_api_v3()
    assert api["api_key_configured"] is False
    assert api["mode"] == "keyless_cid_only"
    assert api["ok"] is None

    assert verify_cuelinks_daily.has_explicit_tracking(
        "https://tjzuh.com/g/abc/?subid=20261221cl1&subid2=343988&ulp=https%3A%2F%2Fwww.tatacliq.com%2F", "343988"
    )
    assert verify_cuelinks_daily.has_explicit_tracking(
        "https://plumgoodness.com/?utm_medium=cuelink&utm_source=ap&utm_campaign=affiliate_20261221cl1", "343988"
    )
    assert verify_cuelinks_daily.has_explicit_tracking(
        "https://oppo-in.sjv.io/jW6ZA0?subId1=20261221cl1&sharedid=343988&u=https://www.oppo.com/in/", "343988"
    )
    assert verify_cuelinks_daily.has_explicit_tracking(
        "https://tracking.ajio.business/click?pid=19&offer_id=18&sub3=20261221cl1&sub1=cuelinks_343988", "343988"
    )
    assert not verify_cuelinks_daily.has_explicit_tracking("https://www.flipkart.com/", "343988")
    assert not verify_cuelinks_daily.has_explicit_tracking("https://www.flipkart.com/?utm_source=random", "343988")

    # Auto-promotion is idempotent, never drops existing, never adds Amazon
    camp_file = tmp_path / "cuelinks_campaigns.json"
    camp_file.write_text(json.dumps(load_or_seed_campaigns(campaigns_path=tmp_path / "none.json")), encoding="utf-8")
    promoted_1 = verify_cuelinks_daily.promote_watchlist_to_campaigns(["Myntra", "Amazon", "Tata Cliq"], "343988", camp_file)
    assert promoted_1 == ["Myntra"]
    promoted_2 = verify_cuelinks_daily.promote_watchlist_to_campaigns(["Myntra", "Croma"], "343988", camp_file)
    assert promoted_2 == ["Croma"]
    saved = json.loads(camp_file.read_text(encoding="utf-8"))
    assert len(saved) == 12
    assert all("amazon" not in c["name"].lower() for c in saved)



def test_featured_amazon_probe_counts_placeholders_and_404s(monkeypatch, tmp_path):
    deals = [
        {"asin": "B0AAAAAAA1", "title": "Amazon Deal B0AAAAAAA1"},
        {"asin": "B0BBBBBBB2", "title": "Real Phone", "trending_score": 9},
        {"asin": "B0CCCCCCC3", "title": "Real Shoe", "trending_score": 5},
        {"asin": "B0DDDDDDD4", "title": "Real Bag", "trending_score": 1},
    ]
    src = tmp_path / "live_deals.json"
    src.write_text(json.dumps(deals), encoding="utf-8")
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        r = MagicMock()
        if url.endswith("B0BBBBBBB2"):
            r.status_code, r.text, r.content = 404, "Page Not Found", b"x" * 100
        else:
            r.status_code, r.text, r.content = 200, "ok", b"x" * 30000
        return r

    monkeypatch.setattr(verify_cuelinks_daily.requests, "get", fake_get)
    res = verify_cuelinks_daily.check_featured_amazon_deals(src, sample_size=2, delay_seconds=0)
    assert res["placeholder_titles_count"] == 1
    assert res["probed_count"] == 2
    assert len(calls) == 2  # limit respected, highest trending first
    assert [r["asin"] for r in res["featured_amazon_404s"]] == ["B0BBBBBBB2"]
    assert [r["asin"] for r in res["featured_amazon_live_ok"]] == ["B0CCCCCCC3"]
