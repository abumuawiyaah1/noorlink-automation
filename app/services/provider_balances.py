"""Fetch reseller wallet balances from upstream providers."""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List

from app.core.config import get_settings

logger = logging.getLogger(__name__)


async def _citrus_balance() -> Dict[str, Any]:
    settings = get_settings()
    if not (settings.citrus_api_key or "").strip():
        return {"provider": "citrus", "configured": False, "ok": False}
    try:
        from app.services.citrus import CitrusClient

        async with CitrusClient() as client:
            wallet = await client.get_wallet_balance()
            account = await client.get_account()
        balance = wallet.get("balance_usd") or wallet.get("balance") or account.get("balance_usd")
        return {
            "provider": "citrus",
            "configured": True,
            "ok": True,
            "balance_usd": balance,
            "detail": account.get("email") or "Citrus reseller wallet",
            "role": "primary_payg_regional",
        }
    except Exception as exc:
        logger.warning("Citrus balance fetch failed: %s", exc)
        return {
            "provider": "citrus",
            "configured": True,
            "ok": False,
            "error": str(exc)[:200],
            "role": "primary_payg_regional",
        }


async def _esimaccess_balance() -> Dict[str, Any]:
    settings = get_settings()
    if not (settings.esim_access_access_code or "").strip():
        return {"provider": "esimaccess", "configured": False, "ok": False}
    try:
        from app.services.esim_access import EsimAccessClient

        async with EsimAccessClient() as client:
            balance = await client.get_balance()
        return {
            "provider": "esimaccess",
            "configured": True,
            "ok": True,
            "balance_usd": balance.get("balance_usd"),
            "detail": "eSIM Access prepaid wallet",
            "role": "primary_fixed_country",
        }
    except Exception as exc:
        logger.warning("eSIM Access balance fetch failed: %s", exc)
        return {
            "provider": "esimaccess",
            "configured": True,
            "ok": False,
            "error": str(exc)[:200],
            "role": "primary_fixed_country",
        }


async def _zesimo_balance() -> Dict[str, Any]:
    settings = get_settings()
    if not (settings.zesimo_api_key or "").strip():
        return {
            "provider": "zesimo",
            "configured": False,
            "ok": False,
            "detail": "No ZESIMO_API_KEY — cannot read wallet from API",
            "role": "funded_optional_rail",
            "status": "missing",
        }
    try:
        from app.services.zesimo import ZesimoClient

        async with ZesimoClient() as client:
            wallet = await client.get_wallet()
        nested = wallet.get("wallet") if isinstance(wallet.get("wallet"), dict) else {}
        raw_balance = (
            wallet.get("balance_usd")
            or wallet.get("balance")
            or wallet.get("available_balance")
            or wallet.get("available")
            or wallet.get("credit")
            or nested.get("balance_usd")
            or nested.get("balance")
            or nested.get("available_balance")
        )
        # Some Zesimo payloads return minor units (cents) under *_cents keys.
        if raw_balance is None:
            cents = (
                wallet.get("balance_cents")
                or nested.get("balance_cents")
                or wallet.get("available_cents")
            )
            if cents is not None:
                try:
                    raw_balance = float(cents) / 100.0
                except (TypeError, ValueError):
                    raw_balance = cents
        try:
            balance_usd = float(raw_balance) if raw_balance is not None else None
        except (TypeError, ValueError):
            balance_usd = raw_balance
        return {
            "provider": "zesimo",
            "configured": True,
            "ok": True,
            "balance_usd": balance_usd,
            "detail": "Zesimo reseller wallet",
            "role": "funded_optional_rail",
            "raw_keys": sorted(wallet.keys())[:12],
        }
    except Exception as exc:
        logger.warning("Zesimo wallet fetch failed: %s", exc)
        return {
            "provider": "zesimo",
            "configured": True,
            "ok": False,
            "error": str(exc)[:200],
            "role": "funded_optional_rail",
        }


async def _simbase_balance() -> Dict[str, Any]:
    settings = get_settings()
    if not (settings.simbase_api_key or "").strip():
        return {"provider": "simbase", "configured": False, "ok": False}
    try:
        from app.services.simbase import SimbaseClient

        async with SimbaseClient() as client:
            payload = await client.get_account_balance()
        return {
            "provider": "simbase",
            "configured": True,
            "ok": True,
            "balance_usd": payload.get("balance") or payload.get("amount"),
            "currency": payload.get("currency") or "USD",
            "role": "legacy_usage_guard",
        }
    except Exception as exc:
        logger.warning("Simbase balance fetch failed: %s", exc)
        return {
            "provider": "simbase",
            "configured": True,
            "ok": False,
            "error": str(exc)[:200],
            "role": "legacy_usage_guard",
        }


async def fetch_provider_balances() -> List[Dict[str, Any]]:
    citrus, access, zesimo, simbase = await asyncio.gather(
        _citrus_balance(),
        _esimaccess_balance(),
        _zesimo_balance(),
        _simbase_balance(),
    )
    rows = [access, zesimo, citrus, simbase]
    rows.append(
        {
            "provider": "telna",
            "configured": bool((get_settings().telna_api_token or "").strip()),
            "ok": None,
            "detail": "Retired for new sales — legacy portal only",
            "portal_url": "https://portal.telna.com/",
            "status": "retired",
            "role": "retired",
        }
    )
    return rows


def fetch_provider_balances_sync() -> List[Dict[str, Any]]:
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(fetch_provider_balances())
    finally:
        loop.close()
