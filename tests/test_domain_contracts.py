import unittest

from pydantic import ValidationError

from pure_jade.domain.cards import BehaviorResponseCard, UserStateCard


class DomainContractTests(unittest.TestCase):
    def test_high_risk_requires_safety_stage_and_need(self):
        payload = {
            "conversation_id": "c1",
            "turn_id": 1,
            "previous_turn_id": None,
            "dialogue_summary": "高风险合成测试",
            "state_update_type": "initial",
            "problem_summary": "高风险合成测试",
            "emotion": ["无助"],
            "emotion_intensity": 3,
            "need": ["被理解"],
            "support_stage": "comforting",
            "risk_level": "high",
            "risk_signals": ["self_harm"],
            "evidence": ["合成风险文本"],
            "risk_memory": {
                "highest_risk_level": "high",
                "risk_signals_seen": ["self_harm"],
                "safety_followup_needed": True,
            },
            "confidence": 0.9,
        }
        with self.assertRaises(ValidationError):
            UserStateCard.model_validate(payload)

    def test_behavior_realization_span_must_exist(self):
        with self.assertRaises(ValidationError):
            BehaviorResponseCard.model_validate(
                {
                    "conversation_id": "c1",
                    "turn_id": 1,
                    "text_response": "这是完整回复。",
                    "tone_style": "warm_and_calm",
                    "strategy_realization": [{"strategy": "Reflection of feelings", "text_span": "不存在"}],
                    "follow_up_question_count": 0,
                    "safety_message_used": False,
                    "uses_previous_context": False,
                    "context_used": [],
                }
            )


if __name__ == "__main__":
    unittest.main()
