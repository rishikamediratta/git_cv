"""Small, testable wrapper around Gemini structured JSON responses."""

from __future__ import annotations

import json
import os
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-3.5-flash-lite"

# This explicit path works whether Uvicorn starts from the repository root or
# from backend/.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class GeminiServiceError(RuntimeError):
    """Safe failure that routes can expose without leaking provider details."""


@lru_cache(maxsize=1)
def get_gemini_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise GeminiServiceError("Gemini is not configured. Set GEMINI_API_KEY and try again.")
    # Do not inherit machine-wide proxy variables. Some development shells set
    # them to a local placeholder, which makes outbound Gemini calls fail.
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=30_000, client_args={"trust_env": False}),
    )


def get_model_id() -> str:
    return os.getenv("GEMINI_MODEL", DEFAULT_MODEL)


def generate_json(prompt: str) -> dict[str, Any]:
    """Ask Gemini for JSON. Kept synchronous because the SDK call is synchronous."""
    try:
        response = None
        for attempt in range(3):
            try:
                response = get_gemini_client().models.generate_content(
                    model=get_model_id(),
                    contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
                break
            except Exception as error:
                # Retry temporary provider capacity/rate-limit responses only.
                if getattr(error, "code", None) not in {429, 503} or attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if response is None:  # Defensive; the loop either returns a response or raises.
            raise RuntimeError("Gemini returned no response")
        text = response.text or "{}"
        value = json.loads(text)
    except GeminiServiceError:
        raise
    except Exception as error:  # provider exceptions intentionally stay private
        raise GeminiServiceError("Gemini could not complete this request. Please try again.") from error
    # Some Gemini models wrap a single structured object in an array even with
    # JSON MIME mode. Treat that equivalent single-object response as valid.
    if isinstance(value, list) and len(value) == 1 and isinstance(value[0], dict):
        value = value[0]
    if not isinstance(value, dict):
        raise GeminiServiceError("Gemini returned an invalid structured response. Please try again.")
    return value
