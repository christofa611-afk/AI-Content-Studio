"""Hosted Agnes AI video-generation client.

This adapter uses the provider's documented free/default API endpoint and keeps
credentials server-side. It does not promise a free output quota; check the
account console before any production batch. Run it only on an approved
ephemeral cloud runner, never on the user's computer.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen


API_BASE = "https://apihub.agnes-ai.com"
VIDEO_MODEL = "agnes-video-v2.0"


class AgnesVideoError(RuntimeError):
    """Agnes AI video API error."""


class AgnesVideoClient:
    def __init__(
        self,
        api_key: str | None = None,
        opener: Callable[..., Any] | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("AGNES_API_KEY", "")
        self._opener = opener or urlopen
        self._sleep = sleep or time.sleep
        if not self.api_key.strip():
            raise AgnesVideoError("AGNES_API_KEY is not configured.")

    def _json_request(self, url: str, method: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Authorization": f"Bearer {self.api_key}", "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = Request(url, data=body, headers=headers, method=method)
        try:
            with self._opener(request, timeout=120) as response:
                raw = response.read()
                status = response.status
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise AgnesVideoError(f"Agnes API HTTP {exc.code}: {detail}") from exc
        except URLError as exc:
            raise AgnesVideoError(f"Agnes API network request failed: {exc.reason}") from exc
        if status < 200 or status >= 300:
            raise AgnesVideoError(f"Agnes API returned HTTP {status}.")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AgnesVideoError("Agnes API returned invalid JSON.") from exc
        if not isinstance(data, dict):
            raise AgnesVideoError("Agnes API response must be a JSON object.")
        return data

    def submit_video(
        self,
        prompt: str,
        width: int,
        height: int,
        num_frames: int = 121,
        frame_rate: int = 24,
    ) -> str:
        """Submit one original AI wildlife clip and return its video_id."""
        if not isinstance(prompt, str) or not prompt.strip():
            raise AgnesVideoError("A non-empty scene prompt is required.")
        if isinstance(width, bool) or isinstance(height, bool) or not isinstance(width, int) or not isinstance(height, int):
            raise AgnesVideoError("Video width and height must be integers.")
        if min(width, height) < 256 or width > 2048 or height > 2048 or width % 8 or height % 8:
            raise AgnesVideoError("Video dimensions must be 256–2048 pixels and divisible by 8.")
        if isinstance(num_frames, bool) or not isinstance(num_frames, int) or not 1 <= num_frames <= 121:
            raise AgnesVideoError("num_frames must be between 1 and 121 for the conservative documented request profile.")
        if isinstance(frame_rate, bool) or not isinstance(frame_rate, int) or not 12 <= frame_rate <= 30:
            raise AgnesVideoError("frame_rate must be between 12 and 30.")
        payload = {
            "model": VIDEO_MODEL,
            "prompt": prompt.strip(),
            "width": width,
            "height": height,
            "num_frames": num_frames,
            "frame_rate": frame_rate,
        }
        data = self._json_request(f"{API_BASE}/v1/videos", "POST", payload)
        video_id = data.get("video_id")
        if not isinstance(video_id, str) or not video_id.strip():
            raise AgnesVideoError("Agnes video creation response did not include video_id.")
        return video_id

    def poll_video(self, video_id: str, timeout_seconds: int = 1800, poll_interval_seconds: int = 15) -> dict[str, Any]:
        """Poll by video_id until completed or failed."""
        if not isinstance(video_id, str) or not video_id.strip():
            raise AgnesVideoError("video_id is required.")
        if timeout_seconds <= 0 or poll_interval_seconds <= 0:
            raise AgnesVideoError("Polling timeout and interval must be positive.")
        deadline = time.monotonic() + timeout_seconds
        url = f"{API_BASE}/agnesapi?{urlencode({'video_id': video_id})}"
        while True:
            data = self._json_request(url, "GET")
            status = str(data.get("status", "")).casefold()
            if status in ("completed", "complete", "succeeded", "success"):
                result_url = data.get("url")
                if not isinstance(result_url, str) or not result_url:
                    raise AgnesVideoError("Completed Agnes task did not return a video URL.")
                return data
            if status in ("failed", "error", "cancelled"):
                raise AgnesVideoError("Agnes video generation failed: " + str(data.get("error") or data.get("message") or status))
            if time.monotonic() >= deadline:
                raise AgnesVideoError("Timed out waiting for Agnes video generation.")
            self._sleep(poll_interval_seconds)

    def download_video(self, result_url: str, destination: str | Path) -> Path:
        """Download the completed asset to an ephemeral cloud-runner workspace."""
        parsed = urlparse(result_url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise AgnesVideoError("Generated video URL must use HTTPS.")
        if parsed.hostname.casefold() in ("localhost", "127.0.0.1", "::1") or parsed.hostname.casefold().endswith(".local"):
            raise AgnesVideoError("Generated video URL cannot target a local host.")
        target = Path(destination)
        if target.suffix.lower() != ".mp4":
            raise AgnesVideoError("Generated video destination must end in .mp4.")
        target.parent.mkdir(parents=True, exist_ok=True)
        request = Request(result_url, headers={"Accept": "video/mp4"}, method="GET")
        try:
            with self._opener(request, timeout=120) as response, target.open("wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
        except (HTTPError, URLError, OSError) as exc:
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass
            raise AgnesVideoError("Could not retrieve the generated video from the provider.") from exc
        if not target.is_file() or target.stat().st_size == 0:
            target.unlink(missing_ok=True)
            raise AgnesVideoError("Agnes returned an empty video file.")
        return target
