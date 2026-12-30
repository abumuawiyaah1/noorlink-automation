from app.services.creator_outreach_vetting import (
    assert_gifted_outreach_allowed,
    can_offer_gifted_esim_for_contact,
    default_policy_dict,
    scan_text_for_competitor_brands,
)


def test_default_policy_has_all_major_brands():
    policy = default_policy_dict()
    brands = " ".join(policy["brands"])
    for token in ("holafly", "airalo", "nomad", "saily", "ubigi", "yesim"):
        assert token in brands


def test_scan_notes_finds_holafly():
    assert "holafly" in scan_text_for_competitor_brands("She uses Holafly on Umrah")


def test_blocked_contact_rejects_gifted_send():
    contact = {
        "handle": "@muslimtravelgirl",
        "competitor_vet": "blocked",
        "competitor_vet_evidence": "Holafly affiliate",
        "competitor_brands_found": ["holafly"],
    }
    check = can_offer_gifted_esim_for_contact(contact, default_policy_dict())
    assert check["ok"] is False
    try:
        assert_gifted_outreach_allowed(contact, "gifted_collab", default_policy_dict())
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_clear_contact_allows_gifted_send():
    contact = {
        "handle": "@saffiyah.travels",
        "competitor_vet": "clear",
        "competitor_vet_evidence": "Clean IG",
        "competitor_brands_found": [],
    }
    check = can_offer_gifted_esim_for_contact(contact, default_policy_dict())
    assert check["ok"] is True
    assert_gifted_outreach_allowed(contact, "gifted_collab", default_policy_dict())