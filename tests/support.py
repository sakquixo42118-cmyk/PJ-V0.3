from __future__ import annotations

import tempfile
from datetime import datetime
from pathlib import Path

from pure_jade.application.dto import RunTurnRequest
from pure_jade.bootstrap.container import build_pipeline, build_settings
from pure_jade.evaluation.fixtures import GoldenFixture, load_fixture
from pure_jade.infrastructure.persistence.json_records import JsonConversationRepository


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def replay_fixture(fixture_name: str):
    fixture: GoldenFixture = load_fixture(PROJECT_ROOT / "tests" / "golden" / fixture_name)
    temporary = tempfile.TemporaryDirectory(prefix=f"test_{fixture_name}_")
    temp_root = Path(temporary.name)
    fixed = datetime.fromisoformat(fixture.manifest["execution"]["fixed_clock"])
    counters: dict[str, int] = {}

    def ids(prefix: str) -> str:
        counters[prefix] = counters.get(prefix, 0) + 1
        return f"{prefix}_{fixture_name}_{counters[prefix]}"

    settings = build_settings(PROJECT_ROOT).model_copy(
        update={"data_dir": temp_root / "data", "reports_dir": temp_root / "reports"}
    )
    pipeline = build_pipeline(
        settings=settings,
        profile_id="recorded_golden",
        recordings=fixture.recordings,
        now=lambda: fixed,
        id_factory=ids,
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
    record = JsonConversationRepository(temp_root / "data" / "conversations", now=lambda: fixed).load(
        fixture.input["conversation_id"]
    )
    assert record is not None
    return temporary, fixture, results, record
