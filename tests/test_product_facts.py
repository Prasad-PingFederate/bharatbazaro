from dealbot.price_freshness import facts_html, finalize_price_claims
from dealbot.product_facts import title_facts


def test_facts_come_from_the_title_only():
    facts = title_facts("Prestige 1.8 Litres Electric Kettle (PKOSS 1.8)| 1500W| Stainless Steel")
    assert facts == [{"name": "Capacity", "value": "1.8 Litres"}, {"name": "Power", "value": "1500W"},
                     {"name": "Material", "value": "Stainless Steel"}]
    assert title_facts("Bata Mens Formal Shoes") == [] and title_facts(None) == []


def test_inches_are_a_screen_size_only_for_screens():
    assert title_facts("LG 27 inch Monitor")[0]["name"] == "Screen size"
    assert title_facts("Leader Mountain Cycle (Frame: 18 Inches)") == [{"name": "Size", "value": "18 Inches"}]


def test_card_facts_are_escaped_and_exported():
    assert "<ul" in facts_html({"title": "Kettle 1500W"}) and facts_html({"title": "Shoes"}) == ""
    assert "&quot;" in facts_html({"title": 'Philips 55" TV'})
    deal = finalize_price_claims([{"asin": "B000000001", "title": "Kettle 1500W"}], {})[0]
    assert deal["facts"] == [{"name": "Power", "value": "1500W"}]
