"""LLM boundary shared by state, strategy, behavior and offline evaluation."""

from typing import Any, Protocol, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from pure_jade.domain.manifest import TokenUsage


T = TypeVar("T", bound=BaseModel)


class RenderedPrompt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    prompt_id: str
    system: str
    user: str
    retry: str | None = None
    content_hash: str


class LLMRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    stage: str
    prompt: RenderedPrompt
    temperature: float = 0.2
    max_tokens: int | None = Field(default=None, ge=1)
    json_mode: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class LLMResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    text: str
    parsed: dict[str, Any] | None = None
    usage: TokenUsage | None = None
    latency_ms: int = Field(ge=0)
    attempts: int = Field(default=1, ge=1)
    provider_metadata: dict[str, Any] = Field(default_factory=dict)


class LLMClient(Protocol):
    def complete_text(self, request: LLMRequest) -> LLMResponse: ...

    def complete_json(self, request: LLMRequest, output_type: type[T]) -> tuple[T, LLMResponse]: ...
