"""Project-scoped social status.

This fork does not implement direct social-network OAuth or publishing.
Facebook distribution is reserved for Buffer after explicit human approval.
"""
import os
from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
def get_social_status():
    """Report Buffer configuration presence without exposing credentials."""
    return {
        "publishing_platform": "facebook",
        "scheduler": "buffer",
        "buffer_api_key_present": bool(os.getenv("BUFFER_API_KEY")),
        "facebook_channel_id_present": bool(os.getenv("BUFFER_FACEBOOK_CHANNEL_ID")),
        "integration_implemented": False,
        "publishing_enabled": False,
        "approval_required": True,
    }
