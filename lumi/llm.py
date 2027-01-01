"""Talks to the AI. Groq answers first; when its free limit is used up, Google takes over."""

import json
import logging
import os
from dataclasses import dataclass
from typing import Any

import httpx

log = logging.getLogger("lumi")


class AIError(Exception):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Provider:
    name: str
    url: str
    key: str
    model: str
    extra: tuple[tuple[str, Any], ...] = ()


def providers() -> list[Provider]:
    """Every AI we have a key for, in the order to try them."""
    known = [
        Provider(
            name="groq",
            url="https://api.groq.com/openai/v1/chat/completions",
            key=os.getenv("GROQ_API_KEY", ""),
            model=os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b",
            extra=(("reasoning_effort", "low"),),
        ),
        Provider(
            name="google",
            url="https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            key=os.getenv("GEMINI_API_KEY", ""),
            model=os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite",
        ),
    ]
    return [provider for provider in known if provider.key]


async def ask_json(
    system: str,
    messages: list[dict[str, str]],
    schema: dict[str, Any],
    *,
    max_tokens: int = 2000,
    client: httpx.AsyncClient | None = None,
) -> dict[str, Any]:
    """One answer in exactly the shape of `schema`, from the first AI that can give it."""
    available = providers()
    if not available:
        raise AIError("not_ready")

    own_client = client is None
    client = client or httpx.AsyncClient(timeout=httpx.Timeout(25, connect=5))
    was_full = False
    try:
        for provider in available:
            try:
                return await _ask_one(client, provider, system, messages, schema, max_tokens)
            except httpx.HTTPStatusError as error:
                was_full |= error.response.status_code in (413, 429) or error.response.status_code >= 500
                # The details stay in the server's log. Visitors get a plain sentence.
                log.warning("%s answered %s: %s", provider.name, error.response.status_code, error.response.text[:300])
            except httpx.HTTPError as error:
                was_full = True
                log.warning("%s could not be reached: %s", provider.name, type(error).__name__)
            except (KeyError, IndexError, TypeError, ValueError) as error:
                log.warning("%s sent an answer we can't read: %s", provider.name, error)
    finally:
        if own_client:
            await client.aclose()
    raise AIError("busy" if was_full else "failed")


async def _ask_one(
    client: httpx.AsyncClient,
    provider: Provider,
    system: str,
    messages: list[dict[str, str]],
    schema: dict[str, Any],
    max_tokens: int,
) -> dict[str, Any]:
    response = await client.post(
        provider.url,
        headers={"Authorization": f"Bearer {provider.key}"},
        json={
            "model": provider.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "max_completion_tokens": max_tokens,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "reply", "strict": True, "schema": schema},
            },
            **dict(provider.extra),
        },
    )
    response.raise_for_status()
    reply = json.loads(response.json()["choices"][0]["message"]["content"])
    if not isinstance(reply, dict) or not set(schema["required"]) <= reply.keys():
        raise ValueError("parts are missing")
    return reply


def shape(**fields: dict[str, Any]) -> dict[str, Any]:
    """A strict JSON object where every field must be there."""
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
