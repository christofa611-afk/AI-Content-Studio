"""Deterministic pre-assembly checks for wildlife footage and factual claims.

This module validates the completeness and internal consistency of supplied
source records. It does NOT identify animals in pixels or independently prove
that a source supports a biological claim; those require human/source review.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List
from urllib.parse import urlparse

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
        for field in ("duration_seconds", "width", "height"):
            value = record.get(field)
            if value is not None:
                try:
                    if float(value) <= 0:
                        errors.append(f"{label}: '{field}' must be greater than zero.")
                except (TypeError, ValueError):
                    errors.append(f"{label}: '{field}' must be numeric.")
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
        if not beat.get("spoken_narration", "").strip():
            errors.append(f"Beat {index + 1} has no spoken narration.")
        if not beat.get("visual_cues"):
            errors.append(f"Beat {index + 1} has no visual cues.")
        if not beat.get("on_screen_text"):
            errors.append(f"Beat {index + 1} has no on-screen text.")
    angle = script.get("unsaturated_angle")
    if angle not in ("A", "B", "C"):
        errors.append("Script must explicitly identify unsaturated_angle as A, B, or C.")
    hooks = script.get("facebook_hook_options")
    if not isinstance(hooks, list) or len(hooks) != 3 or not all(
        isinstance(item, str) and item.strip() for item in hooks
    ):
        errors.append("Script must include exactly three non-empty Facebook title/thumbnail hooks.")
    return errors



def validate_script_text(script_text: str) -> List[str]:
    """Validate the required five-beat script headings and production layout."""
    import re

    if not isinstance(script_text, str) or not script_text.strip():
        return ["Wildlife script is empty."]
    errors: List[str] = []
    positions = []
    for label in REQUIRED_BEATS:
        position = script_text.find(label)
        if position < 0:
            errors.append(f"Script is missing required heading: '{label}'.")
        else:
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
    if not re.search(r"\|\s*Timestamp\s*\|", script_text, re.IGNORECASE):
        errors.append("Script must use the required three-column Timestamp table.")
    if not re.search(r"\[VISUAL CUE\]", script_text, re.IGNORECASE):
        errors.append("Script must include [VISUAL CUE] directions.")
    if not re.search(r"\[ON-SCREEN TEXT\]", script_text, re.IGNORECASE):
        errors.append("Script must include [ON-SCREEN TEXT] callouts.")

    table_rows = [
        line.strip() for line in script_text.splitlines()
        if line.strip().startswith("|") and line.count("|") >= 3
    ]
    data_rows = [
        line for line in table_rows
        if not re.match(r"^\|\s*:?-{3,}", line)
        and "Timestamp" not in line.split("|")[1]
    ]
    if not data_rows:
        errors.append("Script must contain timestamped narration rows, not only a table header.")
    else:
        row_times = []
        for row_number, row in enumerate(data_rows, start=1):
            if not re.search(r"\[VISUAL CUE\]", row, re.IGNORECASE):
                errors.append(f"Table row {row_number} is missing its [VISUAL CUE].")
            callout = re.search(r"\[ON-SCREEN TEXT\]\s*\[([^\]]+)\]", row, re.IGNORECASE)
            if not callout:
                errors.append(f"Table row {row_number} must include a bracketed [ON-SCREEN TEXT] 2–4 word hook.")
            else:
                callout_words = re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)?", callout.group(1))
                if not 2 <= len(callout_words) <= 4:
                    errors.append(f"Table row {row_number} on-screen hook must contain 2–4 words.")
            first_cell = row.split("|")[1]
            timestamp = re.search(r"(\d{1,2}):(\d{2})", first_cell)
            if not timestamp:
                errors.append(f"Table row {row_number} is missing a valid mm:ss timestamp.")
            else:
                row_times.append(int(timestamp.group(1)) * 60 + int(timestamp.group(2)))
        for previous, current in zip(row_times, row_times[1:]):
            interval = current - previous
            if interval < 3 or interval > 5:
                errors.append("Visual/timestamp rows must change every 3–5 seconds.")
                break
    return errors


def validate_production_package(package: Dict[str, Any]) -> List[str]:
    """Aggregate preflight blockers before footage can enter assembly."""
    errors: List[str] = []
    errors.extend(validate_footage_records(package.get("footage", [])))
    errors.extend(validate_claim_records(package.get("claims", [])))
    errors.extend(validate_script_structure(package.get("script", {})))
    return errors
