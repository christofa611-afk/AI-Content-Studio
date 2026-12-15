import os
import unittest
from unittest.mock import patch

from server.core.wildlife_evidence import create_review_signature

_TEST_EVIDENCE_KEY = "test-only-wildlife-hmac-key-32-bytes-min"


def _signed_claim(claim_id, claim_text, source_title="Peer-reviewed field study"):
    claim = {
        "claim_id": claim_id,
        "claim_text": claim_text,
        "source_class": "peer_reviewed",
        "source_title": source_title,
        "evidence_url": "https://example.org/study",
        "source_excerpt": "The reviewed source reports the stated biological observation.",
        "accessed_date": "2026-12-15",
        "supports_claim": True,
        "human_source_reviewed": True,
    }
    reviewer_id = "fixture-reviewer"
    reviewed_at = "2026-12-15T10:00:00+00:00"
    claim["review_record"] = {
        "reviewer_id": reviewer_id,
        "reviewed_at": reviewed_at,
        "signature": create_review_signature(claim, reviewer_id, reviewed_at, _TEST_EVIDENCE_KEY),
    }
    return claim


from server.core.wildlife_preflight import (
    validate_claim_records,
    validate_footage_records,
    validate_script_structure,
    validate_script_text,
    validate_photo_records,
    validate_educational_photo_posts,
    prepare_educational_photo_posts,
    prepare_wildlife_reel_package,
    prepare_wildlife_documentary_package,
    validate_wildlife_reels,
    write_wildlife_approval_queue,
    probe_video_file,
    assemble_wildlife_documentary_video,
)


class WildlifePreflightTests(unittest.TestCase):
    def test_ffprobe_reads_actual_video_stream_metadata(self):
        import json
        from types import SimpleNamespace
        from unittest.mock import patch

        payload = {
            "format": {"duration": "12.5"},
            "streams": [
                {"codec_type": "audio"},
                {"codec_type": "video", "width": 1920, "height": 1080},
            ],
        }
        with patch("subprocess.run", return_value=SimpleNamespace(stdout=json.dumps(payload))) as run:
            actual = probe_video_file("approved_media/test.mp4")
        self.assertEqual(actual, {
            "duration_seconds": 12.5, "width": 1920, "height": 1080, "has_audio": True
        })
        self.assertTrue(run.call_args.kwargs["check"])

    def test_documentary_assembler_uses_only_selected_hash_verified_clips_and_exact_480_seconds(self):
        import hashlib
        import json
        import os
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as root:
            source = os.path.join(root, "approved.mp4")
            with open(source, "wb") as handle:
                handle.write(b"mocked approved media")
            digest = hashlib.sha256(b"mocked approved media").hexdigest()
            package_path = os.path.join(root, "documentary_package.json")
            output_path = os.path.join(root, "documentary_video.mp4")
            package = {
                "documentaries": [{
                    "documentary_id": "doc-test", "target_duration_seconds": 480,
                    "aspect_ratio": "16:9", "human_reviewed": True, "rights_reviewed": True,
                    "manifest_sha256": "manifest-digest", "script_sha256": "script-digest",
                    "footage": [{
                        "asset_id": "selected-clip", "local_path": "approved.mp4",
                        "sha256": digest, "duration_seconds": 480,
                        "width": 1920, "height": 1080,
                    }],
                    "timeline": [{
                        "start_seconds": 0, "duration_seconds": 480,
                        "asset_id": "selected-clip", "source_in_seconds": 0,
                    }],
                }],
            }
            with open(package_path, "w", encoding="utf-8") as handle:
                json.dump(package, handle)
            def fake_ffmpeg(*args, **kwargs):
                command = args[0]
                target = command[-1]
                if target.endswith("documentary_video.mp4"):
                    with open(target, "wb") as handle:
                        handle.write(b"assembled video fixture")
            with patch("server.core.wildlife_preflight.validate_video_file", return_value={
                "duration_seconds": 480.0, "width": 1920, "height": 1080, "has_audio": True
            }), patch("server.core.wildlife_preflight.probe_video_file", return_value={
                "duration_seconds": 480.0, "width": 1920, "height": 1080, "has_audio": False
            }), patch("server.core.wildlife_preflight.subprocess.run", side_effect=fake_ffmpeg) as run:
                receipt_path = assemble_wildlife_documentary_video(package_path, root, output_path)
            with open(receipt_path, "r", encoding="utf-8") as handle:
                receipt = json.load(handle)
            self.assertEqual(receipt["actual_duration_seconds"], 480.0)
            self.assertEqual(receipt["width"], 1920)
            self.assertEqual(receipt["height"], 1080)
            self.assertFalse(receipt["narration_muxed"])
            self.assertEqual([item["asset_id"] for item in receipt["approved_assets"]], ["selected-clip"])
            self.assertEqual(len(run.call_args_list), 2)
            self.assertIn("-t", run.call_args_list[-1].args[0])
            self.assertEqual(run.call_args_list[-1].args[0][run.call_args_list[-1].args[0].index("-t") + 1], "480")

    def test_documentary_assembler_rejects_overlapping_source_ranges(self):
        import hashlib
        import json
        import os
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as root:
            source = os.path.join(root, "approved.mp4")
            with open(source, "wb") as handle:
                handle.write(b"mocked approved media")
            digest = hashlib.sha256(b"mocked approved media").hexdigest()
            package_path = os.path.join(root, "documentary_package.json")
            package = {"documentaries": [{
                "documentary_id": "overlap-doc", "target_duration_seconds": 480,
                "aspect_ratio": "16:9", "human_reviewed": True, "rights_reviewed": True,
                "footage": [{
                    "asset_id": "clip", "local_path": "approved.mp4",
                    "sha256": digest, "duration_seconds": 480,
                    "width": 1920, "height": 1080,
                }],
                "timeline": [
                    {"start_seconds": 0, "duration_seconds": 240, "asset_id": "clip", "source_in_seconds": 0},
                    {"start_seconds": 240, "duration_seconds": 240, "asset_id": "clip", "source_in_seconds": 120},
                ],
            }]}
            with open(package_path, "w", encoding="utf-8") as handle:
                json.dump(package, handle)
            with patch("server.core.wildlife_preflight.validate_video_file", return_value={
                "duration_seconds": 480.0, "width": 1920, "height": 1080, "has_audio": False
            }), patch("server.core.wildlife_preflight.probe_video_file", return_value={
                "duration_seconds": 480.0, "width": 1920, "height": 1080, "has_audio": False
            }), patch("server.core.wildlife_preflight.subprocess.run") as run:
                with self.assertRaisesRegex(ValueError, "repeats overlapping source footage"):
                    assemble_wildlife_documentary_video(package_path, root, os.path.join(root, "out.mp4"))
            self.assertEqual(run.call_count, 1)

    def test_documentary_assembler_rejects_less_than_eight_minutes_of_actual_footage(self):
        import hashlib
        import json
        import os
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as root:
            source = os.path.join(root, "approved.mp4")
            with open(source, "wb") as handle:
                handle.write(b"mocked approved media")
            digest = hashlib.sha256(b"mocked approved media").hexdigest()
            package_path = os.path.join(root, "documentary_package.json")
            package = {"documentaries": [{
                "documentary_id": "short-doc", "target_duration_seconds": 480,
                "aspect_ratio": "16:9", "human_reviewed": True, "rights_reviewed": True,
                "footage": [{
                    "asset_id": "short-clip", "local_path": "approved.mp4",
                    "sha256": digest, "duration_seconds": 479,
                    "width": 1920, "height": 1080,
                }],
                "timeline": [{
                    "start_seconds": 0, "duration_seconds": 480,
                    "asset_id": "short-clip", "source_in_seconds": 0,
                }],
            }]}
            with open(package_path, "w", encoding="utf-8") as handle:
                json.dump(package, handle)
            with patch("server.core.wildlife_preflight.validate_video_file", return_value={
                "duration_seconds": 479.0, "width": 1920, "height": 1080, "has_audio": False
            }), patch("server.core.wildlife_preflight.subprocess.run") as run:
                with self.assertRaisesRegex(ValueError, "exceeds source clip"):
                    assemble_wildlife_documentary_video(package_path, root, os.path.join(root, "out.mp4"))
            run.assert_not_called()

    def test_ffprobe_rejects_media_without_video_stream(self):
        import json
        from types import SimpleNamespace
        from unittest.mock import patch

        payload = {"format": {"duration": "12.5"}, "streams": [{"codec_type": "audio"}]}
        with patch("subprocess.run", return_value=SimpleNamespace(stdout=json.dumps(payload))):
            with self.assertRaisesRegex(ValueError, "no readable video stream"):
                probe_video_file("approved_media/audio-only.mp4")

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

    def test_rejects_nonfinite_duration_and_noninteger_video_dimensions(self):
        record = {
            "asset_id": "clip-invalid", "provider": "Rights holder",
            "source_id": "source-invalid", "source_url": "https://example.org/clip",
            "species_scientific_name": "Panthera leo", "habitat": "African savanna",
            "observed_behavior": "Lion walking", "rights_license": "Commercial-use licence",
            "rights_holder": "Rights holder", "attribution": "Rights holder",
            "duration_seconds": float("nan"), "width": 1920.5, "height": 1080,
            "local_path": "approved_media/clip.mp4",
        }
        errors = validate_footage_records([record])
        self.assertTrue(any("finite number" in item for item in errors))
        self.assertTrue(any("'width' must be a positive integer" in item for item in errors))

    def test_rejects_non_object_footage_record(self):
        self.assertTrue(any(
            "must be an object" in item
            for item in validate_footage_records([None])
        ))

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

    def test_legacy_claim_validator_requires_and_verifies_signed_review(self):
        claim = {
            "claim_id": "signed-claim",
            "claim_text": "A sourced biological claim.",
            "source_title": "Peer-reviewed field study",
            "evidence_url": "https://example.org/study",
            "source_class": "peer_reviewed",
            "source_excerpt": "The paper reports the stated observation.",
            "accessed_date": "2026-12-15",
            "supports_claim": True,
        }
        reviewer_id = "reviewer-test"
        reviewed_at = "2026-12-15T10:00:00+00:00"
        key = "test-only-wildlife-hmac-key-32-bytes-min"
        claim["review_record"] = {
            "reviewer_id": reviewer_id,
            "reviewed_at": reviewed_at,
            "signature": create_review_signature(claim, reviewer_id, reviewed_at, key),
        }
        with patch.dict(os.environ, {"WILDLIFE_EVIDENCE_HMAC_KEY": key}):
            self.assertEqual(validate_claim_records([claim]), [])
            claim["claim_text"] = "An altered claim."
            self.assertTrue(any(
                "signature is invalid" in item for item in validate_claim_records([claim])
            ))

    def test_rejects_script_missing_five_beat_labels(self):
        errors = validate_script_text("A generic wildlife narration.")
        self.assertTrue(any("BEAT 1" in item or "BEAT 2" in item for item in errors))
        self.assertTrue(any("Timestamp table" in item for item in errors))
        self.assertTrue(any("Unsaturated Angle" in item for item in errors))

    def test_accepts_five_beat_script_with_three_hooks(self):
        self.assertEqual(validate_script_text(self._valid_timed_five_beat_script()), [])

    def _valid_timed_five_beat_script(self):
        lines = [
            "Unsaturated Angle: B",
            "| Timestamp | Visual Cue & [On-Screen Text] | Spoken Narration |",
            "| --- | --- | --- |",
        ]
        for index in range(96):
            seconds = index * 5
            beat = 1 if seconds < 15 else 2 if seconds < 90 else 3 if seconds < 150 else 4 if seconds < 470 else 5
            lines.append(
                f"| {seconds // 60:02}:{seconds % 60:02} | BEAT {beat} [VISUAL CUE] lion and prey "
                f"[ON-SCREEN TEXT] [VERIFIED BIOLOGY] | The documented animals use their habitat to survive. |"
            )
        lines.extend([
            "**BEAT 1: The Cold-Open Clash & Biological Paradox**",
            "**BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive**",
            "**BEAT 3: The Escalation / Predator Counter-Move**",
            "**BEAT 4: The Verifiable Climax & Resolution**",
            "**BEAT 5: The Ecosystem Loop & Follow Hook**",
            "Facebook Title/Hook Options",
            "- Hook one",
            "- Hook two",
            "- Hook three",
        ])
        return "\n".join(lines)

    def test_rejects_beat_marker_outside_its_reference_time_window(self):
        script = self._valid_timed_five_beat_script().replace(
            "00:15 | BEAT 2", "00:10 | BEAT 2", 1
        )
        errors = validate_script_text(script)
        self.assertTrue(any("outside its required timeline window" in item for item in errors))

    def test_rejects_story_beats_moving_backwards_in_timeline(self):
        script = self._valid_timed_five_beat_script().replace(
            "| 00:20 | BEAT 2", "| 00:20 | BEAT 1", 1
        )
        errors = validate_script_text(script)
        self.assertTrue(any("keep the five story beats in order" in item for item in errors))

    def test_rejects_missing_beat_marker_in_timed_rows(self):
        script = self._valid_timed_five_beat_script().replace("BEAT 3 [VISUAL CUE]", "[VISUAL CUE]")
        errors = validate_script_text(script)
        self.assertTrue(any("Timed visual rows must explicitly identify BEAT 3" in item for item in errors))

    def test_rejects_extra_documentary_table_column(self):
        script = self._valid_timed_five_beat_script().replace(
            "| 00:00 | BEAT 1", "| 00:00 | EXTRA | BEAT 1", 1
        )
        errors = validate_script_text(script)
        self.assertTrue(any("exactly three columns" in item for item in errors))

    def test_rejects_non_increasing_documentary_timestamps(self):
        script = self._valid_timed_five_beat_script().replace("| 00:05 |", "| 00:00 |", 1)
        errors = validate_script_text(script)
        self.assertTrue(any("strictly increasing" in item for item in errors))

    def test_rejects_empty_spoken_narration_cell(self):
        script = self._valid_timed_five_beat_script().replace(
            "| The documented animals use their habitat to survive. |", "|   |", 1
        )
        errors = validate_script_text(script)
        self.assertTrue(any("has no spoken narration" in item for item in errors))

    def test_rejects_invalid_seconds_in_documentary_timestamp(self):
        script = self._valid_timed_five_beat_script().replace("| 00:05 |", "| 00:64 |", 1)
        errors = validate_script_text(script)
        self.assertTrue(any("valid mm:ss timestamp" in item for item in errors))

    def test_script_requires_exact_five_beat_structure(self):
        self.assertTrue(validate_script_structure({"beats": []}))




class WildlifePhotoPostTests(unittest.TestCase):
    def setUp(self):
        self._evidence_env = patch.dict(os.environ, {"WILDLIFE_EVIDENCE_HMAC_KEY": _TEST_EVIDENCE_KEY})
        self._evidence_env.start()
        self.addCleanup(self._evidence_env.stop)

    def _photo(self, path, suffix="001", width=1800, height=1200):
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
            "selected_hook": "Hook one",
            "featured_fact": "A verified biological claim.",
            "claims": [_signed_claim("claim-1", "A verified biological claim.", "Field study")],
            "human_reviewed": True,
        }

    def test_accepts_reviewed_photo_with_matching_image_metadata(self):
        import os
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "approved_media"))
            image_path = os.path.join(root, "approved_media", "lion.jpg")
            Image.new("RGB", (1800, 1200)).save(image_path, format="JPEG")
            Image.new("RGB", (1800, 1200)).save(os.path.join(root, "approved_media", "lion-2.jpg"), format="JPEG")
            photo = self._photo("approved_media/lion.jpg")
            photo2 = self._photo("approved_media/lion-2.jpg", suffix="002")
            self.assertEqual(validate_photo_records([photo, photo2], root), [])
            self.assertEqual(validate_educational_photo_posts([self._post(), self._post("002")], [photo, photo2]), [])

    def test_rejects_photo_path_traversal_and_wrong_dimensions(self):
        import os
        import tempfile
        from PIL import Image

        with tempfile.TemporaryDirectory() as root:
            traversal_photo = self._photo("../outside/lion.jpg", width=999)
            traversal_errors = validate_photo_records([traversal_photo], root)
            self.assertTrue(any("relative path" in error for error in traversal_errors))

            os.makedirs(os.path.join(root, "approved_media"))
            low_resolution_path = os.path.join(root, "approved_media", "small.jpg")
            Image.new("RGB", (999, 1200)).save(low_resolution_path, format="JPEG")
            low_resolution_photo = self._photo("approved_media/small.jpg", width=999)
            dimension_errors = validate_photo_records([low_resolution_photo], root)
            self.assertTrue(any("high-resolution standard" in error.lower() for error in dimension_errors))

    def test_rejects_photo_post_without_five_beats_or_human_review(self):
        photo = self._photo("approved_media/lion.jpg")
        post = self._post()
        post["beats"] = post["beats"][:4]
        post["human_reviewed"] = False
        errors = validate_educational_photo_posts([post], [photo])
        self.assertTrue(any("exactly two posts" in error for error in errors))
        self.assertTrue(any("exactly five" in error for error in errors))
        self.assertTrue(any("human editorial/photo review" in error for error in errors))


    def test_photo_package_is_original_image_only(self):
        import json, os, tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "approved_media"))
            for name in ("lion.jpg", "lion-2.jpg"):
                Image.new("RGB", (1800, 1200)).save(os.path.join(root, "approved_media", name), format="JPEG")
            photos = [self._photo("approved_media/lion.jpg"), self._photo("approved_media/lion-2.jpg", suffix="002")]
            manifest = {"photos": photos, "posts": [self._post(), self._post("002")]}
            path = os.path.join(root, "wildlife_photo_manifest.json")
            with open(path, "w", encoding="utf-8") as handle: json.dump(manifest, handle)
            output = prepare_educational_photo_posts(path, root)
            with open(output, "r", encoding="utf-8") as handle: package = json.load(handle)
            self.assertEqual(len(package["posts"]), 2)
            self.assertTrue(package["posts"][0]["facebook_caption"].startswith("Hook one"))
            self.assertIn("https://example.org/study", package["posts"][0]["facebook_caption"])
            self.assertFalse(os.path.exists(os.path.join(root, "photo_graphics")))

    def test_reel_validator_requires_three_15_second_reels(self):
        labels = (
            "BEAT 1: The Cold-Open Clash & Biological Paradox",
            "BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive",
            "BEAT 3: The Escalation / Predator Counter-Move",
            "BEAT 4: The Verifiable Climax & Resolution",
            "BEAT 5: The Ecosystem Loop & Follow Hook",
        )
        lines = ("A lion moves.", "Its keen eyesight helps it track movement.", "The prey turns sharply and accelerates away.",
                 "Field evidence explains whether the predator succeeds.", "Next, another African savanna survival challenge awaits.")
        beats = [{"label": label, "spoken_narration": line, "visual_cues": ["approved footage"],
                  "on_screen_text": ["REAL BIOLOGY"]} for label, line in zip(labels, lines)]
        footage = [{"asset_id": "clip-1"}, {"asset_id": "clip-2"}, {"asset_id": "clip-3"}]
        reels = []
        for i in (1, 2, 3):
            reels.append({"reel_id": f"R{i}", "target_duration_seconds": 15, "human_reviewed": True,
                "unsaturated_angle": "A", "facebook_hook_options": ["Hook one", "Hook two", "Hook three"],
                "selected_hook": "Hook one", "beats": beats, "footage_asset_ids": [f"clip-{i}"],
                "claims": [_signed_claim(f"C{i}", "Lions have forward-facing eyes.", "Field study")],
                "facebook_caption": "Hook one caption"})
        self.assertEqual(validate_wildlife_reels(reels, footage), [])
        self.assertTrue(validate_wildlife_reels(reels[:2], footage))

        import copy
        short_callout = copy.deepcopy(reels)
        short_callout[0]["beats"][0]["on_screen_text"] = ["BIOLOGY"]
        self.assertTrue(any(
            "on-screen callout must contain 2–4 words" in error
            for error in validate_wildlife_reels(short_callout, footage)
        ))
        repeated_clip = copy.deepcopy(reels)
        repeated_clip[0]["footage_asset_ids"] = ["clip-1", "clip-1"]
        self.assertTrue(any(
            "cannot be repeated within the same Reel" in error
            for error in validate_wildlife_reels(repeated_clip, footage)
        ))
        import json, os, tempfile
        full_footage = []
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "approved_media"))
            for i in (1, 2, 3):
                clip_path = os.path.join(root, f"approved_media/clip-{i}.mp4")
                with open(clip_path, "wb") as handle: handle.write(b"test-media-bytes")
                full_footage.append({"asset_id": f"clip-{i}", "provider": "Rights holder",
                    "source_id": f"source-{i}", "source_url": f"https://example.org/clip/{i}",
                    "species_scientific_name": "Panthera leo", "habitat": "African savanna",
                    "observed_behavior": "Lion walking", "rights_license": "Commercial-use licence",
                    "rights_holder": "Photographer", "attribution": "Photographer",
                    "duration_seconds": 15, "width": 1920, "height": 1080,
                    "local_path": f"approved_media/clip-{i}.mp4"})
            manifest = os.path.join(root, "wildlife_reels_manifest.json")
            with open(manifest, "w", encoding="utf-8") as handle:
                json.dump({"footage": full_footage, "reels": reels}, handle)
            from unittest.mock import patch
            with patch("server.core.wildlife_preflight.probe_video_file", return_value={
                "duration_seconds": 15.0, "width": 1920, "height": 1080
            }):
                output = prepare_wildlife_reel_package(manifest, root)
            with open(output, "r", encoding="utf-8") as handle: package = json.load(handle)
            self.assertEqual(len(package["reels"]), 3)
            self.assertEqual(package["reels"][0]["aspect_ratio"], "9:16")
            self.assertEqual(package["reels"][0]["rendering_status"], "NOT_RENDERED")
            self.assertEqual(package["publishing_status"], "APPROVAL_REQUIRED")

    def test_approval_queue_references_original_photo_without_rendered_graphic(self):
        import json, os, tempfile
        with tempfile.TemporaryDirectory() as root:
            path = os.path.join(root, "photo.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"posts": [{"post_id": "P1", "photo_local_path": "approved_media/a.jpg",
                    "photo_sha256": "abc", "facebook_caption": "caption", "photo_source": {}, "claims": []}]}, handle)
            output = write_wildlife_approval_queue(root, path, None)
            with open(output, "r", encoding="utf-8") as handle: queue = json.load(handle)
            self.assertEqual(queue["queue"][0]["original_image_path"], "approved_media/a.jpg")
            self.assertFalse(queue["publishing_performed"])

    def test_rejects_graphic_fact_not_present_in_evidence(self):
        photo1 = self._photo("approved_media/lion.jpg")
        photo2 = self._photo("approved_media/lion-2.jpg", suffix="002")
        post1, post2 = self._post(), self._post("002")
        post1["featured_fact"] = "Unsupported claim"
        post2["selected_hook"] = "Not one of the approved hooks"
        errors = validate_educational_photo_posts([post1, post2], [photo1, photo2])
        self.assertTrue(any("featured_fact must exactly match" in error for error in errors))
        self.assertTrue(any("selected_hook must exactly match" in error for error in errors))


class WildlifeDocumentaryTests(unittest.TestCase):
    def setUp(self):
        self._evidence_env = patch.dict(os.environ, {"WILDLIFE_EVIDENCE_HMAC_KEY": _TEST_EVIDENCE_KEY})
        self._evidence_env.start()
        self.addCleanup(self._evidence_env.stop)

    def test_documentary_script_rows_require_explicit_asset_and_source_inpoint(self):
        script = """
Unsaturated Angle: A
| Timestamp | Visual Cue & [On-Screen Text] | Spoken Narration |
| --- | --- | --- |
| 00:00 | BEAT 1 [VISUAL CUE] lion [ON-SCREEN TEXT] [OPENING FACT] | A documented opening. |
**BEAT 1: The Cold-Open Clash & Biological Paradox**
**BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive**
**BEAT 3: The Escalation / Predator Counter-Move**
**BEAT 4: The Verifiable Climax & Resolution**
**BEAT 5: The Ecosystem Loop & Follow Hook**
Facebook Title/Hook Options
- Hook one
- Hook two
- Hook three
"""
        errors = validate_script_text(script, require_asset_mapping=True)
        self.assertTrue(any("must map its visual cue to an approved [ASSET: id]" in item for item in errors))
        self.assertTrue(any("must include a [SOURCE IN: mm:ss]" in item for item in errors))

    def test_weekly_documentary_package_requires_eight_minutes_and_preserves_five_beats(self):
        import json
        import os
        import tempfile

        labels = (
            "BEAT 1: The Cold-Open Clash & Biological Paradox",
            "BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive",
            "BEAT 3: The Escalation / Predator Counter-Move",
            "BEAT 4: The Verifiable Climax & Resolution",
            "BEAT 5: The Ecosystem Loop & Follow Hook",
        )
        script_lines = [
            "Unsaturated Angle: A",
            *[f"**{label}**" for label in labels],
            "| Timestamp | Visual Cue & [On-Screen Text] | Spoken Narration |",
            "| --- | --- | --- |",
        ]
        for index in range(96):
            seconds = index * 5
            timestamp = f"{seconds // 60:02}:{seconds % 60:02}"
            beat_number = (1 if seconds < 15 else 2 if seconds < 90 else 3 if seconds < 150 else 4 if seconds < 470 else 5)
            beat_marker = f"BEAT {beat_number} "
            script_lines.append(
                f"| {timestamp} | {beat_marker}[VISUAL CUE] African lion in savanna "
                f"[ASSET: clip-{index // 16}] [SOURCE IN: {(index % 16) * 5 // 60:02}:{(index % 16) * 5 % 60:02}] "
                f"[ON-SCREEN TEXT] [REAL FIELD EVIDENCE] | "
                "Lions track movement across open grassland while prey animals remain alert. |"
            )
        script_lines.extend([
            "Facebook Title/Hook Options",
            "- A verified predator-prey encounter",
            "- The hidden biology of survival",
            "- What the field evidence reveals",
        ])
        script_text = "\n".join(script_lines)

        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "approved_media"))
            footage = []
            for index in range(6):
                relative = f"approved_media/clip-{index}.mp4"
                with open(os.path.join(root, relative), "wb") as handle:
                    handle.write(f"rights-cleared-test-fixture-{index}".encode("utf-8"))
                footage.append({
                    "asset_id": f"clip-{index}", "provider": "Rights holder",
                    "source_id": f"source-{index}", "source_url": f"https://example.org/clip/{index}",
                    "species_scientific_name": "Panthera leo", "habitat": "African savanna",
                    "observed_behavior": "Lion moving through grassland",
                    "rights_license": "Commercial-use licence", "rights_holder": "Rights holder",
                    "attribution": "Rights holder", "duration_seconds": 80,
                    "width": 1920, "height": 1080, "local_path": relative,
                })
            manifest = {
                "documentary_id": "DOC-WEEKLY-001",
                "human_reviewed": True, "rights_reviewed": True,
                "target_duration_seconds": 480, "aspect_ratio": "16:9",                "footage_asset_ids": [item["asset_id"] for item in footage],
                "footage": footage,
                "claims": [_signed_claim("claim-1", "Lions have forward-facing eyes.")],
            }
            manifest_path = os.path.join(root, "wildlife_manifest.json")
            script_path = os.path.join(root, "podcast_script.txt")
            with open(manifest_path, "w", encoding="utf-8") as handle:
                json.dump(manifest, handle)
            with open(script_path, "w", encoding="utf-8") as handle:
                handle.write(script_text)

            from unittest.mock import patch
            with patch("server.core.wildlife_preflight.probe_video_file", return_value={
                "duration_seconds": 80.0, "width": 1920, "height": 1080
            }):
                output = prepare_wildlife_documentary_package(manifest_path, script_path, root)
            with open(output, "r", encoding="utf-8") as handle:
                package = json.load(handle)
            documentary = package["documentaries"][0]
            self.assertEqual(documentary["target_duration_seconds"], 480)
            self.assertEqual(documentary["aspect_ratio"], "16:9")
            self.assertEqual(documentary["spoken_word_count"], 1056)
            self.assertEqual(len(documentary["footage"]), 6)
            self.assertEqual(len(documentary["timeline"]), 96)
            self.assertEqual(documentary["timeline"][0]["asset_id"], "clip-0")
            self.assertEqual(documentary["timeline"][16]["asset_id"], "clip-1")
            self.assertEqual(documentary["rendering_status"], "NOT_RENDERED")
            self.assertEqual(documentary["publishing_status"], "APPROVAL_REQUIRED")

    def test_documentary_rejects_actual_media_metadata_mismatch(self):
        import json
        import os
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "approved_media"))
            footage = []
            for index in range(6):
                relative = f"approved_media/clip-{index}.mp4"
                with open(os.path.join(root, relative), "wb") as handle:
                    handle.write(b"test fixture only")
                footage.append({
                    "asset_id": f"clip-{index}", "provider": "Rights holder",
                    "source_id": f"source-{index}", "source_url": f"https://example.org/clip/{index}",
                    "species_scientific_name": "Panthera leo", "habitat": "African savanna",
                    "observed_behavior": "Lion walking", "rights_license": "Commercial-use licence",
                    "rights_holder": "Rights holder", "attribution": "Rights holder",
                    "duration_seconds": 82, "width": 1920, "height": 1080,
                    "local_path": relative,
                })
            script = [
                "Unsaturated Angle: A",
                "| Timestamp | Visual Cue & [On-Screen Text] | Spoken Narration |",
                "| --- | --- | --- |",
            ]
            for index in range(96):
                seconds = index * 5
                beat = 1 if seconds < 15 else 2 if seconds < 90 else 3 if seconds < 150 else 4 if seconds < 470 else 5
                script.append(
                    f"| {seconds // 60:02}:{seconds % 60:02} | BEAT {beat} [VISUAL CUE] lion "
                    f"[ASSET: clip-{index // 16}] [SOURCE IN: {(index % 16) * 5 // 60:02}:{(index % 16) * 5 % 60:02}] "
                    f"[ON-SCREEN TEXT] [VERIFIED FACT] | Lions move across savanna as field researchers document their natural behaviour. |"
                )
            script.extend([
                *[f"**{label}**" for label in (
                    "BEAT 1: The Cold-Open Clash & Biological Paradox",
                    "BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive",
                    "BEAT 3: The Escalation / Predator Counter-Move",
                    "BEAT 4: The Verifiable Climax & Resolution",
                    "BEAT 5: The Ecosystem Loop & Follow Hook",
                )],
                "Facebook Title/Hook Options",
                "- A verified predator encounter",
                "- The biology behind survival",
                "- What the evidence reveals",
            ])
            manifest_path = os.path.join(root, "wildlife_manifest.json")
            script_path = os.path.join(root, "podcast_script.txt")
            with open(manifest_path, "w", encoding="utf-8") as handle:
                json.dump({
                    "human_reviewed": True, "rights_reviewed": True,
                    "target_duration_seconds": 480, "aspect_ratio": "16:9",
                    "footage_asset_ids": [item["asset_id"] for item in footage],
                    "footage": footage,
                    "claims": [_signed_claim("claim-1", "Lions are social animals.", "Field study")],
                }, handle)
            with open(script_path, "w", encoding="utf-8") as handle:
                handle.write("\n".join(script))
            with patch("server.core.wildlife_preflight.probe_video_file", return_value={
                "duration_seconds": 80.0, "width": 1920, "height": 1080
            }):
                with self.assertRaisesRegex(ValueError, "actual video duration differs"):
                    prepare_wildlife_documentary_package(manifest_path, script_path, root)

    def test_documentary_rejects_insufficient_unique_footage(self):
        import json
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "approved_media"))
            media = os.path.join(root, "approved_media", "short.mp4")
            with open(media, "wb") as handle:
                handle.write(b"test fixture")
            asset = {
                "asset_id": "short", "provider": "Rights holder", "source_id": "source-short",
                "source_url": "https://example.org/short", "species_scientific_name": "Panthera leo",
                "habitat": "African savanna", "observed_behavior": "Lion walking",
                "rights_license": "Commercial-use licence", "rights_holder": "Rights holder",
                "attribution": "Rights holder", "duration_seconds": 15, "width": 1920,
                "height": 1080, "local_path": "approved_media/short.mp4",
            }
            manifest_path = os.path.join(root, "wildlife_manifest.json")
            script_path = os.path.join(root, "script.txt")
            with open(manifest_path, "w", encoding="utf-8") as handle:
                json.dump({"human_reviewed": True, "rights_reviewed": True,
                           "footage_asset_ids": ["short"], "footage": [asset],
                           "claims": [_signed_claim("c1", "Fact", "Study")]}, handle)
            with open(script_path, "w", encoding="utf-8") as handle:
                handle.write("incomplete")
            from unittest.mock import patch
            with patch("server.core.wildlife_preflight.probe_video_file", return_value={
                "duration_seconds": 15.0, "width": 1920, "height": 1080
            }):
                with self.assertRaisesRegex(ValueError, "480 seconds of distinct approved source footage"):
                    prepare_wildlife_documentary_package(manifest_path, script_path, root)


    def test_documentary_assembler_refuses_preexisting_generated_artifacts(self):
        import json
        import os
        import tempfile
        from unittest.mock import patch

        collision_cases = (
            ("documentary-final.mp4", "documentary output"),
            ("wildlife_documentary_concat.txt", "concat manifest"),
            ("wildlife_assembly_receipt.json", "assembly receipt"),
            ("wildlife_documentary_segment_001.mp4", "documentary segment"),
        )
        for filename, expected_error in collision_cases:
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as root:
                package_path = os.path.join(root, "validated-package.json")
                output_path = os.path.join(root, "documentary-final.mp4")
                with open(package_path, "w", encoding="utf-8") as handle:
                    json.dump({"documentaries": [{
                        "documentary_id": "DOC-COLLISION-TEST",
                        "target_duration_seconds": 480,
                        "aspect_ratio": "16:9",
                        "human_reviewed": True,
                        "rights_reviewed": True,
                        "footage": [{"asset_id": "clip-1"}],
                        "timeline": [{
                            "start_seconds": 0,
                            "duration_seconds": 480,
                            "asset_id": "clip-1",
                            "source_in_seconds": 0,
                        }],
                    }]}, handle)
                existing_path = os.path.join(root, filename)
                with open(existing_path, "wb") as handle:
                    handle.write(b"preserve-existing-user-data")

                with patch("server.core.wildlife_preflight.subprocess.run") as run_ffmpeg:
                    with self.assertRaisesRegex(FileExistsError, expected_error):
                        assemble_wildlife_documentary_video(package_path, root, output_path)
                    run_ffmpeg.assert_not_called()
                with open(existing_path, "rb") as handle:
                    self.assertEqual(handle.read(), b"preserve-existing-user-data")

    def test_documentary_is_added_to_the_shared_approval_queue(self):
        import json
        import os
        import tempfile

        with tempfile.TemporaryDirectory() as root:
            package_path = os.path.join(root, "documentary.json")
            with open(package_path, "w", encoding="utf-8") as handle:
                json.dump({"documentaries": [{
                    "documentary_id": "DOC-001",
                    "script_path": "podcast_script.txt",
                    "target_duration_seconds": 480,
                    "aspect_ratio": "16:9",
                    "script_sha256": "abc123",
                    "rendering_status": "NOT_RENDERED",
                    "footage": [{"asset_id": "clip-1"}],
                    "timeline": [{"start_seconds": 0, "duration_seconds": 480, "asset_id": "clip-1", "source_in_seconds": 0}],
                    "claims": [],
                }]}, handle)
            queue_path = write_wildlife_approval_queue(root, None, None, package_path)
            with open(queue_path, "r", encoding="utf-8") as handle:
                queue = json.load(handle)
            entry = queue["queue"][0]
            self.assertEqual(entry["content_type"], "DOCUMENTARY")
            self.assertEqual(entry["content_id"], "DOC-001")
            self.assertEqual(entry["script_path"], "podcast_script.txt")
            self.assertEqual(entry["target_duration_seconds"], 480)
            self.assertEqual(entry["publishing_status"], "APPROVAL_REQUIRED")
            self.assertEqual(entry["timeline_segments"][0]["asset_id"], "clip-1")
            self.assertFalse(queue["publishing_performed"])


if __name__ == "__main__":
    unittest.main()