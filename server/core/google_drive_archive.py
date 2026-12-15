"""Authenticated client for the user's restricted Apps Script Drive archive bridge.

This module transfers bytes directly to a Google Drive resumable-upload session.
It does not schedule, publish, delete, or change Google account settings.
"""
from __future__ import annotations

import hashlib
import uuid
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests


class GoogleDriveArchiveError(RuntimeError):
    """Raised when Drive archival cannot be safely completed."""


class GoogleDriveArchiveClient:
    CHUNK_SIZE = 8 * 1024 * 1024
    ALLOWED_BRIDGE_HOST = "script.google.com"
    ALLOWED_UPLOAD_HOST = "www.googleapis.com"

    def __init__(
        self,
        bridge_url: str,
        token: str,
        *,
        session: requests.Session | None = None,
        timeout: tuple[int, int] = (20, 180),
    ) -> None:
        self.bridge_url = self._validate_bridge_url(bridge_url)
        if not isinstance(token, str) or len(token) < 32:
            raise GoogleDriveArchiveError("A bridge secret of at least 32 characters is required.")
        self.token = token
        self.session = session or requests.Session()
        self.timeout = timeout

    @classmethod
    def _validate_bridge_url(cls, value: str) -> str:
        parsed = urlparse(value if isinstance(value, str) else "")
        if (
            parsed.scheme != "https"
            or parsed.hostname != cls.ALLOWED_BRIDGE_HOST
            or not parsed.path.startswith("/macros/s/")
            or not parsed.path.endswith("/exec")
            or parsed.username
            or parsed.password
        ):
            raise GoogleDriveArchiveError("The Apps Script bridge URL is not an approved HTTPS endpoint.")
        return value

    @classmethod
    def _validate_upload_url(cls, value: str) -> str:
        parsed = urlparse(value if isinstance(value, str) else "")
        if (
            parsed.scheme != "https"
            or parsed.hostname != cls.ALLOWED_UPLOAD_HOST
            or parsed.path != "/upload/drive/v3/files"
            or not parsed.query.startswith("uploadType=resumable")
            or parsed.username
            or parsed.password
        ):
            raise GoogleDriveArchiveError("Google returned an unexpected resumable upload URL.")
        return value

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()

    def _bridge(self, payload: dict[str, Any]) -> dict[str, Any]:
        body = {"token": self.token, **payload}
        try:
            response = self.session.post(
                self.bridge_url, json=body, timeout=self.timeout, allow_redirects=True
            )
        except requests.RequestException as exc:
            raise GoogleDriveArchiveError("The Drive bridge could not be reached.") from exc
        if response.status_code != 200:
            raise GoogleDriveArchiveError(
                f"The Drive bridge returned HTTP {response.status_code}."
            )
        try:
            result = response.json()
        except ValueError as exc:
            raise GoogleDriveArchiveError("The Drive bridge returned invalid JSON.") from exc
        if not isinstance(result, dict) or result.get("ok") is not True:
            message = result.get("error", "The Drive bridge refused the request.") if isinstance(result, dict) else "Invalid bridge response."
            raise GoogleDriveArchiveError(str(message)[:240])
        return result

    @staticmethod
    def _next_offset(response: requests.Response, current: int, total: int) -> int:
        value = response.headers.get("Range", "")
        if not value:
            raise GoogleDriveArchiveError("Drive did not confirm the received upload range.")
        if not value.startswith("bytes=0-"):
            raise GoogleDriveArchiveError("Drive returned an invalid upload range.")
        try:
            next_offset = int(value.split("-", 1)[1]) + 1
        except ValueError as exc:
            raise GoogleDriveArchiveError("Drive returned an invalid upload range.") from exc
        if next_offset <= current or next_offset > total:
            raise GoogleDriveArchiveError("Drive returned an unexpected upload offset.")
        return next_offset

    def _probe(self, upload_url: str, total: int) -> tuple[int, dict[str, Any] | None]:
        response = self.session.put(
            upload_url,
            data=b"",
            headers={"Content-Length": "0", "Content-Range": f"bytes */{total}"},
            timeout=self.timeout,
        )
        if response.status_code == 308:
            value = response.headers.get("Range", "")
            if not value:
                return 0, None
            if not value.startswith("bytes=0-"):
                raise GoogleDriveArchiveError("Drive returned an invalid upload status.")
            try:
                offset = int(value.split("-", 1)[1]) + 1
            except ValueError as exc:
                raise GoogleDriveArchiveError("Drive returned an invalid upload status.") from exc
            if offset < 0 or offset > total:
                raise GoogleDriveArchiveError("Drive returned an invalid upload offset.")
            return offset, None
        if response.status_code in (200, 201):
            try:
                return total, response.json()
            except ValueError as exc:
                raise GoogleDriveArchiveError("Drive completed the upload without valid file metadata.") from exc
        raise GoogleDriveArchiveError(f"Drive upload status check returned HTTP {response.status_code}.")

    def archive_file(self, file_path: str | Path, *, mime_type: str = "video/mp4") -> dict[str, Any]:
        path = Path(file_path)
        if not path.is_file():
            raise GoogleDriveArchiveError("The archive source file does not exist.")
        size = path.stat().st_size
        if size <= 0:
            raise GoogleDriveArchiveError("The archive source file is empty.")
        sha256 = self._sha256(path)
        upload_id = uuid.uuid4().hex

        init = self._bridge({
            "action": "init_upload",
            "uploadId": upload_id,
            "name": path.name,
            "mimeType": mime_type,
            "size": size,
            "sha256": sha256,
        })
        upload_url = self._validate_upload_url(init.get("uploadUrl", ""))
        offset = 0
        completed: dict[str, Any] | None = None
        recovery_attempts = 0

        with path.open("rb") as stream:
            while offset < size and completed is None:
                stream.seek(offset)
                chunk = stream.read(min(self.CHUNK_SIZE, size - offset))
                if not chunk:
                    raise GoogleDriveArchiveError("The source file ended unexpectedly during upload.")
                end = offset + len(chunk) - 1
                try:
                    response = self.session.put(
                        upload_url,
                        data=chunk,
                        headers={
                            "Content-Length": str(len(chunk)),
                            "Content-Range": f"bytes {offset}-{end}/{size}",
                        },
                        timeout=self.timeout,
                    )
                except requests.RequestException:
                    recovery_attempts += 1
                    if recovery_attempts > 5:
                        raise GoogleDriveArchiveError("Drive upload could not recover after repeated connection failures.")
                    time.sleep(min(2 ** recovery_attempts, 8))
                    offset, completed = self._probe(upload_url, size)
                    continue

                if response.status_code == 308:
                    offset = self._next_offset(response, offset, size)
                    recovery_attempts = 0
                elif response.status_code in (200, 201):
                    try:
                        completed = response.json()
                    except ValueError as exc:
                        raise GoogleDriveArchiveError("Drive completed the upload without valid metadata.") from exc
                    offset = size
                elif response.status_code >= 500:
                    recovery_attempts += 1
                    if recovery_attempts > 5:
                        raise GoogleDriveArchiveError("Drive upload could not recover after repeated server errors.")
                    time.sleep(min(2 ** recovery_attempts, 8))
                    offset, completed = self._probe(upload_url, size)
                else:
                    raise GoogleDriveArchiveError(
                        f"Google Drive upload returned HTTP {response.status_code}."
                    )

        if completed is None:
            offset, completed = self._probe(upload_url, size)
        if not isinstance(completed, dict) or not completed.get("id"):
            raise GoogleDriveArchiveError("Google Drive did not return a completed file ID.")

        receipt = self._bridge({
            "action": "verify_upload",
            "uploadId": upload_id,
            "fileId": str(completed["id"]),
            "sha256": sha256,
        })
        if receipt.get("verified") is not True or receipt.get("fileId") != completed["id"]:
            raise GoogleDriveArchiveError("The Drive archive receipt could not be verified.")
        if int(receipt.get("size", -1)) != size or receipt.get("sha256") != sha256:
            raise GoogleDriveArchiveError("The Drive archive receipt does not match the source file.")
        return receipt
