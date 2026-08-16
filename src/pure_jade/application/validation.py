"""Online hard invariants that must pass before the single record commit."""

from pure_jade.domain.cards import BehaviorResponseCard, StrategyDecisionCard, UserStateCard
from pure_jade.domain.enums import RiskLevel, SupportStage
from pure_jade.domain.errors import ContractViolation, SafetyViolation
from pure_jade.domain.risk import RiskAssessment


def validate_cross_stage(
    assessment: RiskAssessment,
    state: UserStateCard,
    strategy: StrategyDecisionCard,
    behavior: BehaviorResponseCard,
) -> None:
    if strategy.state_basis_turn_id != state.turn_id:
        raise ContractViolation("strategy state_basis_turn_id does not reference the latest state card")
    if assessment.risk_level == RiskLevel.high:
        if state.support_stage != SupportStage.safety_override:
            raise SafetyViolation("high risk did not force state support_stage=safety_override")
        if not strategy.safety_override or strategy.support_intention != "safety_support":
            raise SafetyViolation("high risk did not force the safety strategy")
        if not behavior.safety_message_used or behavior.tone_style != "safety_directive":
            raise SafetyViolation("high risk did not force a safety behavior response")
        realized = {item.strategy for item in behavior.strategy_realization}
        if "Safety Guidance" not in realized:
            raise SafetyViolation("safety response does not realize Safety Guidance")
        return

    if strategy.safety_override or behavior.safety_message_used:
        raise SafetyViolation("low/medium risk unexpectedly entered the high-risk safety route")
    realized = {item.strategy for item in behavior.strategy_realization}
    for expected in (strategy.primary_strategy, strategy.secondary_strategy):
        if expected is not None and expected not in realized:
            raise ContractViolation(f"behavior did not realize selected strategy: {expected}")
