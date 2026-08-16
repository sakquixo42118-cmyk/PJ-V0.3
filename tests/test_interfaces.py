import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from pure_jade.bootstrap.container import build_settings
from pure_jade.interfaces.api.app import create_app
from pure_jade.interfaces.cli import main
from pure_jade.interfaces.schema_export import export_schemas


ROOT = Path(__file__).resolve().parents[1]


class InterfaceTests(unittest.TestCase):
    def test_schema_export(self):
        with tempfile.TemporaryDirectory(prefix="pure_jade_schema_") as temporary:
            paths = export_schemas(Path(temporary))
            self.assertEqual(len(paths), 9)
            self.assertTrue(all(path.is_file() for path in paths))

    def test_api_routes_are_thin_and_available(self):
        app = create_app(build_settings(ROOT))
        paths = {route.path for route in app.routes}
        self.assertIn("/health", paths)
        self.assertIn("/v1/turns", paths)

    def test_cli_rules_smoke(self):
        with tempfile.TemporaryDirectory(prefix="pure_jade_cli_") as temporary:
            temp = Path(temporary)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(
                    [
                        "--project-root",
                        str(ROOT),
                        "run-turn",
                        "--conversation-id",
                        "cli_smoke",
                        "--message",
                        "最近有点说不上来的不对劲。",
                        "--profile",
                        "rules_only",
                        "--data-dir",
                        str(temp / "data"),
                        "--reports-dir",
                        str(temp / "reports"),
                    ]
                )
            self.assertEqual(code, 0)
            self.assertIn('"conversation_id": "cli_smoke"', output.getvalue())


if __name__ == "__main__":
    unittest.main()
