"""One-shot cleanup for Google Ads Purchase QA artifacts."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

ADS_QA_ORDER_NUMBERS = (
    "NL-3C99F40A",
    "NL-26560EE6",
    "NL-03EEFF98",
    "NL-6F7D50DA",
    "NL-93F7EDC7",
)

PROMO_CODE = "TEST-ADS-100"


def _is_ads_qa_email(email: str | None) -> bool:
    value = (email or "").strip().lower()
    return value.startswith("ads-qa") and value.endswith("@noorlink.co")


def cleanup_ads_qa_artifacts() -> Dict[str, Any]:
    """
    Disable TEST-ADS-100 and cancel Ads QA orders.

    Cancels known NL-* QA numbers and any other ads-qa*@noorlink.co orders
    that are still pending/paid/delivered from the complimentary promo path.
    Does not call the provider to revoke eSIMs.
    """
    from app.api import supabase_repository as db

    client = db.get_supabase_client()
    now = datetime.now(timezone.utc).isoformat()

    promo_update = (
        client.table("promo_codes")
        .update(
            {
                "is_active": False,
                "admin_approved": False,
                "label": "Ads Purchase QA (disabled)",
            }
        )
        .eq("code", PROMO_CODE)
        .execute()
    )
    promo_disabled = bool(promo_update.data)

    cancelled: List[str] = []
    skipped: List[Dict[str, str]] = []
    errors: List[str] = []

    # Collect candidates: known numbers + email scan.
    candidates: Dict[str, Dict[str, Any]] = {}
    for order_number in ADS_QA_ORDER_NUMBERS:
        try:
            row = db.get_order_row_by_order_number(order_number)
        except db.SupabaseRepositoryError as exc:
            errors.append(f"{order_number}: {exc}")
            continue
        if row:
            candidates[str(row["order_number"])] = row

    try:
        email_scan = (
            client.table("orders")
            .select(
                "order_number,email,status,amount_cents,iccid,qr_code_url,metadata"
            )
            .ilike("email", "ads-qa%@noorlink.co")
            .limit(50)
            .execute()
        )
        for row in email_scan.data or []:
            on = str(row.get("order_number") or "")
            if on:
                candidates[on] = row
    except Exception as exc:
        logger.warning("Ads QA email scan failed: %s", exc)
        errors.append(f"email_scan: {exc}")

    for order_number, row in sorted(candidates.items()):
        email = str(row.get("email") or "")
        status = str(row.get("status") or "")
        meta = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
        promo_meta = meta.get("promo") if isinstance(meta.get("promo"), dict) else {}
        checkout_meta = (
            meta.get("checkout") if isinstance(meta.get("checkout"), dict) else {}
        )
        is_qa = (
            _is_ads_qa_email(email)
            or order_number in ADS_QA_ORDER_NUMBERS
            or str(promo_meta.get("code") or "").upper() == PROMO_CODE
            or checkout_meta.get("mode") == "complimentary_promo"
        )
        if not is_qa:
            skipped.append({"order": order_number, "reason": "not_ads_qa"})
            continue
        if status == "cancelled":
            skipped.append({"order": order_number, "reason": "already_cancelled"})
            continue

        metadata = dict(meta)
        metadata["ads_qa_cleanup"] = {
            "cancelled_at": now,
            "reason": "ads_purchase_qa_cleanup",
            "previous_status": status,
            "had_iccid": bool(row.get("iccid")),
            "had_qr": bool(row.get("qr_code_url")),
        }

        try:
            (
                client.table("orders")
                .update({"status": "cancelled", "metadata": metadata})
                .eq("order_number", order_number)
                .execute()
            )
            cancelled.append(order_number)
        except Exception as exc:
            logger.exception("Failed cancelling Ads QA order %s", order_number)
            errors.append(f"{order_number}: {exc}")

    return {
        "ok": not errors,
        "promo_code": PROMO_CODE,
        "promo_disabled": promo_disabled,
        "cancelled_orders": cancelled,
        "skipped": skipped,
        "errors": errors,
        "note": (
            "Cancelled orders stay in DB for audit. "
            "Already-provisioned eSIMs were not revoked at the provider."
        ),
    }
