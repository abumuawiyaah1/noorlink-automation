from app.services.ads_qa_cleanup import _is_ads_qa_email


def test_ads_qa_email_detection():
    assert _is_ads_qa_email("ads-qa-retest@noorlink.co")
    assert _is_ads_qa_email("ads-qa+100@noorlink.co")
    assert not _is_ads_qa_email("customer@example.com")
    assert not _is_ads_qa_email("support@noorlink.co")
