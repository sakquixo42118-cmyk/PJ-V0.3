"""Offline-only deterministic checks and research evaluation helpers."""

from .diagnostic import evaluate_result
from .fixtures import GoldenFixture, assert_fixture, load_fixture

__all__ = ["GoldenFixture", "assert_fixture", "evaluate_result", "load_fixture"]
