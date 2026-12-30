"""Guardrail: the 22 prod Telna routes remapped in 20261230120000 migration."""

from __future__ import annotations

TELNA_22_REMAP_KEYS = frozenset(
    {
        "eu-1gb-5",
        "eu-3gb-7",
        "eu-5gb-15",
        "as-1gb-5",
        "as-3gb-7",
        "as-5gb-15",
        "na-1gb-5",
        "na-3gb-7",
        "na-5gb-15",
        "gl-3gb-7",
        "gl-5gb-15",
        "mx-1gb-5",
        "mx-3gb-7",
        "mx-5gb-15",
        "israel-1gb-5",
        "israel-3gb-7",
        "israel-5gb-15",
        "tunisia-1gb-5",
        "tunisia-3gb-7",
        "tunisia-5gb-15",
        "cyprus-1gb-5",
        "cyprus-3gb-7",
        "cyprus-5gb-15",
    }
)

ALLOWED_REMAP_PROVIDERS = frozenset({"esimaccess", "zesimo"})


def test_telna_remap_manifest_count():
    assert len(TELNA_22_REMAP_KEYS) == 23


def test_retired_providers_exclude_telna_from_resolution():
    from app.services.fulfillment_map import _live_provider

    telna_row = {"provider": "telna", "provider_sku": "dead", "is_active": True}
    assert _live_provider(telna_row) is False

    access_row = {"provider": "esimaccess", "provider_sku": "CKH223"}
    assert _live_provider(access_row) is True


def test_choose_fulfillment_drops_stale_telna_map():
    from app.services.fulfillment_map import FulfillmentTarget
    from app.services.fulfillment_resolver import choose_fulfillment_target

    mapped = FulfillmentTarget(
        catalog_key="eu-1gb-5",
        provider="telna",
        provider_sku="bad",
        provider_slug=None,
        wholesale_cents=150,
        period_num=None,
        country_code=None,
        data_gb=1.0,
        validity_days=5,
        source="db",
    )
    chosen = choose_fulfillment_target(
        country="regional-europe",
        data_gb=1.0,
        validity_days=5,
        mapped=mapped,
    )
    assert chosen is None or chosen.provider in ALLOWED_REMAP_PROVIDERS