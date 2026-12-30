"""
Offline audit: Telna remaps + storefront template fulfillment vs locked SKU maps.

Use from tests or: python3 -m app.services.fulfillment_audit
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from app.api.regional_inventory import (
    REGIONAL_TEMPLATES,
    parse_data_total_gb,
    plan_data_label,
    PLAN_KEYS_ORDER,
)
from app.services.zesimo_sku_map import ZESIMO_SKU_MAP, get_sku


def _static_maps() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    from app.services.fulfillment_map import STATIC_FULFILLMENT_MAP, STATIC_ME_ACCESS_MAP

    return STATIC_FULFILLMENT_MAP, STATIC_ME_ACCESS_MAP

# Post-migration expectations (20261230120000)
TELNA_REMAP_ROWS: List[Dict[str, Any]] = [
    {"catalog_key": "eu-1gb-5", "country_slug": "regional-europe", "data_gb": 1.0, "validity_days": 7, "provider": "zesimo", "provider_sku": "11701"},
    {"catalog_key": "eu-3gb-7", "country_slug": "regional-europe", "data_gb": 3.0, "validity_days": 30, "provider": "zesimo", "provider_sku": "11705"},
    {"catalog_key": "eu-5gb-15", "country_slug": "regional-europe", "data_gb": 5.0, "validity_days": 30, "provider": "zesimo", "provider_sku": "11707"},
    {"catalog_key": "as-1gb-5", "country_slug": "regional-asia-pacific", "data_gb": 1.0, "validity_days": 7, "provider": "zesimo", "provider_sku": "11745"},
    {"catalog_key": "as-3gb-7", "country_slug": "regional-asia-pacific", "data_gb": 3.0, "validity_days": 30, "provider": "zesimo", "provider_sku": "11734"},
    {"catalog_key": "as-5gb-15", "country_slug": "regional-asia-pacific", "data_gb": 5.0, "validity_days": 30, "provider": "zesimo", "provider_sku": "11733"},
    {"catalog_key": "na-1gb-5", "country_slug": "regional-north-america", "data_gb": 1.0, "validity_days": 7, "provider": "zesimo", "provider_sku": "580"},
    {"catalog_key": "na-3gb-7", "country_slug": "regional-north-america", "data_gb": 3.0, "validity_days": 30, "provider": "zesimo", "provider_sku": "2290"},
    {"catalog_key": "na-5gb-15", "country_slug": "regional-north-america", "data_gb": 5.0, "validity_days": 30, "provider": "zesimo", "provider_sku": "7063"},
    {"catalog_key": "gl-3gb-7", "country_slug": "regional-global", "data_gb": 3.0, "validity_days": 30, "provider": "zesimo", "provider_sku": "11804"},
    {"catalog_key": "gl-5gb-15", "country_slug": "regional-global", "data_gb": 5.0, "validity_days": 30, "provider": "zesimo", "provider_sku": "11806"},
    {"catalog_key": "mx-1gb-5", "country_slug": "mexico", "data_gb": 1.0, "validity_days": 7, "provider": "esimaccess", "provider_sku": "CKH518"},
    {"catalog_key": "mx-3gb-7", "country_slug": "mexico", "data_gb": 5.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH645"},
    {"catalog_key": "mx-5gb-15", "country_slug": "mexico", "data_gb": 10.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "P84BJ7UTL"},
    {"catalog_key": "israel-1gb-5", "country_slug": "israel", "data_gb": 1.0, "validity_days": 7, "provider": "esimaccess", "provider_sku": "CKH223"},
    {"catalog_key": "israel-3gb-7", "country_slug": "israel", "data_gb": 5.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH225"},
    {"catalog_key": "israel-5gb-15", "country_slug": "israel", "data_gb": 10.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH226"},
    {"catalog_key": "tunisia-1gb-5", "country_slug": "tunisia", "data_gb": 1.0, "validity_days": 7, "provider": "esimaccess", "provider_sku": "KR001"},
    {"catalog_key": "tunisia-3gb-7", "country_slug": "tunisia", "data_gb": 5.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "KR003"},
    {"catalog_key": "tunisia-5gb-15", "country_slug": "tunisia", "data_gb": 10.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "KR004"},
    {"catalog_key": "cyprus-1gb-5", "country_slug": "cyprus", "data_gb": 1.0, "validity_days": 7, "provider": "esimaccess", "provider_sku": "CKH208"},
    {"catalog_key": "cyprus-3gb-7", "country_slug": "cyprus", "data_gb": 5.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH119"},
    {"catalog_key": "cyprus-5gb-15", "country_slug": "cyprus", "data_gb": 10.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH210"},
]

_LIVE_PROVIDERS = frozenset({"esimaccess", "zesimo", "citrus", "mock"})
_RETIRED = frozenset({"telna", "weconnect"})

# Locked in data/provider-cutover/telna_weconnect_replacement.sql (Mexico primaries).
_MX_ACCESS_SKUS = frozenset({"CKH518", "CKH645", "P84BJ7UTL"})


@dataclass
class AuditIssue:
    severity: str  # error | warn
    code: str
    message: str


def _zesimo_by_package_id(package_id: str) -> Optional[Dict[str, Any]]:
    for row in ZESIMO_SKU_MAP:
        if str(row.get("package_id")) == str(package_id):
            return row
    return None


def _access_static_index() -> Dict[Tuple[str, str], Dict[str, Any]]:
    static, me = _static_maps()
    idx: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for row in static + me:
        if not row.get("is_active", True):
            continue
        provider = str(row.get("provider") or "").lower()
        sku = str(row.get("provider_sku") or "")
        if provider and sku:
            idx[(provider, sku)] = row
    return idx


def audit_telna_remap_canonical() -> List[AuditIssue]:
    """Each remapped row must point at a locked Zesimo package or Access static SKU."""
    issues: List[AuditIssue] = []
    access_idx = _access_static_index()

    for expected in TELNA_REMAP_ROWS:
        provider = str(expected["provider"]).lower()
        sku = str(expected["provider_sku"])
        key = expected["catalog_key"]

        if provider == "zesimo":
            twin = _zesimo_by_package_id(sku)
            if twin is None:
                issues.append(
                    AuditIssue("error", "remap_zesimo_missing", f"{key}: Zesimo package_id {sku} not in ZESIMO_SKU_MAP")
                )
                continue
            if str(twin.get("provider_slug", "")).startswith("zesimo-"):
                pass  # ok
        elif provider == "esimaccess":
            static = access_idx.get((provider, sku))
            if static is None and sku not in _MX_ACCESS_SKUS and key.startswith("mx-"):
                issues.append(
                    AuditIssue(
                        "error",
                        "remap_access_missing",
                        f"{key}: Access SKU {sku} not in static seeds or Mexico cutover list",
                    )
                )
                continue
            if static is None and not key.startswith("mx-"):
                issues.append(
                    AuditIssue(
                        "error",
                        "remap_access_missing",
                        f"{key}: Access SKU {sku} not in STATIC_FULFILLMENT_MAP / STATIC_ME_ACCESS_MAP",
                    )
                )
                continue
            if static is None:
                continue
            slug = static.get("country_slug")
            if slug and slug != expected["country_slug"] and not str(expected["country_slug"]).startswith("regional-"):
                if slug != expected["country_slug"]:
                    issues.append(
                        AuditIssue(
                            "warn",
                            "remap_country_slug",
                            f"{key}: map country_slug {expected['country_slug']} vs static {slug}",
                        )
                    )
        else:
            issues.append(AuditIssue("error", "remap_bad_provider", f"{key}: unexpected provider {provider}"))

    return issues


def iter_template_fulfillment_plans() -> Iterable[Dict[str, Any]]:
    for template_key, template in REGIONAL_TEMPLATES.items():
        plans = template.get("plans") or {}
        for plan_key in PLAN_KEYS_ORDER:
            plan = plans.get(plan_key)
            if not plan or plan.get("coming_soon"):
                continue
            fulfillment = plan.get("fulfillment")
            if not isinstance(fulfillment, dict):
                continue
            data_label = plan_data_label(plan)
            yield {
                "template_key": template_key,
                "plan_key": plan_key,
                "days": int(plan["days"]),
                "data_gb": parse_data_total_gb(data_label),
                "fulfillment": fulfillment,
            }


def audit_storefront_template_fulfillment() -> List[AuditIssue]:
    """Every sellable regional template plan must not reference Telna and SKUs must match locked maps."""
    issues: List[AuditIssue] = []
    access_idx = _access_static_index()

    for row in iter_template_fulfillment_plans():
        ful = row["fulfillment"]
        provider = str(ful.get("provider") or "").lower()
        sku = str(ful.get("provider_sku") or "")
        catalog_key = str(ful.get("catalog_key") or "")
        label = f"{row['template_key']}/{row['plan_key']} ({catalog_key})"

        if provider in _RETIRED:
            issues.append(AuditIssue("error", "template_telna", f"{label} still points at retired provider {provider}"))
            continue
        if provider not in _LIVE_PROVIDERS:
            issues.append(AuditIssue("error", "template_provider", f"{label} unknown provider {provider}"))
            continue

        if provider == "zesimo":
            twin = _zesimo_by_package_id(sku)
            if twin is None:
                issues.append(AuditIssue("error", "template_zesimo_sku", f"{label}: package_id {sku} missing from ZESIMO_SKU_MAP"))
            elif get_sku(catalog_key) and get_sku(catalog_key).get("package_id") != sku:
                issues.append(
                    AuditIssue(
                        "warn",
                        "template_catalog_mismatch",
                        f"{label}: catalog_key {catalog_key} maps to package {get_sku(catalog_key).get('package_id')}, template has {sku}",
                    )
                )
        elif provider == "esimaccess" and sku:
            if (provider, sku) not in access_idx:
                issues.append(
                    AuditIssue("error", "template_access_sku", f"{label}: Access SKU {sku} not in static seeds")
                )

        zes = get_sku(catalog_key)
        if zes and provider == "zesimo" and str(zes.get("package_id")) != sku:
            issues.append(
                AuditIssue("error", "template_key_sku", f"{label}: catalog_key zesimo package mismatch")
            )

    return issues


def build_synthetic_fulfillment_db() -> List[Dict[str, Any]]:
    """Approximate post-cutover active map: Zesimo locked map + Access static seeds + Telna remaps."""
    from app.services.zesimo_sku_map import fulfillment_rows

    by_key: Dict[str, Dict[str, Any]] = {}
    for row in fulfillment_rows():
        by_key[str(row["catalog_key"])] = {**row, "admin_approved": True}

    static, me = _static_maps()
    for row in static + me:
        if not row.get("is_active", True):
            continue
        tagged = dict(row)
        tagged.setdefault("admin_approved", True)
        by_key[str(row["catalog_key"])] = tagged

    for row in TELNA_REMAP_ROWS:
        base = by_key.get(row["catalog_key"], {})
        by_key[row["catalog_key"]] = {
            **base,
            "catalog_key": row["catalog_key"],
            "country_slug": row["country_slug"],
            "data_gb": row["data_gb"],
            "validity_days": row["validity_days"],
            "provider": row["provider"],
            "provider_sku": row["provider_sku"],
            "is_active": True,
            "admin_approved": True,
        }

    return list(by_key.values())


def audit_resolver_smoke() -> List[AuditIssue]:
    """
    For each template sellable plan, ensure list_fulfillment_candidates returns a live provider.

    Uses synthetic DB (static + zesimo + remaps). Tier-2 countries (e.g. France on Europe template)
    may rely on catalog cascade in production when the regional row does not match country slug.
    """
    from unittest.mock import patch

    from app.services.fulfillment_map import list_fulfillment_candidates

    issues: List[AuditIssue] = []
    synthetic = build_synthetic_fulfillment_db()

    # Regional product display names map to regional-* slugs at checkout.
    regional_checkout_country = {
        "europe": "Europe",
        "asia-pacific": "Asia Pacific",
        "north-america": "North America",
        "africa": "Africa",
        "caribbean": "Caribbean",
        "south-america": "South America",
        "global": "Global",
        "middle-east": "Middle East",
        "usa": "United States",
        "mexico": "Mexico",
        "australia": "Australia",
    }

    with (
        patch("app.services.fulfillment_map._fetch_db_maps", return_value=synthetic),
        patch("app.services.provider_catalog.fetch_catalog_products", return_value=[]),
    ):
        for row in iter_template_fulfillment_plans():
            ful = row["fulfillment"]
            template_key = row["template_key"]
            country = regional_checkout_country.get(template_key, template_key.replace("-", " ").title())
            order = {
                "country": country,
                "data_total_gb": row["data_gb"],
                "validity_days": row["days"],
                "metadata": {},
            }
            candidates = list_fulfillment_candidates(order)
            if not candidates:
                issues.append(
                    AuditIssue(
                        "warn",
                        "resolver_no_candidate",
                        f"{template_key}/{row['plan_key']}: no map/cascade candidate for "
                        f"{country} {row['data_gb']}GB/{row['days']}d "
                        f"(expected {ful.get('provider')}:{ful.get('provider_sku')})",
                    )
                )
                continue
            primary = candidates[0]
            if primary.provider in _RETIRED:
                issues.append(
                    AuditIssue("error", "resolver_telna", f"{template_key}/{row['plan_key']}: primary is {primary.provider}")
                )
            elif str(primary.provider_sku) != str(ful.get("provider_sku")):
                # Cheaper twin or cascade SKU is OK if same provider family
                if primary.provider != str(ful.get("provider")).lower():
                    issues.append(
                        AuditIssue(
                            "warn",
                            "resolver_sku_diff",
                            f"{template_key}/{row['plan_key']}: primary {primary.provider}:{primary.provider_sku} "
                            f"vs template {ful.get('provider')}:{ful.get('provider_sku')}",
                        )
                    )

    return issues


def run_audit() -> Tuple[List[AuditIssue], Dict[str, int]]:
    buckets: List[AuditIssue] = []
    buckets.extend(audit_telna_remap_canonical())
    buckets.extend(audit_storefront_template_fulfillment())
    buckets.extend(audit_resolver_smoke())
    counts = {"error": 0, "warn": 0}
    for issue in buckets:
        counts[issue.severity] = counts.get(issue.severity, 0) + 1
    return buckets, counts


def _bootstrap_env() -> None:
    import os

    os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
    os.environ.setdefault("SUPABASE_KEY", "test-anon-key")
    os.environ.setdefault("SUPABASE_SERVICE_KEY", "test-service-key")
    os.environ.setdefault("STRIPE_SECRET_KEY", "sk_test")
    os.environ.setdefault("STRIPE_PUBLISHABLE_KEY", "pk_test")
    os.environ.setdefault("STRIPE_WEBHOOK_SECRET", "whsec_test")
    os.environ.setdefault("RESEND_API_KEY", "re_test")


def main() -> int:
    _bootstrap_env()
    issues, counts = run_audit()
    for issue in issues:
        print(f"[{issue.severity.upper()}] {issue.code}: {issue.message}")
    print(f"\nSummary: {counts.get('error', 0)} errors, {counts.get('warn', 0)} warnings")
    return 1 if counts.get("error", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())