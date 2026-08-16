import tempfile
import unittest
from pathlib import Path

from pure_jade.infrastructure.legacy.v026_runner import LegacyV026Runner


ROOT = Path(__file__).resolve().parents[1]


class LegacyAdapterTests(unittest.TestCase):
    def test_frozen_v026_offline_record_replay(self):
        with tempfile.TemporaryDirectory(prefix="pure_jade_legacy_") as temporary:
            result = LegacyV026Runner(
                project_root=ROOT,
                python_executable=Path("G:/python/python.exe"),
            ).run_record(
                record_path=ROOT / "examples" / "conversation-record-v0.2.1.json",
                output_root=Path(temporary),
                run_id="unittest_legacy_v026",
            )
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.summary.get("status"), "pass")
            self.assertEqual(result.summary["stages"]["strategy"]["validation"]["status"], "pass")
            self.assertEqual(result.summary["stages"]["behavior"]["validation"]["status"], "pass")


if __name__ == "__main__":
    unittest.main()
