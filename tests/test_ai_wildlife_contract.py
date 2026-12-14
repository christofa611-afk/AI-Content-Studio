import os
import unittest
from unittest.mock import patch

from server.core.wildlife_evidence import create_review_signature

from server.core.ai_wildlife_contract import REQUIRED_BEATS, validate_ai_wildlife_batch


def asset(label):
    claim = {
        "claim_id": f"claim-{label}",
        "claim_text": "Example claim supported by the cited source.",
        "source_title": "Example peer-reviewed field study",
        "evidence_url": "https://example.org/study",
        "source_class": "peer_reviewed",
        "source_excerpt": "The study reports the stated biological observation.",
        "accessed_date": "2026-12-15",
        "supports_claim": True,
        "human_source_reviewed": True,
    }
    reviewer_id = "test-reviewer"
    reviewed_at = "2026-12-15T10:00:00+00:00"
    claim["review_record"] = {
        "reviewer_id": reviewer_id,
        "reviewed_at": reviewed_at,
        "signature": create_review_signature(
            claim, reviewer_id, reviewed_at, "test-only-wildlife-hmac-key-32-bytes-min"
        ),
    }
    return {
        "visual_origin": "ai_generated",

        "ai_disclosure": "AI-generated visual reconstruction; narration describes verified animal biology.",
        "caption": "AI-generated visual reconstruction. Educational content based on reviewed sources.",
        "human_reviewed": True,
        "approval_status": "APPROVAL_REQUIRED",
        "claims": [claim],
    }

def beats():
    return [{
        "label": label,
        "copy": f"Evidence-led copy for {label}.",
        "visual_direction": f"Specific AI-generated African wildlife reconstruction for {label}.",
    } for label in REQUIRED_BEATS]


def valid_batch():
    reels = []
    for index in range(1, 4):
        reels.append({
            **asset(f"reel-{index}"),
            "reel_id": f"reel-{index}",
            "target_duration_seconds": 15,
            "aspect_ratio": "9:16",
            "spoken_word_count": 35,
            "unsaturated_angle": "A",
            "facebook_hooks": ["Hook one", "Hook two", "Hook three"],
            "beats": beats(),
        })
    images = []
    for index in range(1, 3):
        images.append({
            **asset(f"image-{index}"),
            "post_id": f"image-{index}",
            "educational_text": "How the animal's senses improve survival.",
            "caption": "AI-generated visual reconstruction; the biological explanation is source-backed.",
            "unsaturated_angle": "B",
            "facebook_hooks": ["Image hook one", "Image hook two", "Image hook three"],
        })
    documentary = {
        **asset("documentary"),
        "target_duration_seconds": 480,
        "aspect_ratio": "16:9",
        "unsaturated_angle": "C",
        "facebook_hooks": ["Doc hook one", "Doc hook two", "Doc hook three"],
        "beats": beats(),
    }
    return {
        "publishing_platform": "facebook",
        "scheduler": "buffer",
        "daily_reels": reels,
        "daily_image_posts": images,
        "weekly_documentary": documentary,
        "human_approval": "REQUIRED",
        "drive_archive_policy": "KEEP_APPROVED_MASTER",
        "cleanup_policy": "AFTER_DRIVE_AND_FACEBOOK_VERIFICATION",
    }


class AIWildlifeContractTests(unittest.TestCase):
    def setUp(self):
        self._env = patch.dict(
            os.environ,
            {"WILDLIFE_EVIDENCE_HMAC_KEY": "test-only-wildlife-hmac-key-32-bytes-min"},
        )
        self._env.start()
        self.addCleanup(self._env.stop)

    def test_valid_batch_matches_exact_cadence_and_review_policy(self):
        self.assertEqual(validate_ai_wildlife_batch(valid_batch()), [])

    def test_rejects_two_or_four_reels(self):
        batch = valid_batch()
        batch["daily_reels"] = batch["daily_reels"][:2]
        self.assertTrue(any("exactly three Reels" in e for e in validate_ai_wildlife_batch(batch)))

    def test_rejects_wrong_reel_duration_ratio_and_word_count(self):
        batch = valid_batch()
        batch["daily_reels"][0]["target_duration_seconds"] = 30
        batch["daily_reels"][1]["aspect_ratio"] = "16:9"
        batch["daily_reels"][2]["spoken_word_count"] = 45
        errors = validate_ai_wildlife_batch(batch)
        self.assertTrue(any("15 seconds" in e for e in errors))
        self.assertTrue(any("9:16" in e for e in errors))
        self.assertTrue(any("between 30 and 40" in e for e in errors))

    def test_rejects_wrong_image_post_count(self):
        batch = valid_batch()
        batch["daily_image_posts"].pop()
        self.assertTrue(any("exactly two educational image posts" in e for e in validate_ai_wildlife_batch(batch)))

    def test_rejects_missing_ai_disclosure_and_unreviewed_visual(self):
        batch = valid_batch()
        batch["daily_reels"][0]["ai_disclosure"] = ""
        batch["daily_reels"][1]["human_reviewed"] = False
        errors = validate_ai_wildlife_batch(batch)
        self.assertTrue(any("AI-generated visual disclosure" in e for e in errors))
        self.assertTrue(any("human visual/species/behaviour review" in e for e in errors))

    def test_rejects_missing_or_altered_case_reconstruction_disclosure(self):
        batch = valid_batch()
        batch["daily_reels"][0]["caption"] = "ai-generated visual reconstruction"
        errors = validate_ai_wildlife_batch(batch)
        self.assertTrue(any("exact case-sensitive AI reconstruction disclosure" in e for e in errors))

    def test_rejects_unsourced_claim(self):
        batch = valid_batch()
        batch["weekly_documentary"]["claims"][0]["evidence_url"] = "not-a-url"
        errors = validate_ai_wildlife_batch(batch)
        self.assertTrue(any("evidence_url must be HTTP(S)" in e for e in errors))

    def test_rejects_unreviewed_claim(self):
        batch = valid_batch()
        batch["daily_image_posts"][0]["claims"][0]["human_source_reviewed"] = False
        self.assertTrue(any("human source review" in e for e in validate_ai_wildlife_batch(batch)))

    def test_rejects_youtube_anywhere(self):
        batch = valid_batch()
        batch["metadata"] = {"youtube": {"type": "short"}}
        self.assertTrue(any("YouTube" in e for e in validate_ai_wildlife_batch(batch)))

    def test_rejects_wrong_platform_or_scheduler(self):
        batch = valid_batch()
        batch["publishing_platform"] = "instagram"
        batch["scheduler"] = "native"
        errors = validate_ai_wildlife_batch(batch)
        self.assertTrue(any("must be facebook" in e for e in errors))
        self.assertTrue(any("must be buffer" in e for e in errors))

    def test_rejects_documentary_duration_and_nonapproval_state(self):
        batch = valid_batch()
        batch["weekly_documentary"]["target_duration_seconds"] = 300
        batch["human_approval"] = "AUTO_PUBLISH"
        errors = validate_ai_wildlife_batch(batch)
        self.assertTrue(any("480 seconds" in e for e in errors))
        self.assertTrue(any("Human approval" in e for e in errors))

    def test_rejects_missing_drive_retention_or_unsafe_cleanup(self):
        batch = valid_batch()
        batch["drive_archive_policy"] = "DELETE_AFTER_POST"
        batch["cleanup_policy"] = "IMMEDIATE"
        errors = validate_ai_wildlife_batch(batch)
        self.assertTrue(any("retained in Google Drive" in e for e in errors))
        self.assertTrue(any("verified Drive archive" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
