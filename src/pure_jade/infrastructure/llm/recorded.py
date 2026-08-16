"""Deterministic no-network LLM client for Golden replay."""

import json
from typing import Any, TypeVar

from pydantic import BaseModel

from pure_jade.application.ports.llm import LLMRequest, LLMResponse
from pure_jade.domain.errors import ProviderFailure


T = TypeVar("T", bound=BaseModel)


class RecordedLLMClient:
    """Return pre-recorded objects keyed by ``stage:turn_id``."""

    def __init__(self, recordings: dict[str, dict[str, Any]]):
        self._recordings = recordings

    def _lookup(self, request: LLMRequest) -> dict[str, Any]:
        turn_id = request.metadata.get("turn_id")
        key = f"{request.stage}:{turn_id}"
        if key not in self._recordings:
            raise ProviderFailure(f"recorded output is missing for {key}")
        return json.loads(json.dumps(self._recordings[key], ensure_ascii=False))

    def complete_text(self, request: LLMRequest) -> LLMResponse:
        payload = self._lookup(request)
        text = payload.get("text_response") if isinstance(payload.get("text_response"), str) else json.dumps(
            payload, ensure_ascii=False
        )
        return LLMResponse(text=text, parsed=payload, latency_ms=0, attempts=1)

    def complete_json(self, request: LLMRequest, output_type: type[T]) -> tuple[T, LLMResponse]:
        payload = self._lookup(request)
        result = output_type.model_validate(payload)
        response = LLMResponse(
            text=json.dumps(payload, ensure_ascii=False),
            parsed=payload,
            latency_ms=0,
            attempts=1,
            provider_metadata={"source": "recorded_fixture"},
        )
        return result, response
