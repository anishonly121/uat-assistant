"""Small LLM layer: one client for the Anthropic Messages API, plus JSON checking.

The rest of the code only needs something with a `complete(prompt) -> str` method,
so tests use a fake client and never call the network.
"""

from __future__ import annotations

import json
import os
import re
from typing import Protocol, TypeVar

import httpx
from pydantic import TypeAdapter, ValidationError

T = TypeVar("T")

DEFAULT_MODEL = "claude-haiku-5-5"
API_URL = "https://api.anthropic.com/v1/messages"


class LLMError(RuntimeError):
    pass


class LLMClient(Protocol):
    def complete(self, prompt: str) -> str: ...


class AnthropicClient:
    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: float = 60):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        if not self.api_key:
            raise LLMError("Set ANTHROPIC_API_KEY to use --llm, or leave --llm off to use the rules.")
        self.model = model or os.environ.get("UAT_MODEL", DEFAULT_MODEL)
        self.timeout = timeout

    def complete(self, prompt: str) -> str:
        try:
            r = httpx.post(
                API_URL,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": self.model,
                    "max_tokens": 4000,
                    "temperature": 0,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=self.timeout,
            )
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise LLMError(f"LLM request failed: {e}") from e
        parts = r.json().get("content", [])
        return "".join(p.get("text", "") for p in parts if p.get("type") == "text")


def extract_json(text: str) -> object:
    """Pull the first JSON array or object out of a reply, even if it is wrapped in a code fence."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    starts = [i for i in (text.find("["), text.find("{")) if i != -1]
    if not starts:
        raise LLMError("No JSON found in the reply.")
    start = min(starts)
    closing = "]" if text[start] == "[" else "}"
    end = text.rfind(closing)
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as e:
        raise LLMError(f"Reply was not valid JSON: {e}") from e


def ask_json(client: LLMClient, prompt: str, schema: TypeAdapter[T], retries: int = 1) -> T:
    """Ask for JSON and check it against the schema. On a bad reply, ask once more with the error."""
    attempt_prompt = prompt
    last_error = ""
    for _ in range(retries + 1):
        reply = client.complete(attempt_prompt)
        try:
            return schema.validate_python(extract_json(reply))
        except (LLMError, ValidationError) as e:
            last_error = str(e)
            attempt_prompt = (
                f"{prompt}\n\nYour last reply could not be used because: {last_error[:500]}\n"
                "Reply again with ONLY the JSON."
            )
    raise LLMError(f"LLM reply did not match the expected format: {last_error[:300]}")
