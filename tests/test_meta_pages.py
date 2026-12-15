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


def test_publish_image_accepts_ai_disclosure_case_insensitively(monkeypatch, tmp_path):
    from unittest.mock import Mock

    from server.core.meta_pages import MetaPagesClient

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "test-token")
    image = tmp_path / "wildlife.jpg"
    image.write_bytes(b"image-bytes")

    response = Mock()
    response.status_code = 200
    response.json.return_value = {"id": "123_456"}
    session = Mock()
    session.post.return_value = response

    client = MetaPagesClient(session=session)
    result = client.publish_image(
        str(image),
        "AI-generated wildlife visualisation — educational illustration.",
    )

    assert result["id"] == "123_456"
    session.post.assert_called_once()
