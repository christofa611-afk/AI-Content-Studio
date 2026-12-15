"""Authenticated API routes for Meta Page publishing.

Publishing is deliberately opt-in per request. This router never schedules or
publishes content autonomously, and it never claims that a comment was pinned.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from server.core.meta_pages import (
    MetaPagesClient,
    MetaConfigurationError,
    MetaAPIError,
    build_affiliate_comment,
)

router = APIRouter()


class ReelRequest(BaseModel):
    video_path: str
    caption: str = Field(min_length=1, max_length=5000)
    affiliate_key: str
    recommendation: str = Field(min_length=1, max_length=240)


class ImageRequest(BaseModel):
    image_path: str
    caption: str = Field(min_length=1, max_length=5000)
    affiliate_key: str
    recommendation: str = Field(min_length=1, max_length=240)


def _client() -> MetaPagesClient:
    try:
        return MetaPagesClient()
    except MetaConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


def _comment_result(client: MetaPagesClient, post_id: str, comment: str) -> dict:
    """Report comment failure without making a caller think publishing failed."""
    try:
        comment_id = client.create_affiliate_comment(post_id, comment)
        return {"affiliate_comment_id": comment_id, "affiliate_comment_created": True}
    except (MetaAPIError, ValueError):
        # The post already exists. Returning a partial-success response prevents a
        # blind retry from publishing a duplicate post.
        return {
            "affiliate_comment_id": None,
            "affiliate_comment_created": False,
            "affiliate_comment_error": "Post published, but the affiliate comment could not be created.",
        }


def _pin_status() -> dict:
    return {
        "comment_pinned": False,
        "pin_status": "manual_action_required; no supported pin-comment API operation verified",
    }


@router.post("/reels")
def publish_reel(req: ReelRequest):
    try:
        # Validate the affiliate choice before any irreversible publishing request.
        comment = build_affiliate_comment(req.affiliate_key, req.recommendation)
        client = _client()
        result = client.publish_reel(req.video_path, req.caption, ai_generated=True)
        post_id = result.get("post_id")
        if result.get("success") is not True or not post_id:
            raise MetaAPIError("Meta did not confirm successful Reel publication with a post ID.")
        comment_result = _comment_result(client, str(post_id), comment)
        return {
            **result,
            **comment_result,
            **_pin_status(),
        }
    except (ValueError, MetaConfigurationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MetaAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/images")
def publish_image(req: ImageRequest):
    try:
        # Validate the affiliate choice before any irreversible publishing request.
        comment = build_affiliate_comment(req.affiliate_key, req.recommendation)
        client = _client()
        result = client.publish_image(req.image_path, req.caption)
        post_id = result.get("post_id") or result.get("id")
        if not post_id:
            raise MetaAPIError("Meta did not confirm successful image publication with a post ID.")
        comment_result = _comment_result(client, str(post_id), comment)
        return {
            "post_id": post_id,
            "success": True,
            **comment_result,
            **_pin_status(),
        }
    except (ValueError, MetaConfigurationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MetaAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
