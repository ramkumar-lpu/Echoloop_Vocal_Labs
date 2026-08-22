from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import uuid
import json

from app.database.connection import get_db
from app.models.call import Call
from app.models.failure import Failure, DigitalTwin
from app.models.test import TestCase, TestRun, Evaluation

router = APIRouter(tags=["Seed"])

@router.post("/health/seed")
def seed_database(db: Session = Depends(get_db)):
    """
    Seeds the database with minimal realistic mock data for demonstration and testing.
    This creates sample Failures, Digital Twins, Test Cases, and Evaluations.
    """
    try:
        # Check if DB is already seeded to prevent duplicate huge datasets
        if db.query(Call).count() > 0:
            return {"status": "ok", "message": "Database already contains data."}

        # 1. Create a sample Call
        call_id = uuid.uuid4()
        call = Call(
            id=call_id,
            transcript="User: I want to book a flight.\nAgent: I can help with that. Where to?\nUser: Actually, never mind, cancel it.\nAgent: Booking confirmed for tomorrow.",
            audio_url="https://example.com/audio/sample1.wav",
            call_metadata={"duration": 45, "agent_id": "agent-123"},
            events=[{"type": "intent_mismatch", "timestamp": 40}]
        )
        db.add(call)

        # 2. Create a Failure from this call
        failure = Failure(
            call_id=call_id,
            failure_type="INTENT_MISMATCH",
            status="completed",
            root_cause="The agent confirmed booking despite user cancellation intent.",
            confidence=0.95
        )
        db.add(failure)
        db.commit() # Commit to get failure.id

        # 3. Create a Digital Twin scenario
        dt = DigitalTwin(
            failure_id=failure.id,
            scenario={
                "goal": "Handle user changing their mind and cancelling the process gracefully.",
                "user_persona": "Indecisive customer",
                "intent": "Cancellation",
                "audio_path": ""
            }
        )
        db.add(dt)

        # 4. Create a Regression TestCase derived from the Failure
        test_case = TestCase(
            name="Flight Booking Cancellation",
            description="Verify the agent cancels the workflow when user says 'never mind'.",
            digital_twin_id=dt.id,
            expected_result={"status": "cancelled", "message": "Workflow aborted gracefully"}
        )
        db.add(test_case)
        db.commit() # Commit to get test_case.id

        # 5. Create a TestRun and Evaluation for the Matrix
        test_run = TestRun(
            test_case_id=test_case.id,
            status="completed",
            result={"passed": False, "error": "Agent proceeded with booking"}
        )
        db.add(test_run)
        db.commit()

        eval_result = Evaluation(
            test_run_id=test_run.id,
            call_id=None,
            score=45.0,
            overall_score=45.0,
            confidence_score=0.9,
            confidence=0.9,
            failure_detected=True,
            status="completed",
            reason="The agent ignored the cancellation request."
        )
        db.add(eval_result)
        db.commit()

        return {"status": "success", "message": "Demo data successfully seeded."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
