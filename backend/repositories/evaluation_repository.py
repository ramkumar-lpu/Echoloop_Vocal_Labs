"""Repository interface and in-memory implementation for evaluation results.

This abstraction allows the API layer to persist/retrieve evaluation results
without coupling to a specific database. For production use, replace
InMemoryEvaluationRepository with a PostgreSQL-backed implementation.

The interface is intentionally minimal: save and get by ID.
"""

from __future__ import annotations

from typing import Dict, Optional, Union

from backend.schemas.evaluation_api import EvaluationResponse, EvaluationRunResponse


class EvaluationRepository:
    """Abstract interface for evaluation result storage."""

    def save(self, evaluation: Union[EvaluationResponse, EvaluationRunResponse, dict]) -> None:
        """Persist an evaluation result.

        Subclasses must implement this method.
        """
        raise NotImplementedError("Subclasses must implement save()")

    def get(self, evaluation_id: str) -> Optional[EvaluationResponse]:
        """Retrieve an evaluation result by ID.

        Returns None if not found.
        """
        raise NotImplementedError("Subclasses must implement get()")

    def exists(self, evaluation_id: str) -> bool:
        """Check whether an evaluation ID exists in storage."""
        raise NotImplementedError("Subclasses must implement exists()")


class InMemoryEvaluationRepository(EvaluationRepository):
    """Simple in-memory repository for local development and testing.

    Stores evaluation results in a dict keyed by evaluation_id (for
    EvaluationResponse) or run_id (for EvaluationRunResponse).
    Not suitable for production; replace with a database-backed implementation.
    """

    def __init__(self) -> None:
        self._store: Dict[str, Union[EvaluationResponse, EvaluationRunResponse, dict]] = {}

    def save(self, evaluation: Union[EvaluationResponse, EvaluationRunResponse, dict]) -> None:
        """Store an evaluation result.

        Keys the store by evaluation_id (EvaluationResponse), run_id
        (EvaluationRunResponse), or the "evaluation_id" dict key.
        """
        if isinstance(evaluation, dict):
            key = evaluation.get("evaluation_id") or evaluation.get("run_id")
        else:
            key = getattr(evaluation, "evaluation_id", None) or getattr(evaluation, "run_id", None)
        if key is None:
            raise ValueError("Evaluation result must have evaluation_id or run_id")
        self._store[key] = evaluation

    def get(self, evaluation_id: str) -> Optional[EvaluationResponse]:
        """Retrieve an evaluation result by ID."""
        result = self._store.get(evaluation_id)
        if isinstance(result, EvaluationRunResponse):
            return None
        return result

    def exists(self, evaluation_id: str) -> bool:
        """Check whether an evaluation ID exists."""
        return evaluation_id in self._store