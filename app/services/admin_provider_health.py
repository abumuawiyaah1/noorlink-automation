"""Provider connectivity health checks."""

from __future__ import annotations

from typing import Any, Dict, List

from app.core.config import get_settings
from app.services.admin_scripts import _telna_probe_async
from app.services.provider_balances import fetch_provider_balances


def build_provider_health() -> List[Dict[str, Any]]:
    settings = get_settings()
    rows: List[Dict[str, Any]] = []

    rows.append(
        {
            "provider": "citrus",
            "configured": bool((settings.citrus_api_key or "").strip()),
            "status": "configured" if settings.citrus_api_key else "missing",
            "detail": "PAYG / Flex top-ups and many regional plans",
            "role": "primary_payg_regional",
        }
    )
    rows.append(
        {
            "provider": "esimaccess",
            "configured": bool((settings.esim_access_access_code or "").strip()),
            "status": "configured" if settings.esim_access_access_code else "missing",
            "detail": "Saudi / Umrah, Ghana, and Access-mapped routes",
            "role": "primary_fixed_country",
        }
    )
    zesimo_key = bool((settings.zesimo_api_key or "").strip())
    rows.append(
        {
            "provider": "zesimo",
            "configured": zesimo_key,
            "status": "configured" if zesimo_key else "missing",
            "detail": (
                "Reseller wallet rail — probe balance via Insights refresh "
                "(Turkey sellable ladders are mostly Access; some SKUs still Zesimo)"
                if zesimo_key
                else "ZESIMO_API_KEY missing — cannot spend Zesimo wallet from checkout"
            ),
            "role": "funded_optional_rail",
        }
    )
    rows.append(
        {
            "provider": "simbase",
            "configured": bool((settings.simbase_api_key or "").strip()),
            "status": "configured" if settings.simbase_api_key else "optional",
            "detail": "Legacy usage guard provider",
            "role": "legacy_usage_guard",
        }
    )
    rows.append(
        {
            "provider": "telna",
            "configured": bool((settings.telna_api_token or "").strip()),
            "status": "retired",
            "detail": "Retired for new sales — legacy SIMs only",
            "role": "retired",
        }
    )
    rows.append(
        {
            "provider": "stripe",
            "configured": bool((settings.stripe_secret_key or "").strip()),
            "status": "configured" if settings.stripe_webhook_secret else "partial",
            "detail": "Payments + webhooks",
            "role": "payments",
        }
    )
    rows.append(
        {
            "provider": "resend",
            "configured": bool((settings.resend_api_key or "").strip()),
            "status": "configured" if settings.resend_api_key else "missing",
            "detail": settings.resend_from_email or "",
            "role": "email",
        }
    )
    return rows


def _merge_balance_into_health(
    health: List[Dict[str, Any]], balances: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    by_name = {str(b.get("provider") or "").lower(): b for b in balances}
    merged: List[Dict[str, Any]] = []
    for row in health:
        name = str(row.get("provider") or "").lower()
        bal = by_name.get(name)
        out = dict(row)
        if bal:
            out["probe_ok"] = bal.get("ok")
            if bal.get("balance_usd") is not None:
                out["balance_usd"] = bal.get("balance_usd")
            if bal.get("error"):
                out["error"] = bal.get("error")
                out["status"] = "error"
            elif bal.get("ok") is True:
                out["status"] = "live"
            elif bal.get("ok") is False and out.get("configured"):
                out["status"] = "error"
            if bal.get("detail") and not out.get("error"):
                out["detail"] = bal.get("detail") or out.get("detail")
        merged.append(out)
    return merged


async def run_provider_probes() -> Dict[str, Any]:
    """Live wallet probes for Access / Zesimo / Citrus (+ Telna legacy ping)."""
    balances = await fetch_provider_balances()
    health = _merge_balance_into_health(build_provider_health(), balances)
    telna = await _telna_probe_async()

    # Primary sellable rails: Access + Citrus. Zesimo is a funded optional rail
    # (wallet may still hold credit; some map rows still point at it).
    primary = [
        b
        for b in balances
        if str(b.get("provider") or "").lower() in {"esimaccess", "citrus"}
    ]
    zesimo = next(
        (b for b in balances if str(b.get("provider") or "").lower() == "zesimo"),
        None,
    )
    live_ok = [b for b in primary if b.get("ok") is True]
    live_fail = [b for b in primary if b.get("configured") and b.get("ok") is False]
    missing = [b for b in primary if not b.get("configured")]

    summary_parts = [
        f"{len(live_ok)}/{len(primary)} primary rails (Access+Citrus) ok",
    ]
    if live_fail:
        summary_parts.append(
            "failed: " + ", ".join(str(b.get("provider")) for b in live_fail)
        )
    if missing:
        summary_parts.append(
            "missing creds: " + ", ".join(str(b.get("provider")) for b in missing)
        )
    if zesimo:
        if zesimo.get("ok") is True:
            bal = zesimo.get("balance_usd")
            summary_parts.append(
                f"zesimo live balance=${bal}" if bal is not None else "zesimo live"
            )
        elif not zesimo.get("configured"):
            summary_parts.append("zesimo key missing (wallet unreachable from API)")
        elif zesimo.get("ok") is False:
            summary_parts.append(
                "zesimo probe failed: " + str(zesimo.get("error") or "")[:80]
            )

    return {
        "ok": len(live_fail) == 0 and len(live_ok) >= 1 and not missing,
        "summary": "; ".join(summary_parts),
        "balances": balances,
        "providers": health,
        "telna": telna,
        "backup": {
            "primary_fixed": "esimaccess",
            "payg_regional": "citrus",
            "optional_funded": "zesimo",
            "note": (
                "Turkey sellable ladders are mostly Access in production. "
                "Zesimo may still hold prepaid balance and fulfill leftover "
                "map rows. No automatic mid-order failover between providers."
            ),
        },
    }
