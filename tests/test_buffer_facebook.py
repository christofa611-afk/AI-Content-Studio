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

    def test_scheduling_fails_closed_until_real_verifiers_exist(self):
        client = self.client()
        due = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        # These strings are deliberately insufficient proof of a human approval
        # or a real Google Drive archive. The method must never call Buffer.
        with self.assertRaisesRegex(BufferIntegrationError, "disabled until a trusted human-approval record"):
            client.schedule_approved_post(
                "AI-generated visual reconstruction. Verified animal biology.",
                "asset-1", "video", "reel",
                "AI-generated visual reconstruction.", due,
                "APPROVED-BUT-UNVERIFIED", "FAKE-DRIVE-ID",
            )

    def test_rejects_non_disclosed_ai_and_reel_image(self):
        client = self.client()
        with self.assertRaisesRegex(BufferIntegrationError, "AI disclosure"):
            client.create_draft("Wildlife story.", "asset-1", "video", "reel", "AI-generated")
        with self.assertRaisesRegex(BufferIntegrationError, "must use a video"):
            client.create_draft(
                "AI-generated visual reconstruction.", "asset-1", "image", "reel",
                "AI-generated visual reconstruction.",
            )

    def test_schedule_never_calls_buffer_even_with_nonempty_placeholders(self):
        def forbidden_opener(request, timeout=0):
            raise AssertionError("A scheduled Buffer request must not be sent.")

        client = self.client(forbidden_opener)
        due = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(BufferIntegrationError, "independently verified Google Drive archive receipt"):
            client.schedule_approved_post(
                "AI-generated visual reconstruction. Verified animal biology.",
                "asset-2", "image", "post",
                "AI-generated visual reconstruction.", due,
                "APPROVED-42", "drive-file-42",
            )


if __name__ == "__main__":
    unittest.main()
