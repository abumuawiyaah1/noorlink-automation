"""Primary=cheaper map row; secondary SKU is automatic provision failover."""

from __future__ import annotations

import os
from unittest.mock import MagicMock

import pytest

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test-service-key")
os.environ.setdefault("RESEND_API_KEY", "re_test")
os.environ.setdefault("STRIPE_SECRET_KEY", "sk_test")
os.environ.setdefault("STRIPE_WEBHOOK_SECRET", "whsec_test")
os.environ.setdefault("ESIM_PROVIDER", "mock")
os.environ.setdefault("CITRUS_API_KEY", "rsk_test_key")

from app.core.config import get_settings
from app.services.esim_provision import is_retryable_provision_error, provision_esim
from app.services.fulfillment_map import (
    list_fulfillment_candidates,
    resolve_fulfillment_target,
)
from app.services.zesimo import ZesimoAuthError, ZesimoError


@pytest.fixture(autouse=True)
def _clear_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


US_ZESIMO_THEN_ACCESS = [
    {
        "catalog_key": "us-10gb-30",
        "country_code": "US",
        "country_slug": "united-states",
        "data_gb": 10.0,
        "validity_days": 30,
        "provider": "zesimo",
        "provider_sku": "7673",
        "provider_slug": "zesimo-us-10gb-30d",
        "wholesale_cents": 809,
        "is_active": True,
        "admin_approved": True,
        "notes": "legacy zesimo US; secondary=esimaccess:PVB9R6NQM $6.04",
    },
    {
        "catalog_key": "usa-10gb-30",
        "country_code": "US",
        "country_slug": "usa",
        "data_gb": 10.0,
        "validity_days": 30,
        "provider": "esimaccess",
        "provider_sku": "PVB9R6NQM",
        "provider_slug": "esimaccess-usa-10-30",
        "wholesale_cents": 604,
        "is_active": True,
        "admin_approved": True,
        "notes": "primary=esimaccess:PVB9R6NQM $6.04; secondary=zesimo:7673 $8.09",
    },
]


UAE_ZESIMO_WITH_NOTE = [
    {
        "catalog_key": "uae-20gb-30",
        "country_code": "AE",
        "country_slug": "uae",
        "data_gb": 20.0,
        "validity_days": 30,
        "provider": "zesimo",
        "provider_sku": "8496",
        "provider_slug": "zesimo-uae-20gb-30",
        "wholesale_cents": 2520,
        "is_active": True,
        "admin_approved": True,
        "notes": "primary=zesimo:8496 $25.20; secondary=esimaccess:P0LWCN1S2 $26.00",
    },
]


def test_us_map_picks_cheaper_access_not_first_zesimo_row(monkeypatch):
    monkeypatch.setattr(
        "app.services.fulfillment_map._fetch_db_maps",
        lambda: US_ZESIMO_THEN_ACCESS,
    )
    target = resolve_fulfillment_target(
        {"country": "United States", "data_total_gb": 10, "metadata": {}},
        package={"validity_days": 30, "data_total_gb": 10},
    )
    assert target is not None
    assert target.provider == "esimaccess"
    assert target.provider_sku == "PVB9R6NQM"


def test_us_candidates_include_zesimo_backup(monkeypatch):
    monkeypatch.setattr(
        "app.services.fulfillment_map._fetch_db_maps",
        lambda: US_ZESIMO_THEN_ACCESS,
    )
    monkeypatch.setattr(
        "app.services.fulfillment_resolver.resolve_cascade",
        lambda **kwargs: None,
    )
    candidates = list_fulfillment_candidates(
        {"country": "usa", "data_total_gb": 10, "metadata": {}},
        package={"validity_days": 30, "data_total_gb": 10},
    )
    skus = [(c.provider, c.provider_sku) for c in candidates]
    assert skus[0] == ("esimaccess", "PVB9R6NQM")
    assert ("zesimo", "7673") in skus


def test_uae_secondary_note_becomes_backup(monkeypatch):
    monkeypatch.setattr(
        "app.services.fulfillment_map._fetch_db_maps",
        lambda: UAE_ZESIMO_WITH_NOTE,
    )
    monkeypatch.setattr(
        "app.services.fulfillment_resolver.resolve_cascade",
        lambda **kwargs: None,
    )
    candidates = list_fulfillment_candidates(
        {"country": "United Arab Emirates", "data_total_gb": 20, "metadata": {}},
        package={"validity_days": 30, "data_total_gb": 20},
    )
    skus = [(c.provider, c.provider_sku) for c in candidates]
    assert skus[0] == ("zesimo", "8496")
    assert ("esimaccess", "P0LWCN1S2") in skus


def test_retryable_errors():
    assert is_retryable_provision_error(
        ZesimoError("Package is not active", status_code=422)
    )
    assert not is_retryable_provision_error(ZesimoAuthError("nope", status_code=401))
    assert is_retryable_provision_error(RuntimeError("eSIM Access balance below wholesale"))


def test_provision_failsover_inactive_zesimo_to_access(monkeypatch):
    monkeypatch.setattr(
        "app.services.fulfillment_map._fetch_db_maps",
        lambda: US_ZESIMO_THEN_ACCESS,
    )
    monkeypatch.setattr(
        "app.services.fulfillment_resolver.resolve_cascade",
        lambda **kwargs: None,
    )
    monkeypatch.setattr(
        "app.services.esim_provision.enforce_saudi_access_policy",
        lambda *a, **k: None,
    )

    def _zesimo(_order, target):
        raise ZesimoError("Package is not active", status_code=422)

    access_hit = {}

    def _access(_order, target):
        access_hit["sku"] = target.provider_sku
        return {
            "activation_code": "NL-TEST",
            "qr_code_url": "https://example.com/qr",
            "lpa_string": "LPA:1$smdp.example$NL-TEST",
            "provider": "esimaccess",
            "iccid": "8900",
            "provider_sku": target.provider_sku,
            "catalog_key": target.catalog_key,
        }

    monkeypatch.setattr("app.services.esim_provision._zesimo_provision", _zesimo)
    monkeypatch.setattr("app.services.esim_provision._esimaccess_provision", _access)
    monkeypatch.setattr(
        "app.services.esim_provision._with_branded_install",
        lambda result: result,
    )

    # Force primary to Zesimo so failover is exercised even after cheapest-first.
    monkeypatch.setattr(
        "app.services.fulfillment_resolver.choose_fulfillment_target",
        lambda **kwargs: MagicMock(
            catalog_key="us-10gb-30",
            provider="zesimo",
            provider_sku="7673",
            source="test-lock",
        ),
    )

    result = provision_esim(
        {
            "order_number": "NL-FAILOVER",
            "country": "United States",
            "data_total_gb": 10,
            "metadata": {},
        }
    )
    assert result["provider"] == "esimaccess"
    assert access_hit["sku"] == "PVB9R6NQM"
