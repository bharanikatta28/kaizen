"""
One place that creates the Gemini (Google) model used everywhere in the backend.

- The key normally comes from the app (header X-Google-Api-Key), so every user
  uses their own Google key.
- If the app sends no key, GOOGLE_API_KEY from .env is used as a fallback.
- Model: Gemini 3.5 Flash-Lite. Change it with GEMINI_MODEL in .env if needed.
"""
import os
from functools import lru_cache

from dotenv import load_dotenv
from fastapi import HTTPException

load_dotenv()

DEFAULT_MODEL = "gemini-3.5-flash-lite"
MODEL = (os.getenv("GEMINI_MODEL") or DEFAULT_MODEL).strip()

# Google issues keys starting with "AIza" (classic) and "AQ." (newer format).
KEY_PREFIXES = ("AIza", "AQ.")

# Guard: a pasted API key in GEMINI_MODEL causes "unexpected model name format".
if MODEL.startswith(KEY_PREFIXES) or " " in MODEL:
    raise RuntimeError(
        "GEMINI_MODEL in .env is not a model name (it looks like an API key). "
        f"Set it to a model name like {DEFAULT_MODEL}, or remove the line."
    )

NO_KEY_MESSAGE = "No Google API key received. Add your key in the app's Settings."


@lru_cache(maxsize=64)
def _build(api_key: str, temperature, model: str):
    from langchain_google_genai import ChatGoogleGenerativeAI

    kwargs = {"model": model, "google_api_key": api_key}
    if temperature is not None:
        kwargs["temperature"] = temperature
    return ChatGoogleGenerativeAI(**kwargs)


def get_llm(api_key: str = None, temperature: float = 0):
    key = (api_key or os.getenv("GOOGLE_API_KEY") or "").strip()
    if not key:
        raise ValueError(NO_KEY_MESSAGE)
    # Optional: set GEMINI_DEFAULT_TEMPERATURE=1 in .env to use Google's default temperature
    if os.getenv("GEMINI_DEFAULT_TEMPERATURE") == "1":
        temperature = None
    else:
        temperature = float(temperature)
    return _build(key, temperature, MODEL)


def looks_like_google_key(key: str) -> bool:
    """Light format check. Accepts both AIza... and AQ.... keys."""
    key = (key or "").strip()
    return len(key) >= 20 and " " not in key and key.startswith(KEY_PREFIXES)


def verify_key(api_key: str) -> None:
    """Make one tiny real call so a wrong key is caught when the user saves it."""
    if not looks_like_google_key(api_key):
        raise HTTPException(status_code=400, detail="That doesn't look like a Google API key.")
    try:
        get_llm(api_key).invoke("ping")
    except Exception as exc:
        raise to_http_error(exc)


def to_text(content) -> str:
    """Gemini can return a plain string or a list of content blocks - always give back text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type", "text") == "text":
                parts.append(block.get("text", ""))
        return "".join(parts)
    return str(content)


def to_http_error(exc: Exception) -> HTTPException:
    """Turn a Google/LLM failure into a clear message for the app."""
    low = str(exc).lower()
    if "api key not valid" in low or "api_key_invalid" in low or "permission_denied" in low or "unauthenticated" in low:
        return HTTPException(status_code=401, detail="Google rejected your API key. Check it in Settings.")
    if "quota" in low or "resource_exhausted" in low or "429" in low:
        return HTTPException(status_code=429, detail="Google API limit reached. Wait a minute and try again.")
    if "unexpected model name" in low or ("not found" in low and "model" in low):
        return HTTPException(status_code=502, detail="The Gemini model name is invalid or not found. Set GEMINI_MODEL in .env.")
    return HTTPException(status_code=502, detail="The AI service had a problem. Please try again.")