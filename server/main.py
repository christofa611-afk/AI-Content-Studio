import sys
import os
from contextlib import asynccontextmanager
import asyncio
import hmac

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware

# The upstream/local-first application is retained for compatibility, but it
# must never execute as the default runtime for the wildlife cloud workflow.
# Set this flag explicitly only for isolated legacy development and its tests.
LEGACY_LOCAL_RUNTIME_ENABLED = (
    os.getenv("AI_CONTENT_STUDIO_ENABLE_LEGACY_LOCAL_RUNTIME", "").strip().lower() == "true"
)

from server.core.security import (
    DATA_DIR,
    required_token,
    authenticated,
    COOKIE_NAME,
    RequestSizeLimit,
)

if LEGACY_LOCAL_RUNTIME_ENABLED:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from server.routers import (
        generation, publish, tools, brand, studio,
        campaigns, videofx, explainer, social, style, timeline, intelligence,
        localization, series
    )
    from server.core.scheduler import start_scheduler, stop_scheduler
    from server.core.queue import (
        stop_job, recover_pending_tasks, start_workers, shutdown_workers,
    )
    from server.core.model_gateway import gateway
    from config import load_config, save_config

    # These working directories belong only to the explicitly enabled legacy runtime.
    for directory in ("workspace", "outputs", "agent_workspace", "assets", "videofx_outputs"):
        os.makedirs(directory, exist_ok=True)


@asynccontextmanager
async def lifespan(app):
    if not LEGACY_LOCAL_RUNTIME_ENABLED:
        # No local queue workers, recovery, scheduler, or persistent worker lock.
        yield
        return

    required_token()
    from filelock import FileLock, Timeout
    lock = FileLock(str(DATA_DIR / "server.lock"))
    try:
        lock.acquire(timeout=0)
    except Timeout:
        raise RuntimeError("Run exactly one backend worker per data directory")
    try:
        start_workers()
        recover_pending_tasks()
        start_scheduler()
        yield
    finally:
        await asyncio.to_thread(stop_scheduler)
        await asyncio.to_thread(shutdown_workers)
        lock.release()


app = FastAPI(
    lifespan=lifespan,
    title="AI Content Studio Engine",
    description="Wildlife workflow API shell; legacy local runtime is opt-in",
    version="3.0.0",
)

cors_origins_env = os.getenv("CORS_ORIGINS", "")
if cors_origins_env:
    allowed_origins = [origin.strip() for origin in cors_origins_env.split(",") if origin.strip()]
else:
    allowed_origins = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8008",
        "http://127.0.0.1:8008",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def api_token_auth_middleware(request: Request, call_next):
    public = {"/health", "/api/session"}
    if request.method != "OPTIONS" and request.url.path.startswith("/api/") and request.url.path not in public:
        if not authenticated(request):
            return JSONResponse(status_code=401, content={"detail": "Authentication required"})
        origin = request.headers.get("origin")
        if request.method not in ("GET", "HEAD") and origin:
            if origin.rstrip("/") not in allowed_origins + [str(request.base_url).rstrip("/")]:
                return JSONResponse(status_code=403, content={"detail": "Invalid origin"})
    return await call_next(request)


@app.post("/api/session")
def login(request: Request, token: str = Form(...)):
    if not hmac.compare_digest(token.encode(), required_token().encode()):
        raise HTTPException(401, "Invalid token")
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") not in allowed_origins + [str(request.base_url).rstrip("/")]:
        raise HTTPException(403, "Invalid origin")
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        COOKIE_NAME, token, httponly=True, samesite="strict",
        secure=os.getenv("STUDIO_SECURE_COOKIES", "true").lower() == "true",
        max_age=43200,
    )
    return response


@app.delete("/api/session")
def logout():
    response = JSONResponse({"message": "Signed out"})
    response.delete_cookie(COOKIE_NAME)
    return response


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "AI Content Studio Engine",
        "legacy_local_runtime_enabled": LEGACY_LOCAL_RUNTIME_ENABLED,
    }


if LEGACY_LOCAL_RUNTIME_ENABLED:
    # All legacy local-file, generation, rendering, campaign, and publishing
    # routes are mounted only when the explicit opt-in is present.
    app.include_router(generation.router, prefix="/api/generate", tags=["Generation"])
    app.include_router(videofx.router, prefix="/api/videofx", tags=["VideoFX Flow"])
    app.include_router(explainer.router, prefix="/api/explainer", tags=["Explainer"])
    app.include_router(brand.router, prefix="/api/brand", tags=["Brand"])
    app.include_router(tools.router, prefix="/api/tools", tags=["Tools"])
    app.include_router(publish.router, prefix="/api/publish", tags=["Publish"])
    app.include_router(studio.router, prefix="/api/studio", tags=["Studio"])
    app.include_router(campaigns.router, prefix="/api/campaigns", tags=["Campaigns"])
    app.include_router(social.router, prefix="/api/social", tags=["Social"])
    app.include_router(style.router, prefix="/api/styles", tags=["Style Engine"])
    app.include_router(style.router, prefix="/api/style", tags=["Style Engine"])
    app.include_router(timeline.router, prefix="/api/timeline", tags=["Timeline Editor"])
    app.include_router(intelligence.router, prefix="/api/intelligence", tags=["Intelligence Hub v3"])
    app.include_router(localization.router, prefix="/api/localize", tags=["Global Localization"])
    app.include_router(series.router, prefix="/api/series", tags=["Series Continuity Vault"])

    @app.post("/api/cancel/{job_id}")
    def cancel_job_alias(job_id: str):
        stop_job(job_id)
        return {"message": f"Cancellation requested for {job_id}"}

    @app.get("/api/config")
    def get_config():
        return load_config(masked=True)

    @app.post("/api/config")
    def update_config(new_config: dict):
        current = load_config()
        current.update(new_config)
        save_config(current)
        gateway.refresh_config()
        return {"message": "Configuration updated successfully."}

    @app.post("/api/jobs/{job_id}/retry")
    def retry_job(job_id: str):
        from server.core.queue import retry_interrupted_task
        retry_interrupted_task(job_id)
        return {"job_id": job_id, "message": "Job queued for retry"}

    @app.get("/api/jobs")
    def recent_jobs():
        from server.core.queue import list_jobs
        return list_jobs()


app.add_middleware(RequestSizeLimit)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server.main:app", host="0.0.0.0", port=8008, reload=False)
