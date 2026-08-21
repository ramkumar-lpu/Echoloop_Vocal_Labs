"""Dependency injection for the backend API layer.

Configures and provides the services and repositories used by API routes.
This keeps routes thin and testable.
"""

from __future__ import annotations

from typing import Optional

from backend.repositories.evaluation_repository import EvaluationRepository, InMemoryEvaluationRepository
from backend.schemas.evaluation_api import (
    EvaluationRequest,
    EvaluationResponse,
    EvaluationRunRequest,
    EvaluationRunResponse,
    RegressionRequest,
    RegressionResponse,
    ErrorCode,
    ErrorResponse,
)
from evaluation.service import EvaluationService, EvaluationPipelineAdapter
from evaluation.harness.pipeline import EvaluationPipeline, RealEvaluationPipeline, MockEvaluationPipeline
from evaluation.regression.engine import RegressionEngine, RegressionConfig
from evaluation.regression.reporter import save_report_json, build_console_report


def get_evaluation_repository() -> EvaluationRepository:
    """Provide the evaluation repository dependency.

    Returns InMemoryEvaluationRepository by default; in production this
    would be replaced with a database-backed implementation.
    """
    return InMemoryEvaluationRepository()


def get_evaluation_service() -> EvaluationService:
    """Provide the EvaluationService dependency.

    Assembles the full pipeline: Judge -> Scoring -> Confidence ->
    Failure Detection -> Handle-Being-Wrong.
    """
    from evaluation.service import EvaluationService as _EvalService
    # Build with default dependencies (MockEvaluationPipeline for CI)
    from evaluation.harness.pipeline import MockEvaluationPipeline
    pipeline = MockEvaluationPipeline()
    return EvaluationService(
        judge_model=None,  # Will use defaults inside evaluate()
        scoring_engine=None,
        confidence_engine=None,
        failure_detector=None,
        review_engine=None,
        config=None,
    )


def get_regression_engine() -> RegressionEngine:
    """Provide the RegressionEngine dependency."""
    return RegressionEngine()


def get_regression_config() -> RegressionConfig:
    """Provide configurable regression thresholds."""
    return RegressionConfig()


def get_evaluation_harness() -> type:
    """Provide the harness class reference.

    Routes will call EvaluationHarness.run_all() via the service.
    """
    from evaluation.harness import EvaluationHarness
    return EvaluationHarness


def get_error_codes() -> Dict[str, str]:
    """Provide the standardized error code mapping."""
    from backend.schemas.evaluation_api import ErrorCode
    return {
        "VALIDATION_ERROR": ErrorCode.VALIDATION_ERROR,
        "EVALUATION_NOT_FOUND": ErrorCode.EVALUATION_NOT_FOUND,
        "EVALUATION_FAILED": ErrorCode.EVALUATION_FAILED,
        "HARNESS_FAILED": ErrorCode.HARNESS_FAILED,
        "RUN_NOT_FOUND": ErrorCode.RUN_NOT_FOUND,
        "REGRESSION_NOT_FOUND": ErrorCode.REGRESSION_NOT_FOUND,
        "REGRESSION_FAILED": ErrorCode.REGRESSION_FAILED,
        "INTERNAL_ERROR": ErrorCode.INTERNAL_ERROR,
    }