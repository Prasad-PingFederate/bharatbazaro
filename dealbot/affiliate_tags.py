"""Shared dual Amazon Associates India tracking ID router for Python scripts and APIs."""

import os
from typing import Optional, Set

PRIMARY_AFFILIATE_TAG = (
    os.getenv("AMAZON_TAG")
    or os.getenv("AMAZON_AFFILIATE_TAG")
    or os.getenv("AMAZON_PARTNER_TAG")
    or "dammaiprasad-21"
).strip()

AMAZON_OFFERS_TAG = (os.getenv("AMAZON_OFFERS_TAG") or "amazonoffers0ca-21").strip()

ALLOWED_AFFILIATE_TAGS: Set[str] = {
    PRIMARY_AFFILIATE_TAG,
    AMAZON_OFFERS_TAG,
    "dammaiprasad-21",
    "amazonoffers0ca-21",
}

DEFAULT_AMAZON_OFFERS_ASINS: Set[str] = {
    "B0FBLWG64W",
    "B0FJYJ8LVY",
    "B0CL7CMTXS",
    "B0FN4K4MPY",
    "B0BRNCBF1Y",
    "B0FCLPQG26",
    "B0GPQKGRYC",
    "B0FS17S4WK",
    "B0CJM2NST8",
    "B0G12SRPB9",
    "B0F93Z2PRJ",
    "B09K7RLCPL",
}


def get_amazon_offers_asins() -> Set[str]:
    asins = set(DEFAULT_AMAZON_OFFERS_ASINS)
    extra = (os.getenv("AMAZON_OFFERS_TEST_ASINS") or "").strip()
    if extra:
        for raw in extra.split(","):
            clean = raw.strip().upper()
            if len(clean) == 10 and clean.isalnum():
                asins.add(clean)
    return asins


def get_affiliate_tag_for_asin(asin: Optional[str], override_tag: Optional[str] = None) -> str:
    if override_tag and override_tag.strip() in ALLOWED_AFFILIATE_TAGS:
        return override_tag.strip()
    clean_asin = str(asin or "").strip().upper()
    if clean_asin and clean_asin in get_amazon_offers_asins():
        return AMAZON_OFFERS_TAG
    return PRIMARY_AFFILIATE_TAG
