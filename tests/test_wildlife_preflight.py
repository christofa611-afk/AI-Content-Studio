import unittest

from server.core.wildlife_preflight import (
    validate_claim_records,
    validate_footage_records,
    validate_script_structure,
    validate_script_text,
    validate_photo_records,
    validate_educational_photo_posts,
    prepare_educational_photo_posts,
    render_educational_photo_graphics,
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




class WildlifePhotoPostTests(unittest.TestCase):
    def _photo(self, path, suffix="001", width=1200, height=900):
        return {
            "asset_id": f"still-{suffix}", "provider": "Photographer",
            "source_id": f"photo-source-{suffix}", "source_url": f"https://example.org/photo/{suffix}",
            "species_scientific_name": "Panthera leo", "habitat": "African savanna",
            "observed_behavior": "Adult lion resting in shade",
            "rights_license": "Written commercial-use licence",
            "rights_holder": "Photographer Name", "attribution": "Photo: Photographer Name",
            "width": width, "height": height, "local_path": path,
            "alt_text": "Adult lion resting beneath an acacia tree",
        }

    def _post(self, suffix="001"):
        return {
            "post_id": f"PHOTO-{suffix}", "photo_asset_id": f"still-{suffix}",
            "beats": [
                {"label": label, "copy": f"Evidence-based beat {index}.", "on_screen_text": "REAL BIOLOGY"}
                for index, label in enumerate((
                    "BEAT 1: The Cold-Open Clash & Biological Paradox",
                    "BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive",
                    "BEAT 3: The Escalation / Predator Counter-Move",
                    "BEAT 4: The Verifiable Climax & Resolution",
                    "BEAT 5: The Ecosystem Loop & Follow Hook",
                ), start=1)
            ],
            "unsaturated_angle": "A",
            "facebook_hook_options": ["Hook one", "Hook two", "Hook three"],
            "graphic_title": "Hook one",
            "graphic_fact": "A verified biological claim.",
            "claims": [{
                "claim_id": "claim-1", "claim_text": "A verified biological claim.",
                "source_title": "Field study", "evidence_url": "https://example.org/study",
                "supports_claim": True,
            }],
            "human_reviewed": True,
        }

    def test_accepts_reviewed_photo_with_matching_image_metadata(self):
        import os
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "approved_media"))
            image_path = os.path.join(root, "approved_media", "lion.jpg")
            Image.new("RGB", (1200, 900)).save(image_path, format="JPEG")
            Image.new("RGB", (1200, 900)).save(os.path.join(root, "approved_media", "lion-2.jpg"), format="JPEG")
            photo = self._photo("approved_media/lion.jpg")
            photo2 = self._photo("approved_media/lion-2.jpg", suffix="002")
            self.assertEqual(validate_photo_records([photo, photo2], root), [])
            self.assertEqual(validate_educational_photo_posts([self._post(), self._post("002")], [photo, photo2]), [])

    def test_rejects_photo_path_traversal_and_wrong_dimensions(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            photo = self._photo("../outside/lion.jpg", width=999)
            errors = validate_photo_records([photo], root)
            self.assertTrue(any("relative path" in error for error in errors))

    def test_rejects_photo_post_without_five_beats_or_human_review(self):
        photo = self._photo("approved_media/lion.jpg")
        post = self._post()
        post["beats"] = post["beats"][:4]
        post["human_reviewed"] = False
        errors = validate_educational_photo_posts([post], [photo])
        self.assertTrue(any("exactly two posts" in error for error in errors))
        self.assertTrue(any("exactly five" in error for error in errors))
        self.assertTrue(any("human editorial/photo review" in error for error in errors))


    def test_renders_two_approved_real_photo_graphics_and_five_beat_captions(self):
        import json
        import os
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "approved_media"))
            for name in ("lion.jpg", "lion-2.jpg"):
                Image.new("RGB", (1200, 900), (30, 90, 40)).save(
                    os.path.join(root, "approved_media", name), format="JPEG"
                )
            photo1 = self._photo("approved_media/lion.jpg")
            photo2 = self._photo("approved_media/lion-2.jpg", suffix="002")
            manifest = {
                "photos": [photo1, photo2],
                "posts": [self._post(), self._post("002")],
            }
            manifest_path = os.path.join(root, "wildlife_photo_manifest.json")
            with open(manifest_path, "w", encoding="utf-8") as handle:
                json.dump(manifest, handle)
            package_path = prepare_educational_photo_posts(manifest_path, root)
            receipt_path = render_educational_photo_graphics(package_path, root)
            with open(receipt_path, "r", encoding="utf-8") as handle:
                receipt = json.load(handle)
            self.assertEqual(len(receipt["graphics"]), 2)
            for item in receipt["graphics"]:
                self.assertTrue(item["caption"].startswith("Hook one"))
                self.assertIn("BEAT 1:", item["caption"])
                self.assertEqual(item["fact_source_title"], "Field study")
                self.assertEqual(item["fact_evidence_url"], "https://example.org/study")
                self.assertIn("Biology evidence:", item["caption"])
                self.assertIn("https://example.org/study", item["caption"])
                self.assertEqual((item["width"], item["height"]), (1080, 1350))
                self.assertEqual(item["publishing_status"], "APPROVAL_REQUIRED")
                self.assertIn("BEAT 5:", item["caption"])
                self.assertTrue(os.path.isfile(os.path.join(root, item["graphic_path"])))
                with Image.open(os.path.join(root, item["graphic_path"])) as rendered:
                    self.assertEqual(rendered.size, (1080, 1350))

    def test_rejects_graphic_fact_not_present_in_evidence(self):
        photo1 = self._photo("approved_media/lion.jpg")
        photo2 = self._photo("approved_media/lion-2.jpg", suffix="002")
        post1, post2 = self._post(), self._post("002")
        post1["graphic_fact"] = "Unsupported claim"
        post2["graphic_title"] = "Not one of the approved hooks"
        errors = validate_educational_photo_posts([post1, post2], [photo1, photo2])
        self.assertTrue(any("graphic_fact must exactly match" in error for error in errors))
        self.assertTrue(any("graphic_title must exactly match" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
