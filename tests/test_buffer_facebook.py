import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from server.core.buffer_facebook import BufferFacebookClient, BufferIntegrationError


class FakeResponse:
    def __init__(self, body=b"{}", status=200, headers=None):
        self._body = body
        self.status = status
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self._body


class BufferFacebookTests(unittest.TestCase):
    def client(self, opener=None):
        return BufferFacebookClient(
            api_key="test-token",
            organization_id="org-test",
            channel_id="facebook-page-test",
            opener=opener,
            sleep=lambda _: None,
        )

    def test_requires_all_credentials(self):
        with self.assertRaisesRegex(BufferIntegrationError, "BUFFER_API_KEY"):
            BufferFacebookClient(api_key="", organization_id="org", channel_id="page")
        with self.assertRaisesRegex(BufferIntegrationError, "BUFFER_ORGANIZATION_ID"):
            BufferFacebookClient(api_key="secret", organization_id="", channel_id="page")
        with self.assertRaisesRegex(BufferIntegrationError, "BUFFER_FACEBOOK_CHANNEL_ID"):
            BufferFacebookClient(api_key="secret", organization_id="org", channel_id="")

    def test_uploads_small_asset_and_waits_until_ready(self):
        responses = [
            FakeResponse(json.dumps({"id": "asset-1", "status": "processing"}).encode(), 201),
            FakeResponse(
                json.dumps({
                    "data": {
                        "assets": {
                            "edges": [{
                                "node": {
                                    "id": "asset-1",
                                    "status": "ready",
                                    "type": "video",
                                    "mimeType": "video/mp4",
                                    "size": 3,
                                }
                            }]
                        }
                    }
                }).encode()
            ),
        ]
        requests = []
        def opener(request, timeout=0):
            requests.append(request)
            return responses.pop(0)

        with TemporaryDirectory() as root:
            path = Path(root) / "clip.mp4"
            path.write_bytes(b"mp4")
            asset = self.client(opener).upload_media(path)
        self.assertEqual(asset["id"], "asset-1")
        self.assertEqual(requests[0].full_url, "https://uploads.buffer.com/uploads")
        self.assertEqual(requests[0].get_method(), "POST")
        self.assertEqual(requests[0].headers["Authorization"], "Bearer test-token")
        self.assertEqual(requests[1].get_method(), "POST")

    def test_rejects_missing_and_unsupported_media(self):
        client = self.client()
        with self.assertRaisesRegex(BufferIntegrationError, "does not exist"):
            client.upload_media("/missing/clip.mp4")
        with TemporaryDirectory() as root:
            path = Path(root) / "clip.txt"
            path.write_text("not media")
            with self.assertRaisesRegex(BufferIntegrationError, "Unsupported"):
                client.upload_media(path)

    def test_create_draft_never_schedules_or_publishes(self):
        captured = {}
        def opener(request, timeout=0):
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            response = {"data": {"createPost": {"post": {
                "id": "draft-1", "status": "draft", "dueAt": None, "channelId": "facebook-page-test"
            }}}}
            return FakeResponse(json.dumps(response).encode())

        disclosure = "AI-generated visual reconstruction."
        post = self.client(opener).create_draft(
            f"{disclosure} A verified animal biology explainer.",
            "asset-1", "video", "reel", disclosure,
        )
        input_data = captured["payload"]["variables"]["input"]
        self.assertEqual(post["status"], "draft")
        self.assertTrue(input_data["saveToDraft"])
        self.assertEqual(input_data["metadata"]["facebook"]["type"], "reel")
        self.assertEqual(input_data["assets"][0]["video"]["id"], "asset-1")
        self.assertTrue(input_data["aiAssisted"])
        self.assertFalse(input_data["needsApproval"])

    def test_scheduling_requires_human_approval_and_drive_archive(self):
        client = self.client()
        due = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        args = {
            "text": "AI-generated visual reconstruction. Verified wildlife facts.",
            "asset_id": "asset-1", "media_type": "video", "post_type": "reel",
            "ai_disclosure": "AI-generated visual reconstruction.", "due_at": due,
        }
        with self.assertRaisesRegex(BufferIntegrationError, "approval reference"):
            client.schedule_approved_post(**args, approval_reference="", drive_file_id="drive-1")
        with self.assertRaisesRegex(BufferIntegrationError, "Google Drive file ID"):
            client.schedule_approved_post(**args, approval_reference="APPROVED-1", drive_file_id="")

    def test_scheduling_requires_timezone_and_future_time(self):
        client = self.client()
        args = {
            "text": "AI-generated visual reconstruction. Verified wildlife facts.",
            "asset_id": "asset-1", "media_type": "video", "post_type": "reel",
            "ai_disclosure": "AI-generated visual reconstruction.",
            "approval_reference": "APPROVED-1", "drive_file_id": "drive-1",
        }
        with self.assertRaisesRegex(BufferIntegrationError, "timezone"):
            client.schedule_approved_post(**args, due_at="2026-12-15T09:00:00")
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(BufferIntegrationError, "future"):
            client.schedule_approved_post(**args, due_at=past)

    def test_rejects_non_disclosed_ai_and_reel_image(self):
        client = self.client()
        with self.assertRaisesRegex(BufferIntegrationError, "AI disclosure"):
            client.create_draft("Wildlife story.", "asset-1", "video", "reel", "AI-generated")
        with self.assertRaisesRegex(BufferIntegrationError, "must use a video"):
            client.create_draft(
                "AI-generated visual reconstruction.", "asset-1", "image", "reel",
                "AI-generated visual reconstruction.",
            )

    def test_approved_post_uses_custom_schedule_and_archive_gate(self):
        captured = {}
        def opener(request, timeout=0):
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            response = {"data": {"createPost": {"post": {
                "id": "scheduled-1", "status": "buffer", "dueAt": "2026-12-15T09:00:00+00:00",
                "channelId": "facebook-page-test"
            }}}}
            return FakeResponse(json.dumps(response).encode())

        disclosure = "AI-generated visual reconstruction."
        due = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        post = self.client(opener).schedule_approved_post(
            f"{disclosure} Verified animal biology.",
            "asset-2", "image", "post", disclosure, due, "APPROVED-42", "drive-file-42",
        )
        input_data = captured["payload"]["variables"]["input"]
        self.assertEqual(post["id"], "scheduled-1")
        self.assertFalse(input_data["saveToDraft"])
        self.assertEqual(input_data["mode"], "customScheduled")
        self.assertEqual(input_data["metadata"]["facebook"]["type"], "post")
        self.assertIn("dueAt", input_data)


if __name__ == "__main__":
    unittest.main()
