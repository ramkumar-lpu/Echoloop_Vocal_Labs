import pytest
from unittest.mock import AsyncMock, patch
from app.services.target_agent import TargetAgentService, TargetAgentError

@pytest.mark.anyio
async def test_target_agent_missing_api_key():
    with pytest.raises(TargetAgentError, match="API key not configured"):
        TargetAgentService(api_key="")

@pytest.mark.anyio
@patch("app.services.target_agent.GroqProvider")
async def test_target_agent_success(mock_provider_class):
    mock_provider = AsyncMock()
    mock_provider_class.return_value = mock_provider
    mock_provider.complete.return_value = "Hello, I am a support agent."

    service = TargetAgentService(api_key="fake-key")
    response = await service.generate_response("I need help")
    
    assert response == "Hello, I am a support agent."
    mock_provider.complete.assert_called_once()
    args, kwargs = mock_provider.complete.call_args
    assert kwargs["model"] == "openai/gpt-oss-120b"
    assert len(kwargs["messages"]) == 2
    assert kwargs["messages"][1].content == "I need help"

@pytest.mark.anyio
@patch("app.services.target_agent.GroqProvider")
async def test_target_agent_failure(mock_provider_class):
    mock_provider = AsyncMock()
    mock_provider_class.return_value = mock_provider
    mock_provider.complete.side_effect = Exception("API Error")

    service = TargetAgentService(api_key="fake-key")
    with pytest.raises(TargetAgentError, match="Target agent failed"):
        await service.generate_response("I need help")
