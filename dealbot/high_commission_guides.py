"""Generate 3 polished, Google-Ads-ready comparison guides for high-commission niches:
1. /compare/best-ro-water-purifiers-india-2026.html
2. /compare/best-sofas-home-furniture-india-2026.html
3. /compare/best-plum-skincare-beauty-india-2026.html

All Amazon links stay 100% direct with tag=dammaiprasad-21.
Approved Cuelinks partner banners (Pepperfry, Plum Goodness) carry cid=343988,
rel="sponsored nofollow noopener", and clear #ad disclosure.
"""
from __future__ import annotations

import html as html_lib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote_plus

SITE = "https://bharatbazaro.com"
AMAZON_TAG = "dammaiprasad-21"
PEPPERFRY_CL_URL = (
    "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_guide_pepperfry_4406"
    "&url=https%3A%2F%2Fwww.pepperfry.com%2F"
)
PLUM_CL_URL = (
    "https://linksredirect.com/?cid=343988&source=linkkit&subid=bb_guide_plum_7771"
    "&url=https%3A%2F%2Fplumgoodness.com%2F"
)


def _amazon_url(asin: str, subtag: str) -> str:
    return (
        f"https://www.amazon.in/dp/{asin}"
        f"?tag={AMAZON_TAG}&linkCode=ll1&ascsubtag={subtag}"
    )


def _amazon_search_url(words: str, subtag: str, max_price: Optional[int] = None) -> str:
    limit = f"&high-price={max_price}" if max_price else ""
    return f"https://www.amazon.in/s?k={quote_plus(words)}{limit}&tag={AMAZON_TAG}&linkCode=ll2&ascsubtag={subtag}"


def _load_deals_map(root_dir: Path) -> Dict[str, Dict[str, Any]]:
    live = root_dir / "data" / "live_deals.json"
    if not live.exists():
        return {}
    raw = json.loads(live.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        return {}
    return {
        str(d.get("asin") or "").strip().upper(): d
        for d in raw
        if isinstance(d, dict) and d.get("asin")
    }


def _build_guide_configs() -> List[Dict[str, Any]]:
    return [
        {
            "slug": "best-ro-water-purifiers-india-2026",
            "nav_label": "RO Purifiers",
            "title": "Best RO Water Purifiers India 2027 | BharatBazaro",
            "h1": "Best RO water purifiers for home",
            "subtitle": "4 popular models compared by what matters: tank, hot water, minerals and your water type.",
            "accent": "#0e7490",
            "accent_soft": "#e0f2fe",
            "accent_glow": "rgba(14, 116, 144, 0.08)",
            "subtag": "bb-guide-ro",
            "partner_banner": None,
            # Visitors also look for a budget or a brand that is not among the picks (ad search terms, January 2027).
            "find": {
                "search": "water purifier",
                "budgets": [5000, 10000, 15000],
                "brands": ["Aquaguard", "Havells", "Pureit", "AO Smith", "Native", "Kent"],
                "all_label": "All water purifiers on Amazon",
            },
            # Facts below stand in the product titles on Amazon. Do not add claims that we cannot check.
            "products": [
                {
                    "asin": "B0H2F9KKP9",
                    "short_name": "Aquaguard Aspire Blaze",
                    "need": "Instant hot water",
                    "facts": ["RO + UV", "10 stages", "2 steel tanks"],
                    "why": "Hot and normal drinking water from one machine. Handy for tea, coffee and instant food.",
                    "pros": ["Instant hot water, no kettle needed", "Two stainless steel tanks", "Copper and alkaline boost"],
                    "cons": ["Heating water uses extra electricity", "The tank size is not in the title: check it on Amazon"],
                },
                {
                    "asin": "B0CKVLCMJZ",
                    "short_name": "Havells Delite Kop'ere",
                    "need": "Steel tank",
                    "facts": ["RO + UV", "7 stages", "6.5 L steel tank"],
                    "why": "Stores water in stainless steel and adds copper, zinc and minerals back after RO.",
                    "pros": ["6.5 L stainless steel tank", "Adds copper, zinc and minerals", "pH balance after RO"],
                    "cons": ["No hot water"],
                },
                {
                    "asin": "B0F8QC2Z7C",
                    "short_name": "Havells Aquas Neo",
                    "need": "Saves water",
                    "facts": ["RO + UF", "7 stages", "7 L tank"],
                    "why": "RO purifiers waste some water. The seller promises significant water savings with this one.",
                    "pros": ["Significant water savings, says the seller", "Adds magnesium", "BIS approved, says the seller"],
                    "cons": ["No UV lamp, only RO and UF", "No hot water"],
                },
                {
                    "asin": "B098ZPRGGZ",
                    "short_name": "Ewer 12 Stage RO",
                    "need": "Big tank",
                    "facts": ["RO + UV + UF", "12 stages", "12 L tank"],
                    "why": "The largest tank of the four, with a TDS controller to adjust the taste.",
                    "pros": ["12 L tank, good for bigger families", "TDS controller", "Mineral cartridge"],
                    "cons": ["Less known brand: ask about service in your area first", "No hot water"],
                },
            ],
            "compare_heads": ["Aquaguard Blaze", "Havells Delite", "Havells Aquas", "Ewer 12"],
            "compare_rows": [
                ("Cleaning", ["RO+UV", "RO+UV", "RO+UF", "RO+UV +UF"]),
                ("Stages", ["10", "7", "7", "12"]),
                ("Tank", ["2 tanks", "6.5 L", "7 L", "12 L"]),
                ("Steel tank", ["yes", "yes", "", ""]),
                ("Hot water", ["yes", "", "", ""]),
                ("Minerals", ["yes", "yes", "yes", "yes"]),
                ("TDS control", ["", "", "", "yes"]),
            ],
            "guide_title": "What does your water need?",
            "guide_lead": "Measure the TDS of your water. It shows how much is dissolved in it.",
            "guide_rows": [
                ("TDS below 200", "RO is often not needed. A UV or UF purifier may be enough, and it wastes hardly any water."),
                ("TDS 200 to 500", "RO is optional. Choose it if your water tastes salty or leaves white marks."),
                ("TDS above 500", "Choose RO. This is common with borewell and tanker water."),
            ],
            "goes_with": [
                {"search": "tds meter for drinking water", "short_name": "TDS meter", "why": "Shows in seconds if you need RO at all"},
                {"asin": "B0B176J8V5", "short_name": "Pigeon steel bottles, 2 x 900 ml", "why": "Take your clean water with you"},
                {"asin": "B01N0U17R4", "short_name": "Prestige kettle, 1.8 L", "why": "Hot water, if your purifier has none"},
                {"asin": "B0C85T9PXW", "short_name": "Milton lunch box with steel bottle", "why": "For office, with a 750 ml bottle"},
            ],
            "more_guides": [
                ("Geysers", "/compare/best-water-heaters-geysers-india-2026.html"),
                ("Mixer grinders", "/compare/best-mixer-grinders-kitchen-appliances-india.html"),
                ("All buying guides", "/compare/index.html"),
            ],
            "buying_points": [
                ("RO, UV or UF?", "RO removes dissolved salts, so it helps with hard or salty water. UV kills germs. UF filters out fine dirt and many germs, but not salts."),
                ("Choose the right tank size", "6 to 7 litres suits most small families. For more people, or if the power often goes out, look for 10 litres or more."),
                ("Ask about the yearly filter cost", "Filters and the RO membrane must be replaced regularly. Ask the brand for the yearly cost before you buy. A cheap purifier can cost more over time."),
                ("Check service in your area", "Enter your PIN code on Amazon to see delivery and installation. Then check that the brand has a service centre near you."),
            ],
            "faqs": [
                ("Which purifier is best for borewell water?", "Measure the TDS first. Above 500, choose an RO model. The sellers of the Havells Delite Kop'ere and the Havells Aquas Neo list borewell and tanker water as suitable. The Ewer has a TDS controller."),
                ("What is a good TDS level for drinking water?", "The Indian drinking water standard (IS 10500) gives 500 mg per litre as the acceptable limit. Very low TDS is not automatically better: the water can taste flat."),
                ("How often do I need to replace the filters?", "It depends on your water and how much you use. Many purifiers have a filter change alert. The brand's manual gives the exact time for your model."),
                ("Why do you not show prices here?", "Prices on Amazon can change several times a day. The button takes you to today's real price."),
            ],
        },
        {
            "slug": "best-sofas-home-furniture-india-2026",
            "nav_label": "Sofas & Furniture",
            "title": "Best Sofas & Furniture Deals India 2027 | BharatBazaro",
            "h1": "Best sofas and furniture for home",
            "subtitle": "A sofa, a king size bed, a study desk and an office chair, with the facts you need before ordering.",
            "accent": "#92400e",
            "accent_soft": "#fef3c7",
            "accent_glow": "rgba(146, 64, 14, 0.07)",
            "subtag": "bb-guide-sofa",
            "partner_banner": {
                "kicker": "#ad · Furniture partner",
                "title": "More choice on Pepperfry",
                "desc": "Sofas, recliners, beds and study tables in more sizes and fabrics.",
                "cta": "See Pepperfry furniture",
                "url": PEPPERFRY_CL_URL,
            },
            "products": [
                {
                    "asin": "B0BRNCBF1Y",
                    "short_name": "AMATA Marino 3 Seater Sofa",
                    "need": "Living room",
                    "facts": ["3 seater", "Suede velvet", "3 year warranty"],
                    "why": "Ocean blue velvet sofa with two cushions, so the set looks complete from day one.",
                    "pros": ["Two cushions included", "3 year warranty, says the seller"],
                    "cons": ["Velvet shows dust and pet hair: vacuum it gently"],
                },
                {
                    "asin": "B0GWTFHKQZ",
                    "short_name": "King Size Solid Wood Bed",
                    "need": "Bedroom",
                    "facts": ["King size", "Solid wood", "78 x 72 inches"],
                    "why": "Simple, modern double bed in a walnut finish. Fits a standard 78 x 72 inch mattress.",
                    "pros": ["Solid wood", "Walnut finish suits most rooms"],
                    "cons": ["Heavy: check your door and lift first", "The title does not mention a mattress or storage"],
                },
                {
                    "asin": "B0D4LR117P",
                    "short_name": "Study Desk with 8 Shelves",
                    "need": "Study and work",
                    "facts": ["122 x 61 cm", "8 shelves", "Engineered wood"],
                    "why": "Desk and book shelf in one, so books and files stay off the table.",
                    "pros": ["8 shelves built in", "Wide 122 cm top"],
                    "cons": ["138 cm high: measure your wall first", "Engineered wood: keep it dry"],
                },
                {
                    "asin": "B0DWFP38DG",
                    "short_name": "Da URBAN Dysen Office Chair",
                    "need": "Office chair",
                    "facts": ["Mesh back", "Mid back", "1 year warranty"],
                    "why": "The mesh back lets air through, which helps in Indian summers.",
                    "pros": ["Tilt lock", "1 year warranty"],
                    "cons": ["Mid back: no head support"],
                },
            ],
            "guide_title": "Measure before you order",
            "guide_lead": "Size is the easiest thing to get wrong. Two minutes with a tape saves a lot of trouble.",
            "guide_rows": [
                ("Sofa", "Measure your door, lift and stairs as well as the room. A 3 seater must fit through all of them."),
                ("Bed", "A king size bed of 78 x 72 inches is about 198 x 183 cm. Leave space to walk on both sides."),
                ("Desk", "Keep about 75 cm free behind the desk so the chair can move."),
                ("Chair", "Your feet should be flat on the floor. Check the seat height on the product page."),
            ],
            "goes_with": [
                {"asin": "B0F2MYGF8M", "short_name": "Crompton rechargeable table lamp", "why": "For the study desk, works without a cable"},
                {"asin": "B0CKZGGRT4", "short_name": "Zebronics laptop stand", "why": "Raises the screen, better for your neck"},
                {"asin": "B0D4QWY4S4", "short_name": "CareFoam orthopedic pillow", "why": "For the new bed"},
                {"asin": "B0GW8LX7S8", "short_name": "LED writing board with pen", "why": "Notes and to-do lists on the desk"},
            ],
            "more_guides": [
                ("RO purifiers", "/compare/best-ro-water-purifiers-india-2026.html"),
                ("Room heaters and blankets", "/compare/best-winter-room-heaters-blankets-india-2026.html"),
                ("All buying guides", "/compare/index.html"),
            ],
            "buying_points": [
                ("Choose the fabric for your home", "Velvet looks rich but shows dust. Woven fabric is easier to clean with children or pets."),
                ("Know your wood", "Solid wood is strong and heavy. Engineered wood is lighter and cheaper, but water damages it."),
                ("Ask about assembly", "Check on the product page if someone comes to assemble it, and if that costs extra."),
                ("Read the return rules", "Big items can have different return rules. Check them before you pay."),
            ],
            "faqs": [
                ("Which sofa fabric is easiest to clean?", "Tightly woven fabric is usually easier than velvet. Look for removable, washable covers if you have children or pets."),
                ("Is solid wood better than engineered wood?", "Solid wood usually lasts longer and can be repaired. Engineered wood costs less and is fine for dry rooms and light use."),
                ("Why do you not show prices here?", "Prices on Amazon can change several times a day. The button takes you to today's real price."),
            ],
        },
        {
            "slug": "best-plum-skincare-beauty-india-2026",
            "nav_label": "Skincare & Beauty",
            "title": "Best Plum Skincare & Beauty Picks 2027 | BharatBazaro",
            "h1": "Best skincare and beauty picks",
            "subtitle": "Serum, face wash, body lotion and perfume gift sets, sorted by what you need.",
            "accent": "#a21caf",
            "accent_soft": "#fae8ff",
            "accent_glow": "rgba(162, 28, 175, 0.07)",
            "subtag": "bb-guide-beauty",
            "partner_banner": {
                "kicker": "#ad · Beauty partner",
                "title": "Plum Goodness official store",
                "desc": "Vegan skincare: vitamin C serums, niacinamide and the green tea range for oily skin.",
                "cta": "Shop Plum Goodness",
                "url": PLUM_CL_URL,
            },
            "products": [
                {
                    "asin": "B0CQP46F1H",
                    "short_name": "L'Oreal Paris serum set",
                    "need": "Dry skin",
                    "facts": ["Face serum", "Hyaluronic acid", "Lightweight"],
                    "why": "Hyaluronic acid holds water in the skin. Put it on slightly damp skin, then add a cream.",
                    "pros": ["Lightweight", "Easy to use under a cream"],
                    "cons": ["The photo shows two bottles: check on Amazon what is included", "Use a cream on top"],
                },
                {
                    "asin": "B094RYJQ1K",
                    "short_name": "Garnier Vitamin C Face Wash",
                    "need": "Daily face wash",
                    "facts": ["Pack of 2", "150 g", "Vitamin C"],
                    "why": "A daily cleanser for women and men. The seller says it suits all skin types.",
                    "pros": ["Pack of 2", "For women and men"],
                    "cons": ["Very dry skin may prefer a milder wash"],
                },
                {
                    "asin": "B0HG97GN9R",
                    "short_name": "Cetaphil Baby Cleansing Bar",
                    "need": "Baby skin",
                    "facts": ["3 x 100 g", "Shea butter", "Hypoallergenic"],
                    "why": "Mild bar for babies and newborns, with shea butter, avocado oil and olive oil.",
                    "pros": ["Made for babies", "Pack of 3"],
                    "cons": ["Ask your doctor first if your baby has a skin problem"],
                },
                {
                    "asin": "B0GWMLDVJF",
                    "short_name": "Dove Pro-Ceramide Body Lotion",
                    "need": "Winter body care",
                    "facts": ["240 ml", "Ceramides", "Non-sticky"],
                    "why": "Body serum lotion for smooth skin. Best right after a bath, while skin is still damp.",
                    "pros": ["Lightweight and non-sticky, says the seller"],
                    "cons": ["For the body, not for the face"],
                },
                {
                    "asin": "B0D6NF542S",
                    "short_name": "Bombae Scentsutra Perfume Set",
                    "need": "Gift for women",
                    "facts": ["3 x 30 ml", "Gift set"],
                    "why": "Three perfumes in one set. Good when you do not know which scent she likes.",
                    "pros": ["Three different scents", "Small bottles fit in a handbag"],
                    "cons": ["Scent is personal: read the reviews first"],
                },
                {
                    "asin": "B0CMQMBNBC",
                    "short_name": "Beardo Perfume Gift Set",
                    "need": "Gift for men",
                    "facts": ["4 x 20 ml", "Gift set"],
                    "why": "Whisky Smoke, Godfather, Mariner and Don in one box.",
                    "pros": ["Four scents to try", "Small bottles for travel"],
                    "cons": ["Strong scents: one or two sprays are enough"],
                },
            ],
            "guide_title": "What does your skin need?",
            "guide_lead": "You do not need ten products. Start with three: face wash, cream and sunscreen.",
            "guide_rows": [
                ("Dry skin", "Mild face wash, a serum with hyaluronic acid, then a rich cream."),
                ("Oily skin", "Gentle face wash twice a day and a light, oil-free cream. Niacinamide can help."),
                ("Sensitive skin", "Fewer products, without perfume. Test each new product on a small spot for 24 hours."),
                ("Every skin", "Sunscreen with SPF 30 or more every morning, also in winter."),
            ],
            "goes_with": [
                {"asin": "B0F2MYJNCG", "short_name": "Himalaya sunscreen SPF 50", "why": "The last step every morning"},
                {"asin": "B0GHXYQ318", "short_name": "Cetaphil lotion, 59 ml", "why": "For face and body, small travel size"},
                {"asin": "B07KY9BR2P", "short_name": "Maybelline matte liquid lipstick", "why": "Shade 118 Dancer"},
                {"asin": "B011C1B2XY", "short_name": "Himalaya neem and turmeric soap", "why": "Pack of 4 for the family"},
            ],
            "more_guides": [
                ("RO purifiers", "/compare/best-ro-water-purifiers-india-2026.html"),
                ("Gifts under ₹1,000", "/compare/best-secret-santa-christmas-gifts-under-500-1000-india.html"),
                ("All buying guides", "/compare/index.html"),
            ],
            "buying_points": [
                ("Test it first", "Put a little on your inner arm and wait 24 hours before you use a new product on your face."),
                ("One new product at a time", "Then you know which one helps and which one does not suit you."),
                ("Check the date and the seller", "Look at the expiry date when it arrives, and buy from the brand or a well rated seller."),
                ("Give it time", "Most skincare needs several weeks. If your skin burns or gets red, stop and ask a doctor."),
            ],
            "faqs": [
                ("In which order do I use skincare products?", "From thin to thick: face wash, serum, cream. In the morning, sunscreen comes last."),
                ("Can I use vitamin C and hyaluronic acid together?", "Yes, most people can. Use vitamin C first, then hyaluronic acid, then a cream. Start slowly if your skin is sensitive."),
                ("Why do you not show prices here?", "Prices on Amazon can change several times a day. The button takes you to today's real price."),
            ],
        },
    ]


def _render_picks_body(cfg: Dict[str, Any], enriched: List[Dict[str, Any]], deals_map: Dict[str, Dict[str, Any]],
                       buying_cards: str, faq_html: str, today_human: str) -> Tuple[str, str]:
    """Page body and the button bar for phones, with the products first. Made for phones: photo, facts and button without scrolling far."""
    esc = html_lib.escape

    def amazon_link(url: str, css: str, label: str) -> str:
        return f'<a href="{esc(url, quote=True)}" target="_blank" rel="sponsored nofollow noopener" class="{css}">{label}</a>'

    find = cfg.get("find")
    bar = ""
    if find:
        sub = f"{cfg['subtag']}-find"
        budgets = "".join(
            amazon_link(_amazon_search_url(find["search"], sub, b), "pk-find-budget", f"Under ₹{b:,}") for b in find["budgets"]
        )
        brands = "".join(
            amazon_link(_amazon_search_url(f"{b} {find['search']}".lower(), sub), "pk-find-brand", f"{esc(b)}") for b in find["brands"]
        )
        chooser = f"""<nav class="pk-find" aria-labelledby="pk-find-h">
        <h2 id="pk-find-h">Find yours on Amazon</h2>
        <div>{budgets}</div>
        <div class="pk-find-brands">{brands}</div>
      </nav>"""
        bar_url = _amazon_search_url(find["search"], f"{cfg['subtag']}-bar")
        bar = f'<div class="bar pk-bar">{amazon_link(bar_url, "pk-btn", esc(find["all_label"]))}</div>'
    else:
        needs = "".join(f'<a href="#p-{it["asin"]}">{esc(it["need"])}</a>' for it in enriched)
        chooser = f'<nav class="pk-needs" aria-label="Choose by what you need">{needs}</nav>'
    picks = "".join(
        f"""
      <article class="pk-card" id="p-{it['asin']}">
        <span class="pk-need">{esc(it['need'])}</span>
        <a href="{esc(it['amz_url'], quote=True)}" target="_blank" rel="sponsored nofollow noopener" class="pk-img" tabindex="-1" aria-hidden="true"><img src="{esc(it['img'], quote=True)}" alt="{esc(it['short_name'])}" width="220" height="220" {'fetchpriority="high"' if i < 2 else 'loading="lazy"'} decoding="async" onerror="this.onerror=null;this.src='/fallback-deal.svg';"></a>
        <div class="pk-text">
          <h2>{amazon_link(it['amz_url'], 'pk-name', esc(it['short_name']))}</h2>
          <ul class="pk-facts">{''.join(f'<li>{esc(f)}</li>' for f in it['facts'])}</ul>
          <p>{esc(it['why'])}</p>
        </div>
        {amazon_link(it['amz_url'], 'pk-btn', "See price on Amazon")}
        <details class="pk-more">
          <summary>Good points and limits</summary>
          <ul class="pk-pros">{''.join(f'<li>{esc(x)}</li>' for x in it['pros'])}</ul>
          <ul class="pk-cons">{''.join(f'<li>{esc(x)}</li>' for x in it['cons'])}</ul>
          <a href="{it['history_url']}">Price history</a>
        </details>
      </article>"""
        for i, it in enumerate(enriched)
    )

    def cell(value: str) -> str:
        if value == "yes":
            return '<td class="is-yes"><span aria-hidden="true">✓</span><span class="sr">Yes</span></td>'
        return f"<td>{esc(value)}</td>" if value else '<td class="is-no"><span aria-hidden="true">–</span><span class="sr">Not mentioned</span></td>'

    table = ""
    if cfg.get("compare_rows"):
        heads = "".join(f'<th scope="col">{esc(h)}</th>' for h in cfg["compare_heads"])
        rows = "".join(f'<tr><th scope="row">{esc(name)}</th>{"".join(cell(v) for v in values)}</tr>' for name, values in cfg["compare_rows"])
        links = "".join(f'<td>{amazon_link(it["amz_url"], "pk-tlink", "Price")}</td>' for it in enriched)
        table = f"""<h2 class="hc-section-h">Compare at a glance</h2>
    <table class="pk-table">
      <thead><tr><td></td>{heads}</tr></thead>
      <tbody>{rows}<tr><th scope="row">Amazon</th>{links}</tr></tbody>
    </table>
"""

    water = "".join(f"<li><strong>{esc(level)}</strong><span>{esc(text)}</span></li>" for level, text in cfg["guide_rows"])

    dash = ' "–" means the title does not mention it.' if table else ""
    partner = ""
    pb = cfg.get("partner_banner")
    if pb:
        partner = f"""<aside class="hc-partner" aria-label="Partner store">
      <div class="hc-partner-text"><span class="hc-partner-kicker">{esc(pb['kicker'])}</span>
        <h2 class="hc-partner-title">{esc(pb['title'])}</h2><p class="hc-partner-desc">{esc(pb['desc'])}</p></div>
      <a href="{esc(pb['url'], quote=True)}" target="_blank" rel="sponsored nofollow noopener" data-bb-cuelinks="1" class="hc-partner-btn">{esc(pb['cta'])}</a>
    </aside>
    """

    extras = []
    for g in cfg["goes_with"]:
        if g.get("search"):
            url = _amazon_search_url(g["search"], f"{cfg['subtag']}-extra")
            img = ""
        else:
            src = str(deals_map.get(g["asin"], {}).get("image_url") or "")
            if not src or "/images/P/" in src:
                continue  # no longer in our list
            url = _amazon_url(g["asin"], f"{cfg['subtag']}-extra")
            img = f'<img src="{esc(src, quote=True)}" alt="" width="96" height="96" loading="lazy" decoding="async">'
        inner = f'{img}<strong>{esc(g["short_name"])}</strong><span>{esc(g["why"])}</span><em>See on Amazon</em>'
        extras.append(amazon_link(url, "pk-extra", inner))
    guides = "".join(f'<a href="{url}">{esc(name)}</a>' for name, url in cfg["more_guides"])

    return f"""
    <section class="pk-hero">
      <h1>{esc(cfg['h1'])}</h1>
      <p>{esc(cfg['subtitle'])}</p>
      {chooser}
    </section>

    <section class="pk-grid{' is-three' if len(enriched) % 4 else ''}" aria-label="Products">{picks}
    </section>

{partner}{table}<p class="pk-note">Facts come from the product titles on Amazon.{dash} Please check the product page before you buy. Updated {today_human}.</p>

    <h2 class="hc-section-h">{esc(cfg['guide_title'])}</h2>
    <p class="pk-lead">{esc(cfg['guide_lead'])}</p>
    <ul class="pk-water">{water}</ul>

    <h2 class="hc-section-h">Goes well with it</h2>
    <section class="pk-extras" aria-label="Useful extras">{''.join(extras)}</section>

    <h2 class="hc-section-h">Before you buy</h2>
    <section class="hc-tips" aria-label="Buying tips">
      {buying_cards}
    </section>

    <h2 class="hc-section-h">Questions and answers</h2>
    <section class="hc-faq" aria-label="Questions and answers">
      {faq_html}
    </section>

    <nav class="pk-needs pk-guides" aria-label="More buying guides">{guides}</nav>""", bar


# Light colours and the product-first layout. Text contrast is at least 4.5:1 (WCAG AA).
PICKS_CSS = """
    :root {
      --surface: #fff; --surface-2: #f2f7f7; --muted: #4d6367; --body: #12272b; --accent: #0a6474; --accent-soft: #fff4d6; --green: #15803d;
    }
    .guide main { padding-bottom: 12px; }
    .hc-partner { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 14px; background: var(--accent-soft); border-radius: 18px; padding: 20px; margin: 20px 0; }
    .hc-partner-btn { padding: 13px 20px; border-radius: 12px; background: var(--accent); color: #fff; font-weight: 700; text-decoration: none; }
    .hc-section-h { margin: 36px 0 14px; }
    .hc-tips { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 14px; }
    .hc-tip-card { border: 1px solid var(--line); border-radius: 14px; padding: 16px; }
    .hc-tip-num { display: none; }
    .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
    .pk-hero p, .pk-lead { margin: 0 0 12px; color: var(--body); line-height: 1.5; }
    .pk-needs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
    .pk-needs a { padding: 8px 14px; border-radius: 999px; background: var(--accent-soft); color: var(--accent); font-weight: 700; font-size: 0.88rem; text-decoration: none; }
    .pk-guides { margin: 32px 0 0; }
    .pk-find { margin-bottom: 16px; }
    .pk-find h2 { font-size: 0.95rem; margin: 0 0 8px; }
    .pk-find div { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }
    .pk-find a { padding: 10px 14px; border-radius: 10px; border: 1px solid var(--accent); color: var(--accent); background: var(--surface); font-weight: 700; font-size: 0.88rem; text-decoration: none; white-space: nowrap; }
    .pk-find a.pk-find-budget { background: var(--accent); color: #fff; }
    .pk-name { text-decoration: none; }
    .pk-name:hover { text-decoration: underline; }
    .pk-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
    .pk-card { position: relative; display: flex; flex-direction: column; gap: 10px; padding: 16px; background: var(--surface); border: 1px solid var(--line); border-radius: 16px; scroll-margin-top: 70px; }
    .pk-card:target { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent); }
    .pk-need { align-self: flex-start; padding: 4px 10px; border-radius: 999px; background: #dcfce7; color: #166534; font-weight: 700; font-size: 0.78rem; }
    .pk-img { display: flex; align-items: center; justify-content: center; height: 190px; }
    .pk-img img { max-width: 100%; height: 100%; object-fit: contain; }
    .pk-text { flex: 1; }
    .pk-text h2 { font-size: 1.08rem; margin: 0 0 8px; line-height: 1.3; }
    .pk-text p { margin: 8px 0 0; font-size: 0.88rem; line-height: 1.5; color: var(--body); }
    .pk-facts { display: flex; flex-wrap: wrap; gap: 5px; margin: 0; padding: 0; list-style: none; }
    .pk-facts li { padding: 3px 8px; border-radius: 6px; background: var(--surface-2); font-size: 0.78rem; font-weight: 600; }
    .pk-btn { display: block; padding: 13px 10px; border-radius: 10px; background: var(--gold); color: #231a00; font-weight: 700; font-size: 0.92rem; text-align: center; text-decoration: none; }
    .pk-btn:hover { background: #ffc53d; }
    .pk-more { font-size: 0.85rem; color: var(--body); }
    .pk-more summary { cursor: pointer; padding: 13px 0; font-weight: 600; color: var(--accent); }
    .pk-more ul { margin: 6px 0; padding: 0; list-style: none; line-height: 1.6; }
    .pk-pros li::before { content: "✓ "; color: var(--green); font-weight: 800; }
    .pk-cons li::before { content: "! "; color: var(--pink); font-weight: 800; }
    .pk-table { width: 100%; border-collapse: collapse; table-layout: fixed; background: var(--surface); border: 1px solid var(--line); font-size: 0.92rem; }
    .pk-table th, .pk-table td { padding: 11px 6px; border-bottom: 1px solid var(--line); text-align: center; overflow-wrap: break-word; }
    .pk-table tbody th { text-align: left; padding-left: 10px; color: var(--muted); font-weight: 600; }
    .pk-table thead { background: var(--surface-2); }
    .is-yes { color: var(--green); font-weight: 800; }
    .is-no { color: var(--muted); }
    .pk-tlink { color: var(--pink); font-weight: 700; white-space: nowrap; }
    .pk-note { margin: 8px 0 0; font-size: 0.8rem; color: var(--muted); line-height: 1.5; }
    .pk-water { display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }
    .pk-water li { display: flex; gap: 14px; align-items: center; padding: 14px; background: var(--surface); border: 1px solid var(--line); border-left: 5px solid var(--accent); border-radius: 10px; line-height: 1.5; }
    .pk-water strong { flex: 0 0 84px; }
    .pk-water span { color: var(--body); font-size: 0.92rem; }
    .pk-extras { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
    .pk-extra { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 14px 10px; background: var(--surface); border: 1px solid var(--line); border-radius: 14px; text-align: center; text-decoration: none; }
    .pk-extra img { width: 96px; height: 96px; object-fit: contain; }
    .pk-extra strong { font-size: 0.9rem; line-height: 1.3; }
    .pk-extra span:not(.pk-xicon) { font-size: 0.8rem; color: var(--body); line-height: 1.4; }
    .pk-extra em { margin-top: auto; font-style: normal; font-weight: 700; font-size: 0.85rem; color: var(--pink); }
    .pk-grid.is-three { grid-template-columns: repeat(3, 1fr); }
    @media (max-width: 1000px) { .pk-grid, .pk-grid.is-three { grid-template-columns: 1fr 1fr; } }
    @media (max-width: 640px) {
      .pk-hero p { font-size: 0.92rem; margin-bottom: 10px; }
      .pk-needs { gap: 6px; margin-bottom: 12px; }
      .pk-find { margin-bottom: 12px; }
      .pk-find div { gap: 6px; }
      .pk-find a { padding: 9px 10px; font-size: 0.8rem; }
      .pk-find .pk-find-budget { flex: 1; padding: 9px 2px; font-size: 0.78rem; text-align: center; }
      .pk-find .pk-find-brands { flex-wrap: nowrap; overflow-x: auto; margin-right: -14px; padding-right: 14px; scrollbar-width: none; }
      .pk-needs a { padding: 8px 11px; font-size: 0.8rem; }
      .pk-grid, .pk-grid.is-three { grid-template-columns: 1fr; gap: 12px; }
      .pk-card { display: grid; grid-template-columns: 112px 1fr; gap: 10px 14px; padding: 12px; }
      .pk-need { position: absolute; top: 10px; left: 10px; z-index: 1; font-size: 0.7rem; }
      .pk-img { height: 132px; padding-top: 22px; }
      .pk-btn, .pk-more { grid-column: 1 / -1; }
      .pk-text p { font-size: 0.84rem; }
      .pk-table { font-size: 0.76rem; }
      .pk-table th, .pk-table td { padding: 10px 3px; }
      .pk-table tbody th { padding-left: 7px; }
      .pk-extras { grid-template-columns: 1fr 1fr; }
    }
"""


# Visitors from a Google ad get their own sub-tag, so their Amazon clicks can be told apart. Nothing from the URL is used.
AD_VISITOR_JS = """<script>
if (/[?&](gclid|gbraid|wbraid)=/.test(location.search)) {
  document.querySelectorAll('a[href*="ascsubtag=bb-guide-"]').forEach(function (a) {
    a.href = a.href.replace('ascsubtag=bb-guide-', 'ascsubtag=bb-gads-');
  });
}
</script>"""


def _render_guide_html(
    cfg: Dict[str, Any],
    deals_map: Dict[str, Dict[str, Any]],
    all_cfgs: List[Dict[str, Any]],
    today_human: str,
    today_iso: str,
) -> str:
    from dealbot import shop_design as shop
    from dealbot.ssg_engine import analytics_tags, json_for_script, speculation_rules_tag

    slug = cfg["slug"]
    canonical = f"{SITE}/compare/{slug}.html"
    subtag = cfg["subtag"]

    # Enrich products from live_deals.json
    enriched: List[Dict[str, Any]] = []
    for p in cfg["products"]:
        asin = p["asin"].upper()
        d = deals_map.get(asin, {})
        # These pages are not rebuilt every day, so they never show a price: it would soon be wrong.
        raw_img = str(d.get("image_url") or d.get("image") or "")
        img = raw_img if (raw_img and "/images/P/" not in raw_img) else "/fallback-deal.svg"
        enriched.append(
            {
                **p,
                "asin": asin,
                "img": img,
                "amz_url": _amazon_url(asin, subtag),
                "history_url": f"/deal/{asin}.html",
            }
        )

    # Buying guide cards
    buying_cards = "\n".join(
        f'<div class="hc-tip-card"><span class="hc-tip-num">0{i}</span><h3>{html_lib.escape(h)}</h3><p>{html_lib.escape(body)}</p></div>'
        for i, (h, body) in enumerate(cfg["buying_points"], 1)
    )

    # FAQ HTML + schema
    faq_html = "\n".join(
        f'<details class="hc-faq-item"{" open" if i == 0 else ""}>'
        f'<summary>{html_lib.escape(q)}</summary>'
        f'<p>{html_lib.escape(a)}</p>'
        f'</details>'
        for i, (q, a) in enumerate(cfg["faqs"])
    )

    body, bar = _render_picks_body(cfg, enriched, deals_map, buying_cards, faq_html, today_human)

    schema_obj = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": cfg["title"],
                "description": cfg["subtitle"],
                "datePublished": today_iso,
                "dateModified": today_iso,
                "author": {"@type": "Organization", "name": "BharatBazaro"},
                "publisher": {"@type": "Organization", "name": "BharatBazaro", "url": SITE},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
                    {"@type": "ListItem", "position": 2, "name": cfg["h1"], "item": canonical},
                ],
            },
            {
                "@type": "ItemList",
                "name": cfg["h1"],
                "numberOfItems": len(enriched),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i,
                        "name": it["short_name"],
                        "url": f"{SITE}{it['history_url']}",
                    }
                    for i, it in enumerate(enriched, 1)
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in cfg["faqs"]
                ],
            },
        ],
    }
    schema_json = json_for_script(schema_obj)

    head = f"""<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html_lib.escape(cfg['title'])}</title>
  <meta name="description" content="{html_lib.escape(cfg['subtitle'])}">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  <meta name="geo.region" content="IN">
  <link rel="canonical" href="{canonical}">
  <link rel="alternate" hreflang="en-IN" href="{canonical}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">
  <link rel="alternate" type="application/rss+xml" title="BharatBazaro Live Deals RSS" href="{SITE}/feed.xml">
  <link rel="alternate" type="text/plain" title="BharatBazaro LLM Catalog" href="{SITE}/llms.txt">
  {analytics_tags()}
  <meta property="og:type" content="article">
  <meta property="og:locale" content="en_IN">
  <meta property="og:site_name" content="BharatBazaro">
  <meta property="og:url" content="{canonical}">
  <meta property="og:title" content="{html_lib.escape(cfg['title'])}">
  <meta property="og:description" content="{html_lib.escape(cfg['subtitle'])}">
  <meta property="og:image" content="{SITE}/og-banner.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html_lib.escape(cfg['title'])}">
  <meta name="twitter:description" content="{html_lib.escape(cfg['subtitle'])}">
  <meta name="twitter:image" content="{SITE}/og-banner.png">
  <link rel="icon" href="/favicon.ico" sizes="48x48">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <script type="application/ld+json">{schema_json}</script>
  {speculation_rules_tag()}
  <link rel="stylesheet" href="/style.css">
  <style>{PICKS_CSS}</style>
</head>"""
    return shop._page(head, (
        f'{shop.header()}{shop.DISCLOSURE}<main id="main" class="wrap">'
        f'<nav class="crumbs" aria-label="You are here"><a href="/">Home</a> / <a href="/compare/index.html">Comparisons</a> / '
        f'{html_lib.escape(cfg["nav_label"])}</nav>{body}</main>{bar}{shop.footer()}{AD_VISITOR_JS}'
    ), "guide")


def generate_high_commission_guides(root_dir: Optional[Path] = None) -> List[str]:
    base = root_dir or Path(__file__).resolve().parent.parent
    deals_map = _load_deals_map(base)
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    today_human = now.strftime("%d %B %Y")
    today_iso = now.strftime("%Y-%m-%d")

    cfgs = _build_guide_configs()
    out_dir = base / "compare"
    out_dir.mkdir(parents=True, exist_ok=True)
    urls: List[str] = []

    for cfg in cfgs:
        html_out = _render_guide_html(cfg, deals_map, cfgs, today_human, today_iso)
        dest = out_dir / f"{cfg['slug']}.html"
        dest.write_text(html_out, encoding="utf-8")
        urls.append(f"{SITE}/compare/{cfg['slug']}.html")
    return urls


if __name__ == "__main__":
    written = generate_high_commission_guides()
    print(f"Generated {len(written)} high-commission comparison guides:")
    for u in written:
        print(" ", u)
