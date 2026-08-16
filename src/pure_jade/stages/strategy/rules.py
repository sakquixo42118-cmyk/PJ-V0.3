"""Readable offline strategy mapping derived from the v0.2.6 baseline."""

from pure_jade.application.dto import StrategyStageInput
from pure_jade.domain.cards import StrategyDecisionCard
from pure_jade.domain.enums import SupportStage


def build_rule_strategy(stage_input: StrategyStageInput) -> StrategyDecisionCard:
    state = stage_input.user_state_card
    common = {
        "conversation_id": stage_input.conversation_id,
        "turn_id": stage_input.turn_id,
        "state_basis_turn_id": state.turn_id,
        "state_change_summary": f"状态更新类型为 {state.state_update_type.value}；当前阶段为 {state.support_stage.value}。",
        "esconv_example_ids": [],
        "safety_override": False,
    }
    if state.support_stage == SupportStage.action:
        return StrategyDecisionCard(
            **common,
            support_intention="advise",
            primary_strategy="Providing Suggestions",
            secondary_strategy="Reflection of feelings",
            response_timing="offer_next_step",
            response_intensity="moderate",
            response_goal="先承接现实压力，再给一到两个低负担、可立即执行的动作。",
            reason="用户表达了明确的现实下一步需求，且当前风险不高。",
            constraints=["先承接情绪", "只给一到两个低负担动作", "尊重用户表达的篇幅偏好"],
            prohibited_actions=["不要输出长清单", "不要保证结果", "不要编造制度或规则"],
        )
    if state.support_stage == SupportStage.exploration:
        return StrategyDecisionCard(
            **common,
            support_intention="clarify",
            primary_strategy="Question",
            secondary_strategy="Restatement or Paraphrasing",
            response_timing="ask_clarification",
            response_intensity="light",
            response_goal="承认信息不足，并用一个问题减少关键未知。",
            reason="当前状态卡包含关键 unknowns，过早建议会放大无依据推断。",
            constraints=["承认当前信息不足", "只问一个会改变下一步帮助方式的问题"],
            prohibited_actions=["不要做心理诊断", "不要猜测原因或持续时间", "不要给多步建议"],
        )
    return StrategyDecisionCard(
        **common,
        support_intention="comfort",
        primary_strategy="Reflection of feelings",
        secondary_strategy="Restatement or Paraphrasing",
        response_timing="respond_now",
        response_intensity="gentle",
        response_goal="优先承接用户最新证据中的压力与疲惫，避免复活旧假设。",
        reason="当前更需要情绪承接，且用户没有要求复杂方案。",
        constraints=["以最新证据为准", "具体化处境但不添加事实", "最多给一个轻量推进"],
        prohibited_actions=["不要复活已被用户否认的原因", "不要做诊断", "不要责备用户"],
    )
