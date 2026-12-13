"""Path-brand multi-stop retail overrides for Umrah corridors."""

from app.api.regional_inventory import (
    PATH_BRAND_RETAIL,
    apply_path_brand_retail,
    build_regional_product_rows,
    resolve_path_brand_key,
)


def test_resolve_path_brand_key_aliases():
    assert resolve_path_brand_key("saudi-morocco") == "saudi-morocco"
    assert resolve_path_brand_key("Saudi + Turkey") == "saudi-turkey"
    assert resolve_path_brand_key("umrah-egypt") == "saudi-egypt"
    assert resolve_path_brand_key("regional-middle-east") is None


def test_apply_path_brand_retail_differentiates_corridors():
    base = build_regional_product_rows("regional-middle-east")
    morocco = {r["id"]: r for r in apply_path_brand_retail(base, "saudi-morocco")}
    turkey = {r["id"]: r for r in apply_path_brand_retail(base, "saudi-turkey")}
    egypt = {r["id"]: r for r in apply_path_brand_retail(base, "saudi-egypt")}

    assert morocco["regional-middle-east-standard"]["price"] == PATH_BRAND_RETAIL["saudi-morocco"]["standard"]
    assert turkey["regional-middle-east-standard"]["price"] == PATH_BRAND_RETAIL["saudi-turkey"]["standard"]
    assert egypt["regional-middle-east-standard"]["price"] == PATH_BRAND_RETAIL["saudi-egypt"]["standard"]

    assert morocco["regional-middle-east-plus"]["price"] == 34.99
    assert turkey["regional-middle-east-plus"]["price"] == 33.99
    assert egypt["regional-middle-east-plus"]["price"] == 32.99

    # Small gaps, Morocco highest
    assert (
        morocco["regional-middle-east-plus"]["price"]
        > turkey["regional-middle-east-plus"]["price"]
        > egypt["regional-middle-east-plus"]["price"]
    )

    # Unrelated tiers unchanged vs base ME catalog
    base_map = {r["id"]: r for r in base}
    assert morocco["regional-middle-east-premium"]["price"] == base_map["regional-middle-east-premium"]["price"]
