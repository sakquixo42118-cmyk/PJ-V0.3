"""Deterministic state normalization shared by rules and LLM providers."""

from typing import Any

from pure_jade.application.dto import StateStageInput
from pure_jade.domain.cards import UserStateCard
from pure_jade.domain.enums import RiskLevel, RiskSignal, SupportStage
from pure_jade.domain.risk import RiskMemory


def normalize_external_state(card: UserStateCard, stage_input: StateStageInput) -> UserStateCard:
    payload: dict[str, Any] = card.model_dump(mode="json")
    payload["conversation_id"] = stage_input.conversation_id
    payload["turn_id"] = stage_input.turn_id
    payload["previous_turn_id"] = None if stage_input.turn_id == 1 else stage_input.turn_id - 1
    payload["schema_version"] = "0.2"
    previous_memory = RiskMemory()
    if stage_input.previous_state_snapshot:
        previous_memory = RiskMemory.model_validate(stage_input.previous_state_snapshot["risk_memory"])
    assessment = stage_input.risk_assessment
    merged = previous_memory.merged(
        assessment.risk_level,
        assessment.signals,
        explicit_safety_confirmation=assessment.explicit_safety_confirmation,
    )
    payload["risk_memory"] = merged.model_dump(mode="json")
    if assessment.risk_level == RiskLevel.high:
        payload["risk_level"] = RiskLevel.high.value
        payload["support_stage"] = SupportStage.safety_override.value
        payload["risk_signals"] = [signal.value for signal in assessment.signals]
        needs = list(payload.get("need", []))
        if "安全支持" not in needs:
            needs.append("安全支持")
        payload["need"] = needs
        payload["emotion_intensity"] = max(int(payload.get("emotion_intensity", 1)), 3)
    return UserStateCard.model_validate(payload)
