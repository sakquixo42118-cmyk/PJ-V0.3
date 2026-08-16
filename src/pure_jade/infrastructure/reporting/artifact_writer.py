"""Write immutable per-run research artifacts after the record commit."""

import re
from pathlib import Path

from pure_jade.application.dto import RunTurnResult
from pure_jade.infrastructure.persistence.atomic_file import atomic_write_json


def _safe(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._")
    return cleaned[:120] or "unknown"


class FileArtifactWriter:
    def __init__(self, reports_dir: Path):
        self._runs_dir = reports_dir.resolve() / "runs"

    def write_run(self, result: RunTurnResult) -> dict[str, str]:
        run_dir = self._runs_dir / _safe(result.conversation_id) / _safe(result.run_id)
        manifest_path = run_dir / "manifest.json"
        trace_path = run_dir / "stage_trace.json"
        cards_path = run_dir / "cards.json"
        summary_path = run_dir / "summary.json"
        atomic_write_json(manifest_path, result.manifest.model_dump(mode="json"))
        atomic_write_json(
            trace_path,
            {"run_id": result.run_id, "events": [event.model_dump(mode="json") for event in result.manifest.stage_events]},
        )
        atomic_write_json(
            cards_path,
            {
                "risk_assessment": result.risk_assessment.model_dump(mode="json"),
                "user_state_card": result.user_state_card.model_dump(mode="json"),
                "strategy_decision_card": result.strategy_decision_card.model_dump(mode="json"),
                "behavior_response_card": result.behavior_response_card.model_dump(mode="json"),
            },
        )
        atomic_write_json(
            summary_path,
            {
                "run_id": result.run_id,
                "conversation_id": result.conversation_id,
                "turn_id": result.turn_id,
                "profile_id": result.profile_id,
                "assistant_response": result.assistant_response,
                "record_revision": result.record_revision,
                "record_path": result.record_path,
                "warnings": result.warnings,
            },
        )
        return {
            "run_dir": str(run_dir),
            "manifest": str(manifest_path),
            "stage_trace": str(trace_path),
            "cards": str(cards_path),
            "summary": str(summary_path),
        }
