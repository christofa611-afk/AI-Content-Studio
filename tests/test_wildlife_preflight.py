import unittest

from server.core.wildlife_preflight import (
    validate_claim_records,
    validate_footage_records,
    validate_script_structure,
    validate_script_text,
)


class WildlifePreflightTests(unittest.TestCase):
    def test_rejects_empty_footage(self):
        self.assertTrue(validate_footage_records([]))

    def test_rejects_missing_species_and_rights(self):
        record = {
            "asset_id": "clip-1", "provider": "Pexels", "source_id": "123",
            "source_url": "https://example.org/clip", "habitat": "savanna",
            "observed_behavior": "stalking", "duration_seconds": 12,
            "width": 1920, "height": 1080,
        }
        errors = validate_footage_records([record])
        self.assertTrue(any("species_scientific_name" in item for item in errors))
        self.assertTrue(any("rights_license" in item for item in errors))
        self.assertTrue(any("rights_holder" in item for item in errors))

    def test_rejects_duplicate_source(self):
        base = {
            "provider": "Pexels", "source_url": "https://example.org/clip",
            "species_scientific_name": "Panthera leo", "habitat": "savanna",
            "observed_behavior": "walking", "rights_license": "Example license",
            "rights_holder": "Creator", "attribution": "Creator / provider",
            "duration_seconds": 12, "width": 1920, "height": 1080,
        }
        records = [
            dict(base, asset_id="a", source_id="same"),
            dict(base, asset_id="b", source_id="same"),
        ]
        errors = validate_footage_records(records)
        self.assertTrue(any("duplicate source_id" in item for item in errors))
        self.assertTrue(any("duplicate source_url" in item for item in errors))

    def test_rejects_workspace_path_traversal(self):
        record = {
            "asset_id": "clip-1", "provider": "Pexels", "source_id": "123",
            "source_url": "https://example.org/clip",
            "species_scientific_name": "Panthera leo", "habitat": "savanna",
            "observed_behavior": "walking", "rights_license": "Example licence",
            "rights_holder": "Creator", "attribution": "Creator / provider",
            "duration_seconds": 12, "width": 1920, "height": 1080,
            "local_path": "../outside/clip.mp4",
        }
        errors = validate_footage_records([record])
        self.assertTrue(any("must be relative" in item for item in errors))

    def test_rejects_non_http_source_url(self):
        record = {
            "asset_id": "clip-1", "provider": "Pexels", "source_id": "123",
            "source_url": "javascript:alert(1)",
            "species_scientific_name": "Panthera leo", "habitat": "savanna",
            "observed_behavior": "walking", "rights_license": "Example licence",
            "rights_holder": "Creator", "attribution": "Creator / provider",
            "duration_seconds": 12, "width": 1920, "height": 1080,
            "local_path": "approved_media/clip.mp4",
        }
        errors = validate_footage_records([record])
        self.assertTrue(any("http(s) URL" in item for item in errors))

    def test_claim_requires_confirmed_source_support(self):
        claim = {
            "claim_id": "claim-1", "claim_text": "A biological claim",
            "source_title": "Field study", "evidence_url": "https://example.org/study",
            "supports_claim": False,
        }
        self.assertTrue(any("not been explicitly confirmed" in item
                            for item in validate_claim_records([claim])))

    def test_rejects_script_missing_five_beat_labels(self):
        errors = validate_script_text("A generic wildlife narration.")
        self.assertTrue(any("BEAT 1" in item or "BEAT 2" in item for item in errors))
        self.assertTrue(any("Timestamp table" in item for item in errors))
        self.assertTrue(any("Unsaturated Angle" in item for item in errors))

    def test_accepts_five_beat_script_with_three_hooks(self):
        script = """
Unsaturated Angle: A
| Timestamp | Visual Cue & [On-Screen Text] | Spoken Narration |
| 0:00–0:04 | [VISUAL CUE] [ON-SCREEN TEXT] [SOURCED BIOLOGY] | Narration line one. |
| 0:04–0:08 | [VISUAL CUE] [ON-SCREEN TEXT] [TACTICAL ADVANTAGE] | Narration line two. |
**BEAT 1: The Cold-Open Clash & Biological Paradox**
[VISUAL CUE] [ON-SCREEN TEXT] 0:00
**BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive**
[VISUAL CUE] [ON-SCREEN TEXT] 0:15
**BEAT 3: The Escalation / Predator Counter-Move**
[VISUAL CUE] [ON-SCREEN TEXT] 1:30
**BEAT 4: The Verifiable Climax & Resolution**
[VISUAL CUE] [ON-SCREEN TEXT] 2:30
**BEAT 5: The Ecosystem Loop & Follow Hook**
[VISUAL CUE] [ON-SCREEN TEXT] 3:15
Facebook Title/Hook Options
- Hook one
- Hook two
- Hook three
"""
        self.assertEqual(validate_script_text(script), [])

    def test_script_requires_exact_five_beat_structure(self):
        self.assertTrue(validate_script_structure({"beats": []}))


if __name__ == "__main__":
    unittest.main()
