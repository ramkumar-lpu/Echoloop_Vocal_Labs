import os
import uuid
import json
import asyncio
import tempfile
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.config import config
from app.models.test import TestCase, TestRun, Evaluation
from app.services.stt import GroqSTTService
from app.services.target_agent import TargetAgentService
from model.schemas.input import EvaluationInput
from model.service.factory import build_evaluation_service
from model.adapters.groq_provider import GroqProvider

router = APIRouter(tags=["VoiceSandbox"])

@router.post("/voice-test")
async def voice_test(
    audio: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Process an uploaded voice sample:
    1. STT via Groq
    2. TargetAgentService responds
    3. Evaluation via Raiyan AI Core pipeline
    4. Persist to DB as a TestCase/TestRun/Evaluation
    """
    if not config.GROQ_API_KEY:
        raise HTTPException(status_code=500, detail="GROQ_API_KEY not configured")

    temp_path = None
    try:
        # 1. Save audio to a temporary file
        fd, temp_path = tempfile.mkstemp(suffix=".wav")
        with os.fdopen(fd, 'wb') as f:
            shutil.copyfileobj(audio.file, f)

        # We must ensure it's WAV or GroqSTTService will throw error on RIFF check
        # But we will let GroqSTTService validate it. If the frontend sends WebM, it might fail.
        # Wait, the browser sends WebM. Let's patch GroqSTTService RIFF check if needed, 
        # or we assume we patch it. For now, let's just pass it to STT.
        stt_service = GroqSTTService(api_key=config.GROQ_API_KEY)
        
        try:
            transcript = await stt_service.transcribe(temp_path)
        except Exception as stt_err:
            # If RIFF fails, we can catch it here and provide a clearer message
            # Actually, to be safe against the WebM RIFF check without altering GroqSTTService,
            # we should skip that service's validation? We can't easily without editing stt.py.
            # We will edit stt.py shortly.
            raise HTTPException(status_code=400, detail=f"STT failed: {stt_err}")

        # 2. Target Agent
        agent_service = TargetAgentService(api_key=config.GROQ_API_KEY, model=config.TARGET_AGENT_MODEL)
        try:
            agent_response = await agent_service.generate_response(transcript)
        except Exception as agent_err:
            raise HTTPException(status_code=500, detail=f"Target Agent failed: {agent_err}")

        # 3. Create a mock Test Case in the DB to persist the run
        test_case_id = uuid.uuid4()
        test_case = TestCase(
            id=test_case_id,
            name=f"Voice Sandbox: {transcript[:20]}...",
            expected_result={
                "category": "Voice",
                "scenario": "Tester recorded audio from the Voice Sandbox UI.",
                "expected_behavior": "Respond appropriately to the user"
            }
        )
        db.add(test_case)
        db.commit()

        # 4. Create the EvaluationInput and run the Raiyan Evaluation Pipeline
        eval_input = EvaluationInput(
            call_id=str(test_case_id),
            agent_version="sandbox-v1",
            user_input=transcript,
            expected_behavior="The agent should provide a helpful and polite response.",
            expected_result="{}",
            actual_response=agent_response,
            conversation_context=[],
            scenario={"type": "voice_sandbox"}
        )

        provider = GroqProvider(api_key=config.GROQ_API_KEY)
        eval_svc = build_evaluation_service(
            provider_adapter=provider,
            mock_mode=False,
            model=config.EVALUATION_MODEL
        )
        
        eval_result = await eval_svc.evaluate(eval_input)

        # 5. Persist TestRun and Evaluation
        test_run = TestRun(
            test_case_id=test_case_id,
            status="completed",
            result={
                "passed": not eval_result.failure_detected,
                "latency_ms": eval_result.execution_time_ms,
                "match_confidence": eval_result.confidence
            }
        )
        db.add(test_run)
        db.commit()

        db_status = "completed"
        if hasattr(eval_result.status, 'value'):
            if eval_result.status.value == "needs_review":
                db_status = "needs_human_review"
            elif eval_result.status.value == "error":
                db_status = "failed"

        evaluation = Evaluation(
            test_run_id=test_run.id,
            overall_score=eval_result.overall_score,
            confidence=eval_result.confidence,
            dimension_scores=eval_result.dimension_scores,
            failure_type=eval_result.failure_type.value if hasattr(eval_result.failure_type, 'value') else eval_result.failure_type,
            severity=eval_result.severity.value if hasattr(eval_result.severity, 'value') else eval_result.severity,
            human_review_required=eval_result.human_review_required,
            human_review_reason=eval_result.human_review_reason,
            reasoning=eval_result.reasoning,
            recommendations=eval_result.recommendations,
            status=db_status,
            failure_detected=eval_result.failure_detected,
            reason=eval_result.reasoning,
            score=eval_result.overall_score,
            confidence_score=eval_result.confidence
        )
        db.add(evaluation)
        db.commit()

        return {
            "status": "success",
            "transcript": transcript,
            "agent_response": agent_response,
            "evaluation": {
                "passed": not eval_result.failure_detected,
                "score": eval_result.overall_score,
                "status": db_status,
                "reason": eval_result.reasoning
            }
        }

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
