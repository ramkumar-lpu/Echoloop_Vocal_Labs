"""API-facing schemas for Module 11 backend evaluation contracts.

These schemas separate the public API contract from internal implementation
schemas. They Pydantic models used for request validation and response serialization.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class EvaluationRequest(BaseModel):
    """Request payload for POST /api/v1/evaluations.

    Contains all information needed to evaluate an agent call.
    Expected behavior/result may come from the scenario/metadata if not
    provided directly (LIVE mode support).
    """

    execution_id: str = Field(min_length=1, description="Unique LangGraph execution ID.")
    user_input: str = Field(default="", description="The user's request/utterance.")
    actual_response: str = Field(default="", description="The agent's actual response.")
    expected_behavior: Optional[str] = Field(
        default=None, description="How the agent should behave; may come from scenario."
    )
    expected_result: Optional[str] = Field(
        default=None, description="The correct/expected answer; may come from scenario."
    )
    conversation_context: List[Any] = Field(
        default_factory=list, description="Prior conversation history."
    )
    scenario: Optional[Dict[str, Any]] = Field(
        default=None, description="Scenario metadata (scenario_id, expected_behavior, etc.)."
    )
    agent_version: str = Field(min_length=1, description="Agent version being evaluated.")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata (api keys filtered out)."
    )

    class Config:
        """Allow extra fields from LangGraph state without validation error."""

        extra = "allow"


class EvaluationResponse(BaseModel):
    """Response payload for GET /api/v1/evaluations/{evaluation_id}.

    Contains the structured evaluation result returned by EvaluationService.
    """

    evaluation_id: str = Field(min_length=1, description="Unique evaluation ID.")
    execution_id: str = Field(min_length=1, description="Original execution ID.")
    status: str = Field(min_length=1, description="Final evaluation status.")
    score: float = Field(ge=0.0, le=100.0, description="Overall score (0-100).")
    confidence: float = Field(ge=0.0, le=1.0, description="Evaluation confidence (0-1).")
    failure: Optional[Dict[str, Any]] = Field(
        default=None, description="Failure detection result."
    )
    review_decision: Optional[Dict[str, Any]] = Field(
        default=None, description="Handle-being-wrong engine decision."
    )
    dimensions: Dict[str, float] = Field(
        default_factory=dict, description="Per-dimension scores."
    )
    timestamps: Dict[str, Any] = Field(
        default_factory=dict, description="Timestamp metadata."
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Safe metadata (secrets filtered)."
    )


class EvaluationRunRequest(BaseModel):
    """Request payload for POST /api/v1/evaluations/runs.

    Triggers the 20-test harness for a given agent version.
    """

    agent_version: str = Field(min_length=1, description="Agent version to run harness against.")
    mode: str = Field(default="sequential", description="Execution mode: sequential or concurrent.")
    test_ids: Optional[List[str]] = Field(
        default=None, description="Optional subset of test IDs to run (defaults to all 20)."
    )
    tags: Optional[List[str]] = Field(
        default=None, description="Optional filter by tags (runs tests matching any tag)."
    )


class EvaluationRunResponse(BaseModel):
    """Response payload for GET /api/v1/evaluations/runs/{run_id}.

    Contains the TestRunResult serialized for API consumption.
    """

    run_id: str = Field(min_length=1, description="Harness run identifier.")
    agent_version: str = Field(min_length=1, description="Agent version that was run.")
    total_tests: int = Field(ge=0, description="Total number of tests.")
    passed_tests: int = Field(ge=0, description="Number of passed tests.")
    failed_tests: int = Field(ge=0, description="Number of failed tests.")
    execution_errors: int = Field(ge=0, description="Tests that crashed.")
    pass_rate: float = Field(ge=0.0, le=1.0, description="Pass rate as fraction.")
    average_score: float = Field(ge=0.0, le=100.0, description="Average overall score.")
    median_score: float = Field(ge=0.0, le=100.0, description="Median overall score.")
    min_score: float = Field(ge=0.0, le=100.0, description="Minimum overall score.")
    max_score: float = Field(ge=0.0, le=100.0, description="Maximum overall score.")
    average_confidence: float = Field(ge=0.0, le=1.0, description="Average evaluation confidence.")
    failure_rate: float = Field(ge=0.0, le=1.0, description="Failure rate as fraction.")
    review_rate: float = Field(ge=0.0, le=1.0, description="Review rate as fraction.")
    human_review_rate: float = Field(ge=0.0, le=1.0, description="Human review rate.")
    re_evaluation_rate: float = Field(ge=0.0, le=1.0, description="Re-evaluation rate.")
    escalation_rate: float = Field(ge=0.0, le=1.0, description="Escalation rate.")
    failure_distribution: Dict[str, int] = Field(
        default_factory=dict, description="Count of each failure type."
    )
    severity_distribution: Dict[str, int] = Field(
        default_factory=dict, description="Count of each severity level."
    )
    dimension_averages: Dict[str, float] = Field(
        default_factory=dict, description="Average per-dimension scores."
    )
    results: List[Dict[str, Any]] = Field(
        default_factory=list, description="Per-test results summary."
    )


class RegressionRequest(BaseModel):
    """Request payload for POST /api/v1/evaluations/regression.

    Compares two agent version runs using the RegressionEngine.
    """

    baseline_run_id: str = Field(min_length=1, description="ID of the baseline run (e.g. 'run-v1').")
    candidate_run_id: str = Field(min_length=1, description="ID of the candidate run (e.g. 'run-v2').")


class RegressionResponse(BaseModel):
    """Response payload for GET /api/v1/evaluations/regression/{report_id}.

    Contains the RegressionReport serialized for API consumption.
    """

    report_id: str = Field(min_length=1, description="Regression report identifier.")
    baseline_version: str = Field(min_length=1, description="Baseline agent version.")
    candidate_version: str = Field(min_length=1, description="Candidate agent version.")
    baseline_score: float = Field(ge=0.0, le=100.0, description="Baseline overall score.")
    candidate_score: float = Field(ge=0.0, le=100.0, description="Candidate overall score.")
    score_change: float = Field(description="candidate_score - baseline_score.")
    baseline_pass_rate: float = Field(ge=0.0, le=1.0, description="Baseline pass rate.")
    candidate_pass_rate: float = Field(ge=0.0, le=1.0, description="Candidate pass rate.")
    pass_rate_change: float = Field(description="candidate - baseline in percentage-point units.")
    baseline_failure_rate: float = Field(ge=0.0, le=1.0, description="Baseline failure rate.")
    candidate_failure_rate: float = Field(ge=0.0, le=1.0, description="Candidate failure rate.")
    failure_rate_change: float = Field(description="candidate - baseline.")
    baseline_confidence: float = Field(ge=0.0, le=1.0, description="Baseline average confidence.")
    candidate_confidence: float = Field(ge=0.0, le=1.0, description="Candidate average confidence.")
    confidence_change: float = Field(description="candidate - baseline.")
    overall_status: str = Field(description="RegressionType value (e.g. 'improvement', 'critical_regression').")
    regression_detected: bool = Field(description="True when candidate materially underperforms.")
    critical_regression: bool = Field(description="True when a critical failure was introduced.")
    improved_tests: List[str] = Field(default_factory=list, description="Tests that improved (FAIL->PASS).")
    regressed_tests: List[str] = Field(default_factory=list, description="Tests that regressed (PASS->FAIL).")
    persistent_failures: List[str] = Field(
        default_factory=list, description="Tests that continue to FAIL with same classification."
    )
    failure_type_changes: List[Dict[str, Any]] = Field(
        default_factory=list, description="Tests whose failure classification changed."
    )
    dimension_changes: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict, description="Per-dimension candidate - baseline deltas."
    )
    recommendations: List[str] = Field(default_factory=list, description="Deterministic recommendations.")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata.")


class ErrorCode(str):
    """Standardized error codes for API responses."""

    VALIDATION_ERROR = "VALIDATION_ERROR"
    EVALUATION_NOT_FOUND = "EVALUATION_NOT_FOUND"
    EVALUATION_FAILED = "EVALUATION_FAILED"
    HARNESS_FAILED = "HARNESS_FAILED"
    RUN_NOT_FOUND = "RUN_NOT_FOUND"
    REGRESSION_NOT_FOUND = "REGRESSION_NOT_FOUND"
    REGRESSION_FAILED = "REGRESSION_FAILED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    MISSING_RESPONSE = "MISSING_RESPONSE"
    MISSING_EXECUTION_ID = "MISSING_EXECUTION_ID"
    INVALID_STATE = "INVALID_STATE"
    MISSING_EXPECTATION = "MISSING_EXPECTATION"
    MAPPING_ERROR = "MAPPING_ERROR"
    ADAPTER_EVALUATION_ERROR = "ADAPTER_EVALUATION_ERROR"


class ErrorResponse(BaseModel):
    """Standardized error response for all API endpoints."""

    error: Dict[str, Any] = Field(
        description="Structured error object with code, message, request_id, and details."
    )

    class Config:
        """Force serialized name `error` at root."""

        json_encoders = {dict: lambda v: v}


class LangGraphAdapterErrorResponse(BaseModel):
    """Error response from LangGraph adapter integration."""

    error: Dict[str, Any] = Field(
        description="LangGraph adapter error with type, execution_id, and message."
    )


class HealthCheck(BaseModel):
    """Simple health-check endpoint payload."""

    status: str = Field(default="healthy", description="Service health status.")
    version: str = Field(default="eval-service-v1", description="Service version.")
    modules: List[str] = Field(
        default_factory=lambda: ["foundation", "judge", "scoring", "confidence", "failure", "review", "harness", "regression", "service", "langgraph", "backend"]
    )