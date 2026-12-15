import pytest

from server.core.meta_pages import build_affiliate_comment, _media_file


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
    monkeypatch.chdir(tmp_path)
    media_dir = tmp_path / "outputs"
    media_dir.mkdir()
    image = media_dir / "wildlife.jpg"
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



def test_media_file_rejects_paths_outside_application_media_dirs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "outputs").mkdir()
    secret = tmp_path / "private.txt"
    secret.write_text("not media", encoding="utf-8")

    with pytest.raises(ValueError, match="approved application media directory"):
        _media_file(str(secret))


def test_media_file_accepts_files_inside_application_media_dirs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    media_dir = tmp_path / "outputs"
    media_dir.mkdir()
    media = media_dir / "wildlife.mp4"
    media.write_bytes(b"video")

    assert _media_file(str(media)) == media.resolve()


def test_media_file_rejects_missing_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "outputs").mkdir()

    with pytest.raises(ValueError, match="does not exist"):
        _media_file(str(tmp_path / "outputs" / "missing.mp4"))


def test_invalid_affiliate_key_is_rejected_before_publish(monkeypatch):
    from server.routers import facebook

    class NeverPublishClient:
        def publish_reel(self, *args, **kwargs):
            raise AssertionError("Publishing must not run for invalid affiliate keys.")

    monkeypatch.setattr(facebook, "_client", lambda: NeverPublishClient())
    request = facebook.ReelRequest(
        video_path="outputs/video.mp4",
        caption="AI-generated educational wildlife footage.",
        affiliate_key="not-allowlisted",
        recommendation="Explore wildlife.",
    )

    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc:
        facebook.publish_reel(request)
    assert exc.value.status_code == 400


def test_comment_failure_reports_partial_success_without_retry_signal(monkeypatch):
    from server.routers import facebook
    from server.core.meta_pages import MetaAPIError

    class PartiallyFailingClient:
        def publish_image(self, *args, **kwargs):
            return {"id": "123_456"}

        def create_affiliate_comment(self, *args, **kwargs):
            raise MetaAPIError("temporary failure")

    monkeypatch.setattr(facebook, "_client", lambda: PartiallyFailingClient())
    request = facebook.ImageRequest(
        image_path="outputs/wildlife.jpg",
        caption="AI-generated wildlife illustration.",
        affiliate_key="kruger",
        recommendation="Explore the park.",
    )

    result = facebook.publish_image(request)
    assert result["success"] is True
    assert result["post_id"] == "123_456"
    assert result["affiliate_comment_created"] is False
    assert result["comment_pinned"] is False



def test_meta_network_error_does_not_leak_request_details(monkeypatch):
    from unittest.mock import Mock
    import requests

    from server.core.meta_pages import MetaPagesClient, MetaAPIError

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "secret-token")
    session = Mock()
    session.post.side_effect = requests.ConnectionError(
        "https://graph.facebook.com/?access_token=secret-token"
    )
    client = MetaPagesClient(session=session)

    with pytest.raises(MetaAPIError) as exc:
        client._post("https://graph.facebook.com/test")

    assert "secret-token" not in str(exc.value)
    assert "graph.facebook.com" not in str(exc.value)


def test_meta_error_response_redacts_access_token(monkeypatch):
    from unittest.mock import Mock

    from server.core.meta_pages import MetaPagesClient, MetaAPIError

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "secret-token")
    client = MetaPagesClient(session=Mock())
    response = Mock()
    response.status_code = 400
    response.json.return_value = {"error": {"message": "invalid secret-token"}}

    with pytest.raises(MetaAPIError) as exc:
        client._check(response)

    assert "secret-token" not in str(exc.value)
    assert "[redacted]" in str(exc.value)



def test_affiliate_comment_accepts_composite_page_post_id(monkeypatch):
    from unittest.mock import Mock

    from server.core.meta_pages import MetaPagesClient

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "test-token")
    response = Mock()
    response.status_code = 200
    response.json.return_value = {"id": "987654"}
    session = Mock()
    session.post.return_value = response

    client = MetaPagesClient(session=session)
    comment_id = client.create_affiliate_comment("123_456", "Affiliate disclosure.")

    assert comment_id == "987654"
    session.post.assert_called_once()
    assert session.post.call_args.kwargs["allow_redirects"] is False


def test_affiliate_comment_rejects_malformed_post_id(monkeypatch):
    from unittest.mock import Mock

    from server.core.meta_pages import MetaPagesClient

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "test-token")
    session = Mock()
    client = MetaPagesClient(session=session)

    with pytest.raises(ValueError, match="Facebook post ID"):
        client.create_affiliate_comment("123/../../private", "Affiliate disclosure.")
    session.post.assert_not_called()



def test_meta_client_rejects_non_numeric_page_id(monkeypatch):
    from unittest.mock import Mock

    from server.core.meta_pages import MetaPagesClient, MetaConfigurationError

    monkeypatch.setenv("META_PAGE_ID", "123/other")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "test-token")

    with pytest.raises(MetaConfigurationError, match="META_PAGE_ID must be numeric"):
        MetaPagesClient(session=Mock())



def test_publish_image_rejects_unsupported_format_before_network_call(monkeypatch, tmp_path):
    from unittest.mock import Mock

    from server.core.meta_pages import MetaPagesClient

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "test-token")
    monkeypatch.chdir(tmp_path)
    media_dir = tmp_path / "outputs"
    media_dir.mkdir()
    image = media_dir / "wildlife.webp"
    image.write_bytes(b"image-bytes")
    session = Mock()
    client = MetaPagesClient(session=session)

    with pytest.raises(ValueError, match="Image must be"):
        client.publish_image(str(image), "AI-generated wildlife illustration.")

    session.post.assert_not_called()


def test_publish_image_rejects_files_over_meta_size_limit(monkeypatch, tmp_path):
    from unittest.mock import Mock

    from server.core.meta_pages import MetaPagesClient

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "test-token")
    monkeypatch.chdir(tmp_path)
    media_dir = tmp_path / "outputs"
    media_dir.mkdir()
    image = media_dir / "large.jpg"
    image.write_bytes(b"x" * (10 * 1024 * 1024 + 1))
    session = Mock()
    client = MetaPagesClient(session=session)

    with pytest.raises(ValueError, match="10 MB"):
        client.publish_image(str(image), "AI-generated wildlife illustration.")

    session.post.assert_not_called()



def test_publish_reel_uses_documented_phases_and_ai_flag(monkeypatch, tmp_path):
    from unittest.mock import Mock, call

    from server.core.meta_pages import MetaPagesClient

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "test-token")
    monkeypatch.chdir(tmp_path)
    media_dir = tmp_path / "outputs"
    media_dir.mkdir()
    video = media_dir / "wildlife.mp4"
    video.write_bytes(b"video-bytes")

    started = Mock()
    started.status_code = 200
    started.json.return_value = {
        "video_id": "321",
        "upload_url": "https://rupload.facebook.com/video-upload/321",
    }
    uploaded = Mock()
    uploaded.status_code = 200
    uploaded.json.return_value = {"success": True}
    finished = Mock()
    finished.status_code = 200
    finished.json.return_value = {"success": True, "post_id": "123_456"}

    session = Mock()
    session.post.side_effect = [started, uploaded, finished]
    client = MetaPagesClient(session=session)

    result = client.publish_reel(
        str(video),
        "AI-generated wildlife documentary footage.",
        ai_generated=True,
    )

    assert result == {"video_id": "321", "post_id": "123_456", "success": True}
    calls = session.post.call_args_list
    assert calls[0].kwargs["data"]["upload_phase"] == "START"
    assert calls[2].kwargs["data"]["upload_phase"] == "FINISH"
    assert calls[2].kwargs["data"]["is_ai_generated"] == "true"
    assert calls[1].kwargs["headers"]["Authorization"] == "OAuth test-token"
    assert all(item.kwargs["allow_redirects"] is False for item in calls)


def test_publish_reel_rejects_untrusted_upload_url(monkeypatch, tmp_path):
    from unittest.mock import Mock

    from server.core.meta_pages import MetaPagesClient, MetaAPIError

    monkeypatch.setenv("META_PAGE_ID", "123")
    monkeypatch.setenv("META_PAGE_ACCESS_TOKEN", "test-token")
    monkeypatch.chdir(tmp_path)
    media_dir = tmp_path / "outputs"
    media_dir.mkdir()
    video = media_dir / "wildlife.mp4"
    video.write_bytes(b"video-bytes")

    started = Mock()
    started.status_code = 200
    started.json.return_value = {
        "video_id": "321",
        "upload_url": "https://evil.example/upload/321",
    }
    session = Mock()
    session.post.return_value = started
    client = MetaPagesClient(session=session)

    with pytest.raises(MetaAPIError, match="unexpected upload URL"):
        client.publish_reel(str(video), "AI-generated wildlife documentary.")

    session.post.assert_called_once()
