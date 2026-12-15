import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from server.core.buffer_facebook import BufferFacebookClient, BufferIntegrationError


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

    def test_upload_is_disabled_and_makes_no_network_request(self):
        calls = []
        def opener(request, timeout=0):
            calls.append(request)
            raise AssertionError("Buffer must not be contacted.")
        with TemporaryDirectory() as root:
            path = Path(root) / "clip.mp4"
            path.write_bytes(b"test media")
            with self.assertRaisesRegex(BufferIntegrationError, "uploads are disabled"):
                self.client(opener).upload_media(path)
        self.assertEqual(calls, [])

    def test_rejects_missing_and_unsupported_media(self):
        client = self.client()
        with self.assertRaisesRegex(BufferIntegrationError, "does not exist"):
            client.upload_media("/missing/clip.mp4")
        with TemporaryDirectory() as root:
            path = Path(root) / "clip.txt"
            path.write_text("not media")
            with self.assertRaisesRegex(BufferIntegrationError, "Unsupported"):
                client.upload_media(path)

    def test_draft_creation_is_disabled_and_makes_no_network_request(self):
        calls = []
        def opener(request, timeout=0):
            calls.append(request)
            raise AssertionError("Buffer must not be contacted.")
        with self.assertRaisesRegex(BufferIntegrationError, "draft creation is disabled"):
            self.client(opener).create_draft(
                "AI-generated visual reconstruction.", "asset-1", "video", "reel",
                "AI-generated visual reconstruction.",
            )
        self.assertEqual(calls, [])

    def test_scheduling_fails_closed_and_makes_no_network_request(self):
        calls = []
        def opener(request, timeout=0):
            calls.append(request)
            raise AssertionError("Buffer must not be contacted.")
        due = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(BufferIntegrationError, "disabled until a trusted human-approval record"):
            self.client(opener).schedule_approved_post(
                "AI-generated visual reconstruction.", "asset-1", "video", "reel",
                "AI-generated visual reconstruction.", due, "UNVERIFIED", "UNVERIFIED",
            )
        self.assertEqual(calls, [])

    def test_private_post_mutation_is_disabled(self):
        calls = []
        def opener(request, timeout=0):
            calls.append(request)
            raise AssertionError("Buffer must not be contacted.")
        with self.assertRaisesRegex(BufferIntegrationError, "post mutations are disabled"):
            self.client(opener)._create_post(
                "AI-generated visual reconstruction.", "asset-1", "video", "reel",
                "AI-generated visual reconstruction.", True, None,
            )
        self.assertEqual(calls, [])

    def test_graphql_mutations_are_rejected_before_network_access(self):
        calls = []
        def opener(request, timeout=0):
            calls.append(request)
            raise AssertionError("Buffer must not be contacted.")
        with self.assertRaisesRegex(BufferIntegrationError, "GraphQL mutations are disabled"):
            self.client(opener)._graphql(
                "mutation CreatePost { createPost { __typename } }", {}
            )
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
