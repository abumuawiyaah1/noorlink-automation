"""
Regional pricing templates ported from Desktop/noorlink/esim-database.js.

Tier-2 (template) countries use these plans when no catalog row exists;
the repository can auto-insert an esim_packages row on first checkout.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

# Access-backed regional ladders. Plans without a real SKU set coming_soon=True.
# Fulfillment keys map to plan_fulfillment_map / STATIC seeds (provider esimaccess).
REGIONAL_TEMPLATES: Dict[str, Dict[str, Any]] = {

    "europe": {
        "name": "Europe",
        "currency": "USD",
        # Zesimo Europe ladder (cheap twins).
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 9.99,
                "fulfillment": {
                    "catalog_key": "eu-1gb-7",
                    "provider": "zesimo",
                    "provider_sku": "11701",
                    "provider_slug": "zesimo-eu-1gb-7d",
                    "wholesale_cents": 252,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "5GB",
                "days": 30,
                "price": 17.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "eu-5gb-30",
                    "provider": "zesimo",
                    "provider_sku": "11707",
                    "provider_slug": "zesimo-eu-5gb-30d",
                    "wholesale_cents": 602,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "10GB",
                "days": 30,
                "price": 22.99,
                "fulfillment": {
                    "catalog_key": "eu-10gb-30",
                    "provider": "zesimo",
                    "provider_sku": "11709",
                    "provider_slug": "zesimo-eu-10gb-30d",
                    "wholesale_cents": 966,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 39.99,
                "fulfillment": {
                    "catalog_key": "eu-20gb-30",
                    "provider": "zesimo",
                    "provider_sku": "11711",
                    "provider_slug": "zesimo-eu-20gb-30d",
                    "wholesale_cents": 1526,
                },
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 69.99,
                "coming_soon": True,
            },
        },
    },

    "asia-pacific": {
        "name": "Asia Pacific",
        "currency": "USD",
        # Access Asia-14 1GB + Zesimo Asia ladder for larger packs.
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 9.99,
                "fulfillment": {
                    "catalog_key": "as-1gb-7",
                    "provider": "esimaccess",
                    "provider_sku": "PLF72QJG4",
                    "provider_slug": "AS-14_1_7",
                    "wholesale_cents": 94,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "5GB",
                "days": 30,
                "price": 17.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "as-5gb-30",
                    "provider": "zesimo",
                    "provider_sku": "11733",
                    "provider_slug": "zesimo-as-5gb-30d",
                    "wholesale_cents": 434,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "10GB",
                "days": 30,
                "price": 29.99,
                "fulfillment": {
                    "catalog_key": "as-10gb-30",
                    "provider": "zesimo",
                    "provider_sku": "11736",
                    "provider_slug": "zesimo-as-10gb-30d",
                    "wholesale_cents": 714,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 39.99,
                "fulfillment": {
                    "catalog_key": "as-20gb-30",
                    "provider": "zesimo",
                    "provider_sku": "11738",
                    "provider_slug": "zesimo-as-20gb-30d",
                    "wholesale_cents": 1092,
                },
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 79.99,
                "coming_soon": True,
            },
        },
    },
    "australia": {
        "name": "Australia",
        "currency": "USD",
        # Zesimo Australia ladder (Phase 5). Basic aligned to 1GB/7d (no 1/5 twin).
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 9.99,
                "fulfillment": {
                    "catalog_key": "australia-1gb-7",
                    "provider": "zesimo",
                    "provider_sku": "1620",
                    "provider_slug": "zesimo-australia-1gb-7",
                    "wholesale_cents": 98,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "3GB",
                "days": 7,
                "price": 14.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "australia-3gb-7",
                    "provider": "zesimo",
                    "provider_sku": "33",
                    "provider_slug": "zesimo-australia-3gb-7",
                    "wholesale_cents": 347,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "5GB",
                "days": 15,
                "price": 19.99,
                "fulfillment": {
                    "catalog_key": "australia-5gb-15",
                    "provider": "zesimo",
                    "provider_sku": "34",
                    "provider_slug": "zesimo-australia-5gb-15",
                    "wholesale_cents": 550,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "10GB",
                "days": 30,
                "price": 29.99,
                "fulfillment": {
                    "catalog_key": "australia-10gb-30",
                    "provider": "zesimo",
                    "provider_sku": "2006",
                    "provider_slug": "zesimo-australia-10gb-30",
                    "wholesale_cents": 658,
                },
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 69.99,
                "coming_soon": True,
            },
        },
    },

    "middle-east": {
        "name": "Middle East",
        "currency": "USD",
        # Access ME-5 ladder + Zesimo where cheaper. Off Telna ME Bundle.
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 12.99,
                "fulfillment": {
                    "catalog_key": "me-1gb-7",
                    "provider": "zesimo",
                    "provider_sku": "1083",
                    "provider_slug": "zesimo-me-1gb-7d",
                    "wholesale_cents": 233,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "5GB",
                "days": 30,
                "price": 22.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "me-5gb-30",
                    "provider": "esimaccess",
                    "provider_sku": "PHS28HNA0",
                    "provider_slug": "ME-5_5_30",
                    "wholesale_cents": 826,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "10GB",
                "days": 30,
                "price": 32.99,
                "fulfillment": {
                    "catalog_key": "me-10gb-30",
                    "provider": "zesimo",
                    "provider_sku": "1086",
                    "provider_slug": "zesimo-me-10gb-30d",
                    "wholesale_cents": 1784,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 49.99,
                "fulfillment": {
                    "catalog_key": "me-20gb-30",
                    "provider": "esimaccess",
                    "provider_sku": "PV5V1E2QH",
                    "provider_slug": "ME-5_20_30",
                    "wholesale_cents": 3098,
                },
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 89.99,
                "coming_soon": True,
            },
        },
    },
    "africa": {
        "name": "Africa",
        "currency": "USD",
        # eSIM Access Africa (21 areas) — off Telna Africa Bundle.
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 12.99,
                "fulfillment": {
                    "catalog_key": "af-1gb-7",
                    "provider": "esimaccess",
                    "provider_sku": "P62JQDSN9",
                    "provider_slug": "AF-21_1_7",
                    "wholesale_cents": 368,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "5GB",
                "days": 30,
                "price": 34.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "af-5gb-30",
                    "provider": "esimaccess",
                    "provider_sku": "P9XH83PKC",
                    "provider_slug": "AF-21_5_30",
                    "wholesale_cents": 1636,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "10GB",
                "days": 30,
                "price": 54.99,
                "fulfillment": {
                    "catalog_key": "af-10gb-30",
                    "provider": "esimaccess",
                    "provider_sku": "PH39WU6ZR",
                    "provider_slug": "AF-21_10_30",
                    "wholesale_cents": 2986,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 89.99,
                "fulfillment": {
                    "catalog_key": "af-20gb-30",
                    "provider": "esimaccess",
                    "provider_sku": "PY5HHXU38",
                    "provider_slug": "AF-21_20_30",
                    "wholesale_cents": 6136,
                },
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 119.99,
                "coming_soon": True,
            },
        },
    },
    "caribbean": {
        "name": "Caribbean",
        "currency": "USD",
        # eSIM Access Caribbean (20+ areas) — off Telna. No Access 20GB regional.
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 14.99,
                "fulfillment": {
                    "catalog_key": "cb-1gb-7",
                    "provider": "esimaccess",
                    "provider_sku": "P8N4TBFDC",
                    "provider_slug": "CB_1_7",
                    "wholesale_cents": 590,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "5GB",
                "days": 30,
                "price": 49.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "cb-5gb-30",
                    "provider": "esimaccess",
                    "provider_sku": "PCFAGC825",
                    "provider_slug": "CB_5_30",
                    "wholesale_cents": 2690,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "10GB",
                "days": 30,
                "price": 74.99,
                "fulfillment": {
                    "catalog_key": "cb-10gb-30",
                    "provider": "esimaccess",
                    "provider_sku": "PDWMZ77EO",
                    "provider_slug": "CB_10_30",
                    "wholesale_cents": 4490,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 99.99,
                "coming_soon": True,
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 89.99,
                "coming_soon": True,
            },
        },
    },

    "north-america": {
        "name": "North America",
        "currency": "USD",
        # Zesimo NA regional (USA + Canada + Mexico).
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 7.99,
                "fulfillment": {
                    "catalog_key": "na-1gb-7",
                    "provider": "zesimo",
                    "provider_sku": "580",
                    "provider_slug": "zesimo-na-1gb-7d",
                    "wholesale_cents": 182,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "3GB",
                "days": 30,
                "price": 17.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "na-3gb-30",
                    "provider": "zesimo",
                    "provider_sku": "2290",
                    "provider_slug": "zesimo-na-3gb-30d",
                    "wholesale_cents": 785,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "5GB",
                "days": 30,
                "price": 22.99,
                "fulfillment": {
                    "catalog_key": "na-5gb-30",
                    "provider": "zesimo",
                    "provider_sku": "7063",
                    "provider_slug": "zesimo-na-5gb-30d",
                    "wholesale_cents": 1175,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 39.99,
                "fulfillment": {
                    "catalog_key": "na-20gb-30",
                    "provider": "zesimo",
                    "provider_sku": "588",
                    "provider_slug": "zesimo-na-20gb-30",
                    "wholesale_cents": 2476,
                },
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 79.99,
                "coming_soon": True,
            },
        },
    },

    "mexico": {
        "name": "Mexico",
        "currency": "USD",
        # Zesimo Mexico ladder.
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "5GB",
                "days": 30,
                "price": 17.99,
                "fulfillment": {
                    "catalog_key": "mx-5gb-30",
                    "provider": "zesimo",
                    "provider_sku": "8186",
                    "provider_slug": "zesimo-mx-5gb-30d",
                    "wholesale_cents": 812,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "10GB",
                "days": 30,
                "price": 27.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "mx-10gb-30",
                    "provider": "zesimo",
                    "provider_sku": "8188",
                    "provider_slug": "zesimo-mx-10gb-30d",
                    "wholesale_cents": 1400,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "20GB",
                "days": 30,
                "price": 39.99,
                "fulfillment": {
                    "catalog_key": "mx-20gb-30",
                    "provider": "zesimo",
                    "provider_sku": "8190",
                    "provider_slug": "zesimo-mx-20gb-30d",
                    "wholesale_cents": 2226,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 39.99,
                "coming_soon": True,
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 79.99,
                "coming_soon": True,
            },
        },
    },
    "usa": {
        "name": "United States",
        "currency": "USD",
        # Zesimo USA single-country ladder.
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "5GB",
                "days": 30,
                "price": 14.99,
                "fulfillment": {
                    "catalog_key": "us-5gb-30",
                    "provider": "zesimo",
                    "provider_sku": "3363",
                    "provider_slug": "zesimo-us-5gb-30d",
                    "wholesale_cents": 463,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "10GB",
                "days": 30,
                "price": 19.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "us-10gb-30",
                    "provider": "zesimo",
                    "provider_sku": "7673",
                    "provider_slug": "zesimo-us-10gb-30d",
                    "wholesale_cents": 809,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "20GB",
                "days": 30,
                "price": 29.99,
                "fulfillment": {
                    "catalog_key": "us-20gb-30",
                    "provider": "zesimo",
                    "provider_sku": "7677",
                    "provider_slug": "zesimo-us-20gb-30d",
                    "wholesale_cents": 1450,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 29.99,
                "coming_soon": True,
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 79.99,
                "coming_soon": True,
            },
        },
    },

    "south-america": {
        "name": "South America",
        "currency": "USD",
        # Access SA-6 1GB + Zesimo Latin America ladder.
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 9.99,
                "fulfillment": {
                    "catalog_key": "la-1gb-7",
                    "provider": "esimaccess",
                    "provider_sku": "P0AU9B5BX",
                    "provider_slug": "SA-6_1_7",
                    "wholesale_cents": 264,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "5GB",
                "days": 30,
                "price": 22.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "la-5gb-30",
                    "provider": "zesimo",
                    "provider_sku": "12121",
                    "provider_slug": "zesimo-la-5gb-30d",
                    "wholesale_cents": 1050,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "10GB",
                "days": 30,
                "price": 34.99,
                "fulfillment": {
                    "catalog_key": "la-10gb-30",
                    "provider": "zesimo",
                    "provider_sku": "12122",
                    "provider_slug": "zesimo-la-10gb-30d",
                    "wholesale_cents": 1764,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 49.99,
                "fulfillment": {
                    "catalog_key": "la-20gb-30",
                    "provider": "zesimo",
                    "provider_sku": "12123",
                    "provider_slug": "zesimo-la-20gb-30d",
                    "wholesale_cents": 2814,
                },
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 99.99,
                "coming_soon": True,
            },
        },
    },
    "global": {
        "name": "Global",
        "currency": "USD",
        # Access Global 1GB/20GB + Zesimo mid ladder.
        "plans": {
            "basic": {
                "name": "Basic",
                "data": "1GB",
                "days": 7,
                "price": 12.99,
                "fulfillment": {
                    "catalog_key": "gl-1gb-7",
                    "provider": "esimaccess",
                    "provider_sku": "PHS30M6EZ",
                    "provider_slug": "GL_1_7",
                    "wholesale_cents": 460,
                },
            },
            "standard": {
                "name": "Standard",
                "data": "5GB",
                "days": 30,
                "price": 34.99,
                "popular": True,
                "fulfillment": {
                    "catalog_key": "gl-5gb-30",
                    "provider": "zesimo",
                    "provider_sku": "11806",
                    "provider_slug": "zesimo-global-5gb-30d",
                    "wholesale_cents": 1470,
                },
            },
            "plus": {
                "name": "Plus",
                "data": "10GB",
                "days": 30,
                "price": 49.99,
                "fulfillment": {
                    "catalog_key": "gl-10gb-30",
                    "provider": "zesimo",
                    "provider_sku": "11808",
                    "provider_slug": "zesimo-global-10gb-30d",
                    "wholesale_cents": 2520,
                },
            },
            "premium": {
                "name": "Premium",
                "data": "20GB",
                "days": 30,
                "price": 79.99,
                "fulfillment": {
                    "catalog_key": "gl-20gb-30",
                    "provider": "esimaccess",
                    "provider_sku": "PR3JZMC20",
                    "provider_slug": "GL_20_30",
                    "wholesale_cents": 6000,
                },
            },
            "family": {
                "name": "Family Bundle",
                "lines": 4,
                "sharedData": "40GB",
                "days": 30,
                "price": 149.99,
                "coming_soon": True,
            },
        },
    },
}

# PostgreSQL region_slug enum values
TEMPLATE_KEY_TO_DB_REGION: Dict[str, str] = {
    "europe": "Europe",
    "asia-pacific": "Asia",
    "australia": "Asia",
    "middle-east": "Middle East",
    "africa": "Africa",
    "caribbean": "Americas",
    "north-america": "Americas",
    "usa": "Americas",
    "mexico": "Americas",
    "south-america": "Americas",
    "global": "Global",
}

# Country slug / alias → (display name, regional template key)
# Ported from tier1Countries, addTier2Country, and determineRegion() in esim-database.js
COUNTRY_TEMPLATE_HINTS: Dict[str, Tuple[str, str]] = {
    # North America
    "usa": ("United States", "usa"),
    "united-states": ("United States", "usa"),
    "us": ("United States", "usa"),
    "canada": ("Canada", "north-america"),
    "mexico": ("Mexico", "mexico"),
    "panama": ("Panama", "south-america"),
    "costa-rica": ("Costa Rica", "south-america"),
    "bahamas": ("Bahamas", "caribbean"),
    # Europe
    "uk": ("United Kingdom", "europe"),
    "united-kingdom": ("United Kingdom", "europe"),
    "france": ("France", "europe"),
    "germany": ("Germany", "europe"),
    "italy": ("Italy", "europe"),
    "spain": ("Spain", "europe"),
    "netherlands": ("Netherlands", "europe"),
    "switzerland": ("Switzerland", "europe"),
    "portugal": ("Portugal", "europe"),
    "austria": ("Austria", "europe"),
    "belgium": ("Belgium", "europe"),
    "ireland": ("Ireland", "europe"),
    "sweden": ("Sweden", "europe"),
    "norway": ("Norway", "europe"),
    "denmark": ("Denmark", "europe"),
    "finland": ("Finland", "europe"),
    "iceland": ("Iceland", "europe"),
    "malta": ("Malta", "europe"),
    "europe": ("Europe", "europe"),
    # Asia Pacific
    "japan": ("Japan", "asia-pacific"),
    "china": ("China", "asia-pacific"),
    "india": ("India", "asia-pacific"),
    "australia": ("Australia", "australia"),
    "singapore": ("Singapore", "asia-pacific"),
    "thailand": ("Thailand", "asia-pacific"),
    "south-korea": ("South Korea", "asia-pacific"),
    "korea": ("South Korea", "asia-pacific"),
    "indonesia": ("Indonesia", "asia-pacific"),
    "malaysia": ("Malaysia", "asia-pacific"),
    "philippines": ("Philippines", "asia-pacific"),
    "vietnam": ("Vietnam", "asia-pacific"),
    "fiji": ("Fiji", "asia-pacific"),
    "maldives": ("Maldives", "asia-pacific"),
    # Middle East
    "saudi-arabia": ("Saudi Arabia", "middle-east"),
    "uae": ("United Arab Emirates", "middle-east"),
    "united-arab-emirates": ("United Arab Emirates", "middle-east"),
    "qatar": ("Qatar", "middle-east"),
    "kuwait": ("Kuwait", "middle-east"),
    "bahrain": ("Bahrain", "middle-east"),
    "oman": ("Oman", "middle-east"),
    "turkey": ("Turkey", "middle-east"),
    "egypt": ("Egypt", "middle-east"),
    "jordan": ("Jordan", "middle-east"),
    "lebanon": ("Lebanon", "middle-east"),
    # South America
    "brazil": ("Brazil", "south-america"),
    "argentina": ("Argentina", "south-america"),
    "chile": ("Chile", "south-america"),
    "colombia": ("Colombia", "south-america"),
    "peru": ("Peru", "south-america"),
    # Africa
    "south-africa": ("South Africa", "africa"),
    "nigeria": ("Nigeria", "africa"),
    "morocco": ("Morocco", "africa"),
}

DEFAULT_TEMPLATE_KEY = "europe"

PLAN_KEYS_ORDER: Tuple[str, ...] = ("basic", "standard", "plus", "premium", "family")


def _slugify(value: str) -> str:
    lowered = value.strip().lower()
    lowered = re.sub(r"[^a-z0-9]+", "-", lowered)
    return lowered.strip("-")


def normalize_country_key(country: str) -> str:
    return _slugify(country)


def resolve_country_identity(country: str) -> Tuple[str, str]:
    """
    Return (canonical display name, regional template key).
    Unknown countries default to title-cased input + Europe template (JS parity).
    """
    key = normalize_country_key(country)
    if key in COUNTRY_TEMPLATE_HINTS:
        return COUNTRY_TEMPLATE_HINTS[key]
    display = country.strip()
    if not display:
        display = "Unknown"
    elif display.isupper() or display.islower():
        display = display.title()
    return display, DEFAULT_TEMPLATE_KEY


def infer_template_key(country: str) -> str:
    _, template_key = resolve_country_identity(country)
    return template_key


def get_template(template_key: str) -> Optional[Dict[str, Any]]:
    return REGIONAL_TEMPLATES.get(template_key)


def plan_price_cents(plan: Dict[str, Any]) -> int:
    return int(round(float(plan["price"]) * 100))


def plan_data_label(plan: Dict[str, Any]) -> str:
    return str(plan.get("sharedData") or plan.get("data") or "10GB")


def parse_data_total_gb(data_label: str) -> Optional[float]:
    upper = data_label.upper()
    if "UNLIMITED" in upper:
        return None
    match = re.search(r"(\d+(?:\.\d+)?)\s*GB", data_label, re.IGNORECASE)
    if not match:
        return None
    return float(match.group(1))


def select_plan_for_price(
    template: Dict[str, Any], price_cents: int
) -> Tuple[str, Dict[str, Any]]:
    """Pick plan tier by exact catalog cents, else nearest sellable template price."""
    plans: Dict[str, Dict[str, Any]] = template["plans"]
    exact: List[Tuple[str, Dict[str, Any]]] = []
    ranked: List[Tuple[int, str, Dict[str, Any]]] = []

    for key in PLAN_KEYS_ORDER:
        plan = plans.get(key)
        if not plan or plan.get("coming_soon"):
            continue
        cents = plan_price_cents(plan)
        if cents == price_cents:
            exact.append((key, plan))
        ranked.append((abs(cents - price_cents), key, plan))

    if exact:
        for key in PLAN_KEYS_ORDER:
            for match_key, match_plan in exact:
                if match_key == key:
                    return match_key, match_plan
        return exact[0]

    if not ranked:
        raise ValueError("No sellable plans in regional template")

    ranked.sort(key=lambda item: item[0])
    _, plan_key, plan = ranked[0]
    return plan_key, plan


def build_package_slug(
    country_slug: str, plan_key: str, data_label: str, validity_days: int
) -> str:
    data_part = _slugify(data_label.replace("*", ""))
    return f"{country_slug}-{plan_key}-{data_part}-{validity_days}d"


# region_id values used by pricing_rules REGION scope (see migrations)
TEMPLATE_KEY_TO_REGION_ID: Dict[str, str] = {
    "europe": "europe",
    "asia-pacific": "asia",
    "australia": "asia",
    "middle-east": "middle-east",
    "africa": "africa",
    "caribbean": "americas",
    "north-america": "americas",
    "usa": "americas",
    "mexico": "americas",
    "south-america": "americas",
    "global": "global",
}


def _plan_category_for_template(plan_key: str, data_label: str) -> str:
    if plan_key == "family":
        return "FLEXIBLE"
    if "UNLIMITED" in data_label.upper():
        return "UNLIMITED"
    return "FIXED"


def build_template_mobile_data_rows(country_input: str) -> List[Dict[str, Any]]:
    """
    Synthesize mobile_data_plans-shaped rows from regional templates.

    Used by /api/v1/plans when a country has no seeded catalog rows, so every
    destination still returns browsable priced plans (checkout already
    provisions matching esim_packages from the same templates).
    """
    display_name, template_key = resolve_country_identity(country_input)
    template = get_template(template_key)
    if not template:
        return []

    country_slug = normalize_country_key(display_name)
    # Prefer the request slug when it's already a known hint key
    request_slug = normalize_country_key(country_input)
    if request_slug in COUNTRY_TEMPLATE_HINTS:
        country_slug = request_slug
        # Canonical aliases
        if country_slug in {"united-states", "us"}:
            country_slug = "usa"
        elif country_slug in {"united-kingdom", "gb"}:
            country_slug = "uk"
        elif country_slug in {"united-arab-emirates"}:
            country_slug = "uae"

    region_id = TEMPLATE_KEY_TO_REGION_ID.get(template_key, template_key)
    currency = template.get("currency") or "USD"
    rows: List[Dict[str, Any]] = []

    for sort_index, plan_key in enumerate(PLAN_KEYS_ORDER):
        plan = template["plans"].get(plan_key)
        if not plan:
            continue

        data_label = plan_data_label(plan)
        validity_days = int(plan["days"])
        data_gb = parse_data_total_gb(data_label)
        price = float(plan["price"])
        is_featured = bool(plan.get("popular"))
        category = _plan_category_for_template(plan_key, data_label)

        if plan_key == "family":
            name = f"{display_name} Family · {data_label}"
        elif category == "UNLIMITED":
            name = f"{display_name} Unlimited · {validity_days} Days"
        else:
            name = f"{display_name} {data_label} · {validity_days} Days"

        coming_soon = bool(plan.get("coming_soon"))
        fulfillment = plan.get("fulfillment") if isinstance(plan.get("fulfillment"), dict) else None

        rows.append(
            {
                "id": f"tmpl-{country_slug}-{plan_key}",
                "country_id": country_slug,
                "country_name": display_name,
                "name": name,
                "data_gb": data_gb,
                "duration_days": validity_days,
                "price": price,
                "override_price": price,
                "price_cents": plan_price_cents(plan),
                "currency": currency,
                "pricing_strategy": "MANUAL",
                "plan_category": category,
                "is_featured": is_featured and not coming_soon,
                "is_active": True,
                "sort_order": (sort_index + 1) * 10,
                "region_id": region_id,
                "is_rechargeable": plan_key == "family",
                "coming_soon": coming_soon,
                "fulfillment": fulfillment,
                "wholesale_cost": (
                    round(int(fulfillment["wholesale_cents"]) / 100, 2)
                    if fulfillment and fulfillment.get("wholesale_cents") is not None
                    else None
                ),
            }
        )

    return rows


def build_dynamic_package_payload(
    *,
    country_input: str,
    price_cents: int,
    flag_emoji: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Build an esim_packages insert payload from regional templates.
    Returns None if no template applies.
    """
    regional_id = resolve_regional_product_slug(country_input)
    if not regional_id:
        regional_id = resolve_regional_product_by_display_name(country_input)
    if regional_id:
        return build_regional_package_payload(
            regional_product_id=regional_id,
            price_cents=price_cents,
            flag_emoji=flag_emoji,
        )

    display_name, template_key = resolve_country_identity(country_input)
    template = get_template(template_key)
    if not template:
        return None

    plan_key, plan = select_plan_for_price(template, price_cents)
    data_label = plan_data_label(plan)
    validity_days = int(plan["days"])
    country_slug = normalize_country_key(display_name)
    slug = build_package_slug(country_slug, plan_key, data_label, validity_days)
    db_region = TEMPLATE_KEY_TO_DB_REGION.get(template_key)
    if not db_region:
        return None

    title = f"{display_name} {data_label} · {validity_days} Days"
    if plan_key == "family":
        title = f"{display_name} Family · {data_label} · {validity_days} Days"

    return {
        "slug": slug,
        "name": title,
        "country": display_name,
        "country_code": None,
        "region": db_region,
        "flag_emoji": flag_emoji,
        "data_label": data_label,
        "data_total_gb": parse_data_total_gb(data_label),
        "validity_days": validity_days,
        "price_cents": price_cents,
        "currency": template.get("currency") or "USD",
        "is_active": True,
        "is_managed": False,
        "is_featured": False,
        "tier": "regional",
        "sort_order": 9000,
        "metadata": {
            "source": "dynamic_provision",
            "template_region": template_key,
            "plan_key": plan_key,
            "template_plan_price_cents": plan_price_cents(plan),
        },
    }


# ── Multi-country regional products (one eSIM, many countries) ─────────────

REGIONAL_PRODUCTS: Dict[str, Dict[str, Any]] = {
    "regional-europe": {
        "route_slug": "europe",
        "display_name": "Europe Regional",
        "short_name": "Europe",
        "flag_emoji": "🌍",
        "template_key": "europe",
        "hero_tagline": "One plan across Europe — install once, cross borders freely.",
        "countries": [
            "United Kingdom",
            "France",
            "Germany",
            "Italy",
            "Spain",
            "Netherlands",
            "Switzerland",
            "Portugal",
            "Austria",
            "Belgium",
            "Ireland",
            "Sweden",
            "Norway",
            "Denmark",
            "Finland",
            "Iceland",
            "Malta",
            "Poland",
            "Czechia",
            "Greece",
            "Hungary",
            "Romania",
            "Bulgaria",
            "Croatia",
            "Slovakia",
            "Slovenia",
            "Estonia",
            "Latvia",
            "Lithuania",
            "Luxembourg",
            "Liechtenstein",
            "Cyprus",
            "Albania",
            "Bosnia and Herzegovina",
            "Montenegro",
            "North Macedonia",
            "Serbia",
            "Georgia",
            "Gibraltar",
            "Turkey",
            "Ukraine",
        ],
        "exclusions": ["Russia", "Belarus"],
        "single_country_slug": "france",
    },
    "regional-north-america": {
        "route_slug": "north-america",
        "display_name": "North America Regional",
        "short_name": "North America",
        "flag_emoji": "🌎",
        "template_key": "north-america",
        "hero_tagline": "USA, Canada, and Mexico on one eSIM — no plan swap at the border.",
        "countries": [
            "United States",
            "Canada",
            "Mexico",
        ],
        "exclusions": ["Panama", "Costa Rica", "Bahamas"],
        "single_country_slug": "usa",
    },
    "regional-asia-pacific": {
        "route_slug": "asia-pacific",
        "display_name": "Asia Pacific Regional",
        "short_name": "Asia Pacific",
        "flag_emoji": "🌏",
        "template_key": "asia-pacific",
        "hero_tagline": "Japan to Thailand and beyond — one QR for your Asia trip.",
        "countries": [
            "Japan",
            "China",
            "India",
            "Singapore",
            "Thailand",
            "South Korea",
            "Indonesia",
            "Malaysia",
            "Philippines",
            "Vietnam",
            "Hong Kong",
            "Taiwan",
            "Macau",
            "Bangladesh",
            "Pakistan",
            "Sri Lanka",
            "Laos",
            "Cambodia",
        ],
        "exclusions": ["Australia", "Fiji", "Maldives"],
        "single_country_slug": "japan",
    },
    "regional-middle-east": {
        "route_slug": "middle-east",
        "display_name": "Middle East Regional",
        "short_name": "Middle East",
        "flag_emoji": "🕌",
        "template_key": "middle-east",
        "hero_tagline": "Gulf, Turkey, Egypt and more — one eSIM for multi-stop trips.",
        "countries": [
            "Saudi Arabia",
            "United Arab Emirates",
            "Qatar",
            "Kuwait",
            "Bahrain",
            "Oman",
            "Turkey",
            "Egypt",
            "Jordan",
            "Morocco",
        ],
        "exclusions": ["Lebanon", "Israel", "Tunisia", "Cyprus", "Iraq", "Iran"],
        "single_country_slug": "turkey",
    },
    "regional-caribbean": {
        "route_slug": "caribbean",
        "display_name": "Caribbean Regional",
        "short_name": "Caribbean",
        "flag_emoji": "🏝️",
        "template_key": "caribbean",
        "hero_tagline": "Island-hop on one eSIM — Bahamas, Jamaica, Dominican Republic and 20+ Caribbean destinations.",
        "countries": [
            "Anguilla",
            "Antigua and Barbuda",
            "Aruba",
            "Bahamas",
            "Barbados",
            "British Virgin Islands",
            "Cayman Islands",
            "Curacao",
            "Dominica",
            "Dominican Republic",
            "Grenada",
            "Guadeloupe",
            "Jamaica",
            "Martinique",
            "Montserrat",
            "Puerto Rico",
            "Saint Kitts and Nevis",
            "Saint Lucia",
            "Saint Maarten",
            "Saint Martin",
            "Saint Vincent and the Grenadines",
            "Turks and Caicos Islands",
            "U.S. Virgin Islands",
        ],
        "exclusions": [],
        "single_country_slug": "jamaica",
    },
    "regional-africa": {
        "route_slug": "africa",
        "display_name": "Africa Regional",
        "short_name": "Africa",
        "flag_emoji": "🌍",
        "template_key": "africa",
        "hero_tagline": "Safaris, cities, and coastlines — one plan across African destinations.",
        "countries": [
            "South Africa",
            "Nigeria",
            "Kenya",
            "Ghana",
            "Tanzania",
            "Uganda",
            "Rwanda",
            "Senegal",
            "Algeria",
            "Zambia",
            "Malawi",
            "Madagascar",
            "Mauritius",
            "Gabon",
            "Benin",
            "Niger",
            "Chad",
            "Congo",
            "DR Congo",
            "Reunion",
        ],
        "exclusions": ["Morocco", "Egypt", "Tunisia"],
        "single_country_slug": "south-africa",
    },
    "regional-south-america": {
        "route_slug": "south-america",
        "display_name": "South America Regional",
        "short_name": "South America",
        "flag_emoji": "🌎",
        "template_key": "south-america",
        "hero_tagline": "Brazil to the Andes on one eSIM — Latin America coverage.",
        "countries": [
            "Brazil",
            "Argentina",
            "Chile",
            "Colombia",
            "Peru",
            "Uruguay",
            "Ecuador",
            "Paraguay",
            "Bolivia",
            "Venezuela",
            "Mexico",
            "Panama",
            "Costa Rica",
            "Guatemala",
            "Honduras",
            "El Salvador",
            "Nicaragua",
        ],
        "exclusions": [],
        "single_country_slug": "brazil",
    },
    "regional-global": {
        "route_slug": "global",
        "display_name": "Global Regional",
        "short_name": "Global",
        "flag_emoji": "🌐",
        "template_key": "global",
        "hero_tagline": "193 countries on one plan — for long-haul and multi-region journeys.",
        "countries": [
            "United States",
            "Canada",
            "United Kingdom",
            "France",
            "Germany",
            "Italy",
            "Spain",
            "Japan",
            "Australia",
            "Singapore",
            "United Arab Emirates",
            "Turkey",
            "Mexico",
            "Brazil",
            "South Africa",
            "Thailand",
            "Saudi Arabia",
            "India",
            "China",
            "South Korea",
            "Andorra",
            "Afghanistan",
            "Antigua and Barbuda",
            "Anguilla",
            "Albania",
            "Armenia",
            "Netherlands Antilles",
            "Argentina",
            "Austria",
            "Aruba",
            "Åland Islands",
            "Azerbaijan",
            "Bosnia and Herzegovina",
            "Barbados",
            "Bangladesh",
            "Belgium",
            "Burkina Faso",
            "Bahrain",
            "Benin",
            "Saint Barthélemy",
            "Bermuda",
            "Brunei",
            "Bolivia",
            "Caribbean Netherlands",
            "Bahamas",
            "Botswana",
            "Belarus",
            "Belize",
            "DR Congo",
            "Central African Republic",
            "Switzerland",
            "Ivory Coast",
            "Chile",
            "Cameroon",
            "Colombia",
            "Costa Rica",
            "Cape Verde",
            "Curaçao",
            "Cyprus",
            "Czechia",
            "Denmark",
            "Dominica",
            "Dominican Republic",
            "Algeria",
            "Ecuador",
            "Estonia",
            "Egypt",
            "Ethiopia",
            "Finland",
            "Fiji",
            "Faroe Islands",
            "Gabon",
            "Grenada",
            "Georgia",
            "French Guiana",
            "Guernsey",
            "Ghana",
            "Gibraltar",
            "Greenland",
            "Gambia",
            "Guinea",
            "Guadeloupe",
            "Greece",
            "Guatemala",
            "Guinea-Bissau",
            "Guyana",
            "Hong Kong",
            "Honduras",
            "Croatia",
            "Haiti",
            "Hungary",
            "Indonesia",
            "Ireland",
            "Israel",
            "Isle of Man",
            "Iraq",
            "Iran",
            "Iceland",
            "Jersey",
            "Jamaica",
            "Jordan",
            "Kenya",
            "Kyrgyzstan",
            "Cambodia",
            "Saint Kitts and Nevis",
            "Kuwait",
            "Cayman Islands",
            "Kazakhstan",
            "Laos",
            "Lebanon",
            "Saint Lucia",
            "Liechtenstein",
            "Sri Lanka",
            "Liberia",
            "Lithuania",
            "Luxembourg",
            "Latvia",
            "Morocco",
            "Monaco",
            "Moldova",
            "Montenegro",
            "Saint Martin",
            "Madagascar",
            "North Macedonia",
            "Mali",
            "Mongolia",
            "Macau",
            "Martinique",
            "Montserrat",
            "Malta",
            "Mauritius",
            "Malawi",
            "Malaysia",
            "Mozambique",
            "Niger",
            "Nigeria",
            "Nicaragua",
            "Netherlands",
            "Norway",
            "Nepal",
            "Nauru",
            "New Zealand",
            "Oman",
            "Panama",
            "Peru",
            "French Polynesia",
            "Papua New Guinea",
            "Philippines",
            "Pakistan",
            "Poland",
            "Palestine",
            "Portugal",
            "Paraguay",
            "Qatar",
            "Réunion",
            "Romania",
            "Serbia",
            "Russia",
            "Rwanda",
            "Seychelles",
            "Sweden",
            "Slovenia",
            "Slovakia",
            "Sierra Leone",
            "San Marino",
            "Senegal",
            "Suriname",
            "El Salvador",
            "Sint Maarten",
            "Eswatini",
            "Turks and Caicos Islands",
            "Chad",
            "Togo",
            "Tajikistan",
            "Timor-Leste",
            "Tunisia",
            "Tonga",
            "Trinidad and Tobago",
            "Taiwan",
            "Tanzania",
            "Ukraine",
            "Uganda",
            "Uruguay",
            "Uzbekistan",
            "Vatican City",
            "Saint Vincent and the Grenadines",
            "British Virgin Islands",
            "Vietnam",
            "Samoa",
            "Kosovo",
            "Mayotte",
            "Zambia",
            "Zimbabwe",
        ],
        "exclusions": [],
        "single_country_slug": "usa",
    },
}
# Path-brand retail for Umrah multi-stop cards (same ME wholesale SKUs).
# Keys are ME template plan keys: standard=5GB, plus=10GB.
# Keep in sync with PILGRIM_ROUTE_RETAIL in noorlink-next-new (plus→standard, premium→plus).
PATH_BRAND_RETAIL: Dict[str, Dict[str, float]] = {
    "saudi-morocco": {"standard": 24.99, "plus": 34.99},
    "saudi-turkey": {"standard": 23.99, "plus": 33.99},
    "saudi-egypt": {"standard": 22.99, "plus": 32.99},
}

PATH_BRAND_ALIASES: Dict[str, str] = {
    "saudi-morocco": "saudi-morocco",
    "saudi-turkey": "saudi-turkey",
    "saudi-egypt": "saudi-egypt",
    "saudi-plus-morocco": "saudi-morocco",
    "saudi-plus-turkey": "saudi-turkey",
    "saudi-plus-egypt": "saudi-egypt",
    "umrah-morocco": "saudi-morocco",
    "umrah-turkey": "saudi-turkey",
    "umrah-egypt": "saudi-egypt",
    "hajj-morocco": "saudi-morocco",
    "hajj-turkey": "saudi-turkey",
    "hajj-egypt": "saudi-egypt",
}


def resolve_path_brand_key(slug: str) -> Optional[str]:
    """Return canonical path brand id when slug is a multi-stop pilgrimage brand."""
    key = normalize_country_key(slug)
    if key in PATH_BRAND_RETAIL:
        return key
    return PATH_BRAND_ALIASES.get(key)


def apply_path_brand_retail(
    rows: List[Dict[str, Any]],
    brand_key: str,
) -> List[Dict[str, Any]]:
    """Stamp distinct retail prices onto ME regional rows for a path brand."""
    retail = PATH_BRAND_RETAIL.get(brand_key)
    if not retail or not rows:
        return rows

    updated: List[Dict[str, Any]] = []
    for row in rows:
        plan_id = str(row.get("id") or "")
        plan_key = plan_id.rsplit("-", 1)[-1] if plan_id else ""
        # ids look like regional-middle-east-standard / -plus
        if plan_key not in retail:
            # also accept explicit gb suffixes
            data_gb = row.get("data_gb")
            if data_gb == 5 and "standard" in retail:
                plan_key = "standard"
            elif data_gb == 10 and "plus" in retail:
                plan_key = "plus"
            else:
                updated.append(row)
                continue

        price = float(retail[plan_key])
        price_cents = int(round(price * 100))
        next_row = dict(row)
        next_row["price"] = price
        next_row["override_price"] = price
        next_row["price_cents"] = price_cents
        updated.append(next_row)
    return updated


REGIONAL_ROUTE_TO_PRODUCT: Dict[str, str] = {
    "europe": "regional-europe",
    "regional-europe": "regional-europe",
    "north-america": "regional-north-america",
    "regional-north-america": "regional-north-america",
    "asia-pacific": "regional-asia-pacific",
    "asia": "regional-asia-pacific",
    "regional-asia-pacific": "regional-asia-pacific",
    "middle-east": "regional-middle-east",
    "regional-middle-east": "regional-middle-east",
    # Pilgrimage multi-stop brands (same ME regional wholesale SKUs).
    "saudi-turkey": "regional-middle-east",
    "saudi-egypt": "regional-middle-east",
    "saudi-morocco": "regional-middle-east",
    "saudi-plus-turkey": "regional-middle-east",
    "saudi-plus-egypt": "regional-middle-east",
    "saudi-plus-morocco": "regional-middle-east",
    "umrah-turkey": "regional-middle-east",
    "umrah-egypt": "regional-middle-east",
    "umrah-morocco": "regional-middle-east",
    "hajj-turkey": "regional-middle-east",
    "hajj-egypt": "regional-middle-east",
    "hajj-morocco": "regional-middle-east",

    "caribbean": "regional-caribbean",
    "regional-caribbean": "regional-caribbean",
    "carribean": "regional-caribbean",
    "west-indies": "regional-caribbean",
    "africa": "regional-africa",
    "regional-africa": "regional-africa",
    "south-america": "regional-south-america",
    "latin-america": "regional-south-america",
    "latam": "regional-south-america",
    "regional-south-america": "regional-south-america",
    "global": "regional-global",
    "worldwide": "regional-global",
    "world": "regional-global",
    "regional-global": "regional-global",
}


def resolve_regional_product_slug(slug: str) -> Optional[str]:
    """Map URL/API slug to a regional product id (e.g. europe → regional-europe)."""
    key = normalize_country_key(slug)
    product_id = REGIONAL_ROUTE_TO_PRODUCT.get(key)
    if product_id and product_id in REGIONAL_PRODUCTS:
        return product_id
    if key.startswith("regional-") and key in REGIONAL_PRODUCTS:
        return key
    return None


def resolve_regional_product_by_display_name(name: str) -> Optional[str]:
    """Resolve checkout/display labels like 'Europe Regional'."""
    normalized = name.strip().lower()
    if not normalized:
        return None
    # Pilgrimage path brands → same Middle East regional catalog.
    brand_aliases = {
        "saudi + turkey": "regional-middle-east",
        "saudi+turkey": "regional-middle-east",
        "saudi turkey": "regional-middle-east",
        "saudi + egypt": "regional-middle-east",
        "saudi+egypt": "regional-middle-east",
        "saudi egypt": "regional-middle-east",
        "saudi + morocco": "regional-middle-east",
        "saudi+morocco": "regional-middle-east",
        "saudi morocco": "regional-middle-east",
    }
    if normalized in brand_aliases:
        return brand_aliases[normalized]
    for product_id, product in REGIONAL_PRODUCTS.items():
        display = str(product["display_name"]).lower()
        if normalized == display or normalized.startswith(display):
            return product_id
    return None


def get_regional_product(product_id: str) -> Optional[Dict[str, Any]]:
    return REGIONAL_PRODUCTS.get(product_id)


def build_regional_product_rows(product_id: str) -> List[Dict[str, Any]]:
    """Browsable plans for a multi-country regional SKU."""
    product = REGIONAL_PRODUCTS.get(product_id)
    if not product:
        return []

    template_key = str(product["template_key"])
    template = get_template(template_key)
    if not template:
        return []

    display_name = str(product["display_name"])
    region_id = TEMPLATE_KEY_TO_REGION_ID.get(template_key, template_key)
    currency = template.get("currency") or "USD"
    rows: List[Dict[str, Any]] = []

    for sort_index, plan_key in enumerate(PLAN_KEYS_ORDER):
        plan = template["plans"].get(plan_key)
        if not plan:
            continue

        data_label = plan_data_label(plan)
        validity_days = int(plan["days"])
        data_gb = parse_data_total_gb(data_label)
        price = float(plan["price"])
        is_featured = bool(plan.get("popular"))
        category = _plan_category_for_template(plan_key, data_label)

        if plan_key == "family":
            name = f"{display_name} Family · {data_label}"
        elif category == "UNLIMITED":
            name = f"{display_name} Unlimited · {validity_days} Days"
        else:
            name = f"{display_name} {data_label} · {validity_days} Days"

        coming_soon = bool(plan.get("coming_soon"))
        fulfillment = plan.get("fulfillment") if isinstance(plan.get("fulfillment"), dict) else None

        rows.append(
            {
                "id": f"regional-{product_id.replace('regional-', '')}-{plan_key}",
                "country_id": product_id,
                "country_name": display_name,
                "name": name,
                "data_gb": data_gb,
                "duration_days": validity_days,
                "price": price,
                "override_price": price,
                "price_cents": plan_price_cents(plan),
                "currency": currency,
                "pricing_strategy": "MANUAL",
                "plan_category": category,
                "is_featured": is_featured and not coming_soon,
                "is_active": True,
                "sort_order": (sort_index + 1) * 10,
                "region_id": region_id,
                "is_rechargeable": plan_key == "family",
                "flag_emoji": product.get("flag_emoji"),
                "product_type": "regional",
                "coming_soon": coming_soon,
                "fulfillment": fulfillment,
                "wholesale_cost": (
                    round(int(fulfillment["wholesale_cents"]) / 100, 2)
                    if fulfillment and fulfillment.get("wholesale_cents") is not None
                    else None
                ),
            }
        )

    return rows


def build_regional_package_payload(
    *,
    regional_product_id: str,
    price_cents: int,
    flag_emoji: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Build esim_packages insert payload for a regional multi-country product."""
    product = REGIONAL_PRODUCTS.get(regional_product_id)
    if not product:
        return None

    template_key = str(product["template_key"])
    template = get_template(template_key)
    if not template:
        return None

    plan_key, plan = select_plan_for_price(template, price_cents)
    data_label = plan_data_label(plan)
    validity_days = int(plan["days"])
    display_name = str(product["display_name"])
    route_slug = str(product["route_slug"])
    slug = build_package_slug(
        regional_product_id.replace("regional-", "regional-"),
        plan_key,
        data_label,
        validity_days,
    )
    db_region = TEMPLATE_KEY_TO_DB_REGION.get(template_key)
    if not db_region:
        return None

    title = f"{display_name} {data_label} · {validity_days} Days"
    if plan_key == "family":
        title = f"{display_name} Family · {data_label} · {validity_days} Days"

    return {
        "slug": slug,
        "name": title,
        "country": display_name,
        "country_code": None,
        "region": db_region,
        "flag_emoji": flag_emoji or product.get("flag_emoji"),
        "data_label": data_label,
        "data_total_gb": parse_data_total_gb(data_label),
        "validity_days": validity_days,
        "price_cents": price_cents,
        "currency": template.get("currency") or "USD",
        "is_active": True,
        "is_managed": False,
        "is_featured": False,
        "tier": "regional",
        "sort_order": 8000,
        "metadata": {
            "source": "dynamic_provision",
            "product_type": "regional",
            "region_slug": route_slug,
            "regional_product_id": regional_product_id,
            "template_region": template_key,
            "plan_key": plan_key,
            "coverage_countries": product.get("countries") or [],
            "coverage_exclusions": product.get("exclusions") or [],
            "template_plan_price_cents": plan_price_cents(plan),
        },
    }
