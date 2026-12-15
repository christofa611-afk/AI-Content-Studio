import unittest
from datetime import datetime, timezone

from server.core.media_retention import evaluate_temporary_render_retention


class TemporaryRenderRetentionTests(unittest.TestCase):
    def setUp(self):
        self.record = {
            "human_approved": True,
            "facebook_published": True,
            "facebook_post_id": "fb-post-123",
            "facebook_published_at": "2026-01-01T12:00:00Z",
            "drive_archive_verified": True,
            "drive_file_id": "drive-master-123",
            "target": "temporary_editor_render",
            "permanent_master": False,
            "temporary_asset_id": "editor-render-123",
        }

    def test_not_eligible_before_30_days(self):
        result = evaluate_temporary_render_retention(
            self.record, now=datetime(2026,1,31,11,59,tzinfo=timezone.utc)
        )
        self.assertFalse(result.eligible)
        self.assertIn("not elapsed", result.reason)

    def test_eligible_exactly_30_days_after_verified_publication_and_archive(self):
        result = evaluate_temporary_render_retention(
            self.record, now=datetime(2026,1,31,12,0,tzinfo=timezone.utc)
        )
        self.assertTrue(result.eligible)
        self.assertEqual(result.due_at, datetime(2026,1,31,12,0,tzinfo=timezone.utc))
        self.assertIn("no deletion has been performed", result.reason)

    def test_requires_human_approval(self):
        self.record["human_approved"] = False
        self.assertFalse(evaluate_temporary_render_retention(
            self.record, now=datetime(2026,2,1,tzinfo=timezone.utc)
        ).eligible)

    def test_requires_facebook_publication(self):
        self.record["facebook_published"] = False
        self.assertFalse(evaluate_temporary_render_retention(
            self.record, now=datetime(2026,2,1,tzinfo=timezone.utc)
        ).eligible)

    def test_requires_drive_archive(self):
        self.record["drive_archive_verified"] = False
        self.assertFalse(evaluate_temporary_render_retention(
            self.record, now=datetime(2026,2,1,tzinfo=timezone.utc)
        ).eligible)

    def test_never_eligible_for_permanent_master(self):
        self.record["target"] = "permanent_master"
        self.record["permanent_master"] = True
        self.assertFalse(evaluate_temporary_render_retention(
            self.record, now=datetime(2026,2,1,tzinfo=timezone.utc)
        ).eligible)

    def test_rejects_naive_publication_timestamp(self):
        self.record["facebook_published_at"] = "2026-01-01T12:00:00"
        self.assertFalse(evaluate_temporary_render_retention(
            self.record, now=datetime(2026,2,1,tzinfo=timezone.utc)
        ).eligible)

    def test_rejects_naive_evaluation_time(self):
        self.assertFalse(evaluate_temporary_render_retention(
            self.record, now=datetime(2026,2,1)
        ).eligible)


if __name__ == "__main__":
    unittest.main()
