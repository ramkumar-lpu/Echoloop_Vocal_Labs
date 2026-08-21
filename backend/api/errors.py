"""Error helpers and exception handlers for the backend API.

Provides consistent error formatting and HTTP status mapping
across all Module 11 endpoints.
"""

from __future__ import annotations

from fastapi import HTTPException
from pydantic import BaseModel

from backend.schemas.evaluation_api import ErrorCode, ErrorResponse


def raise_validation_error(message: str, request_id: str = "") -> HTTPException:
    """Raise HTTP 400 validation error."""
    raise HTTPException(
        status_code=400,
        detail=ErrorResponse(
            error={
                "code": ErrorCode.VALIDATION_ERROR,
                "message": message,
                "request_id": request_id,
                "details": {},
            }
        ).model_dump(),
    )


def raise_evaluation_not_found(evaluation_id: str, request_id: str = "") -> HTTPException:
    """Raise HTTP 404 evaluation-not-found error."""
    raise HTTPException(
        status_code=404,
        detail=ErrorResponse(
            error={
                "code": ErrorCode.EVALUATION_NOT_FOUND,
                "message": f"Evaluation {evaluation_id} not found",
                "request_id": request_id,
                "details": {},
            }
        ).model_dump(),
    )


def raise_run_not_found(run_id: str, request_id: str = "") -> HTTPException:
    """Raise HTTP 404 run-not-found error."""
    raise HTTPException(
        status_code=404,
        detail=ErrorResponse(
            error={
                "code": ErrorCode.RUN_NOT_FOUND,
                "message": f"Harness run {run_id} not found",
                "request_id": request_id,
                "details": {},
            }
        ).model_dump(),
    )


def raise_regression_not_found(report_id: str, request_id: str = "") -> HTTPException:
    """Raise HTTP 404 regression-not-found error."""
    raise HTTPException(
        status_code=404,
        detail=ErrorResponse(
            error={
                "code": ErrorCode.REGRESSION_NOT_FOUND,
                "message": f"Regression report {report_id} not found",
                "request_id": request_id,
                "details": {},
            }
        ).model_dump(),
    )


def raise_evaluation_failed(message: str = "Evaluation could not be completed.",
                          request_id: str = "", error_code: ErrorCode = ErrorCode.EVALUATION_FAILED) -> HTTPException:
    """Raise HTTP 500 evaluation-failed error."""
    raise HTTPException(
        status_code=500,
        detail=ErrorResponse(
            error={
                "code": error_code,
                "message": message,
                "request_id": request_id,
                "details": {},
            }
        ).model_dump(),
    )


def raise_internal_error(message: str = "Unexpected internal error.",
                        request_id: str = "") -> HTTPException:
    """Raise HTTP 500 internal error."""
    raise HTTPException(
        status_code=500,
        detail=ErrorResponse(
            error={
                "code": ErrorCode.INTERNAL_ERROR,
                "message": message,
                "request_id": request_id,
                "details": {},
            }
        ).model_dump(),
    )


def adapt_langgraph_error(error: Exception, execution_id: str) -> HTTPException:
    """Convert a LangGraph adapter error into an HTTP response.

    The adapter should have already validated input before calling
    EvaluationService; this handler catches unexpected failures.
    """
    err_msg = str(error)
    # Map known adapter error types
    if "MISSING_RESPONSE" in err_msg:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                error={
                    "code": ErrorCode.MISSING_RESPONSE,
                    "message": err_msg,
                    "request_id": execution_id,
                    "details": {},
                }
            ).model_dump(),
        )
    if "MISSING_EXECUTION_ID" in err_msg:
        raise HTTPException(
            status_code=400,
            detail=ErrorResponse(
                error={
                    "code": ErrorCode.MISSING_EXECUTION_ID,
                    "message": err_msg,
                    "request_id": execution_id,
                    "details": {},
                }
            ).model_dump(),
    )
    # Default
    raise HTTPException(
        status_code=400,
        detail=ErrorResponse(
            error={
                "code": ErrorCode.MAPPING_ERROR,
                "message": err_msg,
                "request_id": execution_id,
                "details": {},
            }
        ).model_dump(),
)