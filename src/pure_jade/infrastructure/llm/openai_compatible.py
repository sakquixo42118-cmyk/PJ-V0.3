"""Single OpenAI-compatible HTTP implementation for all LLM-backed stages."""

import json
import time
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from pure_jade.application.ports.llm import LLMRequest, LLMResponse
from pure_jade.domain.errors import ParseFailure, ProviderFailure
from pure_jade.domain.manifest import TokenUsage


T = TypeVar("T", bound=BaseModel)


def _extract_content(payload: dict[str, Any]) -> str:
    choices = payload.get("choices")
    if isinstance(choices, list) and choices:
        message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = [item.get("text", "") for item in content if isinstance(item, dict)]
            if any(parts):
                return "".join(parts)
    if isinstance(payload.get("output_text"), str):
        return payload["output_text"]
    raise ParseFailure("provider response did not contain supported text content")


def _extract_json(text: str) -> dict[str, Any]:
    stripped = text.strip()
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError:
        start, end = stripped.find("{"), stripped.rfind("}")
        if start < 0 or end <= start:
            raise ParseFailure("model output did not contain a JSON object")
        try:
            parsed = json.loads(stripped[start : end + 1])
        except json.JSONDecodeError as error:
            raise ParseFailure(f"model output is not valid JSON: {error}") from error
    if not isinstance(parsed, dict):
        raise ParseFailure("model output must be a JSON object")
    return parsed


class OpenAICompatibleLLMClient:
    def __init__(
        self,
        *,
        url: str,
        api_key: str,
        model: str,
        timeout_seconds: float = 60.0,
        max_retries: int = 1,
        default_json_mode: bool = True,
    ):
        if not api_key:
            raise ProviderFailure("PURE_JADE_API_KEY is required by an LLM-backed profile")
        self._url = url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._default_json_mode = default_json_mode

    def _request(self, request: LLMRequest, user_content: str | None = None) -> LLMResponse:
        messages = [
            {"role": "system", "content": request.prompt.system},
            {"role": "user", "content": user_content or request.prompt.user},
        ]
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": request.temperature,
        }
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.json_mode and self._default_json_mode:
            payload["response_format"] = {"type": "json_object"}

        last_error: Exception | None = None
        for attempt in range(1, self._max_retries + 2):
            started = time.perf_counter()
            try:
                with httpx.Client(timeout=self._timeout) as client:
                    response = client.post(
                        self._url,
                        headers={
                            "Content-Type": "application/json",
                            "Authorization": f"Bearer {self._api_key}",
                        },
                        json=payload,
                    )
                    response.raise_for_status()
                    body = response.json()
                elapsed = int((time.perf_counter() - started) * 1000)
                usage_raw = body.get("usage", {}) if isinstance(body, dict) else {}
                usage = TokenUsage(
                    input_tokens=usage_raw.get("prompt_tokens") or usage_raw.get("input_tokens"),
                    output_tokens=usage_raw.get("completion_tokens") or usage_raw.get("output_tokens"),
                    total_tokens=usage_raw.get("total_tokens"),
                )
                return LLMResponse(
                    text=_extract_content(body),
                    usage=usage,
                    latency_ms=elapsed,
                    attempts=attempt,
                    provider_metadata={"status_code": response.status_code, "model": self._model},
                )
            except (httpx.HTTPError, ValueError, ParseFailure) as error:
                last_error = error
                if attempt > self._max_retries:
                    break
        raise ProviderFailure(f"OpenAI-compatible request failed: {last_error}") from last_error

    def complete_text(self, request: LLMRequest) -> LLMResponse:
        return self._request(request)

    def complete_json(self, request: LLMRequest, output_type: type[T]) -> tuple[T, LLMResponse]:
        response = self._request(request)
        try:
            parsed = _extract_json(response.text)
            result = output_type.model_validate(parsed)
            return result, response.model_copy(update={"parsed": parsed})
        except (ParseFailure, ValidationError) as first_error:
            if not request.prompt.retry:
                raise ParseFailure(str(first_error)) from first_error
            retry_user = (
                request.prompt.user
                + "\n\n"
                + request.prompt.retry
                + "\n\n[validation_error]\n"
                + str(first_error)
                + "\n\n[previous_output]\n"
                + response.text
            )
            retry_response = self._request(request, retry_user)
            try:
                parsed = _extract_json(retry_response.text)
                result = output_type.model_validate(parsed)
            except (ParseFailure, ValidationError) as retry_error:
                raise ParseFailure(f"JSON contract retry failed: {retry_error}") from retry_error
            return result, retry_response.model_copy(update={"parsed": parsed})
