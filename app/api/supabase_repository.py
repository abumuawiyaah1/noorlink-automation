"""
Persistent data access via Supabase (PostgreSQL).
Requires SUPABASE_URL + SUPABASE_SERVICE_KEY in the environment.
"""

from __future__ import annotations

import logging
import re
import secrets
from datetime import date, datetime, timezone
from functools import lru_cache
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
from uuid import uuid4

from supabase import Client, create_client

from app.core.config import get_settings
from app.services.order_customer_view import enrich_order_row
from app.services.pricing_engine import (
    has_global_pricing_rule,
    normalize_plan_category,
    resolve_display_badge,
    resolve_plan_price,
    select_pricing_rule_hierarchy,
)
from .regional_inventory import (
    apply_path_brand_retail,
    build_dynamic_package_payload,
    build_regional_product_rows,
    build_template_mobile_data_rows,
    get_regional_product,
    resolve_country_identity,
    resolve_path_brand_key,
    resolve_regional_product_by_display_name,
    resolve_regional_product_slug,
)
from .schemas import Order, OrderStatus

logger = logging.getLogger(__name__)


class SupabaseRepositoryError(Exception):
    """Raised when a database operation fails."""


class ManagedPackagePriceMismatchError(SupabaseRepositoryError):
    """Client price does not match the catalog row for a managed package."""


@dataclass(frozen=True)
class CreatedOrder:
    order: Order
    order_id: str
    package: Optional[Dict[str, Any]]


@lru_cache
def get_supabase_client() -> Client:
    cfg = get_settings()
    if not cfg.supabase_url or not cfg.supabase_admin_key:
        raise SupabaseRepositoryError(
            "SUPABASE_URL and SUPABASE_SERVICE_KEY must be set"
        )
    return create_client(cfg.supabase_url, cfg.supabase_admin_key)


def _generate_order_number() -> str:
    return f"NL-{uuid4().hex[:8].upper()}"


def _apply_sale_ready_package_filters(query):
    """Only plans approved by admin and marked on sale are customer-visible."""
    return query.eq("is_active", True).eq("admin_approved", True)


def _package_row_is_sale_ready(row: Dict[str, Any]) -> bool:
    return bool(row.get("is_active", True)) and bool(row.get("admin_approved", True))


def _parse_travel_date(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        return None


def _row_to_order(row: Dict[str, Any]) -> Order:
    amount_cents = row.get("amount_cents") or 0
    created = row.get("created_at")
    if isinstance(created, str):
        created_at = created
    elif isinstance(created, datetime):
        created_at = created.astimezone(timezone.utc).isoformat()
    else:
        created_at = datetime.now(timezone.utc).isoformat()

    status = row.get("status") or "pending"
    if status not in (
        "pending",
        "paid",
        "delivered",
        "active",
        "suspended",
        "expired",
        "refunded",
        "failed",
        "cancelled",
    ):
        status = "pending"

    return Order(
        id=str(row.get("id") or row.get("order_number")),
        order_number=row["order_number"],
        email=row["email"],
        country=row["country"],
        flag=row.get("flag_emoji"),
        package_name=row["package_name"],
        price=round(float(amount_cents) / 100.0, 2),
        currency=row.get("currency") or "USD",
        status=status,  # type: ignore[arg-type]
        created_at=created_at,
        qr_code_url=row.get("qr_code_url"),
        activation_code=row.get("activation_code"),
        data_used_gb=float(row["data_used_gb"]) if row.get("data_used_gb") is not None else None,
        data_total_gb=float(row["data_total_gb"]) if row.get("data_total_gb") is not None else None,
        package_id=str(row["package_id"]) if row.get("package_id") else None,
    )


def _upsert_user_by_email(
    client: Client,
    email: str,
    phone: Optional[str] = None,
) -> Optional[str]:
    normalized = email.strip().lower()
    phone_value = phone.strip() if phone and phone.strip() else None
    try:
        existing = (
            client.table("users")
            .select("id")
            .eq("email", normalized)
            .limit(1)
            .execute()
        )
        if existing.data:
            user_id = str(existing.data[0]["id"])
            if phone_value:
                try:
                    client.table("users").update({"phone": phone_value}).eq(
                        "id", user_id
                    ).execute()
                except Exception:
                    logger.warning(
                        "users phone update skipped for %s", normalized, exc_info=True
                    )
            return user_id

        payload: Dict[str, Any] = {"email": normalized}
        if phone_value:
            payload["phone"] = phone_value
        try:
            inserted = client.table("users").insert(payload).execute()
        except Exception as exc:
            err = str(exc).lower()
            if "password" in err and ("23502" in err or "not-null" in err or "null value" in err):
                payload["password"] = f"guest:{secrets.token_urlsafe(32)}"
                inserted = client.table("users").insert(payload).execute()
            else:
                raise
        if inserted.data:
            return str(inserted.data[0]["id"])
    except Exception:
        logger.warning("users upsert skipped for %s", normalized, exc_info=True)
    return None


def order_access_email_matches(row: Dict[str, Any], email: str) -> bool:
    """Buyer email or gift recipient may access an order."""
    normalized = email.strip().lower()
    if str(row.get("email") or "").strip().lower() == normalized:
        return True
    metadata = row.get("metadata") or {}
    if not isinstance(metadata, dict):
        return False
    gift = metadata.get("gift")
    if not isinstance(gift, dict) or not gift.get("is_gift"):
        return False
    recipient = str(gift.get("recipient_email") or "").strip().lower()
    return bool(recipient and recipient == normalized)


def _has_managed_catalog_for_country(client: Client, country: str) -> bool:
    """Avoid auto-provisioning when a managed SKU already owns this country."""
    try:
        result = (
            _apply_sale_ready_package_filters(
                client.table("esim_packages")
                .select("id")
                .ilike("country", country)
                .eq("is_managed", True)
            )
            .limit(1)
            .execute()
        )
        return bool(result.data)
    except Exception:
        logger.exception("Managed catalog probe failed for %s", country)
        return False


def _provision_dynamic_package(
    client: Client,
    *,
    country: str,
    price_cents: int,
    flag: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Insert a regional template package for an unknown country so future lookups hit DB.
    """
    if _has_managed_catalog_for_country(client, country):
        logger.debug(
            "Skipping dynamic provision; managed catalog exists for %s", country
        )
        return None

    payload = build_dynamic_package_payload(
        country_input=country,
        price_cents=price_cents,
        flag_emoji=flag,
    )
    if not payload:
        return None

    slug = payload["slug"]
    existing = (
        _apply_sale_ready_package_filters(
            client.table("esim_packages").select("*").eq("slug", slug)
        )
        .limit(1)
        .execute()
    )
    if existing.data:
        return existing.data[0]

    try:
        result = client.table("esim_packages").insert(payload).execute()
    except Exception as exc:
        logger.warning("Dynamic package insert conflict for %s: %s", slug, exc)
        retry = (
            client.table("esim_packages")
            .select("*")
            .eq("slug", slug)
            .limit(1)
            .execute()
        )
        if retry.data:
            return retry.data[0]
        logger.exception("Dynamic package provisioning failed for %s", country)
        return None

    if result.data:
        logger.info("Provisioned dynamic package %s for %s", slug, country)
        return result.data[0]
    return None


def _resolve_package(
    client: Client,
    *,
    package_id: Optional[str],
    country: str,
    price_cents: int,
    flag: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    try:
        return _resolve_package_unsafe(
            client,
            package_id=package_id,
            country=country,
            price_cents=price_cents,
            flag=flag,
        )
    except Exception:
        logger.warning(
            "Package resolve failed for country=%s package_id=%s",
            country,
            package_id,
            exc_info=True,
        )
        return None


def _is_synthetic_plan_id(package_id: str) -> bool:
    """Browse-catalog IDs from regional templates are not esim_packages rows."""
    return package_id.startswith("tmpl-") or package_id.startswith("regional-")


def _resolve_package_unsafe(
    client: Client,
    *,
    package_id: Optional[str],
    country: str,
    price_cents: int,
    flag: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    if package_id and not _is_synthetic_plan_id(package_id):
        result = (
            _apply_sale_ready_package_filters(
                client.table("esim_packages").select("*").eq("id", package_id)
            )
            .limit(1)
            .execute()
        )
        if result.data:
            row = result.data[0]
            if row.get("is_managed") and row.get("price_cents") != price_cents:
                return None
            return row
        logger.info(
            "package_id=%s not found in esim_packages; falling back to country/price",
            package_id,
        )
    elif package_id and _is_synthetic_plan_id(package_id):
        logger.debug(
            "Ignoring synthetic plan id %s; resolving via country/price templates",
            package_id,
        )

    result = (
        _apply_sale_ready_package_filters(
            client.table("esim_packages")
            .select("*")
            .eq("country", country)
            .eq("price_cents", price_cents)
        )
        .limit(1)
        .execute()
    )
    if result.data:
        return result.data[0]

    result = (
        _apply_sale_ready_package_filters(
            client.table("esim_packages")
            .select("*")
            .ilike("country", country)
            .eq("price_cents", price_cents)
        )
        .order("sort_order")
        .limit(1)
        .execute()
    )
    if result.data:
        return result.data[0]

    result = (
        _apply_sale_ready_package_filters(
            client.table("esim_packages").select("*").ilike("country", country)
        )
        .order("sort_order")
        .limit(1)
        .execute()
    )
    if result.data:
        row = result.data[0]
        if row.get("is_managed") and row.get("price_cents") != price_cents:
            pass
        else:
            return row

    return _provision_dynamic_package(
        client,
        country=country,
        price_cents=price_cents,
        flag=flag,
    )


def _validate_managed_package_price(
    package: Optional[Dict[str, Any]],
    price_cents: int,
) -> None:
    """Enforce catalog price only for managed (DB-priced) packages."""
    if not package:
        return
    if not package.get("is_managed"):
        return
    catalog_cents = package.get("price_cents")
    if catalog_cents is None:
        return
    if price_cents != int(catalog_cents):
        raise ManagedPackagePriceMismatchError(
            f"Price mismatch for package "
            f"'{package.get('slug') or package.get('id')}': "
            f"expected {catalog_cents} cents, got {price_cents} cents"
        )


def save_newsletter_subscriber(email: str, dream_destination: Optional[str] = None) -> None:
    client = get_supabase_client()
    payload: Dict[str, Any] = {
        "email": email.strip().lower(),
        "unsubscribed_at": None,
    }
    if dream_destination:
        payload["dream_destination"] = dream_destination

    try:
        client.table("newsletter_subscribers").upsert(
            payload,
            on_conflict="email",
        ).execute()
    except Exception as exc:
        logger.exception("newsletter_subscribers upsert failed")
        raise SupabaseRepositoryError(str(exc)) from exc


def unsubscribe_newsletter_subscriber(email: str) -> bool:
    """Mark a subscriber as unsubscribed. Returns True if a row was updated."""
    client = get_supabase_client()
    normalized = email.strip().lower()
    if not normalized:
        return False

    try:
        existing = (
            client.table("newsletter_subscribers")
            .select("email, unsubscribed_at")
            .eq("email", normalized)
            .limit(1)
            .execute()
        )
        rows = existing.data or []
        if not rows:
            return False

        if rows[0].get("unsubscribed_at"):
            return True

        client.table("newsletter_subscribers").update(
            {"unsubscribed_at": datetime.now(timezone.utc).isoformat()}
        ).eq("email", normalized).execute()
        return True
    except Exception as exc:
        logger.exception("newsletter_subscribers unsubscribe failed")
        raise SupabaseRepositoryError(str(exc)) from exc


def list_newsletter_subscribers(
    *,
    active_only: bool = True,
    audience: str = "all",
) -> List[str]:
    """Return Insider recipient emails.

    audience:
      - all: every active subscriber
      - pilgrimage: dream_destination signals Umrah/Hajj/Saudi OR bought
        Saudi / Umrah / Hajj packages
    """
    client = get_supabase_client()
    try:
        query = client.table("newsletter_subscribers").select(
            "email, dream_destination, unsubscribed_at"
        )
        if active_only:
            query = query.is_("unsubscribed_at", "null")
        result = query.execute()
    except Exception as exc:
        logger.exception("newsletter_subscribers list failed")
        raise SupabaseRepositoryError(str(exc)) from exc

    normalized_audience = (audience or "all").strip().lower()
    emails: List[str] = []
    for row in result.data or []:
        email = str(row.get("email") or "").strip().lower()
        if not email:
            continue
        if normalized_audience == "pilgrimage":
            dest = str(row.get("dream_destination") or "").strip().lower()
            if not _looks_like_pilgrimage_interest(dest):
                continue
        emails.append(email)

    if normalized_audience == "pilgrimage":
        buyer_emails = list_pilgrimage_order_emails()
        merged = sorted(set(emails) | buyer_emails)
        return merged

    return emails


_PILGRIMAGE_DEST_TOKENS = (
    "umrah",
    "hajj",
    "saudi",
    "pilgrim",
    "makkah",
    "mecca",
    "madinah",
    "medina",
)


def _looks_like_pilgrimage_interest(value: str) -> bool:
    if not value:
        return False
    lowered = value.lower()
    return any(token in lowered for token in _PILGRIMAGE_DEST_TOKENS)


def list_pilgrimage_order_emails() -> set[str]:
    """Emails that purchased Saudi / Umrah / Hajj related packages."""
    client = get_supabase_client()
    try:
        result = (
            client.table("orders")
            .select("email, country, package_name")
            .execute()
        )
    except Exception as exc:
        logger.exception("pilgrimage order email lookup failed")
        raise SupabaseRepositoryError(str(exc)) from exc

    emails: set[str] = set()
    for row in result.data or []:
        email = str(row.get("email") or "").strip().lower()
        if not email:
            continue
        country = str(row.get("country") or "").strip().lower()
        package = str(row.get("package_name") or "").strip().lower()
        haystack = f"{country} {package}"
        if _looks_like_pilgrimage_interest(haystack):
            emails.add(email)
    return emails


def get_promo_code(code: str) -> Optional[Dict[str, Any]]:
    client = get_supabase_client()
    normalized = code.strip().upper().replace(" ", "")
    try:
        result = (
            client.table("promo_codes")
            .select("*")
            .eq("code", normalized)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        logger.exception("promo_codes lookup failed for %s", normalized)
        raise SupabaseRepositoryError(str(exc)) from exc
    if not result.data:
        return None
    return result.data[0]


def expire_promo_codes() -> int:
    client = get_supabase_client()
    now = datetime.now(timezone.utc).isoformat()
    try:
        result = (
            client.table("promo_codes")
            .update({"is_active": False})
            .eq("is_active", True)
            .lt("ends_at", now)
            .execute()
        )
    except Exception as exc:
        logger.exception("promo_codes expiry sweep failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    return len(result.data or [])


def increment_promo_redemption(code: str) -> None:
    client = get_supabase_client()
    normalized = code.strip().upper().replace(" ", "")
    row = get_promo_code(normalized)
    if not row:
        return
    current = int(row.get("redemption_count") or 0)
    max_redemptions = row.get("max_redemptions")
    if max_redemptions is not None and current >= int(max_redemptions):
        logger.warning("Promo %s already at redemption cap", normalized)
        return
    try:
        query = (
            client.table("promo_codes")
            .update({"redemption_count": current + 1})
            .eq("code", normalized)
        )
        if max_redemptions is not None:
            query = query.lt("redemption_count", int(max_redemptions))
        result = query.execute()
        if not result.data:
            logger.warning(
                "Promo redemption increment lost race for %s (cap may be reached)",
                normalized,
            )
    except Exception as exc:
        logger.warning("promo redemption increment failed for %s", normalized, exc_info=True)


def list_due_insider_issues() -> List[Dict[str, Any]]:
    client = get_supabase_client()
    now = datetime.now(timezone.utc).isoformat()
    try:
        result = (
            client.table("insider_issues")
            .select("*")
            .eq("status", "scheduled")
            .lte("send_at", now)
            .order("send_at")
            .execute()
        )
    except Exception as exc:
        logger.exception("insider_issues due lookup failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    return result.data or []


def mark_insider_issue_status(
    slug: str,
    status: str,
    *,
    error: Optional[str] = None,
) -> None:
    client = get_supabase_client()
    payload: Dict[str, Any] = {"status": status}
    if status == "sent":
        payload["sent_at"] = datetime.now(timezone.utc).isoformat()
        payload["send_error"] = None
    if error:
        payload["send_error"] = error[:500]
    try:
        client.table("insider_issues").update(payload).eq("slug", slug).execute()
    except Exception as exc:
        logger.exception("insider_issues status update failed for %s", slug)
        raise SupabaseRepositoryError(str(exc)) from exc


def create_support_ticket(
    *,
    name: str,
    email: str,
    subject: Optional[str],
    message: str,
    order_number: Optional[str] = None,
    category: Optional[str] = None,
) -> str:
    client = get_supabase_client()
    ticket_number = f"TCK-{uuid4().hex[:8].upper()}"
    payload = {
        "ticket_number": ticket_number,
        "name": name.strip(),
        "email": email.strip().lower(),
        "subject": subject,
        "message": message.strip(),
        "status": "open",
    }
    if order_number:
        payload["order_number"] = order_number.strip().upper()
    if category:
        payload["category"] = category
    try:
        client.table("support_tickets").insert(payload).execute()
    except Exception as exc:
        logger.exception("support_tickets insert failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    return ticket_number


def create_order(
    *,
    email: str,
    country: str,
    price: float,
    flag: Optional[str],
    travel_date: Optional[str],
    package_id: Optional[str] = None,
    phone: Optional[str] = None,
    promo_code: Optional[str] = None,
    promo_discount_cents: Optional[int] = None,
    promo_subtotal_cents: Optional[int] = None,
    total_discount_cents: Optional[int] = None,
    affiliate_metadata: Optional[Dict[str, Any]] = None,
    attribution_metadata: Optional[Dict[str, Any]] = None,
    gift_metadata: Optional[Dict[str, Any]] = None,
    wants_topup: bool = False,
    locale: Optional[str] = None,
) -> CreatedOrder:
    client = get_supabase_client()
    price_cents = int(round(price * 100))
    user_id = _upsert_user_by_email(client, email, phone=phone)
    package = _resolve_package(
        client,
        package_id=package_id,
        country=country,
        price_cents=price_cents,
        flag=flag,
    )
    _validate_managed_package_price(package, price_cents)

    if package_id and not package and not _is_synthetic_plan_id(package_id):
        try:
            managed_probe = (
                _apply_sale_ready_package_filters(
                    client.table("esim_packages")
                    .select("id, is_managed, price_cents, slug")
                    .eq("id", package_id)
                )
                .limit(1)
                .execute()
            )
            if managed_probe.data and managed_probe.data[0].get("is_managed"):
                _validate_managed_package_price(managed_probe.data[0], price_cents)
        except Exception:
            logger.warning("Managed package probe failed for %s", package_id, exc_info=True)

    package_name = (
        package["name"] if package else f"{country} Travel eSIM"
    )
    pkg_id = str(package["id"]) if package else None
    data_total_gb = package.get("data_total_gb") if package else None
    phone_value = phone.strip() if phone and phone.strip() else None

    # Resolve fulfillment for all destinations (map + country→region→global cascade).
    # Saudi still enforced when ESIM_ACCESS_ENFORCE_SAUDI is on.
    from app.services.fulfillment_map import (
        FulfillmentMapError,
        enforce_provider_credentials,
        enforce_saudi_access_policy,
        resolve_fulfillment_target,
    )

    validity_days = None
    if package and package.get("validity_days") is not None:
        try:
            validity_days = int(package["validity_days"])
        except (TypeError, ValueError):
            validity_days = None

    probe_order = {
        "package_id": pkg_id,
        "country": country,
        "data_total_gb": data_total_gb,
        "validity_days": validity_days,
        "metadata": {"wants_topup": bool(wants_topup)},
    }
    fulfillment_target = resolve_fulfillment_target(probe_order, package=package)
    try:
        enforce_saudi_access_policy(probe_order, fulfillment_target)
        enforce_provider_credentials(fulfillment_target)
    except FulfillmentMapError as exc:
        raise SupabaseRepositoryError(str(exc)) from exc

    order_number = _generate_order_number()
    metadata: Dict[str, Any] = {}
    if phone_value:
        metadata["phone"] = phone_value
    if wants_topup:
        metadata["wants_topup"] = True
    if validity_days is not None:
        metadata["validity_days"] = validity_days

    if fulfillment_target:
        metadata["fulfillment_plan"] = {
            "catalog_key": fulfillment_target.catalog_key,
            "provider": fulfillment_target.provider,
            "provider_sku": fulfillment_target.provider_sku,
            "provider_slug": fulfillment_target.provider_slug,
            "wholesale_cents": fulfillment_target.wholesale_cents,
            "source": fulfillment_target.source,
            "data_gb": fulfillment_target.data_gb,
            "validity_days": fulfillment_target.validity_days,
        }

    regional_id = resolve_regional_product_by_display_name(country)
    if regional_id:
        product = get_regional_product(regional_id) or {}
        metadata["product_type"] = "regional"
        metadata["region_slug"] = product.get("route_slug")
        metadata["regional_product_id"] = regional_id
        metadata["coverage_countries"] = product.get("countries") or []
        metadata["coverage_exclusions"] = product.get("exclusions") or []

    if promo_code and promo_discount_cents is not None:
        metadata["promo"] = {
            "code": promo_code.strip().upper(),
            "discount_cents": int(promo_discount_cents),
            "subtotal_cents": int(promo_subtotal_cents or price_cents),
        }

    if affiliate_metadata:
        metadata["affiliate"] = affiliate_metadata

    if attribution_metadata:
        metadata["attribution"] = attribution_metadata

    if gift_metadata:
        metadata["gift"] = gift_metadata
    locale_code = (locale or "").strip().lower().split("-")[0][:8]
    if locale_code in {"en", "es", "ar"}:
        metadata["locale"] = locale_code

    applied_discount = int(total_discount_cents or 0)
    if applied_discount <= 0 and promo_code and promo_discount_cents is not None:
        applied_discount = int(promo_discount_cents)
    if applied_discount > 0:
        price_cents = max(0, price_cents - applied_discount)

    payload: Dict[str, Any] = {
        "order_number": order_number,
        "user_id": user_id,
        "package_id": pkg_id,
        "email": email.strip().lower(),
        "country": country,
        "flag_emoji": flag,
        "package_name": package_name,
        "amount_cents": price_cents,
        "currency": (package or {}).get("currency") or "USD",
        "status": "pending",
        "travel_date": _parse_travel_date(travel_date),
        "data_total_gb": data_total_gb,
        "data_used_gb": 0,
        "metadata": metadata,
    }
    # Never set legacy plan_id: it FKs public.plans, not esim_packages.
    if pkg_id is None:
        payload.pop("package_id", None)

    try:
        result = client.table("orders").insert(payload).execute()
    except Exception as exc:
        logger.exception("orders insert failed")
        message = str(exc)
        if "Could not find the table" in message or "PGRST205" in message:
            raise SupabaseRepositoryError(
                "Checkout tables are missing. Run supabase/bootstrap_checkout_minimal.sql "
                "in the Supabase SQL Editor, then retry."
            ) from exc
        raise SupabaseRepositoryError(message) from exc

    if not result.data:
        raise SupabaseRepositoryError("Order insert returned no data")
    row = result.data[0]
    return CreatedOrder(
        order=_row_to_order(row),
        order_id=str(row["id"]),
        package=package,
    )


def _fetch_order_row(
    client: Client,
    *,
    order_number: Optional[str] = None,
    stripe_checkout_session_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    query = client.table("orders").select("*")
    if order_number:
        query = query.eq("order_number", order_number)
    elif stripe_checkout_session_id:
        query = query.eq("stripe_checkout_session_id", stripe_checkout_session_id)
    else:
        return None
    result = query.limit(1).execute()
    if not result.data:
        return None
    return result.data[0]


def get_order_row_by_stripe_session(session_id: str) -> Optional[Dict[str, Any]]:
    client = get_supabase_client()
    try:
        return _fetch_order_row(client, stripe_checkout_session_id=session_id)
    except Exception as exc:
        logger.exception("Order fetch by Stripe session failed")
        raise SupabaseRepositoryError(str(exc)) from exc


def get_order_row_by_order_number(order_number: str) -> Optional[Dict[str, Any]]:
    client = get_supabase_client()
    try:
        return _fetch_order_row(client, order_number=order_number)
    except Exception as exc:
        logger.exception("Order fetch by order_number failed")
        raise SupabaseRepositoryError(str(exc)) from exc


# Alias used by scripts/fulfill_order.py
get_order_row = get_order_row_by_order_number


def merge_order_metadata(order_number: str, patch: Dict[str, Any]) -> Dict[str, Any]:
    client = get_supabase_client()
    row = _fetch_order_row(client, order_number=order_number)
    if not row:
        raise SupabaseRepositoryError(f"Order not found: {order_number}")

    metadata = row.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}
    merged = {**metadata, **patch}
    # Deep-merge reminder flags so cron jobs don't wipe each other
    if isinstance(patch.get("reminders"), dict):
        existing = metadata.get("reminders") if isinstance(metadata.get("reminders"), dict) else {}
        merged["reminders"] = {**existing, **patch["reminders"]}

    if isinstance(patch.get("fulfillment"), dict):
        existing = metadata.get("fulfillment") if isinstance(metadata.get("fulfillment"), dict) else {}
        merged["fulfillment"] = {**existing, **patch["fulfillment"]}

    if isinstance(patch.get("topups"), dict):
        existing = metadata.get("topups") if isinstance(metadata.get("topups"), dict) else {}
        merged_topups = {**existing, **patch["topups"]}
        if isinstance(patch["topups"].get("history"), list):
            if isinstance(existing.get("history"), list):
                merged_topups["history"] = patch["topups"]["history"]
        merged["topups"] = merged_topups

    if isinstance(patch.get("pending_paypal_topups"), dict):
        existing = (
            metadata.get("pending_paypal_topups")
            if isinstance(metadata.get("pending_paypal_topups"), dict)
            else {}
        )
        merged["pending_paypal_topups"] = {**existing, **patch["pending_paypal_topups"]}

    if isinstance(patch.get("usage_snapshot"), dict):
        merged["usage_snapshot"] = patch["usage_snapshot"]

    if isinstance(patch.get("customer"), dict):
        existing = metadata.get("customer") if isinstance(metadata.get("customer"), dict) else {}
        merged["customer"] = {**existing, **patch["customer"]}

    if isinstance(patch.get("attribution"), dict):
        existing = metadata.get("attribution") if isinstance(metadata.get("attribution"), dict) else {}
        merged["attribution"] = {**existing, **patch["attribution"]}

    if isinstance(patch.get("stripe_payment"), dict):
        existing = (
            metadata.get("stripe_payment")
            if isinstance(metadata.get("stripe_payment"), dict)
            else {}
        )
        merged["stripe_payment"] = {**existing, **patch["stripe_payment"]}

    if isinstance(patch.get("paypal"), dict):
        existing = metadata.get("paypal") if isinstance(metadata.get("paypal"), dict) else {}
        merged["paypal"] = {**existing, **patch["paypal"]}

    try:
        client.table("orders").update({"metadata": merged}).eq(
            "order_number", order_number
        ).execute()
    except Exception as exc:
        logger.exception("orders metadata merge failed for %s", order_number)
        raise SupabaseRepositoryError(str(exc)) from exc
    return merged


def mark_order_paid(
    *,
    order_number: Optional[str] = None,
    stripe_checkout_session_id: Optional[str] = None,
    stripe_payment_intent_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Transition order pending → paid. Idempotent if already paid or delivered.
    Returns the updated order row, or None if not found.
    """
    client = get_supabase_client()
    row = _fetch_order_row(
        client,
        order_number=order_number,
        stripe_checkout_session_id=stripe_checkout_session_id,
    )
    if not row:
        return None

    current_status = row.get("status")
    if current_status in ("paid", "delivered", "active"):
        logger.info(
            "Order %s already %s; skipping paid transition",
            row["order_number"],
            current_status,
        )
        return row

    if current_status != "pending":
        logger.warning(
            "Order %s in unexpected status %s for mark_order_paid",
            row["order_number"],
            current_status,
        )
        return row

    now = datetime.now(timezone.utc).isoformat()
    updates: Dict[str, Any] = {
        "status": "paid",
        "paid_at": now,
    }
    if stripe_payment_intent_id:
        updates["stripe_payment_intent_id"] = stripe_payment_intent_id

    try:
        result = (
            client.table("orders")
            .update(updates)
            .eq("order_number", row["order_number"])
            .eq("status", "pending")
            .execute()
        )
    except Exception as exc:
        logger.exception("mark_order_paid failed for %s", row["order_number"])
        raise SupabaseRepositoryError(str(exc)) from exc

    if result.data:
        return result.data[0]

    refreshed = _fetch_order_row(client, order_number=row["order_number"])
    return refreshed


def mark_order_delivered(
    order_number: str,
    *,
    qr_code_url: str,
    activation_code: str,
    metadata_patch: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    client = get_supabase_client()
    row = _fetch_order_row(client, order_number=order_number)
    if not row:
        raise SupabaseRepositoryError(f"Order not found: {order_number}")

    metadata = row.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}
    if metadata_patch:
        metadata = {**metadata, **metadata_patch}

    now = datetime.now(timezone.utc).isoformat()
    updates: Dict[str, Any] = {
        "status": "delivered",
        "fulfilled_at": now,
        "qr_code_url": qr_code_url,
        "activation_code": activation_code,
        "metadata": metadata,
    }

    try:
        result = (
            client.table("orders")
            .update(updates)
            .eq("order_number", order_number)
            .execute()
        )
    except Exception as exc:
        logger.exception("mark_order_delivered failed for %s", order_number)
        raise SupabaseRepositoryError(str(exc)) from exc

    if not result.data:
        raise SupabaseRepositoryError("Delivered update returned no data")
    return result.data[0]


def update_order_stripe_session(
    order_number: str,
    stripe_checkout_session_id: str,
) -> None:
    client = get_supabase_client()
    try:
        client.table("orders").update(
            {"stripe_checkout_session_id": stripe_checkout_session_id}
        ).eq("order_number", order_number).execute()
    except Exception as exc:
        logger.exception(
            "orders stripe_checkout_session_id update failed for %s",
            order_number,
        )
        raise SupabaseRepositoryError(str(exc)) from exc


def update_order_customer_email(order_number: str, email: str) -> None:
    """Set/replace buyer email after Stripe collects it (optional-email checkout)."""
    normalized = (email or "").strip().lower()
    if not normalized or "@" not in normalized:
        return
    client = get_supabase_client()
    try:
        client.table("orders").update({"email": normalized}).eq(
            "order_number", order_number
        ).execute()
        _upsert_user_by_email(client, normalized)
    except Exception as exc:
        logger.exception("orders email update failed for %s", order_number)
        raise SupabaseRepositoryError(str(exc)) from exc


def update_order_stripe_payment_intent(
    order_number: str,
    stripe_payment_intent_id: str,
) -> None:
    client = get_supabase_client()
    try:
        client.table("orders").update(
            {"stripe_payment_intent_id": stripe_payment_intent_id}
        ).eq("order_number", order_number).execute()
    except Exception as exc:
        logger.exception(
            "orders stripe_payment_intent_id update failed for %s",
            order_number,
        )
        raise SupabaseRepositoryError(str(exc)) from exc


def get_order_row_by_stripe_payment_intent(
    payment_intent_id: str,
) -> Optional[Dict[str, Any]]:
    client = get_supabase_client()
    normalized = (payment_intent_id or "").strip()
    if not normalized:
        return None
    try:
        result = (
            client.table("orders")
            .select("*")
            .eq("stripe_payment_intent_id", normalized)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        logger.exception("Order fetch by Stripe payment intent failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    if not result.data:
        return None
    return result.data[0]


def lookup_order_by_stripe_payment_intent(
    payment_intent_id: str,
    *,
    email: Optional[str] = None,
) -> Optional[Order]:
    row = get_order_row_by_stripe_payment_intent(payment_intent_id.strip())
    if not row:
        return None
    if email and not order_access_email_matches(row, email):
        return None
    allowance = get_breakage_allowance_by_order_id(str(row["id"]))
    _, order = enrich_order_row(row, allowance_row=allowance)
    return order


def get_order_row_by_iccid(iccid: str) -> Optional[Dict[str, Any]]:
    """Fetch an order by Simbase ICCID."""
    client = get_supabase_client()
    normalized = (iccid or "").strip()
    if not normalized:
        return None
    try:
        result = (
            client.table("orders")
            .select("*")
            .eq("iccid", normalized)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        logger.exception("Order fetch by iccid failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    if not result.data:
        return None
    return result.data[0]


def attach_simbase_profile(
    order_number: str,
    *,
    iccid: str,
    smdp_address: str,
    activation_code: str,
    lpa_string: str,
    data_limit_bytes: Optional[int] = None,
    plan_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist Simbase profile fields on an order after provisioning."""
    client = get_supabase_client()
    row = _fetch_order_row(client, order_number=order_number)
    if not row:
        raise SupabaseRepositoryError(f"Order not found: {order_number}")

    updates: Dict[str, Any] = {
        "iccid": iccid.strip(),
        "smdp_address": smdp_address.strip(),
        "activation_code": activation_code.strip(),
        "lpa_string": lpa_string.strip(),
    }
    if data_limit_bytes is not None:
        updates["data_limit_bytes"] = int(data_limit_bytes)
    if plan_name:
        updates["package_name"] = plan_name

    try:
        result = (
            client.table("orders")
            .update(updates)
            .eq("order_number", order_number)
            .execute()
        )
    except Exception as exc:
        logger.exception("attach_simbase_profile failed for %s", order_number)
        raise SupabaseRepositoryError(str(exc)) from exc

    if not result.data:
        raise SupabaseRepositoryError("Simbase profile update returned no data")
    return result.data[0]


def mark_order_suspended(
    iccid: str,
    *,
    usage_bytes: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """
    Set order status to suspended after Simbase disables the SIM.
    Idempotent if already suspended/expired.
    """
    client = get_supabase_client()
    row = get_order_row_by_iccid(iccid)
    if not row:
        return None

    current = row.get("status")
    if current in ("suspended", "expired", "refunded"):
        return row

    metadata = row.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}
    simbase_meta = metadata.get("simbase") or {}
    if not isinstance(simbase_meta, dict):
        simbase_meta = {}
    simbase_meta = {
        **simbase_meta,
        "usage_guard": "suspended",
        "suspended_at": datetime.now(timezone.utc).isoformat(),
        "usage_bytes": usage_bytes,
    }
    metadata = {**metadata, "simbase": simbase_meta}

    updates: Dict[str, Any] = {"status": "suspended", "metadata": metadata}
    if usage_bytes is not None:
        try:
            updates["data_used_gb"] = round(float(usage_bytes) / (1024 ** 3), 4)
        except (TypeError, ValueError):
            pass

    try:
        result = (
            client.table("orders")
            .update(updates)
            .eq("id", row["id"])
            .execute()
        )
    except Exception as exc:
        logger.exception("mark_order_suspended failed for iccid=%s", iccid)
        raise SupabaseRepositoryError(str(exc)) from exc

    if result.data:
        return result.data[0]
    return get_order_row_by_iccid(iccid)


def suspend_order_by_iccid(
    iccid: str,
    *,
    usage_bytes: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """Alias used by the Simbase usage-guard webhook."""
    return mark_order_suspended(iccid, usage_bytes=usage_bytes)


def lookup_order(order_id: str, email: str) -> Optional[Order]:
    client = get_supabase_client()
    # Order IDs are stored uppercase (NL-XXXXXXXX); normalize customer input.
    order_number = order_id.strip().upper()

    try:
        result = (
            client.table("orders")
            .select("*")
            .eq("order_number", order_number)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        logger.exception("orders lookup failed")
        raise SupabaseRepositoryError(str(exc)) from exc

    if not result.data:
        return None
    row = result.data[0]
    if not order_access_email_matches(row, email):
        return None
    allowance = get_breakage_allowance_by_order_id(str(row["id"]))
    _, order = enrich_order_row(row, allowance_row=allowance)
    return order


def list_order_rows_for_email(email: str, *, limit: int = 25) -> List[Dict[str, Any]]:
    """Return recent orders for a buyer email (newest first)."""
    client = get_supabase_client()
    normalized = email.strip().lower()
    if not normalized:
        return []
    try:
        result = (
            client.table("orders")
            .select("*")
            .eq("email", normalized)
            .order("created_at", desc=True)
            .limit(max(1, min(int(limit), 50)))
            .execute()
        )
    except Exception as exc:
        logger.exception("list_order_rows_for_email failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    return [row for row in (result.data or []) if isinstance(row, dict)]


def list_orders_for_email(email: str, *, limit: int = 25) -> List[Order]:
    """Enrich rows into customer Order models for My eSIMs."""
    orders: List[Order] = []
    for row in list_order_rows_for_email(email, limit=limit):
        if not order_access_email_matches(row, email):
            continue
        allowance = get_breakage_allowance_by_order_id(str(row["id"]))
        _, order = enrich_order_row(row, allowance_row=allowance)
        orders.append(order)
    return orders


def lookup_order_by_stripe_session(
    session_id: str,
    *,
    email: Optional[str] = None,
) -> Optional[Order]:
    """Resolve order after Stripe redirect (success page)."""
    row = get_order_row_by_stripe_session(session_id.strip())
    if not row:
        return None
    if email and not order_access_email_matches(row, email):
        return None
    allowance = get_breakage_allowance_by_order_id(str(row["id"]))
    _, order = enrich_order_row(row, allowance_row=allowance)
    return order


# Supabase UI label: "Mobile Data Plans" → PostgreSQL table name:
MOBILE_DATA_PLANS_TABLE = "mobile_data_plans"
PRICING_RULES_TABLE = "pricing_rules"


def fetch_active_pricing_rules() -> list[Dict[str, Any]]:
    """Return all active pricing_rules for hierarchy resolution."""
    client = get_supabase_client()
    try:
        result = (
            client.table(PRICING_RULES_TABLE)
            .select(
                "rule_name, scope, target_id, multiplier, fixed_buffer, "
                "min_margin_amount, price_suffix_rule, is_active"
            )
            .eq("is_active", True)
            .execute()
        )
    except Exception as exc:
        logger.exception("pricing_rules fetch failed")
        raise SupabaseRepositoryError(str(exc)) from exc

    return list(result.data or [])


def _normalize_country_id(country_id: str) -> str:
    """Map URL-friendly country keys to catalog ids."""
    raw = country_id.strip().lower().replace("_", "-")
    aliases = {
        "united-states": "usa",
        "us": "usa",
        "united-kingdom": "uk",
        "gb": "uk",
        "saudi": "saudi-arabia",
        "umrah": "saudi-arabia",
        "hajj": "saudi-arabia",
        "eu": "europe",
        "schengen": "europe",
        "saudi-turkey": "saudi-turkey",
        "saudi-egypt": "saudi-egypt",
        "saudi-morocco": "saudi-morocco",
        "saudi + turkey": "saudi-turkey",
        "saudi + egypt": "saudi-egypt",
        "saudi + morocco": "saudi-morocco",
    }
    cleaned = re.sub(r"[^a-z0-9]+", "-", raw).strip("-")
    return aliases.get(raw, aliases.get(cleaned, cleaned))


def _parse_plan_price(row: Dict[str, Any]) -> float:
    if row.get("price_cents") is not None:
        return round(float(row["price_cents"]) / 100.0, 2)
    if row.get("price") is not None:
        return round(float(row["price"]), 2)
    if row.get("amount") is not None:
        return round(float(row["amount"]), 2)
    return 0.0


def _is_rechargeable_plan(row: Dict[str, Any]) -> bool:
    for key in ("rechargeable", "is_rechargeable", "is_pay_as_you_go", "pay_as_you_go"):
        if row.get(key) is True:
            return True

    plan_type = str(row.get("plan_type") or row.get("type") or "").lower()
    if plan_type in {"payg", "pay-as-you-go", "rechargeable", "flex"}:
        return True

    name = str(row.get("name") or "").lower()
    return "pay-as-you-go" in name or "pay as you go" in name


def _map_mobile_data_plan_row(
    row: Dict[str, Any],
    country_id: str,
    *,
    pricing_rules: list[Dict[str, Any]],
) -> Dict[str, Any]:
    data_gb = row.get("data_gb")
    if data_gb is None and row.get("data_total_gb") is not None:
        data_gb = row.get("data_total_gb")

    duration_days = row.get("duration_days")
    if duration_days is None:
        duration_days = row.get("validity_days")

    rechargeable = _is_rechargeable_plan(row)
    plan_category = normalize_plan_category(row, is_rechargeable=rechargeable)
    is_featured = bool(row.get("is_featured"))

    try:
        rule = select_pricing_rule_hierarchy(
            pricing_rules,
            country_id=country_id,
            region_id=row.get("region_id"),
        )
        price, pricing_strategy, margin_status, formatted_price_parts = (
            resolve_plan_price(row, rule)
        )
    except ValueError as exc:
        raise SupabaseRepositoryError(str(exc)) from exc

    return {
        "id": str(row["id"]),
        "country_id": str(row.get("country_id") or country_id),
        "name": row.get("name") or "Plan",
        "data_gb": float(data_gb) if data_gb is not None else None,
        "duration_days": duration_days,
        "price": price,
        "formatted_price_parts": formatted_price_parts,
        "currency": row.get("currency") or "USD",
        "is_rechargeable": rechargeable,
        "is_pay_as_you_go": rechargeable,
        "pricing_strategy": pricing_strategy,
        "margin_status": margin_status,
        "plan_category": plan_category,
        "display_badge": resolve_display_badge(
            plan_category=plan_category,
            is_featured=is_featured,
        ),
        "coming_soon": bool(row.get("coming_soon")),
    }


def _group_plans_by_category(
    plans: list[Dict[str, Any]],
) -> Dict[str, list[Dict[str, Any]]]:
    groups: Dict[str, list[Dict[str, Any]]] = {
        "fixed": [],
        "unlimited": [],
        "flexible": [],
    }
    for plan in plans:
        category = plan.get("plan_category") or "fixed"
        groups.setdefault(category, []).append(plan)
    return groups


def _fetch_country_metadata(
    client: Client, country_id: str
) -> Dict[str, Optional[str]]:
    """Best-effort country label/flag from optional countries table."""
    for table in ("countries", "country"):
        try:
            result = (
                client.table(table)
                .select("id, slug, name, flag_emoji, flag")
                .or_(f"slug.eq.{country_id},id.eq.{country_id}")
                .limit(1)
                .execute()
            )
            if result.data:
                row = result.data[0]
                return {
                    "country_name": row.get("name"),
                    "flag": row.get("flag_emoji") or row.get("flag"),
                }
        except Exception:
            continue
    return {"country_name": None, "flag": None}


def get_plans_by_country(country_id: str) -> Dict[str, Any]:
    """
    Return browsable plans for a country from public.mobile_data_plans
    (Supabase display name: "Mobile Data Plans").

    When no seeded rows exist, fall back to regional pricing templates so every
    destination still has browsable plans (same system checkout uses to
    auto-provision esim_packages).
    """
    client = get_supabase_client()
    normalized = _normalize_country_id(country_id)
    regional_product_id = resolve_regional_product_slug(normalized)
    if not regional_product_id:
        regional_product_id = resolve_regional_product_by_display_name(country_id)
    if not regional_product_id:
        regional_product_id = resolve_regional_product_by_display_name(normalized)

    if regional_product_id:
        source_rows = build_regional_product_rows(regional_product_id)
        path_brand = resolve_path_brand_key(normalized) or resolve_path_brand_key(
            country_id
        )
        if path_brand:
            source_rows = apply_path_brand_retail(source_rows, path_brand)
        product = get_regional_product(regional_product_id) or {}
        meta = {
            "country_name": product.get("display_name"),
            "flag": product.get("flag_emoji"),
        }
        plan_country_id = regional_product_id
        product_type = "regional"
        coverage_countries = product.get("countries") or []
        coverage_exclusions = product.get("exclusions") or []
        region_slug = product.get("route_slug")
    else:
        lookup_ids = list(dict.fromkeys([country_id.strip(), normalized]))
        product_type = "single"
        coverage_countries = []
        coverage_exclusions = []
        region_slug = None

        rows: list[Dict[str, Any]] = []
        try:
            for lookup_id in lookup_ids:
                result = (
                    client.table(MOBILE_DATA_PLANS_TABLE)
                    .select("*")
                    .eq("country_id", lookup_id)
                    .execute()
                )
                rows = result.data or []
                if rows:
                    break
        except Exception as exc:
            logger.exception(
                "%s fetch failed for country_id=%s",
                MOBILE_DATA_PLANS_TABLE,
                country_id,
            )
            raise SupabaseRepositoryError(str(exc)) from exc

        active_rows = [
            row
            for row in rows
            if row.get("is_active", row.get("active", True)) is not False
        ]
        source_rows = active_rows or rows

        # Sparse DB seeds (e.g. one France plan) should not hide the full
        # regional catalog — travelers always see a complete 5-plan lineup.
        min_catalog_plans = 4
        if len(source_rows) < min_catalog_plans:
            template_rows = build_template_mobile_data_rows(normalized)
            if template_rows and len(template_rows) > len(source_rows):
                logger.info(
                    "Sparse catalog for country_id=%s (%s plans); "
                    "using regional template (%s plans)",
                    normalized,
                    len(source_rows),
                    len(template_rows),
                )
                source_rows = template_rows
            elif not source_rows and template_rows:
                logger.info(
                    "Serving regional template plans for country_id=%s (%s plans)",
                    normalized,
                    len(template_rows),
                )
                source_rows = template_rows

        meta = _fetch_country_metadata(client, normalized)
        if source_rows:
            first = source_rows[0]
            meta["country_name"] = meta.get("country_name") or first.get("country_name")
            meta["flag"] = meta.get("flag") or first.get("flag_emoji") or first.get("flag")

        if not meta.get("country_name"):
            display_name, _ = resolve_country_identity(normalized)
            meta["country_name"] = display_name

        plan_country_id = normalized
        if source_rows:
            plan_country_id = str(source_rows[0].get("country_id") or normalized)

    source_rows.sort(
        key=lambda row: (
            row.get("sort_order") if row.get("sort_order") is not None else 999,
            str(row.get("name") or ""),
        )
    )

    try:
        pricing_rules = fetch_active_pricing_rules()
    except SupabaseRepositoryError:
        raise
    except Exception as exc:
        logger.exception("pricing_rules load failed")
        raise SupabaseRepositoryError(str(exc)) from exc

    if not pricing_rules:
        raise SupabaseRepositoryError(
            "No active pricing rules configured. Add rows to pricing_rules."
        )

    if not has_global_pricing_rule(pricing_rules):
        raise SupabaseRepositoryError(
            "No active GLOBAL pricing rule configured. Margins cannot be computed."
        )

    plans = [
        _map_mobile_data_plan_row(
            row,
            str(row.get("country_id") or plan_country_id),
            pricing_rules=pricing_rules,
        )
        for row in source_rows
    ]
    plan_groups = _group_plans_by_category(plans)

    result: Dict[str, Any] = {
        "country_id": plan_country_id,
        "country_name": meta.get("country_name") or normalized.replace("-", " ").title(),
        "flag": meta.get("flag"),
        "plans": plans,
        "plan_groups": plan_groups,
        "product_type": product_type,
    }
    if product_type == "regional":
        result["coverage_countries"] = coverage_countries
        result["coverage_exclusions"] = coverage_exclusions
        result["region_slug"] = region_slug
    return result


def ping_database() -> bool:
    """Lightweight connectivity check for health endpoint.

    Prefer mobile_data_plans (live catalog used by /api/v1/plans). Fall back to
    esim_packages for older deployments that only have the checkout SKU table.
    """
    client = get_supabase_client()
    for table in (MOBILE_DATA_PLANS_TABLE, "esim_packages"):
        try:
            client.table(table).select("id").limit(1).execute()
            return True
        except Exception:
            logger.warning("Supabase ping failed for table=%s", table, exc_info=True)
    return False


# —— Breakage allowance ledger ——


def create_breakage_allowance(payload: Dict[str, Any]) -> Dict[str, Any]:
    client = get_supabase_client()
    try:
        result = client.table("breakage_allowances").insert(payload).execute()
    except Exception as exc:
        logger.exception("breakage_allowances insert failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    if not result.data:
        raise SupabaseRepositoryError("breakage_allowances insert returned no data")
    return result.data[0]


def get_breakage_allowance_by_order_id(order_id: str) -> Optional[Dict[str, Any]]:
    client = get_supabase_client()
    try:
        result = (
            client.table("breakage_allowances")
            .select("*")
            .eq("order_id", order_id)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        logger.exception("breakage_allowances fetch failed for order_id=%s", order_id)
        raise SupabaseRepositoryError(str(exc)) from exc
    if not result.data:
        return None
    return result.data[0]


def get_breakage_allowance_by_order_number(order_number: str) -> Optional[Dict[str, Any]]:
    client = get_supabase_client()
    try:
        result = (
            client.table("breakage_allowances")
            .select("*")
            .eq("order_number", order_number)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        logger.exception(
            "breakage_allowances fetch failed for order_number=%s", order_number
        )
        raise SupabaseRepositoryError(str(exc)) from exc
    if not result.data:
        return None
    return result.data[0]


def update_breakage_allowance(
    allowance_id: str,
    updates: Dict[str, Any],
) -> Dict[str, Any]:
    client = get_supabase_client()
    try:
        result = (
            client.table("breakage_allowances")
            .update(updates)
            .eq("id", allowance_id)
            .execute()
        )
    except Exception as exc:
        logger.exception("breakage_allowances update failed for id=%s", allowance_id)
        raise SupabaseRepositoryError(str(exc)) from exc
    if not result.data:
        raise SupabaseRepositoryError("breakage_allowances update returned no data")
    return result.data[0]


def list_breakage_allowances_for_sync(*, limit: int = 200) -> list[Dict[str, Any]]:
    """Active/pending allowances that may need provider usage sync or expiry enforcement."""
    client = get_supabase_client()
    try:
        result = (
            client.table("breakage_allowances")
            .select("*")
            .in_("status", ["pending", "active"])
            .order("valid_until")
            .limit(limit)
            .execute()
        )
    except Exception as exc:
        logger.exception("breakage_allowances sync list failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    return list(result.data or [])


def record_breakage_usage_event(payload: Dict[str, Any]) -> Dict[str, Any]:
    client = get_supabase_client()
    try:
        result = client.table("breakage_usage_events").insert(payload).execute()
    except Exception as exc:
        logger.exception("breakage_usage_events insert failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    if not result.data:
        raise SupabaseRepositoryError("breakage_usage_events insert returned no data")
    return result.data[0]


def list_orders_for_expiry_reminders(
    *,
    since_iso: str,
    limit: int = 100,
) -> list[Dict[str, Any]]:
    """Recent delivered/active orders that may need validity reminder emails."""
    client = get_supabase_client()
    try:
        result = (
            client.table("orders")
            .select("*")
            .in_("status", ["delivered", "active", "paid", "expired", "suspended"])
            .gte("created_at", since_iso)
            .order("created_at", desc=True)
            .limit(limit)
            .execute()
        )
    except Exception as exc:
        logger.exception("list_orders_for_expiry_reminders failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    return list(result.data or [])


def list_orders_for_usage_sync(
    *,
    since_iso: str,
    limit: int = 150,
) -> list[Dict[str, Any]]:
    """Recent delivered/active orders for provider usage polling."""
    client = get_supabase_client()
    try:
        result = (
            client.table("orders")
            .select("*")
            .in_("status", ["delivered", "active", "suspended"])
            .gte("created_at", since_iso)
            .order("updated_at", desc=True)
            .limit(max(1, min(int(limit), 300)))
            .execute()
        )
    except Exception as exc:
        logger.exception("list_orders_for_usage_sync failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    return [row for row in (result.data or []) if isinstance(row, dict)]


def list_orders_for_install_reminders(
    *,
    since_iso: str,
    limit: int = 100,
) -> list[Dict[str, Any]]:
    """Recent fulfilled orders that may need an install-help nudge."""
    client = get_supabase_client()
    try:
        result = (
            client.table("orders")
            .select("*")
            .in_("status", ["delivered", "paid", "active"])
            .gte("fulfilled_at", since_iso)
            .order("fulfilled_at", desc=True)
            .limit(limit)
            .execute()
        )
    except Exception as exc:
        logger.exception("list_orders_for_install_reminders failed")
        raise SupabaseRepositoryError(str(exc)) from exc
    return list(result.data or [])

