"""PURE-JADE v0.3 command-line interface."""

import argparse
import json
import tempfile
from datetime import datetime
from pathlib import Path

from pure_jade.application.dto import RunTurnRequest
from pure_jade.bootstrap.container import build_pipeline, build_settings
from pure_jade.evaluation.fixtures import assert_fixture, load_fixture
from pure_jade.infrastructure.config.profiles import ProfileRegistry
from pure_jade.infrastructure.legacy.v026_runner import LegacyV026Runner
from pure_jade.infrastructure.persistence.json_records import JsonConversationRepository
from pure_jade.interfaces.schema_export import export_schemas


def _json(value) -> str:
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")
    return json.dumps(value, ensure_ascii=False, indent=2)


def _run_fixture(project_root: Path, fixture_path: Path) -> dict:
    fixture = load_fixture(fixture_path)
    fixed_clock = datetime.fromisoformat(fixture.manifest["execution"]["fixed_clock"])
    counters: dict[str, int] = {}

    def id_factory(prefix: str) -> str:
        counters[prefix] = counters.get(prefix, 0) + 1
        return f"{prefix}_{fixture.fixture_id}_{counters[prefix]:02d}"

    with tempfile.TemporaryDirectory(prefix=f"pure_jade_{fixture.fixture_id}_") as temporary:
        temp_root = Path(temporary)
        settings = build_settings(project_root).model_copy(
            update={"data_dir": temp_root / "data", "reports_dir": temp_root / "reports"}
        )
        pipeline = build_pipeline(
            settings=settings,
            profile_id="recorded_golden",
            recordings=fixture.recordings,
            now=lambda: fixed_clock,
            id_factory=id_factory,
            perf_counter=lambda: 0.0,
        )
        results = []
        for turn in fixture.input["turns"]:
            results.append(
                pipeline.run_turn(
                    RunTurnRequest(
                        conversation_id=fixture.input["conversation_id"],
                        current_user_message=turn["current_user_message"],
                        requested_turn_id=turn["turn_id"],
                        profile_id="recorded_golden",
                    )
                )
            )
        record = JsonConversationRepository(temp_root / "data" / "conversations", now=lambda: fixed_clock).load(
            fixture.input["conversation_id"]
        )
        if record is None:
            raise RuntimeError("fixture replay did not create a conversation record")
        failures = assert_fixture(fixture, results, record)
        return {
            "fixture_id": fixture.fixture_id,
            "passed": not failures,
            "turns_run": len(results),
            "failures": failures,
        }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path(__file__).resolve().parents[3])
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("profiles", help="List experiment profiles.")

    run = commands.add_parser("run-turn", help="Run one turn through PipelineService.")
    run.add_argument("--conversation-id", required=True)
    run.add_argument("--message", required=True)
    run.add_argument("--profile", default="rules_only")
    run.add_argument("--turn-id", type=int)
    run.add_argument("--data-dir", type=Path)
    run.add_argument("--reports-dir", type=Path)

    replay = commands.add_parser("replay", help="Replay one or all synthetic Golden Fixtures.")
    replay.add_argument("--fixture", default="all", help="Fixture directory name/path or 'all'.")

    legacy = commands.add_parser("legacy-v026", help="Run the frozen v0.2.6 baseline through a subprocess adapter.")
    legacy.add_argument("--record", type=Path, required=True)
    legacy.add_argument("--output-dir", type=Path, required=True)
    legacy.add_argument("--run-id", default="legacy_v026_adapter")
    legacy.add_argument("--python", type=Path, default=Path("G:/python/python.exe"))

    schemas = commands.add_parser("export-schemas", help="Regenerate JSON Schema from Pydantic models.")
    schemas.add_argument("--output-dir", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    project_root = args.project_root.resolve()
    if args.command == "profiles":
        print(_json(ProfileRegistry(project_root / "profiles").available()))
        return 0
    if args.command == "run-turn":
        settings = build_settings(project_root)
        updates = {}
        if args.data_dir:
            updates["data_dir"] = args.data_dir.resolve()
        if args.reports_dir:
            updates["reports_dir"] = args.reports_dir.resolve()
        if updates:
            settings = settings.model_copy(update=updates)
        pipeline = build_pipeline(settings=settings, profile_id=args.profile)
        result = pipeline.run_turn(
            RunTurnRequest(
                conversation_id=args.conversation_id,
                current_user_message=args.message,
                requested_turn_id=args.turn_id,
                profile_id=args.profile,
            )
        )
        print(_json(result))
        return 0
    if args.command == "replay":
        golden_root = project_root / "tests" / "golden"
        if args.fixture == "all":
            paths = sorted(path for path in golden_root.iterdir() if path.is_dir() and path.name.startswith("gfx_"))
        else:
            candidate = Path(args.fixture)
            paths = [candidate.resolve() if candidate.exists() else golden_root / args.fixture]
        summaries = [_run_fixture(project_root, path) for path in paths]
        print(_json(summaries))
        return 0 if all(item["passed"] for item in summaries) else 1
    if args.command == "legacy-v026":
        result = LegacyV026Runner(project_root=project_root, python_executable=args.python).run_record(
            record_path=args.record,
            output_root=args.output_dir,
            run_id=args.run_id,
        )
        print(_json(result))
        return 0
    if args.command == "export-schemas":
        output = args.output_dir or project_root / "schemas" / "exported"
        print(_json([str(path) for path in export_schemas(output)]))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
