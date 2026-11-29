"""Thin wrapper around the Gemini API that returns validated structured output."""

import logging
import time
from functools import lru_cache
from typing import TypeVar

import httpx
from fastapi import HTTPException, status
from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import settings

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger(__name__)

# Overloaded / rate-limited / transient server errors are worth retrying.
_RETRYABLE_CODES = {429, 500, 503, 504}
_MAX_ATTEMPTS = 3


@lru_cache
def _client(api_key: str) -> genai.Client:
    # The SDK has no timeout by default, so an overloaded model can hang a request forever.
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=settings.gemini_timeout_seconds * 1000),
    )


def get_gemini_client() -> genai.Client:
    if not settings.gemini_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini belum dikonfigurasi. Isi GEMINI_API_KEY di .env.",
        )
    return _client(settings.gemini_api_key)


def generate_structured(
    prompt: str,
    response_schema: type[BaseModel],
    validate_as: type[T],
    *,
    system_instruction: str | None = None,
    temperature: float = 0.4,
) -> tuple[T, str]:
    """Ask Gemini for JSON matching `response_schema`, then validate it with `validate_as`.

    `response_schema` should be a plain Pydantic model (no Field constraints) because
    Gemini's schema support is limited; put business rules in `validate_as`.
    Retries transient errors, then tries GEMINI_FALLBACK_MODEL. Returns (result, model_used).
    """
    client = get_gemini_client()
    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
        response_mime_type="application/json",
        response_schema=response_schema,
    )
    models = [settings.gemini_model]
    if settings.gemini_fallback_model and settings.gemini_fallback_model != settings.gemini_model:
        models.append(settings.gemini_fallback_model)

    response = None
    last_status: int | None = None
    last_message = ""
    for model in models:
        for attempt in range(_MAX_ATTEMPTS):
            try:
                response = client.models.generate_content(model=model, contents=prompt, config=config)
                break
            except genai_errors.APIError as exc:
                last_status, last_message = exc.code, exc.message or ""
                if exc.code not in _RETRYABLE_CODES:
                    raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Gemini error ({model}): {exc.message}") from exc
            except httpx.TimeoutException:
                last_status, last_message = 504, f"timeout {settings.gemini_timeout_seconds}s"
            logger.warning("Gemini %s failed: %s %s (attempt %d)", model, last_status, last_message[:80], attempt + 1)
            if attempt < _MAX_ATTEMPTS - 1:
                time.sleep(2 ** attempt)  # 1s, 2s
        if response is not None:
            break

    if response is None:
        code = status.HTTP_429_TOO_MANY_REQUESTS if last_status == 429 else status.HTTP_503_SERVICE_UNAVAILABLE
        raise HTTPException(code, f"Gemini sedang sibuk, coba lagi nanti. ({last_message})")

    if not response.text:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Gemini tidak mengembalikan jawaban.")
    try:
        return validate_as.model_validate_json(response.text), model
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Output Gemini tidak sesuai format: {exc.errors()[:3]}",
        ) from exc
