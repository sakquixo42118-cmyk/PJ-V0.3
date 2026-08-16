"""Immutable run-artifact writer port."""

from typing import Protocol

from pure_jade.application.dto import RunTurnResult


class ArtifactWriter(Protocol):
    def write_run(self, result: RunTurnResult) -> dict[str, str]: ...
