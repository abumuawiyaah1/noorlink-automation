"""Fetch reseller wallet balances from upstream providers."""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
from typing import Any, Dict, List, Optional

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _as_usd(value: Any) -> Optional[float]:
    """Coerce provider wallet payloads to a plain float USD amount."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, dict):
        for key in (
            "balance_usd",
            "balance",
            "available_balance",
            "available",
            "credit",
            "amount",
        ):
            if key in value:
                parsed = _as_usd(value.get(key))
                if parsed is not None:
                    return parsed
        cents = value.get("balance_cents") or value.get("available_cents")
        if cents is not None:
            try:
                return float(cents) / 100.0
            except (TypeError, ValueError):
                return None
        return None
    if isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace("$", "")
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _json_safe_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure admin templates / tojson never see non-primitive wallet fields."""
    out: Dict[str, Any] = {}
    for key, value in row.items():
        if key == "balance_usd":
            out[key] = _as_usd(value)
            continue
        if key == "raw_keys" and isinstance(value, list):
            out[key] = [str(v) for v in value[:12]]
            continue
        if value is None or isinstance(value, (str, int, float, bool)):
            out[key] = value
        else:
            out[key] = str(value)[:240]
    return out


async def _citrus_balance() -> Dict[str, Any]:
    settings = get_settings()
    if not (settings.citrus_api_key or "").strip():
        return {
            "provider": "citrus",
            "configured": False,
            "ok": False,
            "role": "primary_payg_regional",
        }
    try:
        from app.services.citrus import CitrusClient

        async with CitrusClient() as client:
            wallet = await client.get_wallet_balance()
            account = await client.get_account()
        balance = _as_usd(
            wallet.get("balance_usd")
            or wallet.get("balance")
            or account.get("balance_usd")
            or wallet
        )
        return _json_safe_row(
            {
                "provider": "citrus",
                "configured": True,
                "ok": True,
                "balance_usd": balance,
                "detail": str(account.get("email") or "Citrus reseller wallet"),
                "role": "primary_payg_regional",
            }
        )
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
        return {
            "provider": "esimaccess",
            "configured": False,
            "ok": False,
            "role": "primary_fixed_country",
        }
    try:
        from app.services.esim_access import EsimAccessClient

        async with EsimAccessClient() as client:
            balance = await client.get_balance()
        return _json_safe_row(
            {
                "provider": "esimaccess",
                "configured": True,
                "ok": True,
                "balance_usd": _as_usd(balance.get("balance_usd")),
                "detail": "eSIM Access prepaid wallet",
                "role": "primary_fixed_country",
            }
        )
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
            or wallet
        )
        balance_usd = _as_usd(raw_balance)
        if balance_usd is None:
            cents = (
                wallet.get("balance_cents")
                or nested.get("balance_cents")
                or wallet.get("available_cents")
            )
            balance_usd = _as_usd({"balance_cents": cents}) if cents is not None else None
        return _json_safe_row(
            {
                "provider": "zesimo",
                "configured": True,
                "ok": True,
                "balance_usd": balance_usd,
                "detail": "Zesimo reseller wallet",
                "role": "funded_optional_rail",
                "raw_keys": sorted(str(k) for k in wallet.keys())[:12],
            }
        )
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
        return {
            "provider": "simbase",
            "configured": False,
            "ok": False,
            "role": "legacy_usage_guard",
        }
    try:
        from app.services.simbase import SimbaseClient

        async with SimbaseClient() as client:
            payload = await client.get_account_balance()
        return _json_safe_row(
            {
                "provider": "simbase",
                "configured": True,
                "ok": True,
                "balance_usd": _as_usd(
                    payload.get("balance") or payload.get("amount") or payload
                ),
                "currency": str(payload.get("currency") or "USD"),
                "role": "legacy_usage_guard",
            }
        )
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
    return [_json_safe_row(row) for row in rows]


def fetch_provider_balances_sync() -> List[Dict[str, Any]]:
    """Safe from sync or already-running async contexts (admin request handlers)."""

    def _run() -> List[Dict[str, Any]]:
        return asyncio.run(fetch_provider_balances())

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return _run()

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(_run).result(timeout=45)


def wallet_rows_for_template(rows: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Pre-format wallet rows so Jinja never coerces types."""
    out: List[Dict[str, str]] = []
    for row in rows or []:
        provider = str(row.get("provider") or "unknown")
        balance = row.get("balance_usd")
        ok = row.get("ok")
        if isinstance(balance, (int, float)):
            amount = f"${float(balance):.2f}"
            status = "live" if ok else "ok"
            line = f"{amount} ({status})"
        elif ok is False:
            err = str(row.get("error") or row.get("detail") or "unreachable")[:200]
            line = f"unreachable — {err}"
        else:
            line = str(row.get("detail") or "n/a")[:200]
        out.append({"provider": provider, "line": line})
    return out
