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
from typing import Any, Dict, List, Optional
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
                "cta": "See Pepperfry furniture ↗",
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
                "cta": "Shop Plum Goodness ↗",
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
                       buying_cards: str, faq_html: str, today_human: str) -> str:
    """Page body with the products first. Made for phones: photo, facts and button without scrolling far."""
    esc = html_lib.escape

    def amazon_link(url: str, css: str, label: str) -> str:
        return f'<a href="{esc(url, quote=True)}" target="_blank" rel="sponsored nofollow noopener" class="{css}">{label}</a>'

    needs = "".join(f'<a href="#p-{it["asin"]}">{esc(it["need"])}</a>' for it in enriched)
    picks = "".join(
        f"""
      <article class="pk-card" id="p-{it['asin']}">
        <span class="pk-need">{esc(it['need'])}</span>
        <div class="pk-img"><img src="{esc(it['img'], quote=True)}" alt="{esc(it['short_name'])}" width="220" height="220" {'fetchpriority="high"' if i < 2 else 'loading="lazy"'} decoding="async" onerror="this.onerror=null;this.src='/fallback-deal.svg';"></div>
        <div class="pk-text">
          <h2>{esc(it['short_name'])}</h2>
          <ul class="pk-facts">{''.join(f'<li>{esc(f)}</li>' for f in it['facts'])}</ul>
          <p>{esc(it['why'])}</p>
        </div>
        {amazon_link(it['amz_url'], 'pk-btn', "See price on Amazon ↗")}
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
        links = "".join(f'<td>{amazon_link(it["amz_url"], "pk-tlink", "Price ↗")}</td>' for it in enriched)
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
            url = f"https://www.amazon.in/s?k={quote_plus(g['search'])}&tag={AMAZON_TAG}&linkCode=ll2&ascsubtag={cfg['subtag']}-extra"
            img = '<span class="pk-xicon" aria-hidden="true">💧</span>'
        else:
            src = str(deals_map.get(g["asin"], {}).get("image_url") or "")
            if not src or "/images/P/" in src:
                continue  # no longer in our list
            url = _amazon_url(g["asin"], f"{cfg['subtag']}-extra")
            img = f'<img src="{esc(src, quote=True)}" alt="" width="96" height="96" loading="lazy" decoding="async">'
        inner = f'{img}<strong>{esc(g["short_name"])}</strong><span>{esc(g["why"])}</span><em>See on Amazon ↗</em>'
        extras.append(amazon_link(url, "pk-extra", inner))
    guides = "".join(f'<a href="{url}">{esc(name)}</a>' for name, url in cfg["more_guides"])

    return f"""
    <section class="pk-hero">
      <h1>{esc(cfg['h1'])}</h1>
      <p>{esc(cfg['subtitle'])}</p>
      <nav class="pk-needs" aria-label="Choose by what you need">{needs}</nav>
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

    <nav class="pk-needs pk-guides" aria-label="More buying guides">{guides}</nav>"""


# Light colours and the product-first layout. Text contrast is at least 4.5:1 (WCAG AA).
PICKS_CSS = """
    :root {
      --bg: #f4f8fb; --surface: #fff; --surface-2: #eef4f8; --line: #d8e2ea;
      --text: #0f172a; --muted: #526173; --body: #334155; --cta: #c2410c; --cta-hover: #9a3412; --green: #15803d;
    }
    .hc-nav { background: rgba(255,255,255,0.95); }
    .hc-nav-inner { padding: 10px 16px; flex-wrap: nowrap; }
    .hc-nav-links { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; }
    .hc-other-link { white-space: nowrap; }
    .hc-disclosure { background: var(--surface-2); color: var(--muted); }
    .hc-wrap { padding-top: 18px; }
    a:focus-visible, summary:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
    .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
    .pk-hero h1 { font: 800 clamp(1.55rem, 4vw, 2.5rem)/1.15 'Plus Jakarta Sans', sans-serif; letter-spacing: -0.02em; margin: 0 0 6px; }
    .pk-hero p, .pk-lead { margin: 0 0 12px; color: var(--body); line-height: 1.5; }
    .pk-needs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }
    .pk-needs a { padding: 8px 14px; border-radius: 999px; background: var(--accent-soft); color: var(--accent); font-weight: 700; font-size: 0.88rem; text-decoration: none; }
    .pk-guides { margin: 32px 0 0; }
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
    .pk-btn { display: block; padding: 13px 10px; border-radius: 10px; background: var(--cta); color: #fff; font-weight: 700; font-size: 0.92rem; text-align: center; text-decoration: none; }
    .pk-btn:hover { background: var(--cta-hover); }
    .pk-more { font-size: 0.85rem; color: var(--body); }
    .pk-more summary { cursor: pointer; padding: 4px 0; font-weight: 600; color: var(--accent); }
    .pk-more ul { margin: 6px 0; padding: 0; list-style: none; line-height: 1.6; }
    .pk-pros li::before { content: "✓ "; color: var(--green); font-weight: 800; }
    .pk-cons li::before { content: "! "; color: var(--cta); font-weight: 800; }
    .pk-table { width: 100%; border-collapse: collapse; table-layout: fixed; background: var(--surface); border: 1px solid var(--line); font-size: 0.92rem; }
    .pk-table th, .pk-table td { padding: 11px 6px; border-bottom: 1px solid var(--line); text-align: center; overflow-wrap: break-word; }
    .pk-table tbody th { text-align: left; padding-left: 10px; color: var(--muted); font-weight: 600; }
    .pk-table thead { background: var(--surface-2); }
    .is-yes { color: var(--green); font-weight: 800; }
    .is-no { color: var(--muted); }
    .pk-tlink { color: var(--cta); font-weight: 700; white-space: nowrap; }
    .pk-note { margin: 8px 0 0; font-size: 0.8rem; color: var(--muted); line-height: 1.5; }
    .pk-water { display: grid; gap: 10px; margin: 0; padding: 0; list-style: none; }
    .pk-water li { display: flex; gap: 14px; align-items: center; padding: 14px; background: var(--surface); border: 1px solid var(--line); border-left: 5px solid var(--accent); border-radius: 10px; line-height: 1.5; }
    .pk-water strong { flex: 0 0 84px; }
    .pk-water span { color: var(--body); font-size: 0.92rem; }
    .pk-extras { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
    .pk-extra { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 14px 10px; background: var(--surface); border: 1px solid var(--line); border-radius: 14px; text-align: center; text-decoration: none; }
    .pk-extra img, .pk-xicon { width: 96px; height: 96px; object-fit: contain; }
    .pk-xicon { font-size: 3.4rem; line-height: 96px; }
    .pk-extra strong { font-size: 0.9rem; line-height: 1.3; }
    .pk-extra span:not(.pk-xicon) { font-size: 0.8rem; color: var(--body); line-height: 1.4; }
    .pk-extra em { margin-top: auto; font-style: normal; font-weight: 700; font-size: 0.85rem; color: var(--cta); }
    .pk-grid.is-three { grid-template-columns: repeat(3, 1fr); }
    .hc-partner { background: var(--surface); border-color: var(--accent); margin: 20px 0; padding: 16px 18px; }
    .hc-partner-kicker { color: var(--accent); }
    .hc-partner-btn { background: var(--accent); color: #fff; }
    @media (max-width: 1000px) { .pk-grid, .pk-grid.is-three { grid-template-columns: 1fr 1fr; } }
    @media (max-width: 640px) {
      .hc-wrap { padding: 14px 14px 48px; }
      .hc-disclosure { padding: 5px 12px; font-size: 0.68rem; line-height: 1.35; }
      .hc-section-h { font-size: 1.25rem; margin: 30px 0 12px; }
      .pk-hero p { font-size: 0.92rem; margin-bottom: 10px; }
      .pk-needs { gap: 6px; margin-bottom: 12px; }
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


def _render_guide_html(
    cfg: Dict[str, Any],
    deals_map: Dict[str, Dict[str, Any]],
    all_cfgs: List[Dict[str, Any]],
    today_human: str,
    today_iso: str,
) -> str:
    from dealbot.ssg_engine import analytics_tags, cuelinks_tags

    slug = cfg["slug"]
    canonical = f"{SITE}/compare/{slug}.html"
    accent = cfg["accent"]
    accent_soft = cfg["accent_soft"]
    accent_glow = cfg["accent_glow"]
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

    body = _render_picks_body(cfg, enriched, deals_map, buying_cards, faq_html, today_human)

    other_links = "".join(
        f'<a href="/compare/{o["slug"]}.html" class="hc-other-link{" is-active" if o["slug"] == slug else ""}">{html_lib.escape(o["nav_label"])}</a>'
        for o in all_cfgs
    )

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
    schema_json = json.dumps(schema_obj, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en-IN" data-theme="light">
<head>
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
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@700;800&display=swap" rel="stylesheet"></noscript>
  <script type="application/ld+json">{schema_json}</script>
  {__import__('dealbot.ssg_engine', fromlist=['speculation_rules_tag']).speculation_rules_tag()}
  <style>
    :root {{
      --bg: #080d18;
      --surface: #111827;
      --surface-2: #172033;
      --line: rgba(148, 163, 184, 0.16);
      --text: #f8fafc;
      --muted: #94a3b8;
      --body: #cbd5e1;
      --accent: {accent};
      --accent-soft: {accent_soft};
      --accent-glow: {accent_glow};
      --cta: #f97316;
      --cta-hover: #ea580c;
      --green: #34d399;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background: radial-gradient(circle at 18% 0%, var(--accent-glow), transparent 42%), var(--bg);
      color: var(--text);
      font-family: 'Inter', system-ui, -apple-system, sans-serif;
      overflow-x: hidden;
      -webkit-font-smoothing: antialiased;
    }}
    a {{ color: inherit; }}
    .hc-nav {{
      position: sticky; top: 0; z-index: 40;
      backdrop-filter: blur(14px);
      background: rgba(8, 13, 24, 0.86);
      border-bottom: 1px solid var(--line);
    }}
    .hc-nav-inner {{
      max-width: 1160px; margin: 0 auto; padding: 14px 20px;
      display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
    }}
    .hc-brand {{
      text-decoration: none; font-family: 'Plus Jakarta Sans', sans-serif;
      font-weight: 800; font-size: 1.2rem; display: inline-flex; align-items: center; gap: 8px;
    }}
    .hc-brand span {{ color: var(--text); }}
    .hc-brand em {{ color: var(--cta); font-style: normal; }}
    .hc-nav-links {{ display: flex; flex-wrap: wrap; gap: 8px; }}
    .hc-other-link {{
      text-decoration: none; font-size: 0.84rem; font-weight: 600;
      padding: 6px 12px; border-radius: 999px; color: var(--body);
      border: 1px solid transparent; transition: background 0.18s, border-color 0.18s;
    }}
    .hc-other-link:hover {{ background: rgba(255,255,255,0.06); }}
    .hc-other-link.is-active {{
      color: var(--accent); background: var(--accent-soft); border-color: rgba(255,255,255,0.12);
    }}
    .hc-disclosure {{
      text-align: center; padding: 7px 16px; font-size: 0.76rem; color: var(--muted);
      background: rgba(15, 23, 42, 0.85); border-bottom: 1px solid var(--line);
    }}
    .hc-wrap {{ max-width: 1160px; margin: 0 auto; padding: 28px 20px 64px; }}
    .hc-crumb {{ font-size: 0.82rem; color: var(--muted); margin-bottom: 18px; }}
    .hc-crumb a {{ color: var(--accent); text-decoration: none; }}
    .hc-partner {{
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 18px;
      background: linear-gradient(135deg, rgba(255,255,255,0.04), rgba(17,24,39,0.92));
      border: 1px solid color-mix(in srgb, var(--pb-accent) 45%, transparent);
      border-radius: 18px; padding: 22px 24px; margin: 22px 0 34px;
    }}
    .hc-partner-text {{ max-width: 680px; }}
    .hc-partner-kicker {{ font-size: 0.75rem; font-weight: 700; color: var(--pb-accent); letter-spacing: 0.04em; text-transform: uppercase; }}
    .hc-partner-title {{ font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.3rem; margin: 6px 0 8px; }}
    .hc-partner-desc {{ margin: 0; font-size: 0.92rem; line-height: 1.6; color: var(--body); }}
    .hc-partner-btn {{
      text-decoration: none; white-space: nowrap; font-weight: 800; font-size: 0.92rem;
      background: var(--pb-accent); color: #080d18; padding: 13px 22px; border-radius: 12px;
    }}
    .hc-section-h {{
      font-family: 'Plus Jakarta Sans', sans-serif; font-size: 1.5rem; margin: 40px 0 18px;
    }}
    .hc-tips {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; }}
    .hc-tip-card {{ background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 18px; }}
    .hc-tip-num {{ font-size: 0.78rem; font-weight: 800; color: var(--accent); }}
    .hc-tip-card h3 {{ font-size: 1rem; margin: 8px 0 8px; }}
    .hc-tip-card p {{ margin: 0; font-size: 0.88rem; line-height: 1.6; color: var(--body); }}
    .hc-faq {{ display: grid; gap: 12px; }}
    .hc-faq-item {{ background: var(--surface); border: 1px solid var(--line); border-radius: 14px; padding: 14px 18px; }}
    .hc-faq-item summary {{ font-weight: 700; cursor: pointer; font-size: 0.96rem; }}
    .hc-faq-item p {{ margin: 10px 0 0; font-size: 0.9rem; line-height: 1.65; color: var(--body); }}
    .hc-footer {{
      border-top: 1px solid var(--line); padding: 28px 20px; text-align: center;
      color: var(--muted); font-size: 0.82rem;
    }}
    .hc-footer a {{ color: var(--accent); text-decoration: none; margin: 0 8px; }}
    @media (max-width: 780px) {{
      .hc-partner {{ padding: 18px; }}
      .hc-partner-btn {{ width: 100%; text-align: center; }}
    }}
  {PICKS_CSS}</style>
</head>
<body>
  <header class="hc-nav">
    <div class="hc-nav-inner">
      <a href="/" class="hc-brand">⚡ <span>Bharat<em style="color:var(--cta);font-style:normal;">Bazaro</em></span></a>
      <nav class="hc-nav-links" aria-label="Buying Guides">
        {other_links}
        <a href="/credit-cards.html" class="hc-other-link">Credit Cards</a>
        <a href="/" class="hc-other-link">All Deals</a>
      </nav>
    </div>
  </header>
  <div class="hc-disclosure">#ad As an Amazon Associate I earn from qualifying purchases. We also participate in affiliate partner programs (including Cuelinks) and may earn a commission at no extra cost to you.</div>

  <main class="hc-wrap">
    <nav class="hc-crumb" aria-label="Breadcrumb">
      <a href="/">Home</a> &rsaquo; <a href="/compare/index.html">Comparisons</a> &rsaquo; <span>{html_lib.escape(cfg['nav_label'])} Guide</span>
    </nav>

{body}
  </main>

  <footer class="hc-footer">
    <p>
      <a href="/">Home</a> |
      <a href="/compare/index.html">All Comparisons</a> |
      <a href="/guides/index.html">Buying Guides</a> |
      <a href="/tools/savings-calculators.html">Calculators</a> |
      <a href="/compare/best-ro-water-purifiers-india-2026.html">RO Purifiers</a> |
      <a href="/compare/best-sofas-home-furniture-india-2026.html">Sofas &amp; Furniture</a> |
      <a href="/compare/best-plum-skincare-beauty-india-2026.html">Plum Skincare</a> |
      <a href="/credit-cards.html">Credit Cards</a> |
      <a href="/affiliate-disclosure.html">Disclosure</a> |
      <a href="/privacy-policy.html">Privacy</a>
    </p>
    <p style="margin-top:10px;">Prices &amp; availability on Amazon India and partner stores change frequently. Verify final price, warranty, and delivery details before purchase.</p>
  </footer>
  {cuelinks_tags()}
  <script defer src="/affiliate_autopilot.js"></script>
</body>
</html>
"""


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
