import unittest

from server.core.wildlife_evidence import create_review_signature, validate_signed_claim_review


KEY = "test-only-wildlife-hmac-key-32-bytes-min"


def reviewed_claim():
    claim = {
        "claim_id": "claim-1",
        "claim_text": "Lions use cooperative hunting strategies in some contexts.",
        "source_class": "peer_reviewed",
        "source_title": "Example field study",
        "evidence_url": "https://example.org/study",
        "source_excerpt": "The study describes cooperative hunting observations.",
        "accessed_date": "2026-12-15",
        "supports_claim": True,
    }
    reviewer_id = "reviewer-test"
    reviewed_at = "2026-12-15T10:00:00+00:00"
    claim["review_record"] = {
        "reviewer_id": reviewer_id,
        "reviewed_at": reviewed_at,
        "signature": create_review_signature(claim, reviewer_id, reviewed_at, KEY),
    }
    return claim


class WildlifeEvidenceTests(unittest.TestCase):
    def test_accepts_valid_signed_evidence(self):
        self.assertEqual(validate_signed_claim_review(reviewed_claim(), KEY), [])

    def test_rejects_tampered_claim_text(self):
        claim = reviewed_claim()
        claim["claim_text"] = "A different biological claim."
        self.assertTrue(any("signature is invalid" in e for e in validate_signed_claim_review(claim, KEY)))

    def test_rejects_tampered_source_excerpt(self):
        claim = reviewed_claim()
        claim["source_excerpt"] = "An unrelated excerpt."
        self.assertTrue(any("signature is invalid" in e for e in validate_signed_claim_review(claim, KEY)))

    def test_rejects_unsupported_source_class(self):
        claim = reviewed_claim()
        claim["source_class"] = "social_media"
        self.assertTrue(any("approved evidence class" in e for e in validate_signed_claim_review(claim, KEY)))

    def test_rejects_missing_signature(self):
        claim = reviewed_claim()
        claim["review_record"]["signature"] = ""
        self.assertTrue(any("SHA-256 HMAC" in e for e in validate_signed_claim_review(claim, KEY)))

    def test_fails_closed_without_configured_key(self):
        errors = validate_signed_claim_review(reviewed_claim(), "")
        self.assertTrue(any("WILDLIFE_EVIDENCE_HMAC_KEY is not configured" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
