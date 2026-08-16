import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / "src" / "pure_jade"


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


class ArchitectureTests(unittest.TestCase):
    def assert_no_prefix(self, folder: str, forbidden: tuple[str, ...]):
        for path in (ROOT / folder).rglob("*.py"):
            for module in imported_modules(path):
                self.assertFalse(
                    module.startswith(forbidden),
                    f"{path.relative_to(ROOT)} imports forbidden module {module}",
                )

    def test_domain_is_pure(self):
        self.assert_no_prefix(
            "domain",
            ("pure_jade.application", "pure_jade.infrastructure", "pure_jade.interfaces", "pure_jade.stages"),
        )

    def test_application_does_not_import_adapters(self):
        self.assert_no_prefix(
            "application",
            ("pure_jade.infrastructure", "pure_jade.interfaces", "pure_jade.stages", "pure_jade.evaluation"),
        )

    def test_stages_do_not_import_interfaces_or_infrastructure(self):
        self.assert_no_prefix("stages", ("pure_jade.infrastructure", "pure_jade.interfaces", "pure_jade.legacy"))

    def test_core_does_not_import_frozen_legacy(self):
        for folder in ("domain", "application", "stages", "evaluation"):
            self.assert_no_prefix(folder, ("legacy", "pure_jade.infrastructure.legacy"))


if __name__ == "__main__":
    unittest.main()
