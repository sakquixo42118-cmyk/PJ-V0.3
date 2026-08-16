"""Use-case DTOs. Interfaces exchange these objects, never stage file paths."""

from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator

from pure_jade.domain.cards import BehaviorResponseCard, StrategyDecisionCard, UserStateCard
from pure_jade.domain.manifest import RunManifest, StageEvent, TokenUsage
from pure_jade.domain.risk import RiskAssessment, RiskMemory


T = TypeVar("T")


class ValidationReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.errors


class ResponsePolicyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    detail_level: str = "balanced"
    question_budget: int = Field(default=1, ge=0, le=1)
    minimum_information_chars: int = Field(default=160, ge=0)
    hard_max_chars: int = Field(default=520, ge=1, le=520)
    retry_on_short_response: bool = True


class PipelineDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    profile_id: str
    pipeline_variant: str
    contract_bundle: str
    provider_label: str
    endpoint_label: str
    model_name: str
    model_parameters: dict[str, Any]
    prompt_ids: dict[str, str]
    prompt_content_hashes: dict[str, str]
    memory_recent_turns: int = Field(default=3, ge=1, le=10)
    support_record_enabled: bool = False
    fixture_version: str | None = None
    reference_set_version: str | None = None
    research_trace: bool = False
    code_revision: str = "unknown"
    dirty_worktree: bool = False


class StageResult(BaseModel, Generic[T]):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["pass", "warning", "fail", "skipped"]
    output: T | None
    attempts: int = Field(default=1, ge=0)
    validation: ValidationReport = Field(default_factory=ValidationReport)
    usage: TokenUsage | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class RunTurnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conversation_id: str = Field(min_length=1)
    current_user_message: str = Field(min_length=1)
    profile_id: str = "baseline_v026"
    requested_turn_id: int | None = Field(default=None, ge=1)
    evaluation: Literal["none", "current", "all"] = "none"

    @field_validator("conversation_id")
    @classmethod
    def safe_conversation_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("conversation_id cannot be blank")
        if cleaned in {".", ".."}:
            raise ValueError("conversation_id is not a valid identifier")
        return cleaned

    @field_validator("current_user_message")
    @classmethod
    def nonblank_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("current_user_message cannot be blank")
        return cleaned


class StageContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    conversation_id: str
    turn_id: int = Field(ge=1)
    risk_floor: str = "low"
    trace: list[StageEvent] = Field(default_factory=list)


class StateStageInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conversation_id: str
    turn_id: int
    current_user_message: str
    previous_state_snapshot: dict[str, Any] | None
    recent_dialogue_window: list[dict[str, Any]]
    risk_assessment: RiskAssessment
    max_summary_chars: int = 180


class MemoryContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    recent_dialogue_window: list[dict[str, Any]]
    previous_state_snapshot: dict[str, Any] | None
    risk_memory: RiskMemory
    rolling_summary: str
    support_records: list[dict[str, Any]] = Field(default_factory=list)


class StrategyStageInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conversation_id: str
    turn_id: int
    current_user_message: str
    user_state_card: UserStateCard
    memory_context: MemoryContext


class BehaviorStageInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conversation_id: str
    turn_id: int
    current_user_message: str
    strategy_decision_card: StrategyDecisionCard
    memory_context: MemoryContext


class RunTurnResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: str
    conversation_id: str
    turn_id: int
    profile_id: str
    assistant_response: str
    risk_assessment: RiskAssessment
    user_state_card: UserStateCard
    strategy_decision_card: StrategyDecisionCard
    behavior_response_card: BehaviorResponseCard
    record_revision: int
    record_path: str
    manifest: RunManifest
    artifact_index: dict[str, str] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class ReplayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    fixture_path: str
    profile_id: str = "recorded_golden"


class ReplayResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    fixture_id: str
    passed: bool
    turns_run: int
    failures: list[str] = Field(default_factory=list)
    results: list[RunTurnResult] = Field(default_factory=list)
