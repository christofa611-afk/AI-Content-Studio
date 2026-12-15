"""Authenticated API routes for Meta Page publishing.

Publishing is deliberately opt-in per request. This router never schedules or
publishes content autonomously, and it never claims that a comment was pinned.
"""
from pathlib import Path
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from server.core.meta_pages import (
    MetaPagesClient, MetaConfigurationError, MetaAPIError,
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


def _client():
    try:
        return MetaPagesClient()
    except MetaConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/reels")
def publish_reel(req: ReelRequest):
    try:
        result = _client().publish_reel(req.video_path, req.caption, ai_generated=True)
        post_id = result.get("post_id")
        comment_id = None
        if post_id:
            comment = build_affiliate_comment(req.affiliate_key, req.recommendation)
            comment_id = _client().create_affiliate_comment(str(post_id), comment)
        return {
            **result,
            "affiliate_comment_id": comment_id,
            "comment_pinned": False,
            "pin_status": "manual_action_required; no supported pin-comment API operation verified",
        }
    except (ValueError, MetaConfigurationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MetaAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/images")
def publish_image(req: ImageRequest):
    try:
        client = _client()
        result = client.publish_image(req.image_path, req.caption)
        post_id = result.get("post_id") or result.get("id")
        comment_id = None
        if post_id:
            comment = build_affiliate_comment(req.affiliate_key, req.recommendation)
            comment_id = client.create_affiliate_comment(str(post_id), comment)
        return {
            "post_id": post_id,
            "success": bool(post_id),
            "affiliate_comment_id": comment_id,
            "comment_pinned": False,
            "pin_status": "manual_action_required; no supported pin-comment API operation verified",
        }
    except (ValueError, MetaConfigurationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MetaAPIError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
