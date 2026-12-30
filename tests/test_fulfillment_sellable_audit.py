"""Sellable-plan + Telna remap fulfillment audit (offline)."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_KEY", "test-anon-key")
os.environ.setdefault("SUPABASE_SERVICE_KEY", "test-service-key")
os.environ.setdefault("STRIPE_SECRET_KEY", "sk_test")
os.environ.setdefault("STRIPE_PUBLISHABLE_KEY", "pk_test")
os.environ.setdefault("STRIPE_WEBHOOK_SECRET", "whsec_test")
os.environ.setdefault("RESEND_API_KEY", "re_test")

from app.core.config import get_settings  # noqa: E402

from app.services.fulfillment_audit import (  # noqa: E402
    TELNA_REMAP_ROWS,
    audit_telna_remap_canonical,
    audit_storefront_template_fulfillment,
    run_audit,
)


@pytest.fixture(autouse=True)
def _clear_settings():
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_telna_remap_canonical_has_zero_errors():
    issues = [i for i in audit_telna_remap_canonical() if i.severity == "error"]
    assert not issues, "\n".join(i.message for i in issues)


def test_storefront_templates_have_no_telna_errors():
    issues = [i for i in audit_storefront_template_fulfillment() if i.severity == "error"]
    assert not issues, "\n".join(i.message for i in issues)


def test_full_audit_no_errors():
    issues, counts = run_audit()
    errors = [i for i in issues if i.severity == "error"]
    assert counts.get("error", 0) == 0, "\n".join(i.message for i in errors)


def test_remap_row_count():
    assert len(TELNA_REMAP_ROWS) == 23