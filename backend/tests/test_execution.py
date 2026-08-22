import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.workers.execution import VoiceExecutionAdapter, HttpExecutionAdapter, ExecutionError
from app.services.stt import STTError
from app.services.target_agent import TargetAgentError
import uuid

@pytest.fixture
def test_case():
    tc = MagicMock()
    tc.id = uuid.uuid4()
    tc.name = "Test Input"
    tc.digital_twin = None
    return tc

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
async def test_voice_execution_success(mock_exists, test_case):
    stt_service = AsyncMock()
    stt_service.transcribe.return_value = "Transcribed text"
    target_agent = AsyncMock()
    target_agent.generate_response.return_value = "Agent response"

    adapter = VoiceExecutionAdapter(stt_service=stt_service, target_agent=target_agent)
    result = await adapter.execute_test_case(test_case)

    assert result["transcript"] == "Transcribed text"
    assert result["actual_response"] == "Agent response"
    stt_service.transcribe.assert_called_once()
    target_agent.generate_response.assert_called_once_with("Transcribed text")

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
async def test_voice_execution_stt_failure(mock_exists, test_case):
    stt_service = AsyncMock()
    stt_service.transcribe.side_effect = STTError("API down")
    target_agent = AsyncMock()

    adapter = VoiceExecutionAdapter(stt_service=stt_service, target_agent=target_agent)
    with pytest.raises(ExecutionError, match="Voice STT failed"):
        await adapter.execute_test_case(test_case)

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
async def test_voice_execution_target_agent_failure(mock_exists, test_case):
    stt_service = AsyncMock()
    stt_service.transcribe.return_value = "Transcribed text"
    target_agent = AsyncMock()
    target_agent.generate_response.side_effect = TargetAgentError("LLM down")

    adapter = VoiceExecutionAdapter(stt_service=stt_service, target_agent=target_agent)
    with pytest.raises(ExecutionError, match="Target agent failed"):
        await adapter.execute_test_case(test_case)

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
async def test_voice_execution_empty_transcript(mock_exists, test_case):
    stt_service = AsyncMock()
    stt_service.transcribe.return_value = ""
    target_agent = AsyncMock()

    adapter = VoiceExecutionAdapter(stt_service=stt_service, target_agent=target_agent)
    with pytest.raises(ExecutionError, match="Empty transcript"):
        await adapter.execute_test_case(test_case)

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
async def test_voice_execution_empty_response(mock_exists, test_case):
    stt_service = AsyncMock()
    stt_service.transcribe.return_value = "Text"
    target_agent = AsyncMock()
    target_agent.generate_response.return_value = ""

    adapter = VoiceExecutionAdapter(stt_service=stt_service, target_agent=target_agent)
    with pytest.raises(ExecutionError, match="Empty response from target agent"):
        await adapter.execute_test_case(test_case)

@pytest.mark.anyio
@patch('httpx.AsyncClient.post')
async def test_http_execution_success(mock_post, test_case):
    mock_response = MagicMock()
    mock_response.json.return_value = {"actual_response": "JSON response"}
    mock_post.return_value = mock_response

    adapter = HttpExecutionAdapter(target_url="http://fake")
    result = await adapter.execute_test_case(test_case)

    assert result["transcript"] == "Test Input"
    assert result["actual_response"] == "JSON response"
