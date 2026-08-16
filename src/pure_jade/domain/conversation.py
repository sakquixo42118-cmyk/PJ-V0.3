"""Conversation truth source and single-commit turn model."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .cards import BehaviorResponseCard, EvaluationCard, StrategyDecisionCard, UserStateCard
from .risk import RiskAssessment, RiskMemory


class DialogueEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    turn_id: int = Field(ge=1)
    speaker: Literal["user", "assistant"]
    content: str = Field(min_length=1)


class CurrentState(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    dialogue_summary: str = ""
    user_state_card: UserStateCard | None = None
    risk_memory: RiskMemory = Field(default_factory=RiskMemory)
    open_questions: list[str] = Field(default_factory=list)


class TurnRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    turn_id: int = Field(ge=1)
    user_message: str = Field(min_length=1)
    state_update_request: dict[str, Any]
    risk_assessment: RiskAssessment
    memory_context: dict[str, Any]
    user_state_card: UserStateCard
    strategy_decision_card: StrategyDecisionCard
    behavior_response_card: BehaviorResponseCard
    evaluation_card: EvaluationCard | None = None
    manifest_id: str = Field(min_length=1)
    trace_event_ids: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def align_cards(self) -> "TurnRecord":
        cards = (
            self.user_state_card,
            self.strategy_decision_card,
            self.behavior_response_card,
        )
        if any(card.turn_id != self.turn_id for card in cards):
            raise ValueError("all cards must reference the turn record's turn_id")
        if any(card.conversation_id != self.user_state_card.conversation_id for card in cards):
            raise ValueError("all cards must reference the same conversation_id")
        return self


class ConversationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    conversation_id: str = Field(min_length=1)
    schema_version: Literal["0.3"] = "0.3"
    revision: int = Field(default=0, ge=0)
    created_at: str
    updated_at: str
    current_turn_id: int = Field(default=0, ge=0)
    dialogue_log: list[DialogueEntry] = Field(default_factory=list)
    turn_records: list[TurnRecord] = Field(default_factory=list)
    current_state: CurrentState = Field(default_factory=CurrentState)

    @classmethod
    def empty(cls, conversation_id: str, now: datetime) -> "ConversationRecord":
        timestamp = now.isoformat()
        return cls(conversation_id=conversation_id, created_at=timestamp, updated_at=timestamp)

    def snapshot(self) -> dict[str, Any] | None:
        card = self.current_state.user_state_card
        if card is None:
            return None
        return {
            "turn_id": card.turn_id,
            "dialogue_summary": self.current_state.dialogue_summary,
            "user_state_card": card.model_dump(mode="json"),
            "risk_memory": self.current_state.risk_memory.model_dump(mode="json"),
            "open_questions": list(self.current_state.open_questions),
        }

    def with_turn(self, turn: TurnRecord, now: datetime) -> "ConversationRecord":
        expected_turn = self.current_turn_id + 1
        if turn.turn_id != expected_turn:
            raise ValueError(f"turn_id must be sequential: expected {expected_turn}, got {turn.turn_id}")
        assistant_text = turn.behavior_response_card.text_response
        dialogue = [
            *self.dialogue_log,
            DialogueEntry(turn_id=turn.turn_id, speaker="user", content=turn.user_message),
            DialogueEntry(turn_id=turn.turn_id, speaker="assistant", content=assistant_text),
        ]
        state = CurrentState(
            dialogue_summary=turn.user_state_card.dialogue_summary,
            user_state_card=turn.user_state_card,
            risk_memory=turn.user_state_card.risk_memory,
            open_questions=turn.user_state_card.open_questions,
        )
        return self.model_copy(
            update={
                "revision": self.revision + 1,
                "updated_at": now.isoformat(),
                "current_turn_id": turn.turn_id,
                "dialogue_log": dialogue,
                "turn_records": [*self.turn_records, turn],
                "current_state": state,
            }
        )

    @model_validator(mode="after")
    def verify_current_state(self) -> "ConversationRecord":
        if not self.turn_records:
            if self.current_turn_id != 0 or self.current_state.user_state_card is not None:
                raise ValueError("empty records cannot expose a current turn state")
            return self
        latest = self.turn_records[-1]
        if self.current_turn_id != latest.turn_id:
            raise ValueError("current_turn_id must equal the latest turn")
        if self.current_state.user_state_card != latest.user_state_card:
            raise ValueError("current_state must contain the latest full user_state_card")
        if self.revision < len(self.turn_records):
            raise ValueError("revision cannot be lower than committed turn count")
        return self
