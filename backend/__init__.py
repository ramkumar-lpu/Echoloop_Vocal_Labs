"""Module 11 backend integration contract.

Exposes evaluation, harness and regression endpoints that wrap
Raiyan's evaluation pipeline (EvaluationService, EvaluationHarness,
RegressionEngine) without duplicating their logic.

Do NOT modify Ram's LangGraph internals.
Do NOT duplicate evaluation logic (Judge/Scoring/Confidence/Failure/Review).
Do NOT add FastAPI endpoints if the project already provides them.
"""

from __future__ import annotations

from .api.evaluations import router as evaluations_router
from .api.errors import (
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

__all__ = [
    "router",
    "raise_validation_error",
    "raise_evaluation_not_found",
    "raise_run_not_found",
    "raise_regression_not_found",
    "raise_evaluation_failed",
    "raise_internal_error",
    "adapt_langgraph_error",
    "get_evaluation_repository",
    "get_evaluation_service",
    "get_regression_engine",
    "get_regression_config",
    "get_evaluation_harness",
    "get_error_codes",
]