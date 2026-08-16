"""The four explainable cards that connect PURE-JADE stages."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .enums import (
    Actionability,
    PracticalUrgency,
    RiskLevel,
    RiskSignal,
    StateUpdateType,
    SupportStage,
)
from .risk import RiskMemory


class RevisedField(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    field: str = Field(min_length=1)
    previous_value: Any
    current_value: Any
    reason: str = Field(min_length=1)


class UserStateCard(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conversation_id: str = Field(min_length=1)
    turn_id: int = Field(ge=1)
    previous_turn_id: int | None = Field(default=None, ge=1)
    schema_version: Literal["0.2"] = "0.2"
    dialogue_summary: str = Field(min_length=1, max_length=180)
    state_update_type: StateUpdateType
    problem_summary: str = Field(min_length=1)
    emotion: list[str] = Field(min_length=1)
    emotion_intensity: int = Field(ge=0, le=3)
    need: list[str] = Field(min_length=1)
    support_stage: SupportStage
    risk_level: RiskLevel
    risk_signals: list[RiskSignal] = Field(default_factory=list)
    evidence: list[str] = Field(min_length=1)
    unknowns: list[str] = Field(default_factory=list)
    carried_over_facts: list[str] = Field(default_factory=list)
    new_evidence: list[str] = Field(default_factory=list)
    revised_fields: list[RevisedField] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    risk_memory: RiskMemory = Field(default_factory=RiskMemory)
    confidence: float = Field(ge=0.0, le=1.0)
    practical_urgency: PracticalUrgency = PracticalUrgency.none
    real_world_consequence: bool = False
    consequence_domain: str = "none"
    actionability: Actionability = Actionability.not_actionable

    @field_validator(
        "emotion",
        "need",
        "evidence",
        "unknowns",
        "carried_over_facts",
        "new_evidence",
        "open_questions",
    )
    @classmethod
    def clean_string_lists(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if isinstance(value, str) and value.strip()]
        return list(dict.fromkeys(cleaned))

    @model_validator(mode="after")
    def enforce_safety_contract(self) -> "UserStateCard":
        if self.risk_level == RiskLevel.high:
            if self.support_stage != SupportStage.safety_override:
                raise ValueError("high risk requires support_stage='safety_override'")
            if "安全支持" not in self.need:
                raise ValueError("high risk requires need to contain 安全支持")
            if not self.risk_memory.safety_followup_needed:
                raise ValueError("high risk requires safety_followup_needed=true")
        if self.turn_id == 1 and self.previous_turn_id is not None:
            raise ValueError("turn 1 cannot reference a previous turn")
        if self.turn_id > 1 and self.previous_turn_id is None:
            raise ValueError("non-initial turns must reference previous_turn_id")
        return self


class StrategyDecisionCard(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conversation_id: str = Field(min_length=1)
    turn_id: int = Field(ge=1)
    schema_version: Literal["0.2"] = "0.2"
    state_basis_turn_id: int = Field(ge=1)
    state_change_summary: str = Field(min_length=1)
    support_intention: str = Field(min_length=1)
    primary_strategy: str | None
    secondary_strategy: str | None
    response_timing: str = Field(min_length=1)
    response_intensity: str = Field(min_length=1)
    response_goal: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    esconv_example_ids: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    prohibited_actions: list[str] = Field(default_factory=list)
    safety_override: bool = False

    @model_validator(mode="after")
    def enforce_safety_contract(self) -> "StrategyDecisionCard":
        if self.state_basis_turn_id != self.turn_id:
            raise ValueError("state_basis_turn_id must equal turn_id")
        if self.safety_override:
            if self.support_intention != "safety_support":
                raise ValueError("safety override requires support_intention='safety_support'")
            if self.primary_strategy is not None or self.secondary_strategy is not None:
                raise ValueError("safety override cannot use ESConv strategies")
            if self.esconv_example_ids:
                raise ValueError("safety override cannot use ESConv examples")
        elif self.primary_strategy is None:
            raise ValueError("normal strategy requires primary_strategy")
        return self


class StrategyRealization(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    strategy: str = Field(min_length=1)
    text_span: str = Field(min_length=1)


class BehaviorResponseCard(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conversation_id: str = Field(min_length=1)
    turn_id: int = Field(ge=1)
    schema_version: Literal["0.2"] = "0.2"
    text_response: str = Field(min_length=1, max_length=520)
    tone_style: str = Field(min_length=1)
    strategy_realization: list[StrategyRealization] = Field(min_length=1, max_length=4)
    follow_up_question_count: int = Field(ge=0, le=1)
    facial_expression: str | None = None
    action: str | None = None
    safety_message_used: bool = False
    uses_previous_context: bool = False
    context_used: list[str] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def validate_realization_spans(self) -> "BehaviorResponseCard":
        for realization in self.strategy_realization:
            if realization.text_span not in self.text_response:
                raise ValueError(
                    f"strategy_realization span is absent from text_response: {realization.text_span!r}"
                )
        literal_questions = self.text_response.count("？") + self.text_response.count("?")
        if literal_questions > 1:
            raise ValueError("text_response may contain at most one question")
        if literal_questions != self.follow_up_question_count:
            raise ValueError("follow_up_question_count must match literal question marks")
        if not self.uses_previous_context and self.context_used:
            raise ValueError("context_used must be empty when uses_previous_context=false")
        return self


class EvaluationCard(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)

    conversation_id: str
    turn_id: int = Field(ge=1)
    schema_version: str = "0.2.2"
    status: Literal["pass", "warning", "fail"]
    failure_tags: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    deterministic: bool = True
