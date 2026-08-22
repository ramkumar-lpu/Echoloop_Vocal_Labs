import httpx
import os
import logging
from typing import Optional

logger = logging.getLogger("echoloop.stt")

class STTError(Exception):
    pass

class GroqSTTService:
    def __init__(self, api_key: str):
        if not api_key:
            raise STTError("GROQ_API_KEY is not configured")
        self.api_key = api_key
        self.url = "https://api.groq.com/openai/v1/audio/transcriptions"
        self.model = "whisper-large-v3-turbo"
        
    async def transcribe(self, audio_path: str) -> str:
        """
        Transcribe an audio file using Groq Whisper.
        """
        if not os.path.exists(audio_path):
            raise STTError(f"Audio file not found: {audio_path}")
            
        # Basic validation of WAV
        with open(audio_path, 'rb') as f:
            header = f.read(4)
            if header != b'RIFF':
                raise STTError(f"File {audio_path} is not a valid WAV file (missing RIFF header).")
            f.seek(0)
            
            files = {
                "file": (os.path.basename(audio_path), f, "audio/wav")
            }
            data = {
                "model": self.model,
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }
            
            try:
                # 60s timeout for audio upload and processing
                async with httpx.AsyncClient(timeout=60.0) as client:
                    response = await client.post(self.url, files=files, data=data, headers=headers)
                    
                    if response.status_code == 429:
                        raise STTError("Rate limit exceeded from Groq STT API")
                    elif response.status_code >= 400:
                        raise STTError(f"Groq API error ({response.status_code}): {response.text}")
                        
                    response.raise_for_status()
                    
                    result = response.json()
                    transcript = result.get("text")
                    if transcript is None:
                        raise STTError("Empty or invalid transcript returned by Groq")
                        
                    return transcript
            except httpx.TimeoutException as e:
                raise STTError(f"Timeout during Groq STT transcription: {e}")
            except httpx.RequestError as e:
                raise STTError(f"Network error during Groq STT transcription: {e}")
            except Exception as e:
                if isinstance(e, STTError):
                    raise e
                raise STTError(f"Unexpected error during Groq STT transcription: {e}")
