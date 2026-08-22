import pytest
import httpx
from unittest.mock import patch, MagicMock, mock_open
from app.services.stt import GroqSTTService, STTError
import os

@pytest.fixture
def valid_wav_content():
    return b'RIFF\x00\x00\x00\x00WAVEfmt '

@pytest.fixture
def invalid_wav_content():
    return b'MP4A\x00\x00\x00\x00'

@pytest.mark.anyio
async def test_stt_missing_api_key():
    with pytest.raises(STTError, match="GROQ_API_KEY is not configured"):
        GroqSTTService("")

@pytest.mark.anyio
@patch('os.path.exists', return_value=False)
async def test_stt_file_not_found(mock_exists):
    service = GroqSTTService("fake-key")
    with pytest.raises(STTError, match="Audio file not found"):
        await service.transcribe("nonexistent.wav")

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
async def test_stt_invalid_wav_format(mock_exists, invalid_wav_content):
    service = GroqSTTService("fake-key")
    with patch('builtins.open', mock_open(read_data=invalid_wav_content)):
        with pytest.raises(STTError, match="not a valid WAV file"):
            await service.transcribe("fake.wav")

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
@patch('httpx.AsyncClient.post')
async def test_stt_success(mock_post, mock_exists, valid_wav_content):
    service = GroqSTTService("fake-key")
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"text": "This is a transcript."}
    mock_post.return_value = mock_response

    with patch('builtins.open', mock_open(read_data=valid_wav_content)):
        transcript = await service.transcribe("test.wav")
        assert transcript == "This is a transcript."
        
        # Verify request construction
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        assert kwargs['data']['model'] == 'whisper-large-v3-turbo'
        assert kwargs['headers']['Authorization'] == 'Bearer fake-key'
        assert 'file' in kwargs['files']

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
@patch('httpx.AsyncClient.post')
async def test_stt_empty_transcript(mock_post, mock_exists, valid_wav_content):
    service = GroqSTTService("fake-key")
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {} # missing 'text'
    mock_post.return_value = mock_response

    with patch('builtins.open', mock_open(read_data=valid_wav_content)):
        with pytest.raises(STTError, match="Empty or invalid transcript returned"):
            await service.transcribe("test.wav")

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
@patch('httpx.AsyncClient.post')
async def test_stt_rate_limit(mock_post, mock_exists, valid_wav_content):
    service = GroqSTTService("fake-key")
    
    mock_response = MagicMock()
    mock_response.status_code = 429
    mock_post.return_value = mock_response

    with patch('builtins.open', mock_open(read_data=valid_wav_content)):
        with pytest.raises(STTError, match="Rate limit exceeded"):
            await service.transcribe("test.wav")

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
@patch('httpx.AsyncClient.post')
async def test_stt_api_error(mock_post, mock_exists, valid_wav_content):
    service = GroqSTTService("fake-key")
    
    mock_response = MagicMock()
    mock_response.status_code = 401
    mock_response.text = "Unauthorized"
    mock_post.return_value = mock_response

    with patch('builtins.open', mock_open(read_data=valid_wav_content)):
        with pytest.raises(STTError, match="Groq API error \\(401\\): Unauthorized"):
            await service.transcribe("test.wav")

@pytest.mark.anyio
@patch('os.path.exists', return_value=True)
@patch('httpx.AsyncClient.post', side_effect=httpx.TimeoutException("Timeout"))
async def test_stt_timeout(mock_post, mock_exists, valid_wav_content):
    service = GroqSTTService("fake-key")
    
    with patch('builtins.open', mock_open(read_data=valid_wav_content)):
        with pytest.raises(STTError, match="Timeout during"):
            await service.transcribe("test.wav")
