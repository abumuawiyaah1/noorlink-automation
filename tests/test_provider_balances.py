"""Wallet balance coercion helpers."""

from app.services.provider_balances import _as_usd, _json_safe_row


def test_as_usd_accepts_numeric_and_money_strings():
    assert _as_usd(12.5) == 12.5
    assert _as_usd(12) == 12.0
    assert _as_usd("$1,234.50") == 1234.5
    assert _as_usd({"balance": "9.99"}) == 9.99
    assert _as_usd({"balance_cents": 250}) == 2.5
    assert _as_usd(None) is None
    assert _as_usd(True) is None


def test_json_safe_row_coerces_balance():
    row = _json_safe_row(
        {
            "provider": "zesimo",
            "ok": True,
            "balance_usd": {"balance": "42.00"},
            "raw_keys": ["balance", object()],
        }
    )
    assert row["balance_usd"] == 42.0
    assert all(isinstance(k, str) for k in row["raw_keys"])
