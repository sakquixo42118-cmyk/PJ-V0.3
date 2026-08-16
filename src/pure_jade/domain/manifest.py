"""Run provenance and stage trace contracts."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TokenUsage(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)

    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)


class StageEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    event_id: str
    stage: str
    status: Literal["pass", "warning", "fail", "skipped"]
    started_at: str
    latency_ms: int = Field(ge=0)
    attempts: int = Field(default=1, ge=0)
    warnings: list[str] = Field(default_factory=list)
    usage: TokenUsage | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class RunManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    manifest_id: str
    run_id: str
    conversation_id: str
    turn_id: int = Field(ge=1)
    started_at: str
    completed_at: str | None = None
    package_version: str = "0.3.0"
    code_revision: str = "unknown"
    dirty_worktree: bool = False
    profile_id: str
    pipeline_variant: str
    contract_bundle: str
    card_schema_versions: dict[str, str]
    normalizer_versions: dict[str, str]
    prompt_ids: dict[str, str]
    prompt_content_hashes: dict[str, str]
    provider: str
    endpoint_label: str
    model: str
    model_parameters: dict[str, Any]
    fixture_version: str | None = None
    reference_set_version: str | None = None
    evaluator_profile: str | None = None
    research_trace: bool = False
    stage_events: list[StageEvent] = Field(default_factory=list)
