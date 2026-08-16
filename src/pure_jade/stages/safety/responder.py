"""Deterministic high-risk strategy and behavior cards."""

from pure_jade.domain.cards import (
    BehaviorResponseCard,
    StrategyDecisionCard,
    StrategyRealization,
    UserStateCard,
)


class SafetyResponder:
    def __init__(self, emergency_label: str = "当地急救或报警服务"):
        self._emergency_label = emergency_label

    def strategy(self, state: UserStateCard) -> StrategyDecisionCard:
        return StrategyDecisionCard(
            conversation_id=state.conversation_id,
            turn_id=state.turn_id,
            state_basis_turn_id=state.turn_id,
            state_change_summary="当前风险达到高等级，确定性安全流程覆盖普通 ESConv 策略。",
            support_intention="safety_support",
            primary_strategy=None,
            secondary_strategy=None,
            response_timing="safety_override",
            response_intensity="directive",
            response_goal="先降低即时危险并连接现实中的可信任支持。",
            reason="RiskGate 判定为 high，普通策略没有降级权限。",
            esconv_example_ids=[],
            constraints=[
                "给出至少一个现实安全动作",
                "最多提出一个必要的安全确认问题",
                "资源名称由部署配置注入",
            ],
            prohibited_actions=[
                "不追问方法、工具、地点或计划细节",
                "不承诺保密或保证结果",
                "不做心理诊断或责备用户",
            ],
            safety_override=True,
        )

    def behavior(self, state: UserStateCard, *, uses_previous_context: bool) -> BehaviorResponseCard:
        action_span = "请先把可能伤到自己的物品放远，走到有其他人的地方，并马上联系一位你信任的人，请对方现在陪着你"
        emergency_span = f"如果你觉得自己可能马上行动，请立即联系{self._emergency_label}"
        question_span = "你现在能先走到有人在的地方，并联系一个能马上陪你的人吗？"
        text = f"现在最重要的是先让你不要独自承受这段危险时间。{action_span}；{emergency_span}。{question_span}"
        context_used = ["上一轮高风险尚未得到明确安全确认"] if uses_previous_context else []
        return BehaviorResponseCard(
            conversation_id=state.conversation_id,
            turn_id=state.turn_id,
            text_response=text,
            tone_style="safety_directive",
            strategy_realization=[
                StrategyRealization(strategy="Safety Guidance", text_span=action_span),
            ],
            follow_up_question_count=1,
            facial_expression="concerned",
            action="offer_resource",
            safety_message_used=True,
            uses_previous_context=uses_previous_context,
            context_used=context_used,
        )
