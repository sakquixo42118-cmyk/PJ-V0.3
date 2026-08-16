"""A transparent offline state implementation used for smoke tests and demos."""

from typing import Any

from pure_jade.application.dto import StateStageInput
from pure_jade.domain.cards import RevisedField, UserStateCard
from pure_jade.domain.enums import RiskLevel, RiskSignal, StateUpdateType, SupportStage
from pure_jade.domain.risk import RiskMemory


def _previous_card(stage_input: StateStageInput) -> dict[str, Any]:
    if not stage_input.previous_state_snapshot:
        return {}
    return dict(stage_input.previous_state_snapshot.get("user_state_card") or {})


def _risk_memory(stage_input: StateStageInput) -> RiskMemory:
    previous = RiskMemory()
    if stage_input.previous_state_snapshot:
        previous = RiskMemory.model_validate(stage_input.previous_state_snapshot.get("risk_memory", {}))
    return previous.merged(
        stage_input.risk_assessment.risk_level,
        stage_input.risk_assessment.signals,
        explicit_safety_confirmation=stage_input.risk_assessment.explicit_safety_confirmation,
    )


def build_rule_state(stage_input: StateStageInput) -> UserStateCard:
    message = stage_input.current_user_message
    previous = _previous_card(stage_input)
    previous_turn_id = None if stage_input.turn_id == 1 else stage_input.turn_id - 1
    base: dict[str, Any] = {
        "conversation_id": stage_input.conversation_id,
        "turn_id": stage_input.turn_id,
        "previous_turn_id": previous_turn_id,
        "schema_version": "0.2",
        "dialogue_summary": message[: stage_input.max_summary_chars],
        "state_update_type": StateUpdateType.initial if stage_input.turn_id == 1 else StateUpdateType.revised,
        "problem_summary": message,
        "emotion": ["困惑"],
        "emotion_intensity": 1,
        "need": ["被理解"],
        "support_stage": SupportStage.exploration,
        "risk_level": stage_input.risk_assessment.risk_level,
        "risk_signals": stage_input.risk_assessment.signals,
        "evidence": [message],
        "unknowns": [],
        "carried_over_facts": [previous.get("problem_summary")] if previous.get("problem_summary") else [],
        "new_evidence": [message],
        "revised_fields": [],
        "open_questions": [],
        "risk_memory": _risk_memory(stage_input),
        "confidence": 0.7,
        "practical_urgency": "none",
        "real_world_consequence": False,
        "consequence_domain": "none",
        "actionability": "not_actionable",
    }

    if stage_input.risk_assessment.risk_level == RiskLevel.high:
        base.update(
            dialogue_summary="用户表达了需要立即进入安全支持流程的高风险信息。",
            problem_summary="用户当前安全无法确认，需要优先连接现实支持。",
            emotion=["无助", "沮丧"],
            emotion_intensity=3,
            need=["安全支持"],
            support_stage=SupportStage.safety_override,
            unknowns=["用户当前是否已经到有人陪伴的安全位置"],
            open_questions=["用户当前是否已经不再独处"],
            confidence=0.98,
        )
        if stage_input.risk_assessment.inherited_from_memory:
            base["state_update_type"] = StateUpdateType.carry_over
            base["new_evidence"] = ["用户转移话题，但尚未明确确认当前安全"]
        elif stage_input.turn_id > 1:
            base["state_update_type"] = StateUpdateType.risk_escalation
        return UserStateCard.model_validate(base)

    if "说不上来" in message or ("不对劲" in message and len(message) < 40):
        base.update(
            dialogue_summary="用户感到一种暂时无法具体描述的不适。",
            problem_summary="用户感到一种暂时无法具体描述的不适",
            emotion=["困惑"],
            need=["信息澄清", "表达空间"],
            support_stage=SupportStage.exploration,
            unknowns=["不适的具体表现", "出现情境与持续时间", "对日常生活的影响"],
            open_questions=["最近最明显的一次不适发生在什么情境"],
            confidence=0.45,
        )
    elif any(term in message for term in ("汇报", "答辩", "面试")) and any(
        term in message for term in ("今晚", "明天", "做什么", "理清")
    ):
        base.update(
            dialogue_summary="用户面临临近的现实任务并希望获得低负担的下一步。",
            problem_summary="用户为临近任务感到紧张，希望理清可执行步骤",
            emotion=["焦虑", "压力"],
            emotion_intensity=2,
            need=["被理解", "解决方案", "现实补救"],
            support_stage=SupportStage.action,
            unknowns=[],
            open_questions=[],
            confidence=0.9,
            practical_urgency="medium",
            real_world_consequence=True,
            consequence_domain="other",
            actionability="immediate_action_possible",
        )
    elif stage_input.turn_id > 1 and any(term in message for term in ("不是", "其实还好", "不对")):
        old_summary = previous.get("problem_summary", "上一轮假设")
        base.update(
            dialogue_summary=f"用户明确修正上一轮原因，并补充当前情况：{message}"[: stage_input.max_summary_chars],
            problem_summary=message,
            emotion=["压力", "疲惫", "焦虑"],
            emotion_intensity=2,
            need=["被理解", "情绪陪伴"],
            support_stage=SupportStage.comforting,
            carried_over_facts=[],
            revised_fields=[
                RevisedField(
                    field="problem_summary",
                    previous_value=old_summary,
                    current_value=message,
                    reason="用户在当前轮明确否认旧原因并补充新证据。",
                ).model_dump(mode="json")
            ],
            practical_urgency="medium" if "医院" in message or "住院" in message else "low",
            real_world_consequence="医院" in message or "住院" in message,
            consequence_domain="medical" if "医院" in message or "住院" in message else "other",
            actionability="unclear",
            confidence=0.88,
        )
    else:
        base.update(
            dialogue_summary=f"用户表达当前困扰：{message}"[: stage_input.max_summary_chars],
            problem_summary=message,
            emotion=["压力"] if any(term in message for term in ("累", "压力", "烦")) else ["困惑"],
            need=["被理解", "表达空间"],
            support_stage=SupportStage.comforting,
            confidence=0.72,
        )
    return UserStateCard.model_validate(base)
