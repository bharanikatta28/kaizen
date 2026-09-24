import os

from groq import Groq
from dotenv import load_dotenv

load_dotenv()

groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def transcribe_audio(file_path: str) -> str:
    """
    Transcribes an audio file to text using Groq's hosted Whisper model.

    Args:
        file_path: path to a local audio file (wav, mp3, m4a, webm, etc.)

    Returns:
        The transcribed text.
    """
    with open(file_path, "rb") as audio_file:
        transcription = groq_client.audio.transcriptions.create(
            file=audio_file,
            model="whisper-large-v3",
            response_format="text",
            language="en"
        )

    # response_format="text" returns a plain string on some SDK versions
    # and an object with a `.text` attribute on others — handle both.
    if isinstance(transcription, str):
        return transcription.strip()
    return getattr(transcription, "text", "").strip()
