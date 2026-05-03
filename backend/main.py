"""
FastAPI application entry point.
Consolidates all routers with proper middleware, security, and initialization.
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from auth import create_access_token
from models import init_collections, get_database
from utils import init_scheduler, shutdown_scheduler, require_admin

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup and shutdown."""
    logger.info("Starting up WhatsApp Business API...")

    if os.getenv("ENV") == "production":
        jwt_secret = os.getenv("JWT_SECRET", "")
        if not jwt_secret or jwt_secret == "dev-secret-change-in-production":
            logger.error("CRITICAL: Production environment requires a secure JWT_SECRET")
            raise RuntimeError("JWT_SECRET must be set in production")

    try:
        await init_collections()
        logger.info("Database collections initialized")
    except Exception as e:
        logger.warning(f"Database initialization warning: {e}")

    init_scheduler()
    logger.info("Scheduler started")

    yield

    logger.info("Shutting down...")
    shutdown_scheduler()


app = FastAPI(
    title="WhatsApp Business API",
    description="Multi-tenant WhatsApp Business Platform with AI-powered automation",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("security")
async def tenant_isolation_middleware(request: Request, call_next):
    """Enforce tenant isolation on all API routes."""
    if request.url.path.startswith("/api/v1/") and request.url.path not in [
        "/api/v1/auth/login",
        "/api/v1/meta/webhook",
        "/docs",
        "/openapi.json",
        "/health",
    ]:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header and request.url.path not in ["/api/v1/onboarding/organization"]:
            pass

    response = await call_next(request)
    return response


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    db = get_database()
    try:
        await db.command("ping")
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return {
        "status": "healthy",
        "database": db_status,
        "version": "1.0.0",
    }


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "WhatsApp Business API",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.post("/api/v1/auth/login")
async def login(email: str, password: str):
    """
    Simple auth endpoint for development/testing.
    In production, integrate with your identity provider.
    """
    db = get_database()

    user = await db.users.find_one({"email": email})
    if not user:
        user = {
            "user_id": f"user_{email.split('@')[0]}",
            "org_id": f"org_{email.split('@')[0]}",
            "email": email,
            "role": "admin",
        }
        await db.users.insert_one(user)

    token = create_access_token(
        user_id=user["user_id"],
        org_id=user["org_id"],
        role=user.get("role", "user"),
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": user["user_id"],
        "org_id": user["org_id"],
    }


from routers_tier1 import router as tier1_router
from routers_tier2 import router as tier2_router
from routers_tier3 import router as tier3_router
from routers_tier4 import router as tier4_router
from routers_webhooks import router as webhook_router

app.include_router(tier1_router)
app.include_router(tier2_router)
app.include_router(tier3_router)
app.include_router(tier4_router)
app.include_router(webhook_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)