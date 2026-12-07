"""Reusable local Ollama HTTP client with safe deterministic fallback."""

import json
import logging
from typing import Any, Dict, Optional

import httpx

from app.core.config import get_settings

logger = logging.getLogger("founderreach.ai")


def generate_json_with_ollama(prompt: str, system_prompt: str = "") -> Optional[Dict[str, Any]]:
    """Call local Ollama /api/generate expecting JSON output; return None on any failure."""
    settings = get_settings()
    if not settings.OLLAMA_ENABLED:
        return None

    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
    payload = {
        "model": settings.OLLAMA_MODEL,
        "prompt": prompt,
        "system": system_prompt,
        "format": "json",
        "stream": False,
        "options": {"temperature": 0.1},
    }

    try:
        with httpx.Client(timeout=settings.OLLAMA_TIMEOUT_SECONDS) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            raw_response = data.get("response", "")
            if not raw_response:
                return None
            parsed = json.loads(raw_response)
            if isinstance(parsed, dict):
                return parsed
            return None
    except Exception as exc:
        logger.info("Ollama unavailable or returned invalid JSON; falling back (%s)", type(exc).__name__)
        return None
