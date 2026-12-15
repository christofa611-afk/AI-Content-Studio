"""Server-side Buffer API client restricted to the Facebook wildlife workflow.

Draft creation is safe by default. Queue scheduling requires an explicit human
approval reference, a verified Drive archive file ID, and a timezone-aware dueAt.
No direct Facebook Graph API or other social platform is used.
"""
from __future__ import annotations

import base64
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen


GRAPHQL_URL = "https://api.buffer.com"
UPLOAD_URL = "https://uploads.buffer.com/uploads"
MAX_SINGLE_UPLOAD_BYTES = 100 * 1024 * 1024
UPLOAD_CHUNK_BYTES = 48 * 1024 * 1024


class BufferIntegrationError(RuntimeError):
    """A Buffer request failed or returned an invalid response."""


class BufferFacebookClient:
    def __init__(
        self,
        api_key: str | None = None,
        organization_id: str | None = None,
        channel_id: str | None = None,
        opener: Callable[..., Any] | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("BUFFER_API_KEY", "")
        self.organization_id = organization_id if organization_id is not None else os.getenv("BUFFER_ORGANIZATION_ID", "")
        self.channel_id = channel_id if channel_id is not None else os.getenv("BUFFER_FACEBOOK_CHANNEL_ID", "")
        self._opener = opener or urlopen
        self._sleep = sleep or time.sleep
        if not self.api_key.strip():
            raise BufferIntegrationError("BUFFER_API_KEY is not configured.")
        if not self.organization_id.strip():
            raise BufferIntegrationError("BUFFER_ORGANIZATION_ID is not configured.")
        if not self.channel_id.strip():
            raise BufferIntegrationError("BUFFER_FACEBOOK_CHANNEL_ID is not configured.")

    def _http(self, url: str, method: str, body: bytes, headers: dict[str, str]) -> tuple[int, Any, bytes]:
        request = Request(url, data=body, headers=headers, method=method)
        try:
            with self._opener(request, timeout=120) as response:
                return response.status, response.headers, response.read()
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise BufferIntegrationError(f"Buffer HTTP {exc.code}: {detail}") from exc
        except URLError as exc:
            raise BufferIntegrationError(f"Buffer network request failed: {exc.reason}") from exc

    def _graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        # Only read-only GraphQL queries are permitted until approval controls are live.
        if not isinstance(query, str) or not query.lstrip().lower().startswith("query "):
            raise BufferIntegrationError("Buffer GraphQL mutations are disabled.")
        payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
        status, _, body = self._http(
            GRAPHQL_URL,
            "POST",
            payload,
            {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        if status != 200:
            raise BufferIntegrationError(f"Buffer GraphQL returned HTTP {status}.")
        try:
            response = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise BufferIntegrationError("Buffer returned invalid JSON.") from exc
        if response.get("errors"):
            raise BufferIntegrationError("Buffer GraphQL error: " + str(response["errors"])[:800])
        data = response.get("data")
        if not isinstance(data, dict):
            raise BufferIntegrationError("Buffer GraphQL response did not contain data.")
        return data

    @staticmethod
    def _encode_metadata(filename: str, organization_id: str) -> str:
        encoded_name = base64.b64encode(filename.encode("utf-8")).decode("ascii")
        encoded_org = base64.b64encode(organization_id.encode("utf-8")).decode("ascii")
        return f"filename {encoded_name},organizationId {encoded_org}"

    def upload_media(self, file_path: str | Path) -> dict[str, Any]:
        """Upload a generated image/video to Buffer's asset store using TUS."""
        path = Path(file_path)
        if not path.is_file():
            raise BufferIntegrationError("Media file does not exist.")
        size = path.stat().st_size
        if size <= 0:
            raise BufferIntegrationError("Media file is empty.")
        suffix = path.suffix.lower()
        allowed = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov", ".m4v", ".avi", ".webm"}
        if suffix not in allowed:
            raise BufferIntegrationError(f"Unsupported Buffer media extension: {suffix or '(none)'}.")
        if suffix in {".jpg", ".jpeg", ".png", ".webp"} and size > 10 * 1024 * 1024:
            raise BufferIntegrationError("Buffer image uploads are limited to 10 MB.")
        if suffix in {".mp4", ".mov", ".m4v", ".avi", ".webm"} and size > 1024 * 1024 * 1024:
            raise BufferIntegrationError("Buffer video uploads are limited to 1 GB.")
        raise BufferIntegrationError(
            "Buffer media uploads are disabled until human-approval and archive verification "
            "are implemented and tested."
        )
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Tus-Resumable": "1.0.0",
            "Content-Type": "application/offset+octet-stream",
            "Upload-Length": str(size),
            "Upload-Metadata": self._encode_metadata(path.name, self.organization_id),
        }
        if size <= MAX_SINGLE_UPLOAD_BYTES:
            with path.open("rb") as stream:
                status, _, body = self._http(UPLOAD_URL, "POST", stream.read(), headers)
            if status not in (200, 201):
                raise BufferIntegrationError(f"Buffer media upload returned HTTP {status}.")
            try:
                asset = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise BufferIntegrationError("Buffer media upload returned invalid JSON.") from exc
        else:
            status, response_headers, _ = self._http(UPLOAD_URL, "POST", b"", headers)
            if status not in (200, 201):
                raise BufferIntegrationError(f"Buffer TUS session creation returned HTTP {status}.")
            location = response_headers.get("Location")
            if not location:
                raise BufferIntegrationError("Buffer TUS response omitted the upload Location.")
            upload_url = urljoin(UPLOAD_URL, location)
            offset = 0
            asset: dict[str, Any] | None = None
            with path.open("rb") as stream:
                while offset < size:
                    chunk = stream.read(min(UPLOAD_CHUNK_BYTES, size - offset))
                    if not chunk:
                        raise BufferIntegrationError("Unexpected end of file during Buffer upload.")
                    patch_headers = {
                        "Authorization": f"Bearer {self.api_key}",
                        "Tus-Resumable": "1.0.0",
                        "Content-Type": "application/offset+octet-stream",
                        "Upload-Offset": str(offset),
                    }
                    status, _, body = self._http(upload_url, "PATCH", chunk, patch_headers)
                    if status not in (200, 204):
                        raise BufferIntegrationError(f"Buffer TUS chunk upload returned HTTP {status}.")
                    offset += len(chunk)
                    if offset == size:
                        try:
                            asset = json.loads(body.decode("utf-8"))
                        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                            raise BufferIntegrationError("Final Buffer upload response did not contain an asset.") from exc
            if asset is None:
                raise BufferIntegrationError("Buffer TUS upload did not return a completed asset.")
        asset_id = asset.get("id")
        if not isinstance(asset_id, str) or not asset_id:
            raise BufferIntegrationError("Buffer upload response did not contain an asset ID.")
        return self._wait_for_asset(asset_id)

    def _wait_for_asset(self, asset_id: str) -> dict[str, Any]:
        query = """
        query GetAssets($input: AssetsInput!) {
          assets(input: $input) { edges { node { id status type mimeType size } } }
        }
        """
        for delay in (5, 10, 20, 40, 60):
            self._sleep(delay)
            data = self._graphql(query, {"input": {"organizationId": self.organization_id, "ids": [asset_id]}})
            edges = data.get("assets", {}).get("edges", [])
            asset = next((edge.get("node") for edge in edges if edge.get("node", {}).get("id") == asset_id), None)
            if asset and asset.get("status") == "ready":
                return asset
            if asset and asset.get("status") == "failed":
                raise BufferIntegrationError("Buffer could not process the uploaded media.")
        raise BufferIntegrationError("Buffer media asset did not become ready within the allowed wait.")

    def create_draft(self, text: str, asset_id: str, media_type: str, post_type: str, ai_disclosure: str) -> dict[str, Any]:
        """Fail closed until a trusted human-review workflow is integrated."""
        raise BufferIntegrationError(
            "Buffer draft creation is disabled until trusted human-review and approval "
            "records are implemented and tested."
        )

    def schedule_approved_post(
        self,
        text: str,
        asset_id: str,
        media_type: str,
        post_type: str,
        ai_disclosure: str,
        due_at: str,
        approval_reference: str,
        drive_file_id: str,
    ) -> dict[str, Any]:
        """Fail closed until approval and Drive archive evidence can be independently verified.

        Non-empty strings are not proof of a human approval or a real archived
        master. This client has no trusted approval store or Drive verifier yet,
        so it must not create a scheduled Buffer post.
        """
        raise BufferIntegrationError(
            "Buffer scheduling is disabled until a trusted human-approval record "
            "and independently verified Google Drive archive receipt are integrated."
        )

    def _create_post(
        self,
        text: str,
        asset_id: str,
        media_type: str,
        post_type: str,
        ai_disclosure: str,
        save_to_draft: bool,
        due_at: str | None,
    ) -> dict[str, Any]:
        raise BufferIntegrationError(
            "Buffer post mutations are disabled until trusted human approval and archive "
            "verification are implemented and tested."
        )
        if not text.strip() or not asset_id.strip():
            raise BufferIntegrationError("Post text and a Buffer media asset ID are required.")
        if not ai_disclosure.strip() or ai_disclosure not in text:
            raise BufferIntegrationError("Post text must include the approved AI disclosure.")
        if media_type not in ("image", "video"):
            raise BufferIntegrationError("media_type must be image or video.")
        if post_type not in ("post", "reel"):
            raise BufferIntegrationError("Facebook post_type must be post or reel.")
        if post_type == "reel" and media_type != "video":
            raise BufferIntegrationError("A Facebook Reel must use a video asset.")
        asset = {"image" if media_type == "image" else "video": {"id": asset_id}}
        input_data: dict[str, Any] = {
            "channelId": self.channel_id,
            "text": text,
            "schedulingType": "automatic",
            "mode": "addToQueue" if save_to_draft else "customScheduled",
            "assets": [asset],
            "metadata": {"facebook": {"type": post_type}},
            "aiAssisted": True,
            "needsApproval": False,
            "saveToDraft": save_to_draft,
        }
        if due_at is not None:
            input_data["dueAt"] = due_at
        mutation = """
        mutation CreatePost($input: CreatePostInput!) {
          createPost(input: $input) {
            ... on PostActionSuccess { post { id status dueAt channelId } }
            ... on MutationError { message }
          }
        }
        """
        data = self._graphql(mutation, {"input": input_data})
        result = data.get("createPost")
        if not isinstance(result, dict):
            raise BufferIntegrationError("Buffer did not return a post result.")
        if result.get("message"):
            raise BufferIntegrationError("Buffer rejected the post: " + str(result["message"]))
        post = result.get("post")
        if not isinstance(post, dict) or not post.get("id"):
            raise BufferIntegrationError("Buffer did not confirm creation of the Facebook post.")
        return post
