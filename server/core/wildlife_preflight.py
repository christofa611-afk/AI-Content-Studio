"""Deterministic pre-assembly checks for wildlife footage and factual claims.

This module validates the completeness and internal consistency of supplied
source records. It does NOT identify animals in pixels or independently prove
that a source supports a biological claim; those require human/source review.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List
from urllib.parse import urlparse

from server.core.wildlife_evidence import validate_signed_claim_review
import subprocess

REQUIRED_FOOTAGE_FIELDS = (
    "asset_id", "provider", "source_id", "source_url",
    "species_scientific_name", "habitat", "observed_behavior",
    "rights_license", "rights_holder", "attribution",
    "duration_seconds", "width", "height", "local_path",
)
REQUIRED_CLAIM_FIELDS = (
    "claim_id", "claim_text", "source_title", "evidence_url",
    "supports_claim",
)
REQUIRED_BEATS = (
    "BEAT 1: The Cold-Open Clash & Biological Paradox",
    "BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive",
    "BEAT 3: The Escalation / Predator Counter-Move",
    "BEAT 4: The Verifiable Climax & Resolution",
    "BEAT 5: The Ecosystem Loop & Follow Hook",
)


def _valid_http_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def validate_footage_records(records: Iterable[Dict[str, Any]]) -> List[str]:
    """Return blocking errors; an empty list means records are structurally complete."""
    errors: List[str] = []
    seen_ids, seen_sources, seen_urls = set(), set(), set()
    records = list(records)
    if not records:
        return ["No footage records supplied; assembly must not start."]

    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            errors.append(f"Footage record {index} must be an object.")
            continue
        label = str(record.get("asset_id") or f"record {index}")
        for field in REQUIRED_FOOTAGE_FIELDS:
            value = record.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(f"{label}: missing required footage field '{field}'.")
        for field in ("asset_id", "provider", "source_id", "species_scientific_name",
                      "habitat", "observed_behavior", "rights_license", "rights_holder",
                      "attribution", "local_path"):
            value = record.get(field)
            if value is not None and not isinstance(value, str):
                errors.append(f"{label}: '{field}' must be text.")
        value = record.get("source_url")
        if value and not _valid_http_url(value):
            errors.append(f"{label}: 'source_url' must be an http(s) URL.")
        local_path = record.get("local_path")
        if isinstance(local_path, str):
            normalized_path = local_path.replace("\\", "/")
            if normalized_path.startswith("/") or any(part == ".." for part in normalized_path.split("/")):
                errors.append(f"{label}: 'local_path' must be relative and stay inside the project workspace.")
        duration = record.get("duration_seconds")
        if duration is not None:
            try:
                import math
                numeric_duration = float(duration)
                if isinstance(duration, bool) or not math.isfinite(numeric_duration) or numeric_duration <= 0:
                    errors.append(f"{label}: 'duration_seconds' must be a finite number greater than zero.")
            except (TypeError, ValueError):
                errors.append(f"{label}: 'duration_seconds' must be numeric.")
        for field in ("width", "height"):
            value = record.get(field)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value <= 0
            ):
                errors.append(f"{label}: '{field}' must be a positive integer.")
        asset_id = record.get("asset_id")
        source_id = record.get("source_id")
        source_url = record.get("source_url")
        for value, seen, field in (
            (asset_id, seen_ids, "asset_id"),
            (source_id, seen_sources, "source_id"),
            (source_url, seen_urls, "source_url"),
        ):
            if value:
                if value in seen:
                    errors.append(f"{label}: duplicate {field} '{value}'.")
                seen.add(value)
    return errors


def validate_claim_records(records: Iterable[Dict[str, Any]]) -> List[str]:
    """Require traceable evidence metadata for each biological/factual claim."""
    errors: List[str] = []
    records = list(records)
    if not records:
        return ["No factual claim records supplied; factual approval is blocked."]
    seen_ids = set()
    for index, record in enumerate(records, start=1):
        label = str(record.get("claim_id") or f"claim {index}")
        for field in REQUIRED_CLAIM_FIELDS:
            value = record.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(f"{label}: missing required claim field '{field}'.")
        if record.get("evidence_url") and not _valid_http_url(record["evidence_url"]):
            errors.append(f"{label}: 'evidence_url' must be an http(s) URL.")
        if record.get("supports_claim") is not True:
            errors.append(f"{label}: source support has not been explicitly confirmed.")
        errors.extend(validate_signed_claim_review(record))
        claim_id = record.get("claim_id")
        if claim_id:
            if claim_id in seen_ids:
                errors.append(f"{label}: duplicate claim_id '{claim_id}'.")
            seen_ids.add(claim_id)
    return errors


def validate_script_structure(script: Dict[str, Any]) -> List[str]:
    """Check required five-beat labels and editorial metadata, not factual truth."""
    errors: List[str] = []
    beats = script.get("beats") if isinstance(script, dict) else None
    if not isinstance(beats, list) or len(beats) != 5:
        return ["Script must contain exactly five ordered beats."]
    for index, expected in enumerate(REQUIRED_BEATS):
        beat = beats[index]
        if not isinstance(beat, dict) or beat.get("label") != expected:
            errors.append(f"Beat {index + 1} is missing or out of order; expected '{expected}'.")
            continue
        spoken = beat.get("spoken_narration")
        if not isinstance(spoken, str) or not spoken.strip():
            errors.append(f"Beat {index + 1} has no valid spoken narration.")
        visual = beat.get("visual_cues")
        if not (
            isinstance(visual, str) and visual.strip()
            or isinstance(visual, list) and any(isinstance(item, str) and item.strip() for item in visual)
        ):
            errors.append(f"Beat {index + 1} has no valid visual cues.")
        on_screen = beat.get("on_screen_text")
        if not (
            isinstance(on_screen, str) and on_screen.strip()
            or isinstance(on_screen, list) and any(isinstance(item, str) and item.strip() for item in on_screen)
        ):
            errors.append(f"Beat {index + 1} has no valid on-screen text.")
    angle = script.get("unsaturated_angle")
    if angle not in ("A", "B", "C"):
        errors.append("Script must explicitly identify unsaturated_angle as A, B, or C.")
    hooks = script.get("facebook_hook_options")
    if not isinstance(hooks, list) or len(hooks) != 3 or not all(
        isinstance(item, str) and item.strip() for item in hooks
    ):
        errors.append("Script must include exactly three non-empty Facebook title/thumbnail hooks.")
    return errors



def validate_script_text(script_text: str, require_asset_mapping: bool = False) -> List[str]:
    """Validate the five-beat documentary script and its timed three-column edit plan.

    Production documentary rows can additionally require an explicit approved asset
    ID and source in-point so each visual cue is tied to reviewed footage.
    """
    import re

    if not isinstance(script_text, str) or not script_text.strip():
        return ["Wildlife script is empty."]
    errors: List[str] = []
    positions = []
    for label in REQUIRED_BEATS:
        count = script_text.count(label)
        position = script_text.find(label)
        if count != 1:
            errors.append(f"Script must contain the required heading exactly once: '{label}'.")
        if position >= 0:
            positions.append((position, label))
    if len(positions) == 5 and [p[0] for p in positions] != sorted(p[0] for p in positions):
        errors.append("The five required beats are not in the prescribed order.")
    if not re.search(r"Unsaturated Angle\s*[:—-]\s*[ABC]\b", script_text, re.IGNORECASE):
        errors.append("Script must explicitly label Unsaturated Angle A, B, or C.")
    hook_match = re.search(r"Facebook (?:Title(?:/Hook)?|Hook) Options(.*)", script_text, re.IGNORECASE | re.DOTALL)
    if not hook_match:
        errors.append("Script must include three Facebook title/thumbnail hook options.")
    else:
        hook_lines = [
            line for line in hook_match.group(1).splitlines()
            if re.match(r"\s*(?:[-*] |\d+[.)] )\S", line)
        ]
        if len(hook_lines) != 3:
            errors.append("Script must include exactly three Facebook title/thumbnail hook options.")

    header_found = False
    table_rows = []
    for line in script_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if len(cells) == 3 and cells[0].lower() == "timestamp":
            header_found = True
            if "visual cue" not in cells[1].lower() or "on-screen text" not in cells[1].lower():
                errors.append("The second table column must be Visual Cue & [On-Screen Text].")
            if cells[2].lower() != "spoken narration":
                errors.append("The third table column must be Spoken Narration.")
            continue
        if re.fullmatch(r"\|?\s*:?-{3,}:?\s*\|\s*:?-{3,}:?\s*\|\s*:?-{3,}:?\s*\|?", stripped):
            continue
        table_rows.append((stripped, cells))
    if not header_found:
        errors.append("Script must use the required three-column Timestamp table.")
    if not table_rows:
        errors.append("Script must contain timestamped narration rows, not only a table header.")

    row_times = []
    beat_rows = set()
    beat_sequence = []
    beat_time_windows = {
        1: (0, 15), 2: (15, 90), 3: (90, 150),
        4: (150, 470), 5: (470, 481),
    }
    for row_number, (row, cells) in enumerate(table_rows, start=1):
        if len(cells) != 3:
            errors.append(f"Table row {row_number} must contain exactly three columns: timestamp, visual/callout, narration.")
            continue
        timestamp_match = re.fullmatch(
            r"(\d{1,2}):([0-5]\d)(?:\s*[–-]\s*(\d{1,2}):([0-5]\d))?",
            cells[0],
        )
        if not timestamp_match:
            errors.append(f"Table row {row_number} is missing a valid mm:ss timestamp or time range.")
            continue
        start_seconds = int(timestamp_match.group(1)) * 60 + int(timestamp_match.group(2))
        row_times.append(start_seconds)
        if timestamp_match.group(3) is not None:
            end_seconds = int(timestamp_match.group(3)) * 60 + int(timestamp_match.group(4))
            if end_seconds <= start_seconds:
                errors.append(f"Table row {row_number} time range must end after it starts.")
        visual_cell = cells[1]
        narration_cell = cells[2]
        if require_asset_mapping:
            if not re.search(r"\[ASSET:\s*[A-Za-z0-9][A-Za-z0-9_.-]*\s*\]", visual_cell, re.IGNORECASE):
                errors.append(f"Table row {row_number} must map its visual cue to an approved [ASSET: id].")
            if not re.search(r"\[SOURCE IN:\s*\d{1,2}:[0-5]\d\s*\]", visual_cell, re.IGNORECASE):
                errors.append(f"Table row {row_number} must include a [SOURCE IN: mm:ss] footage in-point.")
        if not re.search(r"\[VISUAL CUE\]", visual_cell, re.IGNORECASE):
            errors.append(f"Table row {row_number} is missing its [VISUAL CUE].")
        callout = re.search(r"\[ON-SCREEN TEXT\]\s*\[([^\]]+)\]", visual_cell, re.IGNORECASE)
        if not callout:
            errors.append(f"Table row {row_number} must include a bracketed [ON-SCREEN TEXT] 2–4 word hook.")
        else:
            callout_words = re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)?", callout.group(1))
            if not 2 <= len(callout_words) <= 4:
                errors.append(f"Table row {row_number} on-screen hook must contain 2–4 words.")
        if not narration_cell.strip():
            errors.append(f"Table row {row_number} has no spoken narration.")
        row_beats = [
            beat_number for beat_number in range(1, 6)
            if re.search(rf"\bBEAT\s*{beat_number}\b", visual_cell, re.IGNORECASE)
        ]
        if len(row_beats) > 1:
            errors.append(f"Table row {row_number} must identify only one story beat.")
        for beat_number in row_beats:
            beat_rows.add(beat_number)
            beat_sequence.append(beat_number)
            start, end = beat_time_windows[beat_number]
            if not start <= start_seconds < end:
                errors.append(
                    f"BEAT {beat_number} row {row_number} is outside its required timeline window."
                )

    if row_times:
        if row_times[0] != 0:
            errors.append("Documentary visual timeline must begin at 00:00.")
        if row_times != sorted(row_times) or len(set(row_times)) != len(row_times):
            errors.append("Documentary timestamps must be strictly increasing.")
        for previous, current in zip(row_times, row_times[1:]):
            interval = current - previous
            if interval < 3 or interval > 5:
                errors.append("Visual/timestamp rows must change every 3–5 seconds.")
                break
    for beat_number in range(1, 6):
        if beat_number not in beat_rows:
            errors.append(f"Timed visual rows must explicitly identify BEAT {beat_number}; headings alone are not enough.")
    if beat_sequence != sorted(beat_sequence):
        errors.append("Timed visual rows must keep the five story beats in order without moving backwards.")
    return errors

def validate_production_package(package: Dict[str, Any]) -> List[str]:
    """Aggregate preflight blockers before footage can enter assembly."""
    errors: List[str] = []
    errors.extend(validate_footage_records(package.get("footage", [])))
    errors.extend(validate_claim_records(package.get("claims", [])))
    errors.extend(validate_script_structure(package.get("script", {})))
    return errors


REQUIRED_PHOTO_FIELDS = (
    "asset_id", "provider", "source_id", "source_url",
    "species_scientific_name", "habitat", "observed_behavior",
    "rights_license", "rights_holder", "attribution",
    "width", "height", "local_path", "alt_text",
)


def validate_photo_records(records: Iterable[Dict[str, Any]], project_root: str) -> List[str]:
    """Validate still-photo provenance, rights metadata, file containment and image metadata.

    This does not identify species from pixels or prove licence ownership. Human
    visual and rights review remains mandatory before an asset is marked reviewed.
    """
    import os
    from PIL import Image

    errors: List[str] = []
    records = list(records)
    if not records:
        return ["No still-photo records supplied; educational photo output is blocked."]
    root = os.path.realpath(project_root)
    seen_ids, seen_sources, seen_urls = set(), set(), set()
    for index, record in enumerate(records, start=1):
        label = str(record.get("asset_id") or f"photo {index}")
        for field in REQUIRED_PHOTO_FIELDS:
            value = record.get(field)
            if value is None or (isinstance(value, str) and not value.strip()):
                errors.append(f"{label}: missing required photo field '{field}'.")
        for field in ("asset_id", "provider", "source_id", "species_scientific_name",
                      "habitat", "observed_behavior", "rights_license", "rights_holder",
                      "attribution", "local_path", "alt_text"):
            value = record.get(field)
            if value is not None and not isinstance(value, str):
                errors.append(f"{label}: '{field}' must be text.")
        if record.get("source_url") and not _valid_http_url(record["source_url"]):
            errors.append(f"{label}: 'source_url' must be an http(s) URL.")
        for value, seen, field in (
            (record.get("asset_id"), seen_ids, "asset_id"),
            (record.get("source_id"), seen_sources, "source_id"),
            (record.get("source_url"), seen_urls, "source_url"),
        ):
            if value:
                if value in seen:
                    errors.append(f"{label}: duplicate {field} '{value}'.")
                seen.add(value)
        relative = record.get("local_path")
        if not isinstance(relative, str) or not relative.strip():
            continue
        normalized = relative.replace("\\", "/")
        if normalized.startswith("/") or any(part in ("", ".", "..") for part in normalized.split("/")):
            errors.append(f"{label}: 'local_path' must be a clean relative path inside the project workspace.")
            continue
        path = os.path.realpath(os.path.join(root, relative))
        try:
            if os.path.commonpath([root, path]) != root:
                errors.append(f"{label}: photo path escapes the project workspace.")
                continue
        except ValueError:
            errors.append(f"{label}: photo path is invalid for this workspace.")
            continue
        if not os.path.isfile(path):
            errors.append(f"{label}: photo file does not exist: {relative}.")
            continue
        try:
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                actual_width, actual_height = image.size
                if actual_width <= 0 or actual_height <= 0:
                    errors.append(f"{label}: image dimensions are invalid.")
                if min(actual_width, actual_height) < 1000 or max(actual_width, actual_height) < 1600 or actual_width * actual_height < 2000000:
                    errors.append(f"{label}: original photograph is below the minimum high-resolution standard (1000 px short edge, 1600 px long edge, 2 megapixels).")
                if record.get("width") is not None and int(record["width"]) != actual_width:
                    errors.append(f"{label}: image width differs from the manifest.")
                if record.get("height") is not None and int(record["height"]) != actual_height:
                    errors.append(f"{label}: image height differs from the manifest.")
                if image.format not in ("JPEG", "PNG", "WEBP"):
                    errors.append(f"{label}: unsupported still-image format '{image.format}'.")
        except Exception as exc:
            errors.append(f"{label}: image cannot be decoded or verified ({exc}).")
        for field in ("width", "height"):
            value = record.get(field)
            if value is not None:
                try:
                    if int(value) <= 0:
                        errors.append(f"{label}: '{field}' must be greater than zero.")
                except (TypeError, ValueError):
                    errors.append(f"{label}: '{field}' must be an integer.")
    return errors


def validate_educational_photo_posts(posts: Iterable[Dict[str, Any]], photo_records: Iterable[Dict[str, Any]]) -> List[str]:
    """Require each photo post to use the five-beat editorial structure and sourced claims."""
    import re

    errors: List[str] = []
    posts = list(posts)
    photos = {item.get("asset_id"): item for item in photo_records}
    if len(posts) != 2:        errors.append("Each daily educational photo batch must contain exactly two posts.")
    expected_labels = REQUIRED_BEATS
    seen_photo_assets = set()
    seen_post_ids = set()
    for index, post in enumerate(posts, start=1):
        label = str(post.get("post_id") or f"post {index}")
        if not isinstance(post.get("post_id"), str) or not post.get("post_id", "").strip():
            errors.append(f"{label}: post_id is required.")
        elif not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", post["post_id"]):
            errors.append(f"{label}: post_id must use only 1–80 letters, numbers, underscores, or hyphens.")
        elif post["post_id"] in seen_post_ids:
            errors.append(f"{label}: duplicate post_id.")
        else:
            seen_post_ids.add(post["post_id"])
        asset_id = post.get("photo_asset_id")
        if asset_id in seen_photo_assets:
            errors.append(f"{label}: a still photo cannot be reused for multiple posts in the same package.")
        if asset_id:
            seen_photo_assets.add(asset_id)
        if asset_id not in photos:
            errors.append(f"{label}: photo_asset_id does not match a validated photo asset.")
        beats = post.get("beats")
        if not isinstance(beats, list) or len(beats) != 5:
            errors.append(f"{label}: exactly five ordered editorial beats are required.")
        else:
            for beat_index, expected in enumerate(expected_labels):
                beat = beats[beat_index]
                if not isinstance(beat, dict) or beat.get("label") != expected:
                    errors.append(f"{label}: beat {beat_index + 1} is missing or out of order.")
                    continue
                for field in ("copy", "on_screen_text"):
                    value = beat.get(field)
                    if not isinstance(value, str) or not value.strip():
                        errors.append(f"{label}: beat {beat_index + 1} requires non-empty '{field}'.")
                text = beat.get("on_screen_text", "")
                words = text.split() if isinstance(text, str) else []
                if words and not 2 <= len(words) <= 4:
                    errors.append(f"{label}: beat {beat_index + 1} on_screen_text must contain 2–4 words.")
        if post.get("unsaturated_angle") not in ("A", "B", "C"):
            errors.append(f"{label}: unsaturated_angle must be A, B, or C.")
        hooks = post.get("facebook_hook_options")
        if not isinstance(hooks, list) or len(hooks) != 3 or not all(
            isinstance(item, str) and item.strip() for item in hooks
        ):
            errors.append(f"{label}: exactly three Facebook title/thumbnail hooks are required.")
        if post.get("human_reviewed") is not True:
            errors.append(f"{label}: human editorial/photo review is not confirmed.")
        title = post.get("selected_hook")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"{label}: selected_hook is required.")
        elif isinstance(hooks, list) and title not in hooks:
            errors.append(f"{label}: selected_hook must exactly match one of the three approved Facebook hooks.")
        fact = post.get("featured_fact")
        if not isinstance(fact, str) or not fact.strip():
            errors.append(f"{label}: featured_fact is required.")
        claims = post.get("claims", [])
        if not isinstance(claims, list):
            errors.append(f"{label}: claims must be a list of evidence records.")
        else:
            errors.extend(validate_claim_records(claims))
            if isinstance(fact, str) and fact not in [claim.get("claim_text") for claim in claims if isinstance(claim, dict)]:
                errors.append(f"{label}: featured_fact must exactly match a sourced claim_text.")
    return errors


def prepare_educational_photo_posts(manifest_path: str, project_root: str) -> str:
    """Fail-closed photo workflow: validate source records and write a traceable post package."""
    import json
    import os
    from pathlib import Path

    root = os.path.realpath(project_root)
    manifest_real = os.path.realpath(manifest_path)
    if os.path.commonpath([root, manifest_real]) != root:
        raise ValueError("Educational photo manifest must be inside the project workspace.")
    if not os.path.isfile(manifest_real):
        raise FileNotFoundError("Educational photo manifest is missing.")
    with open(manifest_real, "r", encoding="utf-8") as handle:
        package = json.load(handle)
    photos = package.get("photos", [])
    posts = package.get("posts", [])
    errors = validate_photo_records(photos, root)
    errors.extend(validate_educational_photo_posts(posts, photos))
    if errors:
        raise ValueError("Educational photo preflight failed: " + " | ".join(errors))

    import hashlib
    output_posts = []
    for post in posts:
        photo = next(item for item in photos if item["asset_id"] == post["photo_asset_id"])
        photo_path = os.path.realpath(os.path.join(root, photo["local_path"]))
        digest = hashlib.sha256()
        with open(photo_path, "rb") as photo_handle:
            for chunk in iter(lambda: photo_handle.read(1024 * 1024), b""):
                digest.update(chunk)
        featured_claim = next(
            claim for claim in post["claims"] if claim["claim_text"] == post["featured_fact"]
        )
        output_posts.append({
            "post_id": post["post_id"],
            "photo_asset_id": photo["asset_id"],
            "photo_local_path": photo["local_path"],
            "photo_sha256": digest.hexdigest(),
            "photo_source": {
                "provider": photo["provider"],
                "source_id": photo["source_id"],
                "source_url": photo["source_url"],
                "species_scientific_name": photo["species_scientific_name"],
                "habitat": photo["habitat"],
                "observed_behavior": photo["observed_behavior"],
                "rights_license": photo["rights_license"],
                "rights_holder": photo["rights_holder"],
                "attribution": photo["attribution"],
                "alt_text": photo["alt_text"],
            },
            "beats": post["beats"],
            "selected_hook": post["selected_hook"],
            "featured_fact": post["featured_fact"],
            "facebook_caption": post["selected_hook"] + "\n\n" + "\n\n".join(
                f'{beat["label"]}\n{beat["copy"]}\n[ON-SCREEN TEXT] {beat["on_screen_text"]}'
                for beat in post["beats"]
            ) + f'\n\nPhoto: {photo["attribution"]}\nPhoto source: {photo["source_url"]}\nBiology evidence: {featured_claim["source_title"]} — {featured_claim["evidence_url"]}',
            "unsaturated_angle": post["unsaturated_angle"],
            "facebook_hook_options": post["facebook_hook_options"],
            "claims": post["claims"],
            "human_reviewed": True,
            "publishing_status": "APPROVAL_REQUIRED",
        })
    output_path = os.path.join(root, "educational_photo_posts.json")
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump({
            "manifest_sha256": hashlib.sha256(Path(manifest_real).read_bytes()).hexdigest(),
            "posts": output_posts,
            "publishing_status": "APPROVAL_REQUIRED",
        }, handle, indent=2, ensure_ascii=False)
    return output_path




def validate_wildlife_reels(reels: Iterable[Dict[str, Any]], footage: Iterable[Dict[str, Any]]) -> List[str]:
    """Validate exactly three daily 15-second Reel briefs against approved footage and claims."""
    import re

    errors: List[str] = []
    reels, footage = list(reels), list(footage)
    if len(reels) != 3:
        errors.append("A daily Reel batch must contain exactly three Reels.")
    footage_by_id = {item.get("asset_id"): item for item in footage if isinstance(item, dict)}
    seen_ids = set()
    for index, reel in enumerate(reels, start=1):
        label = str(reel.get("reel_id") or f"Reel {index}")
        reel_id = reel.get("reel_id")
        if not isinstance(reel_id, str) or not reel_id.strip():
            errors.append(f"{label}: reel_id is required.")
        elif reel_id in seen_ids:
            errors.append(f"{label}: duplicate reel_id.")
        else:
            seen_ids.add(reel_id)
        if reel.get("target_duration_seconds") != 15:
            errors.append(f"{label}: target_duration_seconds must be exactly 15.")
        if reel.get("human_reviewed") is not True:
            errors.append(f"{label}: human editorial/species/rights review is required.")
        if reel.get("unsaturated_angle") not in ("A", "B", "C"):
            errors.append(f"{label}: unsaturated_angle must be A, B, or C.")
        hooks = reel.get("facebook_hook_options")
        if not isinstance(hooks, list) or len(hooks) != 3 or not all(isinstance(x, str) and x.strip() for x in hooks):
            errors.append(f"{label}: exactly three non-empty Facebook hook options are required.")
        selected_hook = reel.get("selected_hook")
        if not isinstance(selected_hook, str) or selected_hook not in (hooks if isinstance(hooks, list) else []):
            errors.append(f"{label}: selected_hook must exactly match one approved hook.")
        beats = reel.get("beats")
        if not isinstance(beats, list) or len(beats) != 5:
            errors.append(f"{label}: exactly five ordered beats are required.")
        else:
            errors.extend(f"{label}: {message}" for message in validate_script_structure({
                "beats": beats,
                "unsaturated_angle": reel.get("unsaturated_angle"),
                "facebook_hook_options": hooks,
            }))
            for beat_index, beat in enumerate(beats, start=1):
                if not isinstance(beat, dict):
                    continue
                callouts = beat.get("on_screen_text")
                if isinstance(callouts, str):
                    callout_text = callouts
                elif isinstance(callouts, list):
                    callout_text = " ".join(item for item in callouts if isinstance(item, str))
                else:
                    callout_text = ""
                callout_words = re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)?", callout_text)
                if not 2 <= len(callout_words) <= 4:
                    errors.append(
                        f"{label}: beat {beat_index} on-screen callout must contain 2–4 words."
                    )
        narration = " ".join(
            str(beat.get("spoken_narration", "")) for beat in beats if isinstance(beat, dict)
        ) if isinstance(beats, list) else ""
        word_count = len(re.findall(r"\b[\w’'-]+\b", narration))
        if not 30 <= word_count <= 40:            errors.append(f"{label}: 15-second Reel narration must contain 30–40 spoken words; found {word_count}.")
        asset_ids = reel.get("footage_asset_ids")
        if not isinstance(asset_ids, list) or not asset_ids:
            errors.append(f"{label}: at least one approved footage_asset_id is required.")
        else:
            valid_asset_ids = [item for item in asset_ids if isinstance(item, str) and item.strip()]
            if len(valid_asset_ids) != len(asset_ids):
                errors.append(f"{label}: footage_asset_ids must contain non-empty text IDs.")
            if len(valid_asset_ids) != len(set(valid_asset_ids)):
                errors.append(f"{label}: a footage asset cannot be repeated within the same Reel.")
            for asset_id in valid_asset_ids:
                if asset_id not in footage_by_id:
                    errors.append(f"{label}: footage asset '{asset_id}' is not in the approved footage manifest.")
        claims = reel.get("claims")
        if not isinstance(claims, list):
            errors.append(f"{label}: claims must be a list.")
        else:
            errors.extend(f"{label}: {message}" for message in validate_claim_records(claims))
        caption = reel.get("facebook_caption")
        if not isinstance(caption, str) or not caption.strip():
            errors.append(f"{label}: facebook_caption is required.")
        elif selected_hook and not caption.startswith(selected_hook):
            errors.append(f"{label}: Facebook caption must start with the selected approved hook.")
    return errors


def _stream_sha256(path: str) -> str:
    import hashlib
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()

def probe_video_file(path: str) -> Dict[str, Any]:
    """Read actual video duration and dimensions; metadata alone is never trusted."""
    import json
    import subprocess

    result = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration:stream=codec_type,width,height",
            "-of", "json", path,
        ],
        check=True, capture_output=True, text=True,
    )
    payload = json.loads(result.stdout)
    stream = next(
        (item for item in payload.get("streams", [])
         if item.get("codec_type") == "video" and item.get("width") and item.get("height")),
        None,
    )
    if stream is None:
        raise ValueError("no readable video stream")
    duration = float(payload.get("format", {}).get("duration", 0))
    if duration <= 0:
        raise ValueError("video duration is missing or zero")
    return {
        "duration_seconds": duration,
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "has_audio": any(item.get("codec_type") == "audio" for item in payload.get("streams", [])),
    }


def validate_video_file(path: str, record: Dict[str, Any]) -> Dict[str, Any]:
    """Fail closed when actual media does not match the reviewed footage manifest."""
    label = str(record.get("asset_id") or "wildlife clip")
    actual = probe_video_file(path)
    declared_duration = float(record.get("duration_seconds", 0))
    if abs(actual["duration_seconds"] - declared_duration) > 1.0:
        raise ValueError(f"{label}: actual video duration differs from the manifest.")
    for dimension in ("width", "height"):
        if actual[dimension] != int(record.get(dimension, 0)):
            raise ValueError(f"{label}: actual video {dimension} differs from the manifest.")
    return actual

def assemble_wildlife_documentary_video(
    documentary_package_path: str, project_root: str, output_path: str
) -> str:
    """Assemble the script's 480-second timeline from its explicitly mapped source in-points.

    Produces a silent 16:9 video track only. Narration, captions, final editorial
    approval, and publishing remain separate pipeline stages.
    """
    import json
    import os
    import subprocess

    root = os.path.realpath(project_root)
    package_real = os.path.realpath(documentary_package_path)
    output_real = os.path.realpath(output_path)
    if os.path.commonpath([root, package_real]) != root:
        raise ValueError("Documentary package must be inside the project workspace.")
    if os.path.commonpath([root, output_real]) != root:
        raise ValueError("Documentary output must be inside the project workspace.")
    concat_path = os.path.join(root, "wildlife_documentary_concat.txt")
    receipt_path = os.path.join(root, "wildlife_assembly_receipt.json")
    if output_real == package_real:
        raise ValueError("Documentary output must not overwrite the validated package.")
    for protected_path, label in (
        (output_real, "documentary output"),
        (concat_path, "concat manifest"),
        (receipt_path, "assembly receipt"),
    ):
        if os.path.lexists(protected_path):
            raise FileExistsError(f"Refusing to overwrite existing {label}: {protected_path}")
    if not os.path.isfile(package_real):
        raise FileNotFoundError("Validated documentary package is missing.")
    with open(package_real, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    documentaries = payload.get("documentaries")
    if not isinstance(documentaries, list) or len(documentaries) != 1:
        raise ValueError("Exactly one validated documentary package is required.")
    documentary = documentaries[0]
    if documentary.get("target_duration_seconds") != 480 or documentary.get("aspect_ratio") != "16:9":
        raise ValueError("Documentary assembly requires an eight-minute 16:9 package.")
    if documentary.get("human_reviewed") is not True or documentary.get("rights_reviewed") is not True:
        raise ValueError("Documentary assembly requires human editorial and rights review.")
    footage = documentary.get("footage")
    timeline = documentary.get("timeline")
    if not isinstance(footage, list) or not footage:
        raise ValueError("Documentary package contains no selected source footage.")
    if not isinstance(timeline, list) or not timeline:
        raise ValueError("Documentary package has no script-to-footage timeline mapping.")
    segment_paths = [
        os.path.join(root, f"wildlife_documentary_segment_{index:03d}.mp4")
        for index in range(1, len(timeline) + 1)
    ]
    protected_outputs = {os.path.realpath(path) for path in
                         [package_real, output_real, concat_path, receipt_path, *segment_paths]}
    if len(protected_outputs) != 4 + len(segment_paths):
        raise ValueError("Documentary generated paths must be distinct from each other and the package.")
    for segment_path in segment_paths:
        if os.path.lexists(segment_path):
            raise FileExistsError(f"Refusing to overwrite existing documentary segment: {segment_path}")
    assets_by_id = {}
    approved = []
    actual_by_id = {}
    for asset in footage:
        if not isinstance(asset, dict):
            raise ValueError("Documentary package contains a malformed footage record.")
        asset_id = asset.get("asset_id")
        if not isinstance(asset_id, str) or not asset_id or asset_id in assets_by_id:
            raise ValueError("Documentary package contains malformed or repeated footage assets.")
        relative_path = asset.get("local_path")
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise ValueError(f"Selected documentary footage '{asset_id}' has no local path.")
        source_path = os.path.realpath(os.path.join(root, relative_path))
        if source_path in protected_outputs:
            raise ValueError(f"Selected source footage '{asset_id}' conflicts with a generated output path.")
        if os.path.commonpath([root, source_path]) != root or not os.path.isfile(source_path):
            raise ValueError(f"Selected documentary footage is missing or outside workspace: {asset_id}.")
        source_digest = _stream_sha256(source_path)
        if source_digest != asset.get("sha256"):
            raise ValueError(f"Selected documentary footage changed after preflight: {asset_id}.")
        actual = validate_video_file(source_path, asset)
        assets_by_id[asset_id] = {
            "record": asset,
            "source_path": source_path,
            "sha256": source_digest,
        }
        actual_by_id[asset_id] = actual
        approved.append({
            "asset_id": asset_id,
            "local_path": relative_path,
            "sha256": source_digest,
            "actual_duration_seconds": actual["duration_seconds"],
        })

    expected_start = 0.0
    source_ranges_by_asset = {}
    segment_records = []
    with open(concat_path, "x", encoding="utf-8") as concat_handle:
        for index, segment in enumerate(timeline, start=1):
            if not isinstance(segment, dict):
                raise ValueError(f"Documentary timeline segment {index} is malformed.")
            start_seconds = float(segment.get("start_seconds", -1))
            duration_seconds = float(segment.get("duration_seconds", 0))
            source_in_seconds = float(segment.get("source_in_seconds", -1))
            asset_id = segment.get("asset_id")
            if abs(start_seconds - expected_start) > 0.001 or duration_seconds <= 0 or source_in_seconds < 0:
                raise ValueError(f"Documentary timeline segment {index} is not contiguous or has invalid timing.")
            if start_seconds + duration_seconds > 480.001:
                raise ValueError("Documentary footage timeline extends beyond 08:00.")
            if asset_id not in assets_by_id:
                raise ValueError(f"Documentary timeline segment {index} references unapproved footage '{asset_id}'.")
            actual = actual_by_id[asset_id]
            if source_in_seconds + duration_seconds > actual["duration_seconds"] + 0.001:
                raise ValueError(f"Documentary timeline segment {index} exceeds source clip '{asset_id}'.")
            source_ranges = source_ranges_by_asset.setdefault(asset_id, [])
            source_end = source_in_seconds + duration_seconds
            if any(source_in_seconds < previous_end and source_end > previous_start
                   for previous_start, previous_end in source_ranges):
                raise ValueError(f"Documentary timeline repeats overlapping source footage from '{asset_id}'.")
            source_ranges.append((source_in_seconds, source_end))
            source_path = assets_by_id[asset_id]["source_path"]
            segment_path = segment_paths[index - 1]
            vf = (
                "scale=1920:1080:force_original_aspect_ratio=decrease,"
                "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1"
            )
            subprocess.run(
                [
                    "ffmpeg", "-n", "-i", source_path,
                    "-ss", f"{source_in_seconds:.3f}", "-t", f"{duration_seconds:.3f}",
                    "-vf", vf, "-r", "24", "-an", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-preset", "fast",
                    "-movflags", "+faststart", segment_path,
                ],
                check=True, capture_output=True,
            )
            absolute_segment = os.path.abspath(segment_path)
            if any(character in absolute_segment for character in ("'", "\n", "\r", "\\")):
                raise ValueError("Rendered segment path contains unsupported concat-manifest characters.")
            concat_handle.write(f"file '{absolute_segment}'\n")
            segment_records.append({
                "start_seconds": start_seconds,
                "duration_seconds": duration_seconds,
                "asset_id": asset_id,
                "source_in_seconds": source_in_seconds,
                "rendered_segment_path": os.path.relpath(segment_path, root),            })
            expected_start += duration_seconds
    if abs(expected_start - 480.0) > 0.001:
        raise ValueError(f"Documentary footage timeline ends at {expected_start:.3f}s, not 480s.")

    subprocess.run(
        [
            "ffmpeg", "-n", "-f", "concat", "-safe", "0", "-i", concat_path,
            "-t", "480", "-r", "24", "-an", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-preset", "fast", "-movflags", "+faststart",
            output_real,
        ],
        check=True, capture_output=True,
    )
    final_media = probe_video_file(output_real)
    if abs(final_media["duration_seconds"] - 480.0) > 0.5:
        raise ValueError(
            f"Assembled documentary video is {final_media['duration_seconds']:.3f} seconds; exactly 480 seconds are required."
        )
    if final_media["width"] != 1920 or final_media["height"] != 1080:
        raise ValueError("Assembled documentary video is not 1920x1080.")
    receipt = {
        "documentary_id": documentary.get("documentary_id"),
        "package_sha256": _stream_sha256(package_real),
        "manifest_sha256": documentary.get("manifest_sha256"),
        "script_sha256": documentary.get("script_sha256"),
        "approved_assets": approved,
        "timeline_segments": segment_records,
        "assembled_video_path": os.path.relpath(output_real, root),
        "assembled_video_sha256": _stream_sha256(output_real),
        "actual_duration_seconds": final_media["duration_seconds"],
        "width": final_media["width"],
        "height": final_media["height"],
        "frame_rate": "24",
        "narration_muxed": False,
        "rendering_status": "VIDEO_TRACK_READY_FOR_NARRATION",
        "publishing_status": "APPROVAL_REQUIRED",
    }
    with open(receipt_path, "x", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=2, ensure_ascii=False)
    return receipt_path

def prepare_wildlife_reel_package(manifest_path: str, project_root: str) -> str:
    """Create a rights/evidence-traceable, approval-only package for three daily 15-second Reels."""
    import hashlib
    import json
    import os
    from pathlib import Path

    root = os.path.realpath(project_root)
    manifest_real = os.path.realpath(manifest_path)
    if os.path.commonpath([root, manifest_real]) != root:
        raise ValueError("Wildlife Reel manifest must be inside the project workspace.")
    if not os.path.isfile(manifest_real):
        raise FileNotFoundError("Wildlife Reel manifest is missing.")
    with open(manifest_real, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    footage = manifest.get("footage", [])
    reels = manifest.get("reels", [])
    errors = validate_footage_records(footage)
    errors.extend(validate_wildlife_reels(reels, footage))
    if errors:
        raise ValueError("Wildlife Reel preflight failed: " + " | ".join(errors))

    footage_by_id = {item["asset_id"]: item for item in footage}
    prepared = []
    for reel in reels:
        selected_assets = []
        for asset_id in reel["footage_asset_ids"]:
            asset = footage_by_id[asset_id]
            media_path = os.path.realpath(os.path.join(root, asset["local_path"]))
            if os.path.commonpath([root, media_path]) != root or not os.path.isfile(media_path):
                raise ValueError(f"{reel['reel_id']}: approved source clip is missing or outside the workspace.")
            try:
                validate_video_file(media_path, asset)
            except Exception as exc:
                raise ValueError(f"{reel['reel_id']}: source media validation failed ({exc}).") from exc
            selected_assets.append({
                "asset_id": asset_id,
                "local_path": asset["local_path"],
                "sha256": _stream_sha256(media_path),
                "source_url": asset["source_url"],
                "provider": asset["provider"],
                "source_id": asset["source_id"],
                "species_scientific_name": asset["species_scientific_name"],
                "habitat": asset["habitat"],
                "observed_behavior": asset["observed_behavior"],
                "rights_license": asset["rights_license"],
                "rights_holder": asset["rights_holder"],
                "attribution": asset["attribution"],
            })
        prepared.append({
            "reel_id": reel["reel_id"],
            "target_duration_seconds": 15,
            "aspect_ratio": "9:16",
            "selected_hook": reel["selected_hook"],
            "facebook_hook_options": reel["facebook_hook_options"],
            "beats": reel["beats"],
            "footage": selected_assets,
            "claims": reel["claims"],
            "facebook_caption": reel["facebook_caption"],
            "unsaturated_angle": reel["unsaturated_angle"],
            "human_reviewed": True,
            "publishing_status": "APPROVAL_REQUIRED",
            "rendering_status": "NOT_RENDERED",
        })
    output_path = os.path.join(root, "wildlife_reel_package.json")
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump({
            "manifest_sha256": hashlib.sha256(Path(manifest_real).read_bytes()).hexdigest(),
            "reels": prepared,
            "publishing_status": "APPROVAL_REQUIRED",
        }, handle, indent=2, ensure_ascii=False)
    return output_path


def write_wildlife_approval_queue(project_root: str, photo_package_path: str = None,
                                  reel_package_path: str = None,
                                  documentary_package_path: str = None) -> str:
    """Combine approved-source photo, Reel, and documentary packages into a human approval queue; never publishes."""
    import json
    import os

    root = os.path.realpath(project_root)
    queue_items = []
    for package_path, kind, collection in (
        (photo_package_path, "PHOTO", "posts"),
        (reel_package_path, "REEL", "reels"),
        (documentary_package_path, "DOCUMENTARY", "documentaries"),
    ):
        if not package_path:
            continue
        package_real = os.path.realpath(package_path)
        if os.path.commonpath([root, package_real]) != root or not os.path.isfile(package_real):
            raise ValueError(f"{kind} package is missing or outside the project workspace.")
        with open(package_real, "r", encoding="utf-8") as handle:
            package = json.load(handle)
        for item in package.get(collection, []):
            entry = {
                "content_type": kind,
                "content_id": item.get("post_id") if kind == "PHOTO" else (item.get("reel_id") if kind == "REEL" else item.get("documentary_id")),
                "caption": item.get("facebook_caption"),
                "source_records": item.get("photo_source") if kind == "PHOTO" else item.get("footage"),
                "claims": item.get("claims", []),
                "publishing_status": "APPROVAL_REQUIRED",
                "human_approval_required": True,
            }
            if kind == "PHOTO":
                entry["original_image_path"] = item.get("photo_local_path")
                entry["original_image_sha256"] = item.get("photo_sha256")
                entry["image_output_rule"] = "Original approved photograph only; no overlays, text, filters, crop, collage, or AI image generation."
            elif kind == "REEL":
                entry["target_duration_seconds"] = item.get("target_duration_seconds")
                entry["aspect_ratio"] = item.get("aspect_ratio")
                entry["beats"] = item.get("beats")
                entry["rendering_status"] = item.get("rendering_status")
            else:
                entry["script_path"] = item.get("script_path")
                entry["target_duration_seconds"] = item.get("target_duration_seconds")
                entry["aspect_ratio"] = item.get("aspect_ratio")
                entry["script_sha256"] = item.get("script_sha256")
                entry["timeline_segments"] = item.get("timeline", [])
                entry["rendering_status"] = item.get("rendering_status")
            queue_items.append(entry)
    if not queue_items:
        raise ValueError("No validated photo, Reel, or documentary packages were supplied to the approval queue.")
    output_path = os.path.join(root, "wildlife_approval_queue.json")
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump({
            "queue": queue_items,
            "total_items": len(queue_items),
            "publishing_status": "APPROVAL_REQUIRED",
            "publishing_performed": False,
        }, handle, indent=2, ensure_ascii=False)
    return output_path


def prepare_wildlife_documentary_package(
    manifest_path: str, script_path: str, project_root: str
) -> str:
    """Prepare a weekly 8-minute documentary package from reviewed, rights-cleared source records.

    This is a pre-render package, not an MP4 renderer. It fails closed if the
    script, source evidence, local media, or human review attestations are absent.
    """
    import hashlib
    import json
    import os
    import re
    from pathlib import Path

    root = os.path.realpath(project_root)
    for candidate, label in ((manifest_path, "manifest"), (script_path, "script")):
        candidate_real = os.path.realpath(candidate)
        if os.path.commonpath([root, candidate_real]) != root:
            raise ValueError(f"Wildlife documentary {label} must be inside the project workspace.")
        if not os.path.isfile(candidate_real):
            raise FileNotFoundError(f"Wildlife documentary {label} is missing.")
    with open(manifest_path, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    with open(script_path, "r", encoding="utf-8") as handle:
        script_text = handle.read()

    errors = []
    if manifest.get("human_reviewed") is not True:
        errors.append("Documentary manifest requires human editorial/species review.")
    if manifest.get("rights_reviewed") is not True:
        errors.append("Documentary manifest requires explicit human rights review.")
    if manifest.get("target_duration_seconds", 480) != 480:
        errors.append("Weekly wildlife documentary target must be exactly 480 seconds.")
    if manifest.get("aspect_ratio", "16:9") != "16:9":
        errors.append("Weekly wildlife documentary aspect_ratio must be 16:9.")

    footage = manifest.get("footage", [])
    claims = manifest.get("claims", [])
    errors.extend(validate_footage_records(footage))
    errors.extend(validate_claim_records(claims))
    errors.extend(validate_script_text(script_text, require_asset_mapping=True))

    table_rows = [
        line.strip() for line in script_text.splitlines()
        if line.strip().startswith("|") and line.count("|") >= 3
        and "Timestamp" not in line.split("|")[1]
        and not re.match(r"^\|\s*:?-{3,}", line.strip())
    ]
    narration_parts = []
    row_seconds = []
    for row_number, row in enumerate(table_rows, start=1):
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if len(cells) < 3:
            continue
        timestamp = re.search(r"(\d{1,2}):(\d{2})", cells[0])
        if timestamp:
            row_seconds.append(int(timestamp.group(1)) * 60 + int(timestamp.group(2)))
        narration_parts.append(cells[-1])
    spoken_words = len(re.findall(r"\b[\w’'-]+\b", " ".join(narration_parts)))
    if not 1000 <= spoken_words <= 1200:
        errors.append(
            f"Eight-minute documentary narration must contain 1,000–1,200 spoken words; found {spoken_words}."
        )
    if not row_seconds or row_seconds[0] != 0:
        errors.append("Documentary visual timeline must begin at 00:00.")
    final_rows = []
    for row in table_rows:
        timestamp = re.search(r"(\d{1,2}):(\d{2})", row.split("|")[1] if "|" in row else "")
        if timestamp and int(timestamp.group(1)) * 60 + int(timestamp.group(2)) >= 470:
            final_rows.append(row)
    if not final_rows or not any("BEAT 5" in row for row in final_rows):
        errors.append("The final 10 seconds must contain the labelled BEAT 5 visual/narration rows.")
    if not row_seconds or max(row_seconds) < 470:
        errors.append("Beat 5 must be represented in the final 10 seconds of the 8-minute timeline.")
    if row_seconds and max(row_seconds) > 480:
        errors.append("Documentary timeline cannot extend beyond 08:00.")

    footage_ids = manifest.get("footage_asset_ids")
    footage_by_id = {item.get("asset_id"): item for item in footage if isinstance(item, dict)}
    if not isinstance(footage_ids, list) or not footage_ids:
        errors.append("Documentary manifest must explicitly map footage_asset_ids to the script.")
        footage_ids = []
    if len(set(footage_ids)) != len(footage_ids):
        errors.append("Documentary footage_asset_ids must be unique; do not loop or repeat filler clips.")

    timeline = []
    parsed_rows = []
    for row_number, row in enumerate(table_rows, start=1):
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if len(cells) != 3:
            continue
        timestamp_match = re.fullmatch(r"(\d{1,2}):([0-5]\d)", cells[0])
        asset_match = re.search(r"\[ASSET:\s*([A-Za-z0-9][A-Za-z0-9_.-]*)\s*\]", cells[1], re.IGNORECASE)
        source_match = re.search(r"\[SOURCE IN:\s*(\d{1,2}):([0-5]\d)\s*\]", cells[1], re.IGNORECASE)
        if not timestamp_match or not asset_match or not source_match:
            continue
        start_seconds = int(timestamp_match.group(1)) * 60 + int(timestamp_match.group(2))
        source_in_seconds = int(source_match.group(1)) * 60 + int(source_match.group(2))
        parsed_rows.append({
            "row_number": row_number,
            "start_seconds": start_seconds,
            "asset_id": asset_match.group(1),
            "source_in_seconds": source_in_seconds,
            "visual_cue": cells[1],
            "on_screen_text": re.search(
                r"\[ON-SCREEN TEXT\]\s*\[([^\]]+)\]", cells[1], re.IGNORECASE
            ).group(1) if re.search(
                r"\[ON-SCREEN TEXT\]\s*\[([^\]]+)\]", cells[1], re.IGNORECASE
            ) else "",
            "spoken_narration": cells[2],
        })
    for index, row in enumerate(parsed_rows):
        next_start = (
            parsed_rows[index + 1]["start_seconds"]
            if index + 1 < len(parsed_rows) else 480
        )
        duration_seconds = next_start - row["start_seconds"]
        if duration_seconds <= 0:
            errors.append(f"Documentary timeline row {row['row_number']} has no positive duration.")
            continue
        if row["asset_id"] not in footage_ids:
            errors.append(
                f"Documentary timeline row {row['row_number']} references unselected footage '{row['asset_id']}'."
            )
        timeline.append({
            "start_seconds": row["start_seconds"],
            "duration_seconds": duration_seconds,
            "asset_id": row["asset_id"],
            "source_in_seconds": row["source_in_seconds"],
            "visual_cue": row["visual_cue"],
            "on_screen_text": row["on_screen_text"],
            "spoken_narration": row["spoken_narration"],
        })
    if not timeline or timeline[0]["start_seconds"] != 0:
        errors.append("Documentary footage mapping must begin at 00:00.")
    if timeline and timeline[-1]["start_seconds"] + timeline[-1]["duration_seconds"] != 480:
        errors.append("Documentary footage mapping must end at exactly 08:00.")
    source_ranges_by_asset = {}
    for item in timeline:
        source_start = item["source_in_seconds"]
        source_end = source_start + item["duration_seconds"]
        ranges = source_ranges_by_asset.setdefault(item["asset_id"], [])
        if any(source_start < previous_end and source_end > previous_start
               for previous_start, previous_end in ranges):
            errors.append(
                f"Documentary timeline reuses overlapping source footage from '{item['asset_id']}'."
            )
        ranges.append((source_start, source_end))
    if set(item["asset_id"] for item in timeline) != set(footage_ids):
        errors.append("Every selected footage_asset_id must be mapped to at least one timed visual row, with no unused clips.")

    selected_footage = []
    actual_media_by_id = {}
    for asset_id in footage_ids:
        asset = footage_by_id.get(asset_id)
        if asset is None:
            errors.append(f"Documentary references footage asset '{asset_id}' absent from the manifest.")
            continue
        media_path = os.path.realpath(os.path.join(root, asset.get("local_path", "")))
        if os.path.commonpath([root, media_path]) != root or not os.path.isfile(media_path):
            errors.append(f"Documentary footage '{asset_id}' is missing or outside the workspace.")
            continue
        try:
            actual_media_by_id[asset_id] = validate_video_file(media_path, asset)
        except Exception as exc:
            errors.append(f"Documentary footage '{asset_id}' failed actual media validation ({exc}).")
            continue
        selected_footage.append({
            "asset_id": asset_id,
            "local_path": asset["local_path"],
            "duration_seconds": float(asset.get("duration_seconds", 0)),
            "sha256": _stream_sha256(media_path),
            "provider": asset["provider"],
            "source_id": asset["source_id"],
            "source_url": asset["source_url"],
            "species_scientific_name": asset["species_scientific_name"],
            "habitat": asset["habitat"],
            "observed_behavior": asset["observed_behavior"],
            "rights_license": asset["rights_license"],
            "rights_holder": asset["rights_holder"],
            "attribution": asset["attribution"],
        })
    for item in timeline:
        actual = actual_media_by_id.get(item["asset_id"])
        if actual and item["source_in_seconds"] + item["duration_seconds"] > actual["duration_seconds"] + 0.001:
            errors.append(
                f"Timeline row at {item['start_seconds']}s exceeds the actual duration of footage '{item['asset_id']}'."
            )
    available_seconds = sum(
        actual_media_by_id[item["asset_id"]]["duration_seconds"]
        for item in selected_footage if item["asset_id"] in actual_media_by_id
    )
    if available_seconds < 480:
        errors.append(
            f"Documentary requires at least 480 seconds of distinct approved source footage; found {available_seconds:g} seconds."
        )
    if errors:
        raise ValueError("Wildlife documentary preflight failed: " + " | ".join(errors))

    script_real = os.path.realpath(script_path)
    manifest_real = os.path.realpath(manifest_path)
    package = {
        "documentary_id": manifest.get("documentary_id", Path(root).name),
        "cadence": "WEEKLY",
        "target_duration_seconds": 480,
        "aspect_ratio": "16:9",
        "spoken_word_count": spoken_words,
        "script_path": os.path.relpath(script_real, root),
        "script_sha256": hashlib.sha256(Path(script_real).read_bytes()).hexdigest(),
        "manifest_sha256": hashlib.sha256(Path(manifest_real).read_bytes()).hexdigest(),
        "footage": selected_footage,
        "timeline": timeline,
        "claims": claims,
        "human_reviewed": True,
        "rights_reviewed": True,
        "publishing_status": "APPROVAL_REQUIRED",
        "rendering_status": "NOT_RENDERED",
    }
    output_path = os.path.join(root, "wildlife_documentary_package.json")
    with open(output_path, "w", encoding="utf-8") as handle:
        json.dump({"documentaries": [package], "publishing_status": "APPROVAL_REQUIRED"}, handle, indent=2)
    return output_path
