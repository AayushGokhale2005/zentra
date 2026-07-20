"""ElevenLabs text-to-speech for mock interviews."""

from __future__ import annotations

import base64

import httpx
from fastapi import HTTPException

DEFAULT_VOICE_ID = "JBFqnCBsd6RMkjVDRZzb"  # George


def synthesize_speech(*, api_key: str, text: str, voice_id: str | None = None) -> bytes:
    voice = voice_id or DEFAULT_VOICE_ID
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice}"
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.45, "similarity_boost": 0.75},
    }
    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"ElevenLabs unreachable: {exc}") from exc

    if response.status_code >= 400:
        raise HTTPException(
            status_code=502,
            detail=f"ElevenLabs error ({response.status_code}): {response.text[:400]}",
        )
    return response.content


def synthesize_speech_base64(*, api_key: str, text: str, voice_id: str | None = None) -> str:
    audio = synthesize_speech(api_key=api_key, text=text, voice_id=voice_id)
    return base64.b64encode(audio).decode("ascii")
