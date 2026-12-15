"""Project-scoped social status.

Facebook distribution uses Buffer only. The app does not expose direct social
network OAuth or publishing endpoints.
"""
import os
from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def get_social_status():
    """Report Buffer configuration presence without exposing credentials."""
    api_key_present = bool(os.getenv("BUFFER_API_KEY"))
    organization_id_present = bool(os.getenv("BUFFER_ORGANIZATION_ID"))
    channel_id_present = bool(os.getenv("BUFFER_FACEBOOK_CHANNEL_ID"))
    return {
        "publishing_platform": "facebook",
        "scheduler": "buffer",
        "buffer_client_available": True,
        "buffer_api_key_present": api_key_present,
        "buffer_organization_id_present": organization_id_present,
        "facebook_channel_id_present": channel_id_present,
        "draft_credentials_present": api_key_present and organization_id_present and channel_id_present,
        "live_connection_verified": False,
        "scheduled_publishing_enabled": False,
        "publishing_enabled": False,
        "approval_required": True,
        "drive_archive_verification_available": False,
    }
