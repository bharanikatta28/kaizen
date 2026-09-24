import logging

from dotenv import load_dotenv
load_dotenv()

from groq import Groq

logger = logging.getLogger(__name__)


# --------------------------------------------------
# MODULE-LEVEL SINGLETON
# --------------------------------------------------
# Same pattern as rag.py: build the client once, reuse it, instead of
# constructing a new one per request.
# --------------------------------------------------

_client = None


def get_groq_client():
    global _client
    if _client is None:
        _client = Groq()  # reads GROQ_API_KEY from env
    return _client


TRANSCRIPTION_MODEL = "whisper-large-v3-turbo"


def transcribe_audio(audio_bytes: bytes, filename: str = "answer.webm") -> str:
    """
    Transcribe a short voice-answer recording to text.

    audio_bytes: raw bytes of the uploaded audio file
    filename: original filename (extension helps the API infer the format)

    Raises ValueError on empty input, transcription failure, or an
    empty/silent result, so callers (main.py) can turn it into a 422.
    """

    if not audio_bytes:
        raise ValueError("No audio data received")

    client = get_groq_client()

    try:
        transcription = client.audio.transcriptions.create(
            file=(filename, audio_bytes),
            model=TRANSCRIPTION_MODEL,
            response_format="text",
            language="en",
        )
    except Exception as exc:
        logger.error("Transcription request failed: %s", exc)
        raise ValueError(f"Could not transcribe audio: {exc}") from exc

    # response_format="text" returns a plain string with some SDK versions,
    # and an object with a .text attribute on others - handle both.
    text = transcription if isinstance(transcription, str) else getattr(transcription, "text", "")
    text = (text or "").strip()

    if not text:
        raise ValueError(
            "Transcription returned empty text - audio may be silent, "
            "too short, or in an unsupported format"
        )

    return text
