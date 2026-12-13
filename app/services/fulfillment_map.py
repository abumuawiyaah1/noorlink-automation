"""
Virtual catalog → provider fulfillment resolution.

Looks up plan_fulfillment_map (DB), then falls back to built-in Access seeds
(Saudi + Ghana) so local/dev can route before the migration is applied.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.api import supabase_repository as db
from app.core.config import get_settings

logger = logging.getLogger(__name__)

# Built-in Phase A seeds (same as migration). Used when the table is missing.
STATIC_SA_MAP: List[Dict[str, Any]] = [
    {
        "catalog_key": "sa-5gb-30",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 5.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "CKH279",
        "provider_slug": "SA_5_30",
        "wholesale_cents": 722,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-10gb-30",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 10.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "CKH280",
        "provider_slug": "SA_10_30",
        "wholesale_cents": 1150,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-20gb-30",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 20.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "CKH800",
        "provider_slug": "SA_20_30",
        "wholesale_cents": 1950,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-50gb-30",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 50.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "CKH801",
        "provider_slug": "SA_50_30",
        "wholesale_cents": 5990,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-unlimited-3gb-1d",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 3.0,
        "validity_days": 1,
        "provider": "esimaccess",
        "provider_sku": "PVEXXS543",
        "provider_slug": "SA_3_Daily_1Mbps",
        "wholesale_cents": 486,
        "period_num": 1,
        "is_active": True,
    },
    {
        "catalog_key": "sa-unlimited-3gb-3d",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 3.0,
        "validity_days": 3,
        "provider": "zesimo",
        "provider_sku": "10899",
        "provider_slug": "zesimo-sa-unlimited-3d",
        "wholesale_cents": 1162,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-unlimited-3gb-5d",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 3.0,
        "validity_days": 5,
        "provider": "zesimo",
        "provider_sku": "10901",
        "provider_slug": "zesimo-sa-unlimited-5d",
        "wholesale_cents": 1680,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-unlimited-3gb-7d",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 3.0,
        "validity_days": 7,
        "provider": "zesimo",
        "provider_sku": "10903",
        "provider_slug": "zesimo-sa-unlimited-7d",
        "wholesale_cents": 2142,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-unlimited-3gb-10d",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 3.0,
        "validity_days": 10,
        "provider": "zesimo",
        "provider_sku": "10905",
        "provider_slug": "zesimo-sa-unlimited-10d",
        "wholesale_cents": 2786,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-unlimited-3gb-15d",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 3.0,
        "validity_days": 15,
        "provider": "zesimo",
        "provider_sku": "10907",
        "provider_slug": "zesimo-sa-unlimited-15d",
        "wholesale_cents": 5152,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-unlimited-3gb-30d",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 3.0,
        "validity_days": 30,
        "provider": "zesimo",
        "provider_sku": "10909",
        "provider_slug": "zesimo-sa-unlimited-30d",
        "wholesale_cents": 7266,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "sa-unlimited-3gb-14d",
        "country_code": "SA",
        "country_slug": "saudi-arabia",
        "data_gb": 3.0,
        "validity_days": 14,
        "provider": "esimaccess",
        "provider_sku": "PVEXXS543",
        "provider_slug": "SA_3_Daily_1Mbps",
        "wholesale_cents": 6804,
        "period_num": 14,
        "is_active": True,
    },
]

# Ghana storefront ladder → eSIM Access (off Telna Africa cascade).
STATIC_GHANA_ACCESS_MAP: List[Dict[str, Any]] = [
    {
        "catalog_key": "ghana-1gb-7",
        "country_code": "GH",
        "country_slug": "ghana",
        "data_gb": 1.0,
        "validity_days": 7,
        "provider": "esimaccess",
        "provider_sku": "MB025",
        "provider_slug": "GH_1_7",
        "wholesale_cents": 175,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "ghana-5gb-30",
        "country_code": "GH",
        "country_slug": "ghana",
        "data_gb": 5.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "MB035",
        "provider_slug": "GH_5_30",
        "wholesale_cents": 778,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "ghana-10gb-30",
        "country_code": "GH",
        "country_slug": "ghana",
        "data_gb": 10.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "MB040",
        "provider_slug": "GH_10_30",
        "wholesale_cents": 1557,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "ghana-20gb-30",
        "country_code": "GH",
        "country_slug": "ghana",
        "data_gb": 20.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "MB057",
        "provider_slug": "GH_20_30",
        "wholesale_cents": 2916,
        "period_num": None,
        "is_active": True,
    },
]


def _regional_fulfillment_seeds() -> List[Dict[str, Any]]:
    """Access SKUs declared on regional template plans."""
    try:
        from app.api.regional_inventory import (
            REGIONAL_PRODUCTS,
            REGIONAL_TEMPLATES,
            parse_data_total_gb,
            plan_data_label,
        )
    except Exception:
        return []

    seeds: List[Dict[str, Any]] = []
    for product_id, product in REGIONAL_PRODUCTS.items():
        template = REGIONAL_TEMPLATES.get(str(product.get("template_key")))
        if not template:
            continue
        for plan in (template.get("plans") or {}).values():
            if not isinstance(plan, dict) or plan.get("coming_soon"):
                continue
            fulfillment = plan.get("fulfillment")
            if not isinstance(fulfillment, dict):
                continue
            catalog_key = str(fulfillment.get("catalog_key") or "").strip()
            sku = str(fulfillment.get("provider_sku") or "").strip()
            if not catalog_key or not sku:
                continue
            data_label = plan_data_label(plan)
            seeds.append(
                {
                    "catalog_key": catalog_key,
                    "country_code": None,
                    "country_slug": product_id,
                    "data_gb": parse_data_total_gb(data_label),
                    "validity_days": int(plan.get("days") or 0) or None,
                    "provider": str(fulfillment.get("provider") or "esimaccess"),
                    "provider_sku": sku,
                    "provider_slug": fulfillment.get("provider_slug"),
                    "wholesale_cents": fulfillment.get("wholesale_cents"),
                    "period_num": None,
                    "is_active": True,
                }
            )
    return seeds


@dataclass(frozen=True)
class FulfillmentTarget:
    catalog_key: str
    provider: str
    provider_sku: str
    provider_slug: Optional[str] = None
    wholesale_cents: Optional[int] = None
    period_num: Optional[int] = None
    country_code: Optional[str] = None
    data_gb: Optional[float] = None
    validity_days: Optional[int] = None
    source: str = "map"


class FulfillmentMapError(Exception):
    """Cannot resolve or enforce a fulfillment target."""


def normalize_country_slug(value: Optional[str]) -> str:
    raw = (value or "").strip().lower()
    aliases = {
        "saudi": "saudi-arabia",
        "saudi arabia": "saudi-arabia",
        "sa": "saudi-arabia",
        "umrah": "saudi-arabia",
        "hajj": "saudi-arabia",
        "middle east": "regional-middle-east",
        "middle-east": "regional-middle-east",
        "middle east regional": "regional-middle-east",
        # Same ME regional SKU, pilgrim-facing path brands.
        "saudi + turkey": "regional-middle-east",
        "saudi+turkey": "regional-middle-east",
        "saudi turkey": "regional-middle-east",
        "saudi-turkey": "regional-middle-east",
        "saudi + egypt": "regional-middle-east",
        "saudi+egypt": "regional-middle-east",
        "saudi egypt": "regional-middle-east",
        "saudi-egypt": "regional-middle-east",
        "saudi + morocco": "regional-middle-east",
        "saudi+morocco": "regional-middle-east",
        "saudi morocco": "regional-middle-east",
        "saudi-morocco": "regional-middle-east",

        "europe": "regional-europe",
        "europe regional": "regional-europe",
        "asia pacific": "regional-asia-pacific",
        "asia-pacific": "regional-asia-pacific",
        "asia": "regional-asia-pacific",
        "north america": "regional-north-america",
        "north-america": "regional-north-america",
        "africa": "regional-africa",
        "africa regional": "regional-africa",
        "caribbean": "regional-caribbean",
        "caribbean regional": "regional-caribbean",
        "west indies": "regional-caribbean",
        "south america": "regional-south-america",
        "south-america": "regional-south-america",
        "latin america": "regional-south-america",
        "latam": "regional-south-america",
        "global": "regional-global",
        "global regional": "regional-global",
        "worldwide": "regional-global",
        "australia": "australia",
        "mexico": "mexico",
        "uae": "uae",
        "united arab emirates": "uae",
        "united-arab-emirates": "uae",
        # Inventory / frontend use "usa"; Zesimo map uses united-states.
        "usa": "united-states",
        "us": "united-states",
        "united states": "united-states",
        "u-s-a": "united-states",
        "uk": "uk",
        "united kingdom": "uk",
        "united-kingdom": "uk",
        "great britain": "uk",
        "gb": "uk",
        "korea": "south-korea",
        "south korea": "south-korea",
        "gulf": "regional-gulf",
        "gulf region": "regional-gulf",
        "gcc": "regional-gulf",
        "eu uk": "regional-eu-uk",
        "eu-uk": "regional-eu-uk",
        "europe uk": "regional-eu-uk",
        "european union and united kingdom": "regional-eu-uk",
        "global lite": "regional-global-lite",
        "global-lite": "regional-global-lite",
    }
    if raw in aliases:
        return aliases[raw]
    return re.sub(r"[^a-z0-9]+", "-", raw).strip("-")


def is_saudi_destination(country: Optional[str], country_code: Optional[str] = None) -> bool:
    if (country_code or "").strip().upper() == "SA":
        return True
    return normalize_country_slug(country) == "saudi-arabia"


# Legacy name kept for resolver imports — Telna ME silent cutover is retired.
# Israel / Tunisia / Cyprus use Access maps (STATIC_ME_ACCESS_MAP + DB).
ME_SILENT_TELNA_COUNTRY_SLUGS = frozenset()

# Hand-wired single-country maps (Zesimo Phase 5 + prior US/MX). Prefer map over cascade.
COUNTRY_MAP_LOCK_SLUGS = frozenset(
    {
        "uae",
        "united-arab-emirates",
        "turkey",
        "egypt",
        "qatar",
        "kuwait",
        "bahrain",
        "oman",
        "jordan",
        "morocco",
        "uk",
        "united-kingdom",
        "spain",
        "italy",
        "germany",
        "france",
        "japan",
        "thailand",
        "indonesia",
        "singapore",
        "south-korea",
        "korea",
        "malaysia",
        "china",
        "australia",
        "united-states",
        "usa",
        "mexico",
        "ghana",
        "aruba",
        "cayman-islands",
        "taiwan",
        "puerto-rico",
        "israel",
        "tunisia",
        "cyprus",
    }
)

# Israel / Tunisia / Cyprus — Access country ladders (was Telna ME silent).
STATIC_ME_ACCESS_MAP: List[Dict[str, Any]] = [
    {"catalog_key": "israel-1gb-7", "country_code": "IL", "country_slug": "israel", "data_gb": 1.0, "validity_days": 7, "provider": "esimaccess", "provider_sku": "CKH223", "provider_slug": "IL_1_7", "wholesale_cents": 90, "period_num": None, "is_active": True},
    {"catalog_key": "israel-5gb-30", "country_code": "IL", "country_slug": "israel", "data_gb": 5.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH225", "provider_slug": "IL_5_30", "wholesale_cents": 425, "period_num": None, "is_active": True},
    {"catalog_key": "israel-10gb-30", "country_code": "IL", "country_slug": "israel", "data_gb": 10.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH226", "provider_slug": "IL_10_30", "wholesale_cents": 636, "period_num": None, "is_active": True},
    {"catalog_key": "israel-20gb-30", "country_code": "IL", "country_slug": "israel", "data_gb": 20.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH722", "provider_slug": "IL_20_30", "wholesale_cents": 1220, "period_num": None, "is_active": True},
    {"catalog_key": "tunisia-1gb-7", "country_code": "TN", "country_slug": "tunisia", "data_gb": 1.0, "validity_days": 7, "provider": "esimaccess", "provider_sku": "KR001", "provider_slug": "TN_1_7", "wholesale_cents": 95, "period_num": None, "is_active": True},
    {"catalog_key": "tunisia-5gb-30", "country_code": "TN", "country_slug": "tunisia", "data_gb": 5.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "KR003", "provider_slug": "TN_5_30", "wholesale_cents": 423, "period_num": None, "is_active": True},
    {"catalog_key": "tunisia-10gb-30", "country_code": "TN", "country_slug": "tunisia", "data_gb": 10.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "KR004", "provider_slug": "TN_10_30", "wholesale_cents": 772, "period_num": None, "is_active": True},
    {"catalog_key": "tunisia-20gb-30", "country_code": "TN", "country_slug": "tunisia", "data_gb": 20.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "KR006", "provider_slug": "TN_20_30", "wholesale_cents": 1311, "period_num": None, "is_active": True},
    {"catalog_key": "cyprus-1gb-7", "country_code": "CY", "country_slug": "cyprus", "data_gb": 1.0, "validity_days": 7, "provider": "esimaccess", "provider_sku": "CKH208", "provider_slug": "CY_1_7", "wholesale_cents": 57, "period_num": None, "is_active": True},
    {"catalog_key": "cyprus-5gb-30", "country_code": "CY", "country_slug": "cyprus", "data_gb": 5.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH119", "provider_slug": "CY_5_30", "wholesale_cents": 238, "period_num": None, "is_active": True},
    {"catalog_key": "cyprus-10gb-30", "country_code": "CY", "country_slug": "cyprus", "data_gb": 10.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH210", "provider_slug": "CY_10_30", "wholesale_cents": 428, "period_num": None, "is_active": True},
    {"catalog_key": "cyprus-20gb-30", "country_code": "CY", "country_slug": "cyprus", "data_gb": 20.0, "validity_days": 30, "provider": "esimaccess", "provider_sku": "CKH708", "provider_slug": "CY_20_30", "wholesale_cents": 946, "period_num": None, "is_active": True},
]


def _me_silent_lookup_slugs(slug: str) -> List[str]:
    """Compatibility stub — Telna ME silent list is empty after cutover."""
    return []


def _me_silent_static_seeds() -> List[Dict[str, Any]]:
    """No Telna ME silent seeds; Access maps live in STATIC_ME_ACCESS_MAP."""
    return []


STATIC_GAP_FIX_MAP: List[Dict[str, Any]] = [
    {
        "catalog_key": "aruba-1gb-7",
        "country_code": "AW",
        "country_slug": "aruba",
        "data_gb": 1.0,
        "validity_days": 7,
        "provider": "esimaccess",
        "provider_sku": "P6ZPW9SU5",
        "provider_slug": "AW_1_7",
        "wholesale_cents": 836,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "aruba-5gb-30",
        "country_code": "AW",
        "country_slug": "aruba",
        "data_gb": 5.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "PQMJF478J",
        "provider_slug": "AW_5_30",
        "wholesale_cents": 3715,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "aruba-10gb-30",
        "country_code": "AW",
        "country_slug": "aruba",
        "data_gb": 10.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "P2ALZ6B4P",
        "provider_slug": "AW_10_30",
        "wholesale_cents": 6779,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "aruba-20gb-30",
        "country_code": "AW",
        "country_slug": "aruba",
        "data_gb": 20.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "P9LT8LCF5",
        "provider_slug": "AW_20_30",
        "wholesale_cents": 13929,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "cayman-islands-1gb-7",
        "country_code": "KY",
        "country_slug": "cayman-islands",
        "data_gb": 1.0,
        "validity_days": 7,
        "provider": "esimaccess",
        "provider_sku": "PK93SBDBR",
        "provider_slug": "KY_1_7",
        "wholesale_cents": 565,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "cayman-islands-5gb-30",
        "country_code": "KY",
        "country_slug": "cayman-islands",
        "data_gb": 5.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "P7SKZOMJ1",
        "provider_slug": "KY_5_30",
        "wholesale_cents": 2512,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "cayman-islands-10gb-30",
        "country_code": "KY",
        "country_slug": "cayman-islands",
        "data_gb": 10.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "PCE87XXRF",
        "provider_slug": "KY_10_30",
        "wholesale_cents": 4584,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "cayman-islands-20gb-30",
        "country_code": "KY",
        "country_slug": "cayman-islands",
        "data_gb": 20.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "PXR6X2UVA",
        "provider_slug": "KY_20_30",
        "wholesale_cents": 8414,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "taiwan-1gb-7",
        "country_code": "TW",
        "country_slug": "taiwan",
        "data_gb": 1.0,
        "validity_days": 7,
        "provider": "esimaccess",
        "provider_sku": "PLF72QJG4",
        "provider_slug": "AS-14_1_7",
        "wholesale_cents": 94,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "taiwan-5gb-30",
        "country_code": "TW",
        "country_slug": "taiwan",
        "data_gb": 5.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "P81GHARZ9",
        "provider_slug": "AS-14_5_30",
        "wholesale_cents": 416,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "taiwan-10gb-30",
        "country_code": "TW",
        "country_slug": "taiwan",
        "data_gb": 10.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "P7MMYE69X",
        "provider_slug": "AS-14_10_30",
        "wholesale_cents": 759,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "taiwan-20gb-30",
        "country_code": "TW",
        "country_slug": "taiwan",
        "data_gb": 20.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "PJ9W0NTK3",
        "provider_slug": "AS-14_20_30",
        "wholesale_cents": 1560,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "puerto-rico-1gb-7",
        "country_code": "PR",
        "country_slug": "puerto-rico",
        "data_gb": 1.0,
        "validity_days": 7,
        "provider": "esimaccess",
        "provider_sku": "CKH315",
        "provider_slug": "PR_1_7",
        "wholesale_cents": 169,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "puerto-rico-5gb-30",
        "country_code": "PR",
        "country_slug": "puerto-rico",
        "data_gb": 5.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "CKH347",
        "provider_slug": "PR_5_30",
        "wholesale_cents": 752,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "puerto-rico-10gb-30",
        "country_code": "PR",
        "country_slug": "puerto-rico",
        "data_gb": 10.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "PDWMZ77EO",
        "provider_slug": "CB_10_30",
        "wholesale_cents": 4490,
        "period_num": None,
        "is_active": True,
    },
    {
        "catalog_key": "puerto-rico-20gb-30",
        "country_code": "PR",
        "country_slug": "puerto-rico",
        "data_gb": 20.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "PY1G7FDKC",
        "provider_slug": "US_20_30",
        "wholesale_cents": 1159,
        "period_num": None,
        "is_active": True,
    },
]

STATIC_FULFILLMENT_MAP: List[Dict[str, Any]] = (
    STATIC_SA_MAP
    + STATIC_GHANA_ACCESS_MAP
    + STATIC_GAP_FIX_MAP
    + STATIC_ME_ACCESS_MAP
    + _regional_fulfillment_seeds()
    + _me_silent_static_seeds()
)


def _row_to_target(row: Dict[str, Any], *, source: str) -> FulfillmentTarget:
    return FulfillmentTarget(
        catalog_key=str(row.get("catalog_key") or ""),
        provider=str(row.get("provider") or "").strip().lower(),
        provider_sku=str(row.get("provider_sku") or "").strip(),
        provider_slug=(str(row["provider_slug"]).strip() if row.get("provider_slug") else None),
        wholesale_cents=int(row["wholesale_cents"]) if row.get("wholesale_cents") is not None else None,
        period_num=int(row["period_num"]) if row.get("period_num") is not None else None,
        country_code=(str(row["country_code"]).upper() if row.get("country_code") else None),
        data_gb=float(row["data_gb"]) if row.get("data_gb") is not None else None,
        validity_days=int(row["validity_days"]) if row.get("validity_days") is not None else None,
        source=source,
    )


def _gb_close(a: Optional[float], b: Optional[float], tol: float = 0.05) -> bool:
    if a is None or b is None:
        return False
    return abs(float(a) - float(b)) <= tol


_RETIRED_PROVIDERS = frozenset({"telna", "weconnect"})
_SECONDARY_NOTE_RE = re.compile(
    r"secondary=(esimaccess|zesimo):([A-Za-z0-9_-]+)(?:\s+\$([0-9]+(?:\.[0-9]+)?))?",
    re.IGNORECASE,
)


def _lookup_slugs_for_country(country: Optional[str]) -> set[str]:
    slug = normalize_country_slug(country)
    if slug == "united-arab-emirates":
        slug = "uae"
    lookup_slugs = set(_me_silent_lookup_slugs(slug or ""))
    if slug:
        lookup_slugs.add(slug)
    return lookup_slugs


def _row_country_ok(
    row: Dict[str, Any], *, lookup_slugs: set[str], country: Optional[str]
) -> bool:
    row_slug = normalize_country_slug(row.get("country_slug"))
    if row_slug == "united-arab-emirates":
        row_slug = "uae"
    row_code = (row.get("country_code") or "").upper()
    if lookup_slugs and row_slug and row_slug in lookup_slugs:
        return True
    if is_saudi_destination(country) and row_code == "SA":
        return True
    return False


def _row_plan_ok(
    row: Dict[str, Any],
    *,
    data_gb: Optional[float],
    validity_days: Optional[int],
) -> bool:
    if data_gb is not None and row.get("data_gb") is not None:
        if not _gb_close(float(data_gb), float(row["data_gb"])):
            return False
    elif data_gb is None:
        return False
    if (
        validity_days is not None
        and row.get("validity_days") is not None
        and int(validity_days) != int(row["validity_days"])
    ):
        return False
    return True


def _live_provider(row: Dict[str, Any]) -> bool:
    return str(row.get("provider") or "").strip().lower() not in _RETIRED_PROVIDERS


def _wholesale_sort_key(row: Dict[str, Any]) -> tuple:
    cents = row.get("wholesale_cents")
    if cents is None:
        return (1, 10**12)
    try:
        return (0, int(cents))
    except (TypeError, ValueError):
        return (1, 10**12)


def _target_sku_key(target: FulfillmentTarget) -> tuple:
    return (
        str(target.provider or "").strip().lower(),
        str(target.provider_sku or "").strip().lower(),
    )


def _secondary_row_from_notes(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Cutover notes encode `secondary=esimaccess:SKU $x.xx` for failover."""
    match = _SECONDARY_NOTE_RE.search(str(row.get("notes") or ""))
    if not match:
        return None
    provider = match.group(1).strip().lower()
    sku = match.group(2).strip()
    wholesale_cents = None
    if match.group(3):
        try:
            wholesale_cents = int(round(float(match.group(3)) * 100))
        except (TypeError, ValueError):
            wholesale_cents = None
    catalog_key = str(row.get("catalog_key") or "").strip()
    return {
        "catalog_key": f"{catalog_key}-secondary" if catalog_key else f"{provider}-{sku}",
        "country_code": row.get("country_code"),
        "country_slug": row.get("country_slug"),
        "data_gb": row.get("data_gb"),
        "validity_days": row.get("validity_days"),
        "provider": provider,
        "provider_sku": sku,
        "provider_slug": f"{provider}-{sku}",
        "wholesale_cents": wholesale_cents,
        "period_num": row.get("period_num"),
        "is_active": True,
        "notes": "parsed from secondary= note",
    }


def _match_static(
    *,
    package_id: Optional[str],
    country: Optional[str],
    data_gb: Optional[float],
    validity_days: Optional[int],
) -> Optional[FulfillmentTarget]:
    slug = normalize_country_slug(country)
    if slug == "united-arab-emirates":
        slug = "uae"
    lookup_slugs = set(_me_silent_lookup_slugs(slug or ""))
    if slug:
        lookup_slugs.add(slug)
    for row in STATIC_FULFILLMENT_MAP:
        if not row.get("is_active"):
            continue
        row_slug = normalize_country_slug(row.get("country_slug"))
        if row_slug == "united-arab-emirates":
            row_slug = "uae"
        if lookup_slugs and row_slug and row_slug not in lookup_slugs:
            continue
        if data_gb is None or not _gb_close(data_gb, float(row["data_gb"])):
            continue
        if (
            validity_days is not None
            and int(row["validity_days"]) != int(validity_days)
        ):
            continue
        return _row_to_target(row, source="static")
    return None


def _fetch_db_maps() -> List[Dict[str, Any]]:
    try:
        client = db.get_supabase_client()
        result = (
            client.table("plan_fulfillment_map")
            .select("*")
            .eq("is_active", True)
            .eq("admin_approved", True)
            .execute()
        )
        return list(result.data or [])
    except Exception as exc:
        logger.info("plan_fulfillment_map unavailable (%s); using static seeds", exc)
        return []


def resolve_fulfillment_target(
    order_row: Dict[str, Any],
    *,
    package: Optional[Dict[str, Any]] = None,
    use_smart_cascade: bool = True,
) -> Optional[FulfillmentTarget]:
    """
    Resolve provider target for an order.
    Returns None when no map applies (caller uses global ESIM_PROVIDER).

    When use_smart_cascade is True (default), after the hand-wired map lookup we
    apply country → region → global matching from the provider catalog cache.
    Browse paths never call providers — cache only.
    """
    package_id = order_row.get("package_id") or (package or {}).get("id")
    country = order_row.get("country") or (package or {}).get("country")
    data_gb = order_row.get("data_total_gb")
    if data_gb is None and package:
        data_gb = package.get("data_total_gb")
    validity_days = None
    if package and package.get("validity_days") is not None:
        try:
            validity_days = int(package["validity_days"])
        except (TypeError, ValueError):
            validity_days = None
    if validity_days is None and order_row.get("validity_days") is not None:
        try:
            validity_days = int(order_row["validity_days"])
        except (TypeError, ValueError):
            validity_days = None

    metadata = order_row.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}
    wants_topup = bool(
        metadata.get("wants_topup")
        or metadata.get("wantsTopUp")
        or order_row.get("wants_topup")
    )

    candidates = list_fulfillment_map_targets(
        package_id=str(package_id) if package_id else None,
        country=country,
        data_gb=float(data_gb) if data_gb is not None else None,
        validity_days=validity_days,
    )
    mapped = candidates[0] if candidates else None

    if not use_smart_cascade:
        return mapped

    try:
        from app.services.fulfillment_resolver import choose_fulfillment_target

        return choose_fulfillment_target(
            country=str(country or ""),
            data_gb=float(data_gb) if data_gb is not None else None,
            validity_days=validity_days,
            mapped=mapped,
            wants_topup=wants_topup,
        )
    except Exception as exc:
        logger.warning("Smart fulfillment cascade failed (%s); using map only", exc)
        return mapped


def list_fulfillment_map_targets(
    *,
    package_id: Optional[str] = None,
    country: Optional[str],
    data_gb: Optional[float],
    validity_days: Optional[int],
) -> List[FulfillmentTarget]:
    """
    All live map rows for this plan, cheapest wholesale first.

    Duplicate catalog keys (e.g. Zesimo `us-10gb-30` + Access `usa-10gb-30`) both
    match after slug aliasing. Cutover design is primary=cheaper, secondary=failover.
    """
    rows = [r for r in (_fetch_db_maps() or []) if _live_provider(r)]
    matched: List[Dict[str, Any]] = []
    seen_skus: set[tuple] = set()

    def _add_row(row: Dict[str, Any], *, source: str) -> None:
        provider = str(row.get("provider") or "").strip().lower()
        sku = str(row.get("provider_sku") or "").strip().lower()
        key = (provider, sku)
        if not provider or not sku or key in seen_skus:
            return
        seen_skus.add(key)
        tagged = dict(row)
        tagged["_source"] = source
        matched.append(tagged)

    if rows and package_id:
        for row in rows:
            if str(row.get("package_id") or "") == str(package_id):
                _add_row(row, source="db:package_id")
                break

    lookup_slugs = _lookup_slugs_for_country(country)
    for row in rows:
        if not _row_country_ok(row, lookup_slugs=lookup_slugs, country=country):
            continue
        if not _row_plan_ok(row, data_gb=data_gb, validity_days=validity_days):
            continue
        _add_row(row, source="db:country_data")

    for row in list(matched):
        secondary = _secondary_row_from_notes(row)
        if secondary and _live_provider(secondary):
            _add_row(secondary, source="db:secondary_note")

    if not matched:
        static = _match_static(
            package_id=package_id,
            country=country,
            data_gb=data_gb,
            validity_days=validity_days,
        )
        return [static] if static else []

    matched.sort(key=_wholesale_sort_key)
    return [
        _row_to_target(row, source=str(row.get("_source") or "db:country_data"))
        for row in matched
    ]


def list_fulfillment_candidates(
    order_row: Dict[str, Any],
    *,
    package: Optional[Dict[str, Any]] = None,
) -> List[FulfillmentTarget]:
    """
    Ordered provision attempts: chosen primary, then map backups, then catalog cascade.

    Locked-country maps stay primary (cheapest live row). If that SKU is dead
    upstream, provision walks the rest instead of failing the paid order.
    """
    package_id = order_row.get("package_id") or (package or {}).get("id")
    country = order_row.get("country") or (package or {}).get("country")
    data_gb = order_row.get("data_total_gb")
    if data_gb is None and package:
        data_gb = package.get("data_total_gb")
    validity_days = None
    if package and package.get("validity_days") is not None:
        try:
            validity_days = int(package["validity_days"])
        except (TypeError, ValueError):
            validity_days = None
    if validity_days is None and order_row.get("validity_days") is not None:
        try:
            validity_days = int(order_row["validity_days"])
        except (TypeError, ValueError):
            validity_days = None

    metadata = order_row.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}
    wants_topup = bool(
        metadata.get("wants_topup")
        or metadata.get("wantsTopUp")
        or order_row.get("wants_topup")
    )

    map_targets = list_fulfillment_map_targets(
        package_id=str(package_id) if package_id else None,
        country=country,
        data_gb=float(data_gb) if data_gb is not None else None,
        validity_days=validity_days,
    )
    mapped = map_targets[0] if map_targets else None
    chosen = mapped
    try:
        from app.services.fulfillment_resolver import choose_fulfillment_target

        chosen = choose_fulfillment_target(
            country=str(country or ""),
            data_gb=float(data_gb) if data_gb is not None else None,
            validity_days=validity_days,
            mapped=mapped,
            wants_topup=wants_topup,
        )
    except Exception as exc:
        logger.warning("Smart fulfillment cascade failed (%s); using map only", exc)

    out: List[FulfillmentTarget] = []
    seen: set[tuple] = set()

    def _add(target: Optional[FulfillmentTarget]) -> None:
        if target is None:
            return
        key = _target_sku_key(target)
        if not key[0] or not key[1] or key in seen:
            return
        if key[0] in _RETIRED_PROVIDERS:
            return
        seen.add(key)
        out.append(target)

    _add(chosen)
    for target in map_targets:
        _add(target)

    if (
        not is_saudi_destination(country)
        and data_gb is not None
        and validity_days is not None
    ):
        try:
            from app.services.fulfillment_resolver import resolve_cascade

            _add(
                resolve_cascade(
                    country=str(country or ""),
                    data_gb=float(data_gb),
                    validity_days=int(validity_days),
                )
            )
        except Exception as exc:
            logger.warning("Cascade backup lookup failed: %s", exc)
    return out


def enforce_provider_credentials(
    target: Optional[FulfillmentTarget],
) -> None:
    """Fail fast at checkout when mapped provider credentials are missing."""
    if target is None:
        return
    settings = get_settings()
    provider = (target.provider or "").strip().lower()
    if provider == "zesimo" and not settings.zesimo_api_key.strip():
        raise FulfillmentMapError(
            f"Zesimo fulfillment for {target.catalog_key or target.provider_slug} "
            "requires ZESIMO_API_KEY"
        )
    if provider == "esimaccess" and not settings.esim_access_access_code.strip():
        # Saudi path has a dedicated message; keep a generic guard for other Access SKUs.
        raise FulfillmentMapError(
            f"eSIM Access fulfillment for {target.catalog_key or target.provider_slug} "
            "requires ESIM_ACCESS_ACCESS_CODE"
        )


def enforce_saudi_access_policy(
    order_row: Dict[str, Any],
    target: Optional[FulfillmentTarget],
) -> None:
    """
    Restriction: Saudi / Umrah must fulfill via eSIM Access when enforcement is on,
    except Zesimo-mapped SA unlimited 7d/10d catalog keys.
    """
    settings = get_settings()
    if not settings.esim_access_enforce_saudi:
        return
    if not is_saudi_destination(order_row.get("country")):
        return

    if target is None:
        raise FulfillmentMapError(
            "Saudi Arabia orders require a plan_fulfillment_map entry "
            "(sa-5gb-30 / sa-10gb-30 / sa-20gb-30 / sa-50gb-30 / sa-unlimited-*)."
        )

    catalog_key = (target.catalog_key or "").strip().lower()
    if target.provider == "zesimo" and catalog_key.startswith("sa-unlimited"):
        if not settings.zesimo_api_key.strip():
            raise FulfillmentMapError(
                "Saudi unlimited Zesimo fulfillment requires ZESIMO_API_KEY"
            )
        return

    if target.provider != "esimaccess":
        raise FulfillmentMapError(
            f"Saudi Arabia must use esimaccess, got provider={target.provider}"
        )
    if not settings.esim_access_access_code.strip():
        raise FulfillmentMapError(
            "Saudi Arabia fulfillment requires ESIM_ACCESS_ACCESS_CODE"
        )
