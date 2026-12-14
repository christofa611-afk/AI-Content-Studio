"""The default app must not mount or start the legacy local-first runtime."""
import os
import subprocess
import sys


def test_default_runtime_keeps_legacy_routes_and_scheduler_disabled():
    script = r"""
import sys
from fastapi.testclient import TestClient
from server.main import app

paths = {route.path for route in app.routes}
for prefix in (
    "/api/generate", "/api/videofx", "/api/explainer", "/api/brand",
    "/api/tools", "/api/publish", "/api/studio", "/api/campaigns",
    "/api/social", "/api/styles", "/api/style", "/api/timeline",
    "/api/intelligence", "/api/localize", "/api/series",
    "/api/cancel/{job_id}", "/api/config", "/api/jobs",
):
    assert not any(path == prefix or path.startswith(prefix + "/") for path in paths), prefix

assert "server.core.scheduler" not in sys.modules
assert "server.routers.generation" not in sys.modules
with TestClient(app) as client:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["legacy_local_runtime_enabled"] is False
"""
    env = os.environ.copy()
    env.pop("AI_CONTENT_STUDIO_ENABLE_LEGACY_LOCAL_RUNTIME", None)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [".", env.get("PYTHONPATH", "")]))
    result = subprocess.run(
        [sys.executable, "-c", script],
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
