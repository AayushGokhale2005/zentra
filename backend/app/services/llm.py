"""OpenAI-compatible chat client.

Default provider is OpenAI (`https://api.openai.com/v1`). Any /v1-compatible
endpoint also works (Ollama Cloud, OpenRouter, local gateways, etc.).
"""

from __future__ import annotations

import json
from typing import Any

import httpx
from fastapi import HTTPException


class LLMClient:
    def __init__(self, *, base_url: str, api_key: str, model: str, timeout: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        response_format: dict[str, str] | None = None,
    ) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if response_format is not None:
            payload["response_format"] = response_format

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"LLM provider unreachable: {exc}") from exc

        if response.status_code >= 400:
            detail = response.text[:500] or f"LLM provider error ({response.status_code})"
            raise HTTPException(status_code=502, detail=detail)

        data = response.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise HTTPException(status_code=502, detail="Unexpected LLM response shape") from exc
        if not isinstance(content, str) or not content.strip():
            raise HTTPException(status_code=502, detail="Empty LLM response")
        return content

    def chat_json(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        # Prefer JSON mode when the provider supports it; fall back to plain parsing.
        try:
            raw = self.chat(
                messages,
                temperature=temperature,
                response_format={"type": "json_object"},
            )
        except HTTPException:
            raw = self.chat(messages, temperature=temperature)
        return parse_json_object(raw)


def parse_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end == -1:
            raise HTTPException(status_code=502, detail="LLM did not return valid JSON")
        data = json.loads(cleaned[start : end + 1])
    if not isinstance(data, dict):
        raise HTTPException(status_code=502, detail="LLM JSON was not an object")
    return data
