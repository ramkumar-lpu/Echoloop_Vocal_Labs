"""FastAPI application for Module 11 backend evaluation contracts."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.evaluations import router
from backend.api.errors import (
    raise_validation_error,
    raise_evaluation_not_found,
    raise_run_not_found,
    raise_regression_not_found,
    raise_evaluation_failed,
    raise_internal_error,
    adapt_langgraph_error,
)
from backend.dependencies import (
    get_evaluation_repository,
    get_evaluation_service,
    get_regression_engine,
    get_regression_config,
    get_evaluation_harness,
    get_error_codes,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager replacing deprecated on_event handlers."""
    # Startup
    from backend.repositories.evaluation_repository import InMemoryEvaluationRepository
    app.state.repo = InMemoryEvaluationRepository()
    yield
    # Shutdown
    app.state.repo = None


app = FastAPI(
    title="EchoLoop Backend API - Module 11",
    description="Backend integration contract for the EchoLoop evaluation system.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", include_in_schema=False)
async def health_check():
    """Simple health-check endpoint."""
    return {
        "status": "healthy",
        "version": "eval-service-v1",
        "modules": [
            "foundation", "judge", "scoring", "confidence",
            "failure", "review", "harness", "regression",
            "service", "langgraph", "backend"
        ],
    }


app.include_router(router)
print(f"DEBUG: Router included, total routes: {len(app.routes)}")