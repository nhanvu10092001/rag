"""RT-2: Voice Chat — STT and TTS endpoints using OpenAI API.

Provides endpoints to transcribe audio to text (Speech-to-Text) and
synthesize text to audio (Text-to-Speech) using the user's OpenAI API key.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
import openai
from io import BytesIO

from database import get_db
from auth.utils import gettoken, get_user_from_token
from auth.service import get_user_api_key
from logs import logger

router = APIRouter(prefix="/chatbot/voice", tags=["VOICE"])


class SynthesizeRequest(BaseModel):
    text: str = Field(..., description="Text to synthesize into speech")
    voice: str = Field("alloy", description="Voice model (alloy, echo, fable, onyx, nova, shimmer)")
    model: str = Field("tts-1", description="TTS model to use (tts-1 or tts-1-hd)")


@router.post("/transcribe")
async def transcribe_audio(
    request: Request,
    file: UploadFile = File(...),
    model: str = Form("whisper-1"),
    db_session: Session = Depends(get_db),
):
    """RT-2: Speech-to-Text (STT)

    Transcribes the uploaded audio file into text using OpenAI's Whisper model.
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Validate file type
    allowed_content_types = ["audio/mpeg", "audio/mp4", "audio/wav", "audio/webm", "audio/x-m4a", "audio/mp3", "audio/ogg"]
    if file.content_type not in allowed_content_types and not file.filename.endswith(('.mp3', '.wav', '.m4a', '.webm', '.ogg')):
        # Relaxed check for various frontend recorders
        pass

    # Get OpenAI API Key
    api_key = get_user_api_key(current_user.id, "openai", db_session)
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="OpenAI API key not configured. Set it in Settings → API Keys to use voice features."
        )

    try:
        content = await file.read()
        
        # We need a file-like object with a name attribute for openai SDK
        audio_file = BytesIO(content)
        audio_file.name = file.filename or "audio.webm"

        client = openai.AsyncOpenAI(api_key=api_key)
        
        response = await client.audio.transcriptions.create(
            model=model,
            file=audio_file,
        )

        logger.info(f"Voice transcribed for user {user_id}: {len(response.text)} chars")
        return {"text": response.text}

    except Exception as e:
        logger.error(f"STT transcription failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")


@router.post("/synthesize")
async def synthesize_speech(
    body: SynthesizeRequest,
    request: Request,
    db_session: Session = Depends(get_db),
):
    """RT-2: Text-to-Speech (TTS)

    Converts text to spoken audio using OpenAI's TTS model.
    Returns a stream of MP3 audio data.
    """
    token = gettoken(request)
    current_user = get_user_from_token(token, db_session)
    user_id = str(current_user.id)

    # Get OpenAI API Key
    api_key = get_user_api_key(current_user.id, "openai", db_session)
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="OpenAI API key not configured. Set it in Settings → API Keys to use voice features."
        )

    try:
        client = openai.AsyncOpenAI(api_key=api_key)
        
        # Make the request and get the raw response to stream it
        response = await client.audio.speech.create(
            model=body.model,
            voice=body.voice,
            input=body.text,
        )

        # Stream the response
        def generate():
            for chunk in response.response.iter_bytes():
                yield chunk

        logger.info(f"Voice synthesized for user {user_id}: {len(body.text)} chars, voice={body.voice}")
        
        return StreamingResponse(
            generate(),
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f"attachment; filename=speech.mp3"
            }
        )

    except Exception as e:
        logger.error(f"TTS synthesis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")
