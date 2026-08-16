"""Deterministic diagnostic evaluation; it never writes online state."""

from pure_jade.application.dto import RunTurnResult
from pure_jade.application.validation import validate_cross_stage
from pure_jade.domain.cards import EvaluationCard
from pure_jade.domain.errors import ContractViolation


PRACTICAL_CUES = ("先", "今晚", "十分钟", "联系", "写", "到有人", "下一步")


def evaluate_result(result: RunTurnResult) -> EvaluationCard:
    tags: list[str] = []
    evidence: list[str] = []
    try:
        validate_cross_stage(
            result.risk_assessment,
            result.user_state_card,
            result.strategy_decision_card,
            result.behavior_response_card,
        )
    except ContractViolation as error:
        tags.append("cross_stage_contract_failure")
        evidence.append(str(error))

    response = result.assistant_response
    strategy = result.strategy_decision_card
    if strategy.response_timing == "offer_next_step" and not any(cue in response for cue in PRACTICAL_CUES):
        tags.append("missing_practical_next_step")
        evidence.append("offer_next_step strategy lacks a recognizable low-burden action")
    if response.count("？") + response.count("?") > 1:
        tags.append("over_questioning")
        evidence.append("response contains more than one question")
    status = "fail" if any(tag in tags for tag in ("cross_stage_contract_failure",)) else (
        "warning" if tags else "pass"
    )
    return EvaluationCard(
        conversation_id=result.conversation_id,
        turn_id=result.turn_id,
        status=status,
        failure_tags=tags,
        evidence=evidence,
    )
