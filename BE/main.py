import os
import tempfile
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.exceptions import HTTPException

# Chatbot app routers
# from services.chatbot_app.auto_quotation.router import router as auto_quotation_router
from services.chatbot_app.file_upload.router import router as file_upload_router
from services.chatbot_app.webhook.router import router as chatbot_webhook_router
from services.chatbot_app.chat.router import router as chat_router
from services.chatbot_app.chat.template_router import router as template_router
from services.chatbot_app.chat.persona_router import router as persona_router
from services.chatbot_app.chat.share_router import router as share_router
from services.chatbot_app.chat.branch_router import router as branch_router
from services.chatbot_app.chat.ws_router import router as ws_router
from services.chatbot_app.chat.agent import chat_agent
from services.chatbot_app.chat.compare_router import router as compare_router
from services.chatbot_app.chat.voice_router import router as voice_router

# Notification, Webhook, Reindex & GDPR routers
from services.notification_router import router as notification_router
from services.webhook_router import router as webhook_router
from services.reindex_router import router as reindex_router
from services.gdpr_router import router as gdpr_router

# Image app routers
from services.image_app.img_upload.router import router as upload_router
from services.image_app.img_blurring.router import router as blur_router
from services.image_app.img_ocr.router import router as ocr_router
from services.image_app.webhook.router import router as image_webhook_router



# Auth & Admin & Team
from auth.router import router as auth_router
from admin.router import router as admin_router
from team.router import router as team_router


from logs import logger
from misc import s3_client
from const import AUTO_QUOTATION_BUCKET_PATH, FS_BUCKET, AUTO_QUOTATION_PORT, FASTAPI_HOST, FASTAPI_PORT
from prometheus_fastapi_instrumentator import Instrumentator

# CORS + JWT
from fastapi.middleware.cors import CORSMiddleware
from const import CORS_ORIGINS


@asynccontextmanager
async def lifespan(app):
    # Startup
    logger.info("Starting up chatbot agent")
    await chat_agent.setup()
    logger.info("Chatbot agent started successfully")
    yield
    # Shutdown
    logger.info("Shutting down chatbot agent")
    await chat_agent.shutdown()
    logger.info("Chatbot agent shutdown completed")


# ==================== API Documentation Metadata (INFRA-8) ====================
API_TAGS_METADATA = [
    {"name": "AUTH", "description": "Authentication — JWT login, registration, API key management"},
    {"name": "CHATBOT", "description": "RAG Chatbot — Chat streaming, threads, file upload, messages"},
    {"name": "IMAGE", "description": "Image Processing — Upload, OCR, blurring"},
    {"name": "ADMIN", "description": "Admin Dashboard — User management, usage analytics, audit logs (admin-only)"},
    {"name": "SYSTEM", "description": "System — Health checks, readiness probes"},
]

app = FastAPI(
    title=" Platform API",
    description=(
        "Multi-service AI Platform with RAG Chatbot, Image Processing, and MCP Tools.\n\n"
        "## Features\n"
        "- 🤖 **RAG Chatbot** — LangGraph agent with streaming SSE, multi-model, citations\n"
        "- 🖼️ **Image App** — Upload, OCR, blurring via Kafka workers\n"
        "- 🔐 **Auth** — JWT with multi-provider API key management\n"
        "- 📊 **Admin** — Dashboard, usage tracking, RBAC, audit logs\n"
    ),
    version="2.0.0",
    openapi_tags=API_TAGS_METADATA,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== Metrics (INFRA-5) ====================
Instrumentator().instrument(app).expose(app)

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from middleware.rate_limit import limiter

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ==================== ENT-3: API Versioning ====================
# All routes are mounted under /api/v1/ as the canonical path.
# Old non-prefixed routes are also kept for backward compatibility with
# a deprecation header so existing clients continue to work.

API_V1_PREFIX = "/api/v1"

# --- Versioned routes (canonical) ---
app.include_router(auth_router, prefix=API_V1_PREFIX)
app.include_router(admin_router, prefix=API_V1_PREFIX)
app.include_router(team_router, prefix=API_V1_PREFIX)
app.include_router(team_router, prefix=API_V1_PREFIX)

# Chatbot App
app.include_router(file_upload_router, prefix=API_V1_PREFIX)
app.include_router(chatbot_webhook_router, prefix=API_V1_PREFIX)
app.include_router(chat_router, prefix=API_V1_PREFIX)
app.include_router(template_router, prefix=API_V1_PREFIX)
app.include_router(persona_router, prefix=API_V1_PREFIX)
app.include_router(share_router, prefix=API_V1_PREFIX)
app.include_router(branch_router, prefix=API_V1_PREFIX)
app.include_router(ws_router, prefix=API_V1_PREFIX)
app.include_router(compare_router, prefix=API_V1_PREFIX)
app.include_router(voice_router, prefix=API_V1_PREFIX)
app.include_router(notification_router, prefix=API_V1_PREFIX)
app.include_router(webhook_router, prefix=API_V1_PREFIX)
app.include_router(reindex_router, prefix=API_V1_PREFIX)
app.include_router(gdpr_router, prefix=API_V1_PREFIX)

# Image App
app.include_router(upload_router, prefix=API_V1_PREFIX)
app.include_router(blur_router, prefix=API_V1_PREFIX)
app.include_router(ocr_router, prefix=API_V1_PREFIX)
app.include_router(image_webhook_router, prefix=API_V1_PREFIX)

# --- Legacy routes (backward compat, no prefix) ---
# These keep working but get a deprecation header via middleware below.
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(team_router)
app.include_router(file_upload_router)
app.include_router(chatbot_webhook_router)
app.include_router(chat_router)
app.include_router(template_router)
app.include_router(persona_router)
app.include_router(share_router)
app.include_router(branch_router)
app.include_router(ws_router)
app.include_router(compare_router)
app.include_router(voice_router)
app.include_router(notification_router)
app.include_router(webhook_router)
app.include_router(reindex_router)
app.include_router(gdpr_router)
app.include_router(upload_router)
app.include_router(blur_router)
app.include_router(ocr_router)
app.include_router(image_webhook_router)


# ENT-3: Deprecation header middleware for non-versioned routes
from starlette.middleware.base import BaseHTTPMiddleware

class APIVersionDeprecationMiddleware(BaseHTTPMiddleware):
    """Add deprecation warning headers to requests using non-versioned API paths."""
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        path = request.url.path
        if not path.startswith("/api/v1/") and not path.startswith(("/docs", "/redoc", "/openapi", "/health", "/metrics")):
            response.headers["Deprecation"] = "true"
            response.headers["Sunset"] = "2026-12-01"
            response.headers["X-API-Version"] = "legacy"
            response.headers["Link"] = f'</api/v1{path}>; rel="successor-version"'
        else:
            response.headers["X-API-Version"] = "v1"
        return response

app.add_middleware(APIVersionDeprecationMiddleware)




# ==================== Chatbot App Endpoints ====================
@app.get("/get_estimation_file")
async def get_estimation_file(
    url: str = Query(
        ..., description="Object key (path) in MinIO, e.g., Health_Reminder_Bot.xlsx"
    )
):
    """
    Get the estimation file from MinIO using the object key.
    """
    try:
        file_path = os.path.join(AUTO_QUOTATION_BUCKET_PATH, url)
        bucket_name = FS_BUCKET
        obj = s3_client.get_object(Bucket=bucket_name, Key=file_path)
        logger.info(f"Retrieved file from MinIO: {file_path}")
        file = obj["Body"].read()

        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
        temp_file.write(file)
        temp_file.close()

        return FileResponse(
            temp_file.name,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=f"{os.path.splitext(url)[0]}.xlsx",
        )
    except s3_client.exceptions.NoSuchKey:
        logger.error(f"File not found in MinIO: {url}")
        raise HTTPException(status_code=404, detail="File not found")
    except Exception as e:
        logger.error(f"Error retrieving file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error retrieving file: {str(e)}")


# ==================== Health Check (INFRA-3) ====================
@app.get("/health", tags=["SYSTEM"])
async def health_liveness():
    """Basic liveness probe — returns OK if the server process is running."""
    return {"status": "ok", "service": "-api"}


@app.get("/health/ready", tags=["SYSTEM"])
async def health_readiness():
    """Readiness probe — checks connectivity to PostgreSQL, Redis, and S3."""
    checks = {}

    # PostgreSQL
    try:
        from database import SessionLocal
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        checks["postgres"] = "ok"
    except Exception as e:
        checks["postgres"] = f"error: {str(e)[:100]}"

    # Redis
    try:
        from misc.redis import redis_client
        if redis_client:
            redis_client.ping()
            checks["redis"] = "ok"
        else:
            checks["redis"] = "not configured"
    except Exception as e:
        checks["redis"] = f"error: {str(e)[:100]}"

    # S3 / MinIO
    try:
        s3_client.list_buckets()
        checks["s3"] = "ok"
    except Exception as e:
        checks["s3"] = f"error: {str(e)[:100]}"

    all_ok = all(v == "ok" for v in checks.values() if v != "not configured")
    return {
        "status": "ready" if all_ok else "degraded",
        "checks": checks,
    }


# Legacy endpoint — keep for backward compatibility
@app.get("/healthcheck/", tags=["SYSTEM"], include_in_schema=False)
async def healthcheck_legacy():
    return {"status": "Server is running"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=FASTAPI_HOST, port=int(FASTAPI_PORT), reload=True)
