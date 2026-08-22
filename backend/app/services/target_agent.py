import logging
from typing import Optional
from model.adapters.groq_provider import GroqProvider
from model.judge.provider import ChatMessage

logger = logging.getLogger("echoloop.target_agent")

class TargetAgentError(Exception):
    pass

class TargetAgentService:
    def __init__(self, api_key: str, model: str = "openai/gpt-oss-120b"):
        if not api_key:
            raise TargetAgentError("API key not configured for target agent")
        self.provider = GroqProvider(api_key=api_key)
        self.model = model

    async def generate_response(self, text: str) -> str:
        """
        Generates a conversational response to the user's transcript.
        """
        messages = [
            ChatMessage(role="system", content="You are a helpful customer support agent."),
            ChatMessage(role="user", content=text)
        ]
        try:
            response = await self.provider.complete(
                messages=messages,
                model=self.model,
                temperature=0.7,
                max_tokens=150
            )
            return response
        except Exception as e:
            logger.error(f"Target agent generation failed: {e}")
            raise TargetAgentError(f"Target agent failed: {e}") from e
