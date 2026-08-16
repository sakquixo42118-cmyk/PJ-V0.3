"""Versioned prompt store port."""

from typing import Mapping, Protocol

from .llm import RenderedPrompt


class PromptStore(Protocol):
    def render(self, prompt_id: str, variables: Mapping[str, object]) -> RenderedPrompt: ...

    def fingerprint(self, prompt_id: str) -> str: ...
