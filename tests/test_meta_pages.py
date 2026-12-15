import pytest

from server.core.meta_pages import build_affiliate_comment


def test_affiliate_comment_contains_one_link_and_disclosure():
    comment = build_affiliate_comment("wild-animals-book", "Explore African wildlife.")
    assert comment.count("https://") == 1
    assert "Affiliate link:" in comment
    assert "may earn a commission" in comment
    assert "no additional cost" in comment


def test_affiliate_comment_rejects_unknown_link():
    with pytest.raises(ValueError):
        build_affiliate_comment("unapproved-url", "Explore wildlife.")


def test_affiliate_comment_rejects_empty_recommendation():
    with pytest.raises(ValueError):
        build_affiliate_comment("kruger", " ")
