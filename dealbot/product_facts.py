"""Product facts read from the title. Shown on cards that have no confirmed price.

Only text that really stands in the title is returned, never a guess.
The compare view (`FACT_RULES` in shopper_studio.js) uses the same rules.
"""
import re
from typing import Dict, List

MAX_FACTS = 4

_RULES = [
    ("Technology", r"\b(?:RO|UV|UF|TDS)(?:\s*\+\s*(?:RO|UV|UF|TDS|pH)\b)+"),
    ("Stages", r"\b\d{1,2}[\s-]*stages?\b"),
    ("Capacity", r"\b\d+(?:\.\d+)?\s*(?:ml|litres?|liters?|ltr|kg|l)\b"),
    ("Power", r"\b\d+(?:\.\d+)?\s*(?:w|watts?)\b"),
    ("Screen size", r"\b\d+(?:\.\d+)?\s*(?:[\"”″]|-?\s?inch(?:es)?\b)"),
    ("Size", r"\b\d+(?:\.\d+)?\s*(?:cm|mm)\b"),
    ("Memory", r"\b\d+\s*GB(?:\s*RAM)?\s*\+\s*\d+\s*GB(?:\s*ROM)?"),
    ("Battery", r"\b\d+(?:\.\d+)?\s*(?:mah|h(?:rs?|ours?)?)\b(?:\s*battery)?"),
    ("Energy rating", r"\b[1-5]\s*star\b"),
    ("Suction", r"\b\d+\s*m(?:3|³)/hr"),
    ("Material", r"stainless steel|toughened glass|vegan leather|\bleather\b|non-?stick|\bplastic\b|\bcotton\b"),
    ("Pack", r"\b(?:pack|set) of \d+\b"),
    ("Warranty", r"\b\d+\s*(?:years?|yrs?)\s*(?:\w+\s*)?warranty"),
]
_RULES = [(name, re.compile(rule, re.I)) for name, rule in _RULES]
_SCREEN = re.compile(r"\b(?:tv|television|monitor|laptop|tablet|display|phone|led)\b", re.I)


def title_facts(title: str) -> List[Dict[str, str]]:
    """Up to MAX_FACTS facts as [{"name": "Power", "value": "1500W"}]."""
    title = str(title or "")
    facts = []
    for name, rule in _RULES:
        found = rule.search(title)
        if found:
            if name == "Screen size" and not _SCREEN.search(title):
                name = "Size"
            if any(f["name"] == name for f in facts):
                continue
            facts.append({"name": name, "value": re.sub(r"\s+", " ", found.group(0)).strip()})
    return facts[:MAX_FACTS]
