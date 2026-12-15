"""Non-destructive 30-day temporary-render retention policy."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

RETENTION_DAYS = 30


@dataclass(frozen=True)
class RetentionDecision:
    eligible: bool
    reason: str
    due_at: datetime | None = None


def _parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def evaluate_temporary_render_retention(
    record: dict[str, Any], *, now: datetime | None = None
) -> RetentionDecision:
    """Determine eligibility only; never delete or mutate anything.

    The clock starts at confirmed Facebook publication. Both successful
    publication and independently verified Drive archival are mandatory.
    The permanent Drive master is never a deletion target.
    """
    if not isinstance(record, dict):
        return RetentionDecision(False, "A valid publication record is required.")
    if record.get("human_approved") is not True:
        return RetentionDecision(False, "Human approval is not verified.")
    if record.get("facebook_published") is not True or not record.get("facebook_post_id"):
        return RetentionDecision(False, "Successful Facebook publication is not verified.")
    if record.get("drive_archive_verified") is not True or not record.get("drive_file_id"):
        return RetentionDecision(False, "Google Drive archival is not verified.")
    if record.get("target") != "temporary_editor_render" or record.get("permanent_master") is True:
        return RetentionDecision(False, "Only temporary editor renders may be considered.")
    if not record.get("temporary_asset_id"):
        return RetentionDecision(False, "The temporary editor asset ID is missing.")

    published_at = _parse_timestamp(record.get("facebook_published_at"))
    if published_at is None:
        return RetentionDecision(False, "A timezone-aware confirmed publication timestamp is required.")
    due_at = published_at + timedelta(days=RETENTION_DAYS)
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        return RetentionDecision(False, "The evaluation time must include a timezone.")
    if current.astimezone(timezone.utc) < due_at:
        return RetentionDecision(False, "The 30-day retention period has not elapsed.", due_at)
    return RetentionDecision(
        True, "Eligible for provider-specific deletion review; no deletion has been performed.", due_at
    )
