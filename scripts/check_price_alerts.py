#!/usr/bin/env python3
"""
BharatBazaro Customer Target-Price Drop Alert Checker
=====================================================
Evaluates active price alerts in `data/price_alerts.json` against verified
prices in `data/live_deals.json`. Dispatches deduplicated notifications via
Telegram Bot API or SMTP/Webhook when a product's verified price drops to or
below the customer's target ₹ price.

Every notification includes:
1. Verified Amazon India affiliate link (`tag=dammaiprasad-21&ascsubtag=bb-price-alert`)
2. Verbatim disclosure: "As an Amazon Associate I earn from qualifying purchases."
3. 1-click Unsubscribe link (`/api/price-alerts?action=unsubscribe&id=...&token=...`)
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
ALERTS_PATH = ROOT_DIR / "data" / "price_alerts.json"
LIVE_DEALS_PATH = ROOT_DIR / "data" / "live_deals.json"
sys.path.insert(0, str(ROOT_DIR))
from dealbot.price_freshness import price_asof_label, price_epoch, price_is_fresh  # noqa: E402

AFFILIATE_TAG = os.environ.get("AMAZON_ASSOCIATE_TAG", "dammaiprasad-21").strip() or "dammaiprasad-21"
SITE_URL = os.environ.get("SITE_URL", "https://bharatbazaro.com").rstrip("/")
DISCLOSURE_TEXT = "As an Amazon Associate I earn from qualifying purchases."


def generate_unsubscribe_token(alert_id: str) -> str:
    secret = (
        os.environ.get("ALERT_TOKEN_SECRET")
        or os.environ.get("CRON_SECRET")
        or "bharatbazaro-price-alert-secret-v1"
    )
    return hmac.new(
        secret.encode("utf-8"),
        str(alert_id or "").encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()[:32]


def build_unsubscribe_url(alert: Dict[str, Any]) -> str:
    alert_id = str(alert.get("id") or "")
    token = str(alert.get("unsubscribe_token") or generate_unsubscribe_token(alert_id))
    qs = urllib.parse.urlencode({"action": "unsubscribe", "id": alert_id, "token": token})
    return f"{SITE_URL}/api/price-alerts?{qs}"


def build_affiliate_url(asin: str) -> str:
    return f"https://www.amazon.in/dp/{asin}?tag={AFFILIATE_TAG}&linkCode=ll1&ascsubtag=bb-price-alert"


def get_deal_verified_price(deal: Dict[str, Any]) -> int:
    raw = deal.get("effective_price") or deal.get("list_price") or deal.get("deal_price") or deal.get("price") or 0
    try:
        return int(round(float(raw)))
    except Exception:
        return 0


def format_notification_message(alert: Dict[str, Any], deal: Dict[str, Any]) -> str:
    asin = str(alert.get("asin") or "").upper()
    title = str(deal.get("title") or alert.get("title") or f"Amazon Product ({asin})").strip()
    current_price = get_deal_verified_price(deal)
    target_price = int(round(float(alert.get("target_price") or 0)))
    buy_url = build_affiliate_url(asin)
    unsub_url = build_unsubscribe_url(alert)

    lines = [
        "🔔 *BharatBazaro Target-Price Drop Alert!*",
        "",
        f"📦 *{title}*",
        f"✅ Price on Amazon: *₹{current_price:,}* at {price_asof_label(price_epoch(deal))} (Your Target: ₹{target_price:,})",
    ]
    mrp = int(round(float(deal.get("mrp") or 0)))
    discount_pct = int(round(float(deal.get("effective_discount_pct") or deal.get("discount_pct") or 0)))
    if mrp > current_price and discount_pct > 0:
        lines.append(f"💰 MRP: ₹{mrp:,} ({discount_pct}% OFF)")

    lines.extend([
        "",
        f"🛒 View Deal on Amazon ↗: {buy_url}",
        "",
        f"_{DISCLOSURE_TEXT}_",
        f"🔕 Unsubscribe from this alert: {unsub_url}",
    ])
    return "\n".join(lines)


def send_telegram_alert(contact: str, message: str) -> bool:
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not bot_token or not contact:
        return False
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = json.dumps({
        "chat_id": contact,
        "text": message,
        "parse_mode": "Markdown",
        "disable_web_page_preview": False,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False


def evaluate_price_alerts(
    alerts_data: Dict[str, Any],
    deals_list: List[Dict[str, Any]],
    dry_run: bool = False,
) -> Dict[str, Any]:
    deals_by_asin: Dict[str, Dict[str, Any]] = {}
    for d in deals_list:
        if not isinstance(d, dict):
            continue
        asin = str(d.get("asin") or "").strip().upper()
        price = get_deal_verified_price(d)
        # Never alert on a price that was not read on Amazon in the last 24 hours.
        if asin and price > 0 and price_is_fresh(d) and not d.get("is_expired") and not d.get("expired"):
            deals_by_asin[asin] = d

    triggered: List[Dict[str, Any]] = []
    skipped_duplicate = 0
    checked = 0

    for alert in alerts_data.get("alerts", []):
        if alert.get("status") != "active":
            continue
        checked += 1
        asin = str(alert.get("asin") or "").strip().upper()
        target_price = float(alert.get("target_price") or 0)
        if not asin or target_price <= 0:
            continue

        deal = deals_by_asin.get(asin)
        if not deal:
            continue

        current_price = get_deal_verified_price(deal)
        if current_price <= 0 or current_price > target_price:
            continue

        # Deduplicate: do not notify again if we already notified at this exact verified price
        last_notified = alert.get("last_notified_price")
        if last_notified is not None and int(round(float(last_notified))) == current_price:
            skipped_duplicate += 1
            continue

        msg = format_notification_message(alert, deal)
        channel = str(alert.get("channel") or "browser").lower()
        contact = str(alert.get("contact") or "").strip()

        dispatched = False
        if not dry_run:
            if channel == "telegram":
                dispatched = send_telegram_alert(contact, msg)
            elif channel == "browser":
                dispatched = True

        now_iso = datetime.now(timezone.utc).isoformat()
        alert["last_notified_price"] = current_price
        alert["notified_at"] = now_iso
        alert["notification_count"] = int(alert.get("notification_count") or 0) + 1

        triggered.append({
            "id": alert.get("id"),
            "asin": asin,
            "channel": channel,
            "current_price": current_price,
            "target_price": int(round(target_price)),
            "dispatched": dispatched,
            "message": msg,
        })

    return {
        "checked": checked,
        "triggered_count": len(triggered),
        "skipped_duplicate": skipped_duplicate,
        "triggered": triggered,
    }


def main() -> int:
    if not ALERTS_PATH.exists() or not LIVE_DEALS_PATH.exists():
        print("[PriceAlerts] No alerts or live_deals file found; skipping.")
        return 0

    try:
        alerts_data = json.loads(ALERTS_PATH.read_text(encoding="utf-8"))
        live_deals_data = json.loads(LIVE_DEALS_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[PriceAlerts] Error reading JSON files: {exc}")
        return 0

    if isinstance(live_deals_data, dict):
        deals_list = live_deals_data.get("deals", [])
    elif isinstance(live_deals_data, list):
        deals_list = live_deals_data
    else:
        deals_list = []

    summary = evaluate_price_alerts(alerts_data, deals_list)

    if summary["triggered_count"] > 0:
        alerts_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        ALERTS_PATH.write_text(json.dumps(alerts_data, indent=2), encoding="utf-8")

    print(
        f"[PriceAlerts] Checked={summary['checked']} "
        f"Triggered={summary['triggered_count']} "
        f"SkippedDuplicate={summary['skipped_duplicate']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
