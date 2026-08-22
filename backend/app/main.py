from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api import api_router
from app.database.connection import SessionLocal
from app.database.redis_client import get_redis_client

from app.config import config

app = FastAPI(
    title="EchoLoop API",
    description="Backend API for EchoLoop - Voice-Agent Failure Analysis, Simulation Twin & Regression Harness",
    version="1.0.0",
)

# Explicit allowed origins
origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "https://echoloop-vocal-labs.vercel.app"
]
if config.FRONTEND_URL:
    origins.append(config.FRONTEND_URL.rstrip("/"))

# Deduplicate origins
origins = list(set(origins))

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all domain routers
app.include_router(api_router)


@app.get("/health")
def health_check():
    """Basic service health check."""
    return {"status": "ok"}


@app.get("/health/dependencies")
def check_dependencies():
    """Inspects PostgreSQL and Redis connectivity, returning individual dependency statuses."""
    health_status = {
        "status": "ok",
        "database": "ok",
        "redis": "ok",
    }

    # 1. Check PostgreSQL connection
    db = None
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
    except Exception:
        health_status["database"] = "degraded"
        health_status["status"] = "degraded"
    finally:
        if db:
            db.close()

    # 2. Check Redis connection
    try:
        redis_client = get_redis_client()
        redis_client.ping()
    except Exception:
        health_status["redis"] = "degraded"
        health_status["status"] = "degraded"

    http_status = 200 if health_status["status"] == "ok" else 503
    return JSONResponse(status_code=http_status, content=health_status)