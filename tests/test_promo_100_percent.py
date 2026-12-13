"""100% promo discount math and complimentary final totals."""

from app.services.promo_codes import compute_discount_cents, validate_promo_row


def test_compute_discount_allows_full_wipe_at_100_percent():
    discount = compute_discount_cents(
        {"percent_off": 100, "min_order_cents": 0},
        subtotal_cents=1999,
    )
    assert discount == 1999


def test_validate_promo_row_100_percent_final_zero():
    row = {
        "code": "TEST-ADS-100",
        "percent_off": 100,
        "is_active": True,
        "admin_approved": True,
        "starts_at": "2020-01-01T00:00:00+00:00",
        "ends_at": "2099-12-31T23:59:59+00:00",
        "min_order_cents": 0,
        "redemption_count": 0,
        "max_redemptions": 50,
        "label": "Ads QA",
    }
    result = validate_promo_row(row, subtotal_cents=2500)
    assert result.discount_cents == 2500
    assert result.final_cents == 0
