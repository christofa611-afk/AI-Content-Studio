"""HMAC-backed, fail-closed validation for human-reviewed wildlife claims."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from datetime import date, datetime
from typing import Any

ALLOWED_SOURCE_CLASSES = frozenset({
    "peer_reviewed", "government", "university", "museum",
    "conservation_organization",
})
SIGNED_FIELDS = (
    "claim_id", "claim_text", "source_class", "source_title",
    "evidence_url", "source_excerpt", "accessed_date",
)


def _canonical_payload(claim: dict[str, Any], reviewer_id: str, reviewed_at: str) -> bytes:
    payload = {field: claim.get(field) for field in SIGNED_FIELDS}
    payload["supports_claim"] = claim.get("supports_claim")
    payload["reviewer_id"] = reviewer_id
    payload["reviewed_at"] = reviewed_at
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def create_review_signature(
    claim: dict[str, Any], reviewer_id: str, reviewed_at: str, secret: str
) -> str:
    """Create a signature for controlled tests or a trusted review service."""
    if not isinstance(secret, str) or len(secret.encode("utf-8")) < 32:
        raise ValueError("HMAC secret must contain at least 32 UTF-8 bytes.")
    return hmac.new(
        secret.encode("utf-8"),
        _canonical_payload(claim, reviewer_id, reviewed_at),
        hashlib.sha256,
    ).hexdigest()


def validate_signed_claim_review(claim: Any, secret: str | None = None) -> list[str]:
    """Validate evidence metadata and a keyed, tamper-evident human review record."""
    errors: list[str] = []
    if not isinstance(claim, dict):
        return ["claim must be an object."]
    label = str(claim.get("claim_id") or "claim")
    for field in SIGNED_FIELDS:
        value = claim.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{label}: signed evidence is missing {field}.")
    if claim.get("source_class") not in ALLOWED_SOURCE_CLASSES:
        errors.append(f"{label}: source_class is not an approved evidence class.")
    accessed = claim.get("accessed_date")
    if isinstance(accessed, str) and accessed.strip():
        try:
            date.fromisoformat(accessed)
        except ValueError:
            errors.append(f"{label}: accessed_date must be an ISO date.")
    if claim.get("supports_claim") is not True:
        errors.append(f"{label}: source support has not been explicitly confirmed.")
    review = claim.get("review_record")
    if not isinstance(review, dict):
        errors.append(f"{label}: signed human source-review record is required.")
        return errors
    reviewer_id = review.get("reviewer_id")
    reviewed_at = review.get("reviewed_at")
    signature = review.get("signature")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip():
        errors.append(f"{label}: review_record.reviewer_id is required.")
    if not isinstance(reviewed_at, str) or not reviewed_at.strip():
        errors.append(f"{label}: review_record.reviewed_at is required.")
    else:
        try:
            parsed = datetime.fromisoformat(reviewed_at.replace("Z", "+00:00"))
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                errors.append(f"{label}: reviewed_at must include a timezone.")
        except ValueError:
            errors.append(f"{label}: reviewed_at must be an ISO timestamp.")
    if not isinstance(signature, str) or not re.fullmatch(r"[0-9a-f]{64}", signature):
        errors.append(f"{label}: review_record.signature must be a SHA-256 HMAC hex digest.")
    key = secret if secret is not None else os.getenv("WILDLIFE_EVIDENCE_HMAC_KEY", "")
    if not isinstance(key, str) or len(key.encode("utf-8")) < 32:
        errors.append("WILDLIFE_EVIDENCE_HMAC_KEY is not configured with at least 32 bytes.")
    elif (
        isinstance(reviewer_id, str) and reviewer_id.strip()
        and isinstance(reviewed_at, str) and reviewed_at.strip()
        and isinstance(signature, str) and re.fullmatch(r"[0-9a-f]{64}", signature)
        and not any("signed evidence is missing" in item for item in errors)
        and claim.get("source_class") in ALLOWED_SOURCE_CLASSES
        and claim.get("supports_claim") is True
    ):
        expected = hmac.new(
            key.encode("utf-8"),
            _canonical_payload(claim, reviewer_id, reviewed_at),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, signature):
            errors.append(f"{label}: human source-review signature is invalid or evidence was altered.")
    return errors
