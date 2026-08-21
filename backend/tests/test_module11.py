"""Module 11 backend API tests.

Tests the evaluation, harness, and regression endpoints
without duplicating evaluation logic.
"""

from __future__ import annotations

import json
import pytest

from fastapi.testclient import TestClient

from backend.schemas.evaluation_api import (
    EvaluationRequest, EvaluationResponse, EvaluationRunRequest,
    EvaluationRunResponse, RegressionRequest, RegressionResponse,
    ErrorCode, ErrorResponse, HealthCheck
)
from backend.repositories.evaluation_repository import EvaluationRepository, InMemoryEvaluationRepository
from backend.api.errors import (
    raise_validation_error, raise_evaluation_not_found,
    raise_run_not_found, raise_regression_not_found,
    raise_evaluation_failed, raise_internal_error,
    adapt_langgraph_error
)


@pytest.fixture
def client():
    """FastAPI test client with Module 11 routes."""
    from backend.main import app  # Will create this; fallback to inline
    return TestClient(app)


@pytest.fixture
def repo():
    """In-memory evaluation repository."""
    return InMemoryEvaluationRepository()


# --- Helpers ---

def _make_eval_request(**overrides) -> EvaluationRequest:
    """Build a minimal valid EvaluationRequest."""
    base = {
        "execution_id": "exec-001",
        "user_input": "Sort [3, 1, 2]",
        "actual_response": "[1, 2, 3]",
        "expected_behavior": "Return ascending order.",
        "expected_result": "[1, 2, 3]",
        "conversation_context": [],
        "scenario": {"scenario_id": "TEST-001"},
        "agent_version": "v1",
        "metadata": {},
    }
    base.update(overrides)
    return EvaluationRequest(**base)


def _make_eval_model() -> EvaluationRequest:
    """Build a minimal valid EvaluationRequest (returns the model, not dump)."""
    return _make_eval_request()


# --- Tests ---

class TestEvaluateEndpoint:
    """POST /api/v1/evaluations"""

    def test_successful_evaluation(self, client, repo):
        """Successful evaluation returns 201 with EvaluationResponse."""
        request = _make_eval_model()
        response = client.post("/api/v1/evaluations", json=request.model_dump())
        assert response.status_code == 201
        data = response.json()
        assert "evaluation_id" in data
        assert data["execution_id"] == "exec-001"
        assert data["status"] in ("pass", "fail")
        assert "score" in data
        assert "confidence" in data
        repo.save(response.json())  # type: ignore

    def test_missing_user_input(self, client, repo):
        """Missing user_input returns 400."""
        request = _make_eval_request(user_input="")
        response = client.post("/api/v1/evaluations", json=request.model_dump())
        assert response.status_code == 400

    def test_missing_actual_response(self, client, repo):
        """Missing actual_response returns 400."""
        request = _make_eval_request(actual_response="")
        response = client.post("/api/v1/evaluations", json=request.model_dump())
        assert response.status_code == 400


class GetEvaluationTests:
    """GET /api/v1/evaluations/{evaluation_id}"""

    def test_get_existing_evaluation(self, client, repo):
        """Retrieving a stored evaluation returns 200."""
        # First create one
        request = _make_eval_request()
        create_resp = client.post("/api/v1/evaluations", json=request.model_dump())
        eval_id = create_resp.json()["evaluation_id"]
        # Then retrieve
        get_resp = client.get(f"/api/v1/evaluations/{eval_id}")
        assert get_resp.status_code == 200
        assert get_resp.json()["evaluation_id"] == eval_id

    def test_get_nonexistent_evaluation(self, client, repo):
        """Retrieving a non-existent evaluation returns 404."""
        resp = client.get("/api/v1/evaluations/nonexistent-id")
        assert resp.status_code == 404


class TestHarnessRun:
    """POST /api/v1/evaluations/runs"""

    def test_harness_run(self, client, repo):
        """Running the harness returns a 20-test run result."""
        request = EvaluationRunRequest(agent_version="v1")
        response = client.post("/api/v1/evaluations/runs", json=request.model_dump())
        assert response.status_code == 200
        data = response.json()
        assert data["total_tests"] == 20
        assert data["agent_version"] == "v1"

    def test_get_harness_run(self, client, repo):
        """Retrieving a stored harness run returns 200."""
        # First run one
        run_req = EvaluationRunRequest(agent_version="v1")
        run_resp = client.post("/api/v1/evaluations/runs", json=run_req.model_dump())
        run_id = run_resp.json()["run_id"]
        # Retrieve
        get_resp = client.get(f"/api/v1/evaluations/runs/{run_id}")
        assert get_resp.status_code == 200
        assert get_resp.json()["run_id"] == run_id


class TestRegressionEndpoint:
    """POST /api/v1/evaluations/regression / GET /api/v1/evaluations/regression/{report_id}"""

    def test_regression_request(self, client, repo):
        """Regression comparison returns a RegressionResponse."""
        # First store two run results
        baseline = EvaluationRunResponse(
            run_id="run-v1", agent_version="v1", total_tests=20,
            passed_tests=15, failed_tests=5, execution_errors=0,
            pass_rate=0.75, average_score=72.0, median_score=75.0,
            min_score=50.0, max_score=90.0, average_confidence=0.75,
            failure_rate=0.25, review_rate=0.5, human_review_rate=0.25,
            re_evaluation_rate=0.1, escalation_rate=0.2,
            failure_distribution={}, severity_distribution={},
            dimension_averages={}, results=[]
        )
        candidate = EvaluationRunResponse(
            run_id="run-v2", agent_version="v2", total_tests=20,
            passed_tests=18, failed_tests=2, execution_errors=0,
            pass_rate=0.9, average_score=84.0, median_score=85.0,
            min_score=60.0, max_score=95.0, average_confidence=0.85,
            failure_rate=0.1, review_rate=0.3, human_review_rate=0.15,
            re_evaluation_rate=0.05, escalation_rate=0.1,
            failure_distribution={}, severity_distribution={},
            dimension_averages={}, results=[]
        )
        repo.save(baseline)
        repo.save(candidate)

        request = RegressionRequest(
            baseline_run_id="run-v1", candidate_run_id="run-v2"
        )
        response = client.post("/api/v1/evaluations/regression", json=request.model_dump())
        assert response.status_code == 200
        data = response.json()
        assert "report_id" in data
        assert data["baseline_version"] == "v1"
        assert data["candidate_version"] == "v2"

    def test_missing_baseline_run(self, client, repo):
        """Missing baseline run returns 404."""
        request = RegressionRequest(
            baseline_run_id="nonexistent", candidate_run_id="run-v2"
        )
        response = client.post("/api/v1/evaluations/regression", json=request.model_dump())
        assert response.status_code == 404

    def test_missing_candidate_run(self, client, repo):
        """Missing candidate run returns 404."""
        baseline = EvaluationRunResponse(
            run_id="run-v1", agent_version="v1", total_tests=20,
            passed_tests=15, failed_tests=5, execution_errors=0,
            pass_rate=0.75, average_score=72.0, median_score=75.0,
            min_score=50.0, max_score=90.0, average_confidence=0.75,
            failure_rate=0.25, review_rate=0.5, human_review_rate=0.25,
            re_evaluation_rate=0.1, escalation_rate=0.2,
            failure_distribution={}, severity_distribution={},
            dimension_averages={}, results=[]
        )
        repo.save(baseline)
        request = RegressionRequest(
            baseline_run_id="run-v1", candidate_run_id="nonexistent"
        )
        response = client.post("/api/v1/evaluations/regression", json=request.model_dump())
        assert response.status_code == 404


class TestHealthCheck:
    """GET /api/v1/evaluations/health"""

    def test_health_check(self, client):
        """Health check returns 200 with status."""
        response = client.get("/api/v1/evaluations/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("healthy", "ok")


class TestErrorResponses:
    """Test consistent error response format."""

    def test_validation_error(self, client):
        """400 validation error has consistent format."""
        resp = client.post(
            "/api/v1/evaluations",
            json={"execution_id": "x"}  # missing required fields
        )
        assert resp.status_code == 400
        body = resp.json()
        assert "error" in body
        assert "code" in body["error"]
        assert "message" in body["error"]
        assert "request_id" in body["error"]

    def test_not_found_error(self, client):
        """404 has consistent format."""
        resp = client.get("/api/v1/evaluations/nonexistent")
        assert resp.status_code == 404
        body = resp.json()
        assert "error" in body
        assert "code" in body["error"]

    def test_regression_not_found(self, client, repo):
        """404 for missing regression report."""
        # First ensure no reports exist; just test the endpoint directly
        resp = client.get("/api/v1/evaluations/regression/nonexistent-report")
        assert resp.status_code == 404


class TestLangGraphAdapterIntegration:
    """Integration tests for LangGraph adapter error handling."""

    def test_adapter_missing_response(self, client):
        """MISSING_RESPONSE error from adapter."""
        # This tests the adapt_langgraph_error mapping
        err = adapt_langgraph_error(Exception("No final agent response was found."), "exec-001")
        assert err.status_code == 400

    def test_adapter_missing_execution_id(self, client):
        """MISSING_EXECUTION_ID error from adapter."""
        err = adapt_langgraph_error(Exception("LangGraph execution input missing execution_id."), "unknown")
        assert err.status_code == 400