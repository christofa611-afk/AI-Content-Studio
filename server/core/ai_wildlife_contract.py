"""Fail-closed contract checks for the AI-generated wildlife project.

These checks validate package shape and declared review gates. They do not
prove that generated pixels are biologically accurate or that claims are true.
Those require source review and human inspection.
"""
from __future__ import annotations

from typing import Any

from server.core.wildlife_evidence import validate_signed_claim_review


AI_RECONSTRUCTION_DISCLOSURE = "AI-generated visual reconstruction"

REQUIRED_BEATS = (
    "BEAT 1: The Cold-Open Clash & Biological Paradox",
    "BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive",
    "BEAT 3: The Escalation / Predator Counter-Move",
    "BEAT 4: The Verifiable Climax & Resolution",
    "BEAT 5: The Ecosystem Loop & Follow Hook",
)


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_evidence(claims: Any, label: str, errors: list[str]) -> None:
    from urllib.parse import urlparse

    if not isinstance(claims, list) or not claims:
        errors.append(f"{label}: at least one sourced factual claim is required.")
        return
    seen: set[str] = set()
    for index, claim in enumerate(claims, 1):
        prefix = str(claim.get("claim_id") or f"claim {index}") if isinstance(claim, dict) else f"claim {index}"
        if not isinstance(claim, dict):
            errors.append(f"{label}: {prefix} must be an object.")
            continue
        for field in ("claim_id", "claim_text", "source_title", "evidence_url"):
            if not _nonempty(claim.get(field)):
                errors.append(f"{label}: {prefix} is missing {field}.")
        url = claim.get("evidence_url")
        if _nonempty(url):
            parsed = urlparse(url.strip())
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                errors.append(f"{label}: {prefix} evidence_url must be HTTP(S).")
        if claim.get("human_source_reviewed") is not True:
            errors.append(f"{label}: {prefix} has not passed human source review.")
        errors.extend(validate_signed_claim_review(claim))
        claim_id = claim.get("claim_id")
        if _nonempty(claim_id):
            if claim_id in seen:
                errors.append(f"{label}: duplicate claim_id {claim_id}.")
            seen.add(claim_id)


def _validate_ai_asset(asset: Any, label: str, errors: list[str]) -> None:
    if not isinstance(asset, dict):
        errors.append(f"{label}: asset must be an object.")
        return
    if asset.get("visual_origin") != "ai_generated":
        errors.append(f"{label}: visual_origin must be ai_generated.")
    disclosure = asset.get("ai_disclosure")
    if not _nonempty(disclosure) or AI_RECONSTRUCTION_DISCLOSURE not in disclosure:
        errors.append(
            f"{label}: AI-generated visual disclosure must include the exact case-sensitive reconstruction phrase."
        )
    caption = asset.get("caption")
    if not _nonempty(caption) or AI_RECONSTRUCTION_DISCLOSURE not in caption:
        errors.append(
            f"{label}: public caption must include the exact case-sensitive AI reconstruction disclosure."
        )
    if asset.get("human_reviewed") is not True:
        errors.append(f"{label}: human visual/species/behaviour review is required.")
    if asset.get("approval_status") != "APPROVAL_REQUIRED":
        errors.append(f"{label}: approval_status must remain APPROVAL_REQUIRED.")
    _valid_evidence(asset.get("claims"), label, errors)


def _validate_five_beats(beats: Any, label: str, errors: list[str]) -> None:
    if not isinstance(beats, list) or len(beats) != 5:
        errors.append(f"{label}: exactly five ordered story beats are required.")
        return
    for index, expected in enumerate(REQUIRED_BEATS):
        beat = beats[index]
        if not isinstance(beat, dict) or beat.get("label") != expected:
            errors.append(f"{label}: beat {index + 1} is missing or out of order.")
            continue
        if not _nonempty(beat.get("copy")):
            errors.append(f"{label}: beat {index + 1} requires copy.")
        if not _nonempty(beat.get("visual_direction")):
            errors.append(f"{label}: beat {index + 1} requires a specific visual direction.")


def _contains_youtube_key(value: Any) -> bool:
    if isinstance(value, dict):
        return any(
            str(key).casefold() == "youtube" or _contains_youtube_key(child)
            for key, child in value.items()
        )
    if isinstance(value, list):
        return any(_contains_youtube_key(item) for item in value)
    return False


def validate_ai_wildlife_batch(batch: Any) -> list[str]:
    """Validate the exact daily/weekly deliverable contract without publishing."""
    errors: list[str] = []
    if not isinstance(batch, dict):
        return ["Production batch must be an object."]
    if _contains_youtube_key(batch):
        errors.append("YouTube fields/workflows are prohibited for this project.")
    if batch.get("publishing_platform") != "facebook":
        errors.append("publishing_platform must be facebook.")
    if batch.get("scheduler") != "buffer":
        errors.append("scheduler must be buffer.")

    reels = batch.get("daily_reels")
    if not isinstance(reels, list) or len(reels) != 3:
        errors.append("Each daily batch must contain exactly three Reels.")
        reels = []
    seen_reel_ids: set[str] = set()
    for index, reel in enumerate(reels, 1):
        label = str(reel.get("reel_id") or f"Reel {index}") if isinstance(reel, dict) else f"Reel {index}"
        if not isinstance(reel, dict):
            errors.append(f"{label}: Reel must be an object.")
            continue
        reel_id = reel.get("reel_id")
        if not _nonempty(reel_id) or reel_id in seen_reel_ids:
            errors.append(f"{label}: reel_id must be present and unique.")
        elif _nonempty(reel_id):
            seen_reel_ids.add(reel_id)
        if reel.get("target_duration_seconds") != 15:
            errors.append(f"{label}: target duration must be 15 seconds.")
        if reel.get("aspect_ratio") != "9:16":
            errors.append(f"{label}: aspect_ratio must be 9:16.")
        words = reel.get("spoken_word_count")
        if isinstance(words, bool) or not isinstance(words, int) or not 30 <= words <= 40:
            errors.append(f"{label}: spoken_word_count must be between 30 and 40.")
        if reel.get("unsaturated_angle") not in ("A", "B", "C"):
            errors.append(f"{label}: Unsaturated Angle A, B, or C is required.")
        hooks = reel.get("facebook_hooks")
        if not isinstance(hooks, list) or len(hooks) != 3 or not all(_nonempty(item) for item in hooks):
            errors.append(f"{label}: exactly three Facebook hooks are required.")
        _validate_ai_asset(reel, label, errors)
        _validate_five_beats(reel.get("beats"), label, errors)

    images = batch.get("daily_image_posts")
    if not isinstance(images, list) or len(images) != 2:
        errors.append("Each daily batch must contain exactly two educational image posts.")
        images = []
    seen_image_ids: set[str] = set()
    for index, post in enumerate(images, 1):
        label = str(post.get("post_id") or f"Image post {index}") if isinstance(post, dict) else f"Image post {index}"
        if not isinstance(post, dict):
            errors.append(f"{label}: image post must be an object.")
            continue
        post_id = post.get("post_id")
        if not _nonempty(post_id) or post_id in seen_image_ids:
            errors.append(f"{label}: post_id must be present and unique.")
        elif _nonempty(post_id):
            seen_image_ids.add(post_id)
        if not _nonempty(post.get("educational_text")):
            errors.append(f"{label}: educational_text is required.")
        if not _nonempty(post.get("caption")):
            errors.append(f"{label}: Facebook caption is required.")
        if post.get("unsaturated_angle") not in ("A", "B", "C"):
            errors.append(f"{label}: Unsaturated Angle A, B, or C is required.")
        hooks = post.get("facebook_hooks")
        if not isinstance(hooks, list) or len(hooks) != 3 or not all(_nonempty(item) for item in hooks):
            errors.append(f"{label}: exactly three Facebook hooks are required.")
        _validate_ai_asset(post, label, errors)

    documentary = batch.get("weekly_documentary")
    if not isinstance(documentary, dict):
        errors.append("Exactly one weekly documentary package is required.")
    else:
        if documentary.get("target_duration_seconds") != 480:
            errors.append("Weekly documentary target duration must be 480 seconds.")
        if documentary.get("aspect_ratio") != "16:9":
            errors.append("Weekly documentary aspect_ratio must be 16:9.")
        if documentary.get("unsaturated_angle") not in ("A", "B", "C"):
            errors.append("Weekly documentary requires Unsaturated Angle A, B, or C.")
        hooks = documentary.get("facebook_hooks")
        if not isinstance(hooks, list) or len(hooks) != 3 or not all(_nonempty(item) for item in hooks):
            errors.append("Weekly documentary requires exactly three Facebook hooks.")
        _validate_ai_asset(documentary, "Weekly documentary", errors)
        _validate_five_beats(documentary.get("beats"), "Weekly documentary", errors)

    if batch.get("human_approval") != "REQUIRED":
        errors.append("Human approval must remain REQUIRED before Buffer scheduling.")
    if batch.get("drive_archive_policy") != "KEEP_APPROVED_MASTER":
        errors.append("Approved final masters must be retained in Google Drive.")
    if batch.get("cleanup_policy") != "AFTER_DRIVE_AND_FACEBOOK_VERIFICATION":
        errors.append("Temporary cleanup must wait for verified Drive archive and Facebook publication.")
    return errors
