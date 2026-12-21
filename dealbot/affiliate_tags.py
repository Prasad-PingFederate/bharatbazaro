"""Unified Amazon Associates India tracking ID router (dammaiprasad-21) for Python scripts and APIs."""

import os
from typing import Optional, Set

PRIMARY_AFFILIATE_TAG = (
    os.getenv("AMAZON_TAG")
    or os.getenv("AMAZON_AFFILIATE_TAG")
    or os.getenv("AMAZON_PARTNER_TAG")
    or "dammaiprasad-21"
).strip()

AMAZON_OFFERS_TAG = PRIMARY_AFFILIATE_TAG

ALLOWED_AFFILIATE_TAGS: Set[str] = {
    PRIMARY_AFFILIATE_TAG,
    "dammaiprasad-21",
}

DEFAULT_AMAZON_OFFERS_ASINS: Set[str] = set()


def get_amazon_offers_asins() -> Set[str]:
    return set()


def get_primary_affiliate_tag() -> str:
    """Read the tag at call time so env changes after import are honoured."""
    return (
        os.getenv("AMAZON_TAG")
        or os.getenv("AMAZON_AFFILIATE_TAG")
        or os.getenv("AMAZON_PARTNER_TAG")
        or "dammaiprasad-21"
    ).strip()


def get_affiliate_tag_for_asin(asin: Optional[str], override_tag: Optional[str] = None) -> str:
    return (override_tag or "").strip() or get_primary_affiliate_tag()
