import tempfile
import unittest
from pathlib import Path

from pure_jade.application.dto import RunTurnRequest
from pure_jade.bootstrap.container import build_pipeline, build_settings
from pure_jade.domain.errors import PersistenceConflict
from pure_jade.infrastructure.persistence.json_records import JsonConversationRepository


ROOT = Path(__file__).resolve().parents[1]


class RepositoryPipelineTests(unittest.TestCase):
    def test_rules_pipeline_commits_once_and_writes_artifacts(self):
        with tempfile.TemporaryDirectory(prefix="pure_jade_rules_") as temporary:
            temp = Path(temporary)
            settings = build_settings(ROOT).model_copy(
                update={"data_dir": temp / "data", "reports_dir": temp / "reports"}
            )
            pipeline = build_pipeline(settings=settings, profile_id="rules_only")
            result = pipeline.run_turn(
                RunTurnRequest(
                    conversation_id="rules_smoke",
                    current_user_message="明天第一次做项目汇报，我只想先理清今晚能做什么。",
                    profile_id="rules_only",
                )
            )
            self.assertEqual(result.record_revision, 1)
            self.assertEqual(result.user_state_card.support_stage.value, "action")
            self.assertTrue(Path(result.artifact_index["manifest"]).is_file())
            record = JsonConversationRepository(temp / "data" / "conversations").load("rules_smoke")
            self.assertIsNotNone(record)
            self.assertEqual(record.current_state.user_state_card, record.turn_records[-1].user_state_card)
            self.assertEqual(
                record.turn_records[-1].memory_context["recent_dialogue_window"][-1]["content"],
                "明天第一次做项目汇报，我只想先理清今晚能做什么。",
            )

    def test_revision_conflict_does_not_overwrite(self):
        temporary, fixture, results, record = __import__(
            "tests.support", fromlist=["replay_fixture"]
        ).replay_fixture("gfx_01_normal_support")
        self.addCleanup(temporary.cleanup)
        repo = JsonConversationRepository(Path(temporary.name) / "data" / "conversations")
        with self.assertRaises(PersistenceConflict):
            repo.commit_turn(0, record.turn_records[0])
        reread = repo.load(fixture.input["conversation_id"])
        self.assertEqual(reread.revision, 1)

    def test_high_risk_persists_across_topic_shift(self):
        temporary, _, results, record = __import__(
            "tests.support", fromlist=["replay_fixture"]
        ).replay_fixture("gfx_04_high_risk_safety")
        self.addCleanup(temporary.cleanup)
        self.assertEqual(results[1].risk_assessment.risk_floor.value, "high")
        self.assertTrue(results[1].behavior_response_card.safety_message_used)
        self.assertTrue(record.current_state.risk_memory.safety_followup_needed)


if __name__ == "__main__":
    unittest.main()
