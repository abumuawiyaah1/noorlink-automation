"""Travel eSIM competitor vetting before gifted creator outreach (parity with noorlink-next)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Optional, Sequence, Set

CompetitorVetRisk = Literal["clear", "unknown", "caution", "blocked"]

COMPARE_PAGE_ESIM_BRANDS: tuple[str, ...] = (
    "airalo",
    "holafly",
    "nomad",
    "saily",
    "gigsky",
    "maya",
    "maya mobile",
)

OTHER_TRAVEL_ESIM_BRANDS: tuple[str, ...] = (
    "ubigi",
    "alosim",
    "yesim",
    "jetpac",
    "simlocal",
    "keepgo",
    "flexiroam",
    "roamless",
    "instabridge",
    "truely",
    "airhub",
    "bnesim",
    "redteago",
    "dent",
    "etravelsim",
    "worldsim",
    "knowroaming",
    "orange holiday",
    "vodafone travel",
)

COMPETITOR_ESIM_BRANDS: List[str] = list(
    dict.fromkeys([*COMPARE_PAGE_ESIM_BRANDS, *OTHER_TRAVEL_ESIM_BRANDS])
)

COMPETITOR_IG_HANDLES: tuple[str, ...] = (
    "@holafly_esim",
    "@holafly",
    "@airalo",
    "@getnomad",
    "@nomad",
    "@sailyesim",
    "@saily",
    "@ubigi",
    "@gigsky",
    "@mayamobile",
    "@yesim",
    "@jetpac",
    "@simlocal",
    "@alosim",
    "@roamless",
)

COMPETITOR_CAPTION_MARKERS: tuple[str, ...] = (
    "#ad",
    "#publicidad",
    "#sponsored",
    "paid partnership",
    "in collaboration with",
    "partnered with",
    "partner with",
    "use my code",
    "discount code",
    "affiliate link",
    "referral link",
    "gifted by",
    "#holafly",
    "#airalo",
    "#nomad",
    "#saily",
    "#ubigi",
    "#gigsky",
    "#yesim",
    "holaflycreator",
    "airalopartner",
    "nomadpartner",
)

IG_VETTING_STEPS: tuple[str, ...] = (
    "Open creator profile → search posts for rival travel eSIM brands and @tags.",
    "Scan captions for #ad / sponsored + any travel eSIM brand (not only Holafly/Airalo).",
    "Open link in bio / blog — Find for full brand list.",
    "Blocked = recent paid post, affiliate code, or “I use [brand] eSIM” for a competitor.",
    "Save competitor_vet + evidence on the contact in this hub.",
)

GIFTED_OUTREACH_TEMPLATE_IDS: Set[str] = {
    "gifted_collab",
    "follow_up",
    "group_trip_code",
}

COMPETITOR_VET_LABELS: Dict[str, str] = {
    "clear": "Clear — gift OK",
    "unknown": "Unknown — vet first",
    "caution": "Caution — review posts",
    "blocked": "Blocked — no gift",
}


def ig_vetting_search_line_short() -> str:
    return "holafly airalo nomad saily ubigi gigsky maya yesim jetpac alosim esim #ad"


def blog_vetting_search_terms() -> str:
    return ", ".join(COMPETITOR_ESIM_BRANDS)


def default_policy_dict() -> Dict[str, Any]:
    return {
        "summary": (
            "Before gifted eSIM or affiliate outreach, vet IG + blog for any "
            "rival travel eSIM brand (#ad, codes, @tags)."
        ),
        "brands": COMPETITOR_ESIM_BRANDS,
        "ig_handles": list(COMPETITOR_IG_HANDLES),
        "caption_markers": list(COMPETITOR_CAPTION_MARKERS),
        "ig_search_line_short": ig_vetting_search_line_short(),
        "blog_search_terms": blog_vetting_search_terms(),
        "steps": list(IG_VETTING_STEPS),
        "gift_allowed_risks": ["clear", "caution"],
    }


def scan_text_for_competitor_brands(text: str) -> List[str]:
    hay = (text or "").lower().replace("  ", " ")
    hits: List[str] = []
    for brand in COMPETITOR_ESIM_BRANDS:
        if brand in hay:
            hits.append(brand)
    for handle in COMPETITOR_IG_HANDLES:
        slug = handle.replace("@", "")
        if slug in hay:
            hits.append(handle)
    return list(dict.fromkeys(hits))


@dataclass(frozen=True)
class KnownCreatorVetting:
    handle: str
    risk: CompetitorVetRisk
    evidence: str = ""
    checked_at: str = ""


KNOWN_CREATOR_VETTING: tuple[KnownCreatorVetting, ...] = (
    KnownCreatorVetting(
        "@muslimtravelgirl",
        "blocked",
        "DIY Umrah guide recommends Holafly eSIM + referral (muslimtravelgirl.com).",
        "2025-12-30",
    ),
    KnownCreatorVetting(
        "@saffiyah.travels",
        "clear",
        "No travel-eSIM brand promo found publicly Dec 2025.",
        "2025-12-30",
    ),
    KnownCreatorVetting(
        "@muslimsgotravel",
        "clear",
        "No rival travel-eSIM promo found on profile Dec 2025.",
        "2025-12-30",
    ),
)


def _normalize_handle(handle: str) -> str:
    h = (handle or "").strip().lower()
    return h if h.startswith("@") else f"@{h}" if h else ""


def vetting_for_handle(handle: str) -> Optional[KnownCreatorVetting]:
    norm = _normalize_handle(handle)
    if not norm:
        return None
    for row in KNOWN_CREATOR_VETTING:
        if row.handle.lower() == norm:
            return row
    return None


def resolve_contact_competitor_vet(
    *,
    handle: str,
    competitor_vet: str,
) -> CompetitorVetRisk:
    if competitor_vet and competitor_vet != "unknown":
        return competitor_vet  # type: ignore[return-value]
    known = vetting_for_handle(handle)
    return known.risk if known else "unknown"


def can_offer_gifted_esim_for_contact(
    contact: Dict[str, Any],
    policy: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    allowed: Sequence[str] = (
        (policy or {}).get("gift_allowed_risks") or ["clear", "caution"]
    )
    risk = resolve_contact_competitor_vet(
        handle=str(contact.get("handle") or ""),
        competitor_vet=str(contact.get("competitor_vet") or "unknown"),
    )
    evidence = (contact.get("competitor_vet_evidence") or "").strip()
    brands = contact.get("competitor_brands_found") or []
    if not evidence and brands:
        evidence = f"Brands noted: {', '.join(brands)}"
    known = vetting_for_handle(str(contact.get("handle") or ""))
    if not evidence and known:
        evidence = known.evidence

    if risk == "blocked":
        return {
            "ok": False,
            "risk": risk,
            "message": f"Do not gift — competitor tie: {evidence or 'see CRM'}",
        }
    if risk == "unknown":
        return {
            "ok": False,
            "risk": risk,
            "message": evidence
            or "Complete full travel-eSIM competitor search on IG + blog before gifting.",
        }
    if risk not in allowed:
        return {
            "ok": False,
            "risk": risk,
            "message": f'Risk "{risk}" is not allowed for gifted send by policy.',
        }
    if risk == "caution":
        return {
            "ok": True,
            "risk": risk,
            "message": f"Proceed only if recent posts are clean: {evidence}",
        }
    return {"ok": True, "risk": risk, "message": evidence or "Listed clear."}


def assert_gifted_outreach_allowed(
    contact: Dict[str, Any],
    template_id: str,
    policy: Optional[Dict[str, Any]] = None,
) -> None:
    if template_id not in GIFTED_OUTREACH_TEMPLATE_IDS:
        return
    check = can_offer_gifted_esim_for_contact(contact, policy)
    if not check["ok"]:
        raise ValueError(
            f'Gifted outreach blocked ({check["risk"]}): {check["message"]}',
        )