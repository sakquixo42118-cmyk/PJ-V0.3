import unittest
from pathlib import Path

from pure_jade.infrastructure.config.profiles import ProfileRegistry
from pure_jade.infrastructure.prompts.file_store import FilePromptStore


ROOT = Path(__file__).resolve().parents[1]


class ProfilePromptTests(unittest.TestCase):
    def test_expected_profiles_load(self):
        registry = ProfileRegistry(ROOT / "profiles")
        self.assertEqual(
            registry.available(),
            ["baseline_v026", "legacy_v026", "recorded_golden", "rules_only"],
        )
        self.assertEqual(registry.get("rules_only").providers.state, "rules")

    def test_prompt_render_is_strict_and_hashed(self):
        store = FilePromptStore(ROOT / "prompts")
        rendered = store.render("state.v026_compat", {"state_input_json": {"turn_id": 1}})
        self.assertIn('"turn_id": 1', rendered.user)
        self.assertEqual(len(rendered.content_hash), 64)
        self.assertEqual(len(store.fingerprint("state.v026_compat")), 64)


if __name__ == "__main__":
    unittest.main()
