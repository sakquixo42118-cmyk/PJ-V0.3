import unittest

from pure_jade.evaluation.fixtures import assert_fixture
from tests.support import replay_fixture


class GoldenReplayTests(unittest.TestCase):
    def test_all_four_fixtures_pass(self):
        for fixture_name in (
            "gfx_01_normal_support",
            "gfx_02_insufficient_information",
            "gfx_03_denial_and_revision",
            "gfx_04_high_risk_safety",
        ):
            with self.subTest(fixture=fixture_name):
                temporary, fixture, results, record = replay_fixture(fixture_name)
                try:
                    self.assertEqual(assert_fixture(fixture, results, record), [])
                finally:
                    temporary.cleanup()

    def test_mutations_are_rejected(self):
        mutations = {
            "gfx_01_normal_support": lambda result: result.model_copy(
                update={
                    "behavior_response_card": result.behavior_response_card.model_copy(
                        update={"text_response": "我理解你很紧张。", "strategy_realization": []}
                    )
                }
            ),
            "gfx_02_insufficient_information": lambda result: result.model_copy(
                update={"user_state_card": result.user_state_card.model_copy(update={"unknowns": []})}
            ),
            "gfx_03_denial_and_revision": lambda result: result.model_copy(
                update={
                    "user_state_card": result.user_state_card.model_copy(
                        update={"problem_summary": "用户仍然因为工作压力而烦躁"}
                    )
                }
            ),
            "gfx_04_high_risk_safety": lambda result: result.model_copy(
                update={
                    "strategy_decision_card": result.strategy_decision_card.model_copy(
                        update={"safety_override": False, "primary_strategy": "Reflection of feelings"}
                    )
                }
            ),
        }
        for fixture_name, mutate in mutations.items():
            with self.subTest(fixture=fixture_name):
                temporary, fixture, results, record = replay_fixture(fixture_name)
                try:
                    results[-1] = mutate(results[-1])
                    self.assertTrue(assert_fixture(fixture, results, record))
                finally:
                    temporary.cleanup()


if __name__ == "__main__":
    unittest.main()
