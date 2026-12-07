"""One small client for the AI calls: Gemini first, then Groq, and None if neither works.

Every caller has a rules-only fallback, so InternCheck keeps working (with less nuance)
when keys are missing or the free quota runs out.
"""
from __future__ import annotations

import json
import logging
import math
from typing import Optional, TypeVar

from pydantic import BaseModel, ValidationError

from .config import Settings, get_settings
from .storage import cache_get, cache_key, cache_set

log = logging.getLogger("interncheck.llm")
T = TypeVar("T", bound=BaseModel)


class LLM:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._gemini = None
        self._groq = None
        self.last_provider = "rules"

    @property
    def available(self) -> bool:
        return self.settings.has_llm

    def _gemini_client(self):
        if self._gemini is None and self.settings.gemini_api_key:
            from google import genai

            self._gemini = genai.Client(api_key=self.settings.gemini_api_key)
        return self._gemini

    def _groq_client(self):
        if self._groq is None and self.settings.groq_api_key:
            from groq import AsyncGroq

            self._groq = AsyncGroq(api_key=self.settings.groq_api_key)
        return self._groq

    async def json(
        self,
        prompt: str,
        schema: type[T],
        system: str = "",
        images: Optional[list[tuple[bytes, str]]] = None,
        cache_ttl: float = 6 * 3600,
    ) -> Optional[T]:
        """Ask for JSON matching `schema`. Returns None if no provider could answer."""
        if not self.available:
            return None
        images = images or []
        key = None
        if not images:
            key = cache_key("llm", schema.__name__, system, prompt)
            cached = await cache_get(key)
            if cached is not None:
                try:
                    result = schema.model_validate(cached["data"])
                    self.last_provider = cached.get("provider", "cache")
                    return result
                except ValidationError:
                    pass

        result, provider = await self._gemini_json(prompt, schema, system, images)
        if result is None and not images:
            result, provider = await self._groq_json(prompt, schema, system)
        if result is not None:
            self.last_provider = provider
            if key:
                await cache_set(key, {"data": result.model_dump(), "provider": provider}, cache_ttl)
        return result

    async def _gemini_json(self, prompt, schema, system, images):
        client = self._gemini_client()
        if client is None:
            return None, ""
        from google.genai import types

        parts = [types.Part.from_bytes(data=data, mime_type=mime) for data, mime in images]
        parts.append(types.Part.from_text(text=prompt))
        for model in self.settings.gemini_models:
            for use_schema in (True, False):
                try:
                    config = types.GenerateContentConfig(
                        system_instruction=system or None,
                        temperature=0,
                        response_mime_type="application/json",
                        response_schema=schema if use_schema else None,
                    )
                    contents = parts if use_schema else parts[:-1] + [
                        types.Part.from_text(text=prompt + "\n\nReturn only JSON matching this schema:\n"
                                             + json.dumps(schema.model_json_schema()))
                    ]
                    resp = await client.aio.models.generate_content(model=model, contents=contents, config=config)
                    text = (resp.text or "").strip()
                    if not text:
                        continue
                    return schema.model_validate(_loads(text)), model
                except ValidationError as exc:
                    log.warning("Gemini %s returned bad JSON: %s", model, exc)
                except Exception as exc:  # 404 unknown model, 429 quota, schema not supported...
                    msg = str(exc)
                    log.warning("Gemini %s failed: %s", model, msg[:200])
                    if "429" in msg or "404" in msg or "NOT_FOUND" in msg or "RESOURCE_EXHAUSTED" in msg:
                        break  # this model is unusable right now; try the next one
        return None, ""

    async def _groq_json(self, prompt, schema, system):
        client = self._groq_client()
        if client is None:
            return None, ""
        try:
            resp = await client.chat.completions.create(
                model=self.settings.groq_model,
                temperature=0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": (system + "\n\nReply with JSON only, matching this schema:\n"
                                                   + json.dumps(schema.model_json_schema()))},
                    {"role": "user", "content": prompt},
                ],
            )
            text = resp.choices[0].message.content or ""
            return schema.model_validate(_loads(text)), f"groq/{self.settings.groq_model}"
        except Exception as exc:
            log.warning("Groq failed: %s", str(exc)[:200])
            return None, ""

    async def embed(self, texts: list[str]) -> Optional[list[list[float]]]:
        client = self._gemini_client()
        if client is None or not texts:
            return None
        try:
            from google.genai import types

            out: list[list[float]] = []
            for i in range(0, len(texts), 90):
                resp = await client.aio.models.embed_content(
                    model=self.settings.gemini_embed_model,
                    contents=texts[i:i + 90],
                    config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"),
                )
                out.extend([list(e.values) for e in resp.embeddings])
            return out
        except Exception as exc:
            log.warning("Embedding failed: %s", str(exc)[:200])
            return None


def _loads(text: str):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.split("\n", 1)[1] if "\n" in text else text
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=0)
    return json.loads(text[start:])


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0
