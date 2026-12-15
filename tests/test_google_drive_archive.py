import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from server.core.google_drive_archive import (
    GoogleDriveArchiveClient,
    GoogleDriveArchiveError,
)


class GoogleDriveArchiveClientTests(unittest.TestCase):
    def test_rejects_non_https_or_unapproved_bridge(self):
        with self.assertRaises(GoogleDriveArchiveError):
            GoogleDriveArchiveClient("http://script.google.com/macros/s/x/exec", "x" * 32)
        with self.assertRaises(GoogleDriveArchiveError):
            GoogleDriveArchiveClient("https://example.com/macros/s/x/exec", "x" * 32)

    def test_rejects_unexpected_upload_session_host(self):
        with self.assertRaises(GoogleDriveArchiveError):
            GoogleDriveArchiveClient._validate_upload_url(
                "https://evil.example/upload/drive/v3/files?uploadType=resumable"
            )

    def test_requires_long_bridge_secret(self):
        with self.assertRaises(GoogleDriveArchiveError):
            GoogleDriveArchiveClient("https://script.google.com/macros/s/x/exec", "short")

    def test_archive_upload_and_verified_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wildlife.mp4"
            path.write_bytes(b"test video bytes")
            session = Mock()

            init = Mock(status_code=200)
            init.json.return_value = {
                "ok": True,
                "uploadUrl": "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&upload_id=opaque"
            }
            upload = Mock(status_code=200)
            upload.json.return_value = {"id": "drive-file-123"}
            verify = Mock(status_code=200)
            verify.json.return_value = {
                "ok": True, "verified": True, "fileId": "drive-file-123",
                "size": len(b"test video bytes"),
                "sha256": "b0c0f9d8c5c3d6f3bdb3d8f3f5a6c8e1a3f3c9a4d2c9f7e6d5b4a392817161514"
            }
            # Use a real expected checksum so the receipt comparison is meaningful.
            import hashlib
            verify.json.return_value["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            session.post.side_effect = [init, verify]
            session.put.return_value = upload

            client = GoogleDriveArchiveClient(
                "https://script.google.com/macros/s/deployment/exec",
                "s" * 40,
                session=session,
            )
            receipt = client.archive_file(path)
            self.assertTrue(receipt["verified"])
            self.assertEqual(receipt["fileId"], "drive-file-123")
            self.assertEqual(session.put.call_count, 1)
            self.assertEqual(session.post.call_count, 2)


if __name__ == "__main__":
    unittest.main()
