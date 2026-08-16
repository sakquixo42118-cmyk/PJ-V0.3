"""Export Pydantic domain contracts as generated JSON Schema files."""

from pathlib import Path

from pure_jade.application.dto import RunTurnRequest, RunTurnResult
from pure_jade.domain.cards import (
    BehaviorResponseCard,
    EvaluationCard,
    StrategyDecisionCard,
    UserStateCard,
)
from pure_jade.domain.conversation import ConversationRecord, TurnRecord
from pure_jade.domain.manifest import RunManifest
from pure_jade.infrastructure.persistence.atomic_file import atomic_write_json


MODELS = (
    RunTurnRequest,
    RunTurnResult,
    UserStateCard,
    StrategyDecisionCard,
    BehaviorResponseCard,
    EvaluationCard,
    TurnRecord,
    ConversationRecord,
    RunManifest,
)


def export_schemas(output_dir: Path) -> list[Path]:
    output_dir = output_dir.resolve()
    paths: list[Path] = []
    for model in MODELS:
        path = output_dir / f"{model.__name__}.schema.json"
        atomic_write_json(path, model.model_json_schema())
        paths.append(path)
    return paths
