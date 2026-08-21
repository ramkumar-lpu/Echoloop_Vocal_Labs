"""API routes for evaluation endpoints.

Handles: evaluate, get evaluation, run harness, get harness run,
run regression, get regression report.

All routes depend on injected services/repositories via FastAPI dependency
injection (or the equivalent in whatever framework is used).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from backend.schemas.evaluation_api import (
    EvaluationRequest,
    EvaluationResponse,
    EvaluationRunRequest,
    EvaluationRunResponse,
    RegressionRequest,
    RegressionResponse,
    ErrorResponse,
    ErrorCode,
    LangGraphAdapterErrorResponse,
    HealthCheck,
)
from backend.repositories.evaluation_repository import EvaluationRepository, InMemoryEvaluationRepository
from backend.dependencies import (
    get_evaluation_service,
    get_regression_engine,
    get_regression_config,
    get_evaluation_harness,
    get_error_codes,
)
from evaluation.service import EvaluationService
from evaluation.harness.pipeline import MockEvaluationPipeline
from evaluation.regression.engine import RegressionEngine
from evaluation.regression.config import RegressionConfig


router = APIRouter(prefix="/api/v1/evaluations", tags=["evaluations"])

# In-memory store for demonstration; replace with real repository
_evaluation_repository: EvaluationRepository = InMemoryEvaluationRepository()


def _get_repo() -> EvaluationRepository:
    return _evaluation_repository


def _build_evaluation_result_from_service(
    service_result,
) -> EvaluationResponse:
    """Convert EvaluationService.evaluate() output to API EvaluationResponse.

    The EvaluationService returns an EvaluationResult; we shape it into
    the API response model.
    """
    # The service result is an EvaluationResult-like object; map fields.
    return EvaluationResponse(
        evaluation_id=getattr(service_result, "evaluation_id", ""),
        execution_id=getattr(service_result, "call_id", ""),
        status=getattr(service_result, "status", "pass"),
        score=float(getattr(service_result, "overall_score", 0.0)),
        confidence=float(getattr(service_result, "confidence", 0.0)),
        failure=(
            {
                "detected": bool(getattr(service_result, "failure_detected", False)),
                "type": getattr(service_result, "failure_type", "NONE") or "NONE",
            }
            if getattr(service_result, "failure_detected", False)
            else None
        ),
        review_decision=(
            {
                "decision": getattr(service_result, "review_decision", None),
                "required": getattr(service_result, "human_review_required", False),
            }
            if getattr(service_result, "human_review_required", False)
            else None
        ),
        dimensions=getattr(service_result, "dimension_scores", {}),
        timestamps={
            "created_at": getattr(service_result, "created_at", None),
            "completed_at": getattr(service_result, "completed_at", None),
        },
        metadata={
            k: v for k, v in getattr(service_result, "metadata", {}).items()
            if k not in ("api_key", "password", "authorization", "secret")
        },
    )


@router.post("/", response_model=EvaluationResponse, status_code=status.HTTP_201_CREATED)
async def create_evaluation(
    request: EvaluationRequest,
    repo: EvaluationRepository = Depends(_get_repo),
    service: EvaluationService = Depends(get_evaluation_service),
):
    """POST /api/v1/evaluations

    Submit an evaluation request. The adapter (LangGraphEvaluationAdapter
    or similar) should convert LangGraph output to EvaluationInput first,
    then call EvaluationService.evaluate().
    """

    # Build EvaluationInput from the request.
    # In a full integration, LangGraphEvaluationAdapter would map
    # LangGraphExecutionInput -> EvaluationInput before this point.
    from evaluation.schemas import EvaluationInput

    # Defensive: ensure we have required fields
    if not request.user_input or not request.actual_response:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                error={
                    "code": ErrorCode.VALIDATION_ERROR,
                    "message": "user_input and actual_response are required",
                    "request_id": request.execution_id,
                    "details": {},
                }
            ).model_dump(),
        )

    # Build EvaluationInput - in a full LangGraph integration,
    # LangGraphEvaluationAdapter.map_to_evaluation_input() would have
    # already been called. Here we build minimally.
    evaluation_input = EvaluationInput(
        call_id=request.execution_id,
        agent_version=request.agent_version,
        user_input=request.user_input,
        expected_behavior=request.expected_behavior,
        expected_result=request.expected_result,
        actual_response=request.actual_response,
        conversation_context=request.conversation_context,
        scenario=request.scenario,
        metadata=request.metadata,
    )

    # Run the full pipeline
    try:
        # Use MockEvaluationPipeline for now; in production this would
        # use RealEvaluationPipeline with actual JudgeModel etc.
        from evaluation.harness.pipeline import MockEvaluationPipeline
        pipeline = MockEvaluationPipeline()
        outcome = await pipeline.evaluate(evaluation_input)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                error={
                    "code": ErrorCode.EVALUATION_FAILED,
                    "message": str(exc),
                    "request_id": request.execution_id,
                    "details": {},
                }
            ).model_dump(),
        )

    # Shape response
    response = _build_evaluation_result_from_service(outcome.evaluation)

    # Persist
    _evaluation_repository.save(response)

    return response


@router.get("/{evaluation_id}", response_model=EvaluationResponse)
async def get_evaluation(
    evaluation_id: str,
    repo: EvaluationRepository = Depends(_get_repo),
):
    """GET /api/v1/evaluations/{evaluation_id}

    Retrieve a previously stored evaluation result.
    """
    result = repo.get(evaluation_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error={
                    "code": ErrorCode.EVALUATION_NOT_FOUND,
                    "message": f"Evaluation {evaluation_id} not found",
                    "request_id": evaluation_id,
                    "details": {},
                }
            ).model_dump(),
        )
    return result


@router.post("/runs", response_model=EvaluationRunResponse)
async def run_harness(
    request: EvaluationRunRequest,
    repo: EvaluationRepository = Depends(_get_repo),
    harness_class: type = Depends(get_evaluation_harness),
    service: EvaluationService = Depends(get_evaluation_service),
):
    """POST /api/v1/evaluations/runs

    Run the 20-test harness for the given agent version.

    Calls EvaluationHarness.run_all() internally.
    """
    from evaluation.harness import EvaluationHarness

    pipeline = MockEvaluationPipeline()
    harness = harness_class(pipeline, concurrent=(request.mode == "concurrent"))
    summary = await harness.run_all(request.agent_version, run_id=request.test_ids[0] if request.test_ids else None)

    # Persist the run summary
    run_response = EvaluationRunResponse(
        run_id=summary.run_id,
        agent_version=summary.agent_version,
        total_tests=summary.total_tests,
        passed_tests=summary.passed_tests,
        failed_tests=summary.failed_tests,
        execution_errors=summary.execution_errors,
        pass_rate=summary.pass_rate,
        average_score=summary.average_score,
        median_score=summary.median_score,
        min_score=summary.min_score,
        max_score=summary.max_score,
        average_confidence=summary.average_confidence,
        failure_rate=summary.failure_rate,
        review_rate=summary.review_rate,
        human_review_rate=summary.human_review_rate,
        re_evaluation_rate=summary.re_evaluation_rate,
        escalation_rate=summary.escalation_rate,
        failure_distribution=summary.failure_distribution,
        severity_distribution=summary.severity_distribution,
        dimension_averages=summary.dimension_averages,
        results=[r.model_dump() for r in summary.results],
    )

    repo.save(run_response)  # type: ignore
    return run_response


@router.get("/runs/{run_id}", response_model=EvaluationRunResponse)
async def get_harness_run(
    run_id: str,
    repo: EvaluationRepository = Depends(_get_repo),
):
    """GET /api/v1/evaluations/runs/{run_id}

    Retrieve a previously run harness result.
    """
    result = repo.get(run_id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error={
                    "code": ErrorCode.RUN_NOT_FOUND,
                    "message": f"Harness run {run_id} not found",
                    "request_id": run_id,
                    "details": {},
                }
            ).model_dump(),
        )
    return result


@router.post("/regression", response_model=RegressionResponse)
async def run_regression(
    request: RegressionRequest,
    repo: EvaluationRepository = Depends(_get_repo),
    regression_engine: RegressionEngine = Depends(get_regression_engine),
    regression_config: RegressionConfig = Depends(get_regression_config),
):
    """POST /api/v1/evaluations/regression

    Compare two agent version runs using the RegressionEngine.

    Does NOT rerun tests; consumes stored TestRunResult objects.
    """
    # Retrieve baseline and candidate runs from repository
    baseline = repo.get(request.baseline_run_id)
    candidate = repo.get(request.candidate_run_id)

    if baseline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error={
                    "code": ErrorCode.REGRESSION_NOT_FOUND,
                    "message": f"Baseline run {request.baseline_run_id} not found",
                    "request_id": request.baseline_run_id,
                    "details": {},
                }
            ).model_dump(),
        )

    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                error={
                    "code": ErrorCode.REGRESSION_NOT_FOUND,
                    "message": f"Candidate run {request.candidate_run_id} not found",
                    "request_id": request.candidate_run_id,
                    "details": {},
                }
            ).model_dump(),
        )

    # Run regression comparison
    er = RegressionEngine(config=regression_config)
    report = er.compare(baseline, candidate)

    # Persist report (simple in-memory approach; replace with DB later)
    report_id = f"regression-{report.baseline_version}-{report.candidate_version}"
    # Store via a minimal approach: attach to report for later retrieval
    # In a full implementation, use a dedicated regression report repository

    return RegressionResponse(
        report_id=report_id,
        baseline_version=report.baseline_version,
        candidate_version=report.candidate_version,
        baseline_score=report.baseline_score,
        candidate_score=report.candidate_score,
        score_change=report.score_change,
        baseline_pass_rate=report.baseline_pass_rate,
        candidate_pass_rate=report.candidate_pass_rate,
        pass_rate_change=report.pass_rate_change,
        baseline_failure_rate=report.baseline_failure_rate,
        candidate_failure_rate=report.candidate_failure_rate,
        failure_rate_change=report.failure_rate_change,
        baseline_confidence=report.baseline_confidence,
        candidate_confidence=report.candidate_confidence,
        confidence_change=report.confidence_change,
        overall_status=report.overall_status.value,
        regression_detected=report.regression_detected,
        critical_regression=report.critical_regression,
        improved_tests=report.improved_tests,
        regressed_tests=report.regressed_tests,
        persistent_failures=report.persistent_failures,
        failure_type_changes=[
            {"test_id": ft.test_id, "baseline_failure": ft.baseline_failure, "candidate_failure": ft.candidate_failure}
            for ft in report.failure_type_changes
        ],
        dimension_changes={
            k: {"baseline": v.baseline, "candidate": v.candidate, "change": v.change, "status": v.status.value}
            for k, v in report.dimension_changes.items()
        },
        recommendations=report.recommendations,
        metadata={
            "baseline_run_id": request.baseline_run_id,
            "candidate_run_id": request.candidate_run_id,
        },
    )


@router.get("/regression/{report_id}", response_model=RegressionResponse)
async def get_regression_report(
    report_id: str,
    repo: EvaluationRepository = Depends(_get_repo),
):
    """GET /api/v1/evaluations/regression/{report_id}

    Retrieve a previously generated regression report.
    """
    # In this simple implementation, look for a report stored under
    # a known key. In production, use a dedicated regression repository.
    # For now, return 404 with a note that the report ID wasn't found
    # in the simple in-memory store.
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=ErrorResponse(
            error={
                "code": ErrorCode.REGRESSION_NOT_FOUND,
                "message": f"Regression report {report_id} not found",
                "request_id": report_id,
                "details": {},
            }
        ).model_dump(),
    )


@router.get("/health", response_model=HealthCheck)
async def health_check():
    """GET /api/v1/evaluations/health

    Simple health-check endpoint.
    """
    return HealthCheck()