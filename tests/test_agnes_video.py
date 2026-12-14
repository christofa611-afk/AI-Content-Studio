import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from server.core.agnes_video import AgnesVideoClient, AgnesVideoError, API_BASE, VIDEO_MODEL


class FakeResponse:
    def __init__(self, body=b"{}", status=200):
        self.body = body
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        if size is None or size < 0:
            body, self.body = self.body, b""
            return body
        body, self.body = self.body[:size], self.body[size:]
        return body


class AgnesVideoTests(unittest.TestCase):
    def test_requires_api_key(self):
        with self.assertRaisesRegex(AgnesVideoError, "AGNES_API_KEY"):
            AgnesVideoClient(api_key="")

    def test_submit_uses_documented_hosted_video_endpoint_and_safe_profile(self):
        captured = {}
        def opener(request, timeout=0):
            captured["url"] = request.full_url
            captured["method"] = request.get_method()
            captured["headers"] = request.headers
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            return FakeResponse(b'{"video_id":"vid-123"}')

        client = AgnesVideoClient(api_key="secret-test", opener=opener)
        video_id = client.submit_video(
            "A scientifically accurate African elephant herd at a natural waterhole.",
            width=1280, height=720,
        )
        self.assertEqual(video_id, "vid-123")
        self.assertEqual(captured["url"], f"{API_BASE}/v1/videos")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["headers"]["Authorization"], "Bearer secret-test")
        self.assertEqual(captured["payload"]["model"], VIDEO_MODEL)
        self.assertEqual(captured["payload"]["num_frames"], 121)

    def test_rejects_bad_prompt_dimensions_and_frame_profile(self):
        client = AgnesVideoClient(api_key="secret-test")
        with self.assertRaisesRegex(AgnesVideoError, "prompt"):
            client.submit_video("", 1280, 720)
        with self.assertRaisesRegex(AgnesVideoError, "divisible by 8"):
            client.submit_video("scene", 1279, 720)
        with self.assertRaisesRegex(AgnesVideoError, "num_frames"):
            client.submit_video("scene", 1280, 720, num_frames=122)

    def test_poll_uses_video_id_and_returns_completed_result(self):
        seen = {}
        def opener(request, timeout=0):
            seen["url"] = request.full_url
            return FakeResponse(b'{"status":"completed","url":"https://media.example/clip.mp4"}')

        result = AgnesVideoClient(api_key="secret-test", opener=opener).poll_video("vid-123")
        self.assertIn("video_id=vid-123", seen["url"])
        self.assertEqual(result["status"], "completed")

    def test_poll_rejects_failed_tasks(self):
        def opener(request, timeout=0):
            return FakeResponse(b'{"status":"failed","error":"model rejected prompt"}')
        client = AgnesVideoClient(api_key="secret-test", opener=opener)
        with self.assertRaisesRegex(AgnesVideoError, "generation failed"):
            client.poll_video("vid-failed")

    def test_download_requires_https_and_nonempty_mp4(self):
        client = AgnesVideoClient(api_key="secret-test")
        with TemporaryDirectory() as root:
            with self.assertRaisesRegex(AgnesVideoError, "HTTPS"):
                client.download_video("http://media.example/clip.mp4", Path(root) / "clip.mp4")

            def opener(request, timeout=0):
                return FakeResponse(b"fake-mp4-content")
            client = AgnesVideoClient(api_key="secret-test", opener=opener)
            result = client.download_video("https://media.example/clip.mp4", Path(root) / "clip.mp4")
            self.assertTrue(result.is_file())
            self.assertGreater(result.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
