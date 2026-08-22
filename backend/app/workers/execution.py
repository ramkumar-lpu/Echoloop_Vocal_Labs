import logging
import httpx
from typing import Protocol, Optional
from app.models.test import TestCase

logger = logging.getLogger("echoloop.execution")

class ConfigurationError(Exception):
    pass

class ExecutionError(Exception):
    pass

class TestExecutionAdapter(Protocol):
    async def execute_test_case(self, test_case: TestCase) -> dict:
        """Executes a test case against a target agent and returns a dict with transcript and actual_response."""
        ...

class HttpExecutionAdapter:
    def __init__(self, target_url: Optional[str] = None):
        self.target_url = target_url

    async def execute_test_case(self, test_case: TestCase) -> dict:
        if not self.target_url:
            raise ConfigurationError("TARGET_AGENT_URL is not configured for test execution.")

        # Design for future voice/wav integration: we can use test_case metadata or check voices directory
        # For now, we send a text/JSON request to the target agent
        payload = {
            "test_case_id": str(test_case.id),
            "input_text": test_case.name,
            # Placeholder for future voice integration:
            # "audio_path": f"voices/generated/{test_case.id}.wav"
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(self.target_url, json=payload)
                response.raise_for_status()
                data = response.json()
                return {
                    "transcript": test_case.name,
                    "actual_response": data.get("actual_response", "")
                }
        except httpx.HTTPError as e:
            logger.error(f"HTTP error during target agent execution: {e}")
            raise ExecutionError(f"HTTP execution failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during target agent execution: {e}")
            raise ExecutionError(f"Unexpected execution failure: {e}")

from app.services.stt import GroqSTTService, STTError
from app.services.target_agent import TargetAgentService, TargetAgentError

class VoiceExecutionAdapter:
    def __init__(self, stt_service: GroqSTTService, target_agent: TargetAgentService):
        self.stt_service = stt_service
        self.target_agent = target_agent

    async def execute_test_case(self, test_case: TestCase) -> dict:

        audio_path = None
        # Attempt to find the audio file path in the digital twin scenario or test case name
        if hasattr(test_case, 'digital_twin') and test_case.digital_twin and hasattr(test_case.digital_twin, 'scenario'):
            audio_path = test_case.digital_twin.scenario.get('audio_path')

        # Fallback to generated if just an ID or name convention
        if not audio_path:
            import os
            potential_path = f"voices/generated/{test_case.id}.wav"
            if os.path.exists(potential_path):
                audio_path = potential_path

        if not audio_path or not os.path.exists(audio_path):
            raise ExecutionError(f"Audio file not found at {audio_path}")

        try:
            transcript = await self.stt_service.transcribe(audio_path)
            if not transcript:
                raise ExecutionError("Empty transcript returned from STT")
        except STTError as e:
            logger.error(f"STT error during voice target agent execution: {e}")
            raise ExecutionError(f"Voice STT failed: {e}") from e

        try:
            actual_response = await self.target_agent.generate_response(transcript)
            if not actual_response:
                raise ExecutionError("Empty response from target agent")
        except TargetAgentError as e:
            logger.error(f"Target agent error during voice execution: {e}")
            raise ExecutionError(f"Target agent failed: {e}") from e

        return {
            "transcript": transcript,
            "actual_response": actual_response
        }

def get_execution_adapter(config_obj, test_case: TestCase) -> TestExecutionAdapter:
    audio_path = None
    if hasattr(test_case, 'digital_twin') and test_case.digital_twin and hasattr(test_case.digital_twin, 'scenario'):
        audio_path = test_case.digital_twin.scenario.get('audio_path')

    if not audio_path:
        import os
        potential_path = f"voices/generated/{test_case.id}.wav"
        if os.path.exists(potential_path):
            audio_path = potential_path

    if audio_path:
        stt_service = GroqSTTService(api_key=config_obj.GROQ_API_KEY)
        target_agent = TargetAgentService(
            api_key=config_obj.GROQ_API_KEY,
            model=config_obj.TARGET_AGENT_MODEL
        )
        return VoiceExecutionAdapter(stt_service=stt_service, target_agent=target_agent)
    return HttpExecutionAdapter(target_url=config_obj.TARGET_AGENT_URL)


