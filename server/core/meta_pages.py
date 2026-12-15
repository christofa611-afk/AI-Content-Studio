"""Minimal, fail-closed Meta Pages publishing client for Nature Frontiers SA.

No SDK, paid provider, or automatic billing is introduced. Credentials are supplied
only through environment variables and are never returned by API responses.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests


GRAPH_VERSION = os.getenv("META_GRAPH_VERSION", "v27.0")
GRAPH_ROOT = f"https://graph.facebook.com/{GRAPH_VERSION}"


class MetaConfigurationError(RuntimeError):
    pass


class MetaAPIError(RuntimeError):
    pass


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise MetaConfigurationError(f"Missing required setting: {name}")
    return value

def _media_file(path_value: str) -> Path:
    """Resolve a media file and confine it to the application's media directories."""
    if not isinstance(path_value, str) or not path_value.strip():
        raise ValueError("A media file path is required.")
    candidate = Path(path_value).expanduser()
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    try:
        path = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError("Media file does not exist or cannot be accessed.") from exc

    allowed_roots = [
        (Path.cwd() / name).resolve()
        for name in ("outputs", "assets", "workspace", "agent_workspace", "videofx_outputs")
    ]
    if not any(path.is_relative_to(root) for root in allowed_roots):
        raise ValueError("Media files must be inside an approved application media directory.")
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Media file is missing or empty.")
    return path


def _affiliate_links() -> dict[str, str]:
    # Allowlisted campaign URLs; do not accept arbitrary destinations from clients.
    return {
        "sabi-sands": "https://safari.com/sabi-sand?a=GM26",
        "kruger": "https://safari.com/kruger-national-park?a=GM26",
        "serengeti": "https://safari.com/destinations/serengeti?a=GM26",
        "singita-boulders": "https://safari.com/singita-boulders?a=GM26",
        "londolozi": "https://safari.com/safaris/4-day-londolozi-varty-camp-fly-in-safari?a=GM26",
        "wild-animals-book": "https://selar.com/s8555vcbzj",
        "wild-secrets": "https://selar.com/m/kehinde-ajiboye3108854",
        "animal-flashcards": "https://selar.com/416kj17z11",
        "animal-coloring-book": "https://selar.com/wb0hxfnk26",
    }


def build_affiliate_comment(key: str, recommendation: str) -> str:
    links = _affiliate_links()
    if key not in links:
        raise ValueError("Unknown affiliate recommendation key.")
    if not recommendation.strip() or len(recommendation) > 240:
        raise ValueError("Recommendation must be 1–240 characters.")
    return (
        f"🦁 {recommendation.strip()}\n\n"
        f"Affiliate link: {links[key]}\n"
        "Disclosure: This is an affiliate link. Nature Frontiers SA may earn a "
        "commission if you make a purchase, at no additional cost to you."
    )


class MetaPagesClient:
    def __init__(self, session: requests.Session | None = None):
        self.page_id = _required_env("META_PAGE_ID")
        if not self.page_id.isdigit():
            raise MetaConfigurationError("META_PAGE_ID must be numeric.")
        self.access_token = _required_env("META_PAGE_ACCESS_TOKEN")
        self.session = session or requests.Session()

    def _post(self, *args: Any, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("allow_redirects", False)
        try:
            return self.session.post(*args, **kwargs)
        except requests.RequestException as exc:
            # Never expose request URLs, headers, or credential-bearing request data.
            raise MetaAPIError("Meta API request could not be completed.") from exc

    def _check(self, response: requests.Response) -> dict[str, Any]:
        try:
            data = response.json()
        except ValueError as exc:
            raise MetaAPIError("Meta returned a non-JSON response.") from exc
        if not isinstance(data, dict):
            raise MetaAPIError("Meta returned an invalid response.")
        if response.status_code >= 400 or "error" in data:
            error = data.get("error", {})
            message = str(error.get("message", "unknown error"))[:300]
            if self.access_token:
                message = message.replace(self.access_token, "[redacted]")
            raise MetaAPIError(
                f"Meta API request failed ({response.status_code}): {message}"
            )
        return data

    def publish_reel(self, video_path: str, caption: str, ai_generated: bool = True) -> dict[str, Any]:
        path = _media_file(video_path)
        if not caption.strip() or "ai-generated" not in caption.lower():
            raise ValueError("Caption must contain an explicit AI-generated disclosure.")

        start = self._post(
            f"{GRAPH_ROOT}/{self.page_id}/video_reels",
            data={"upload_phase": "start", "access_token": self.access_token},
            timeout=30,
        )
        started = self._check(start)
        video_id = str(started.get("video_id", ""))
        upload_url = started.get("upload_url")
        if not video_id or not upload_url:
            raise MetaAPIError("Meta did not return a Reel upload session.")
        try:
            parsed = urlparse(upload_url)
            valid_upload_url = (
                parsed.scheme == "https"
                and parsed.hostname in {"rupload.facebook.com", "graph.facebook.com"}
                and parsed.username is None
                and parsed.password is None
                and parsed.port in (None, 443)
            )
        except (TypeError, ValueError):
            valid_upload_url = False
        if not valid_upload_url:
            raise MetaAPIError("Meta returned an unexpected upload URL.")

        with path.open("rb") as stream:
            uploaded = self._post(
                upload_url,
                data=stream,
                headers={
                    "Authorization": f"OAuth {self.access_token}",
                    "offset": "0",
                    "file_size": str(path.stat().st_size),
                    "Content-Type": "application/octet-stream",
                },
                timeout=(30, 600),
            )
        self._check(uploaded)

        finished = self._post(
            f"{GRAPH_ROOT}/{self.page_id}/video_reels",
            data={
                "upload_phase": "finish",
                "video_id": video_id,
                "video_state": "PUBLISHED",
                "description": caption,
                "is_ai_generated": "true" if ai_generated else "false",
                "access_token": self.access_token,
            },
            timeout=60,
        )
        result = self._check(finished)
        return {"video_id": video_id, "post_id": result.get("post_id"), "success": result.get("success") is True}

    def publish_image(self, image_path: str, caption: str) -> dict[str, Any]:
        path = _media_file(image_path)
        if not caption.strip() or "ai-generated" not in caption.lower():
            raise ValueError("Caption must contain an explicit AI-generated disclosure.")
        if path.suffix.lower() not in {".jpg", ".jpeg", ".bmp", ".png", ".gif", ".tif", ".tiff"}:
            raise ValueError("Image must be JPEG, BMP, PNG, GIF, or TIFF.")
        if path.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("Image exceeds Meta's 10 MB Page photo limit.")
        with path.open("rb") as stream:
            response = self._post(
                f"{GRAPH_ROOT}/{self.page_id}/photos",
                data={"caption": caption, "access_token": self.access_token},
                files={"source": (path.name, stream)},
                timeout=(30, 600),
            )
        return self._check(response)

    def create_affiliate_comment(self, post_id: str, comment: str) -> str:
        if not isinstance(post_id, str) or not re.fullmatch(r"\d+(?:_\d+)?", post_id):
            raise ValueError("A valid Facebook post ID is required.")
        response = self._post(
            f"{GRAPH_ROOT}/{post_id}/comments",
            data={"message": comment, "access_token": self.access_token},
            timeout=30,
        )
        data = self._check(response)
        comment_id = data.get("id")
        if not comment_id:
            raise MetaAPIError("Meta did not return a comment ID.")
        return str(comment_id)
