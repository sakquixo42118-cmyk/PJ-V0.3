"""Strict, hash-tracked file prompt store."""

import hashlib
import json
from pathlib import Path
from string import Template
from typing import Mapping

from pure_jade.application.ports.llm import RenderedPrompt
from pure_jade.domain.errors import PromptRenderFailure


class FilePromptStore:
    def __init__(self, prompts_dir: Path):
        self._prompts_dir = prompts_dir.resolve()

    def render(self, prompt_id: str, variables: Mapping[str, object]) -> RenderedPrompt:
        try:
            stage, version = prompt_id.split(".", 1)
        except ValueError as error:
            raise PromptRenderFailure(f"invalid prompt id: {prompt_id!r}") from error
        folder = self._prompts_dir / stage / version
        manifest_path = folder / "manifest.json"
        if not manifest_path.is_file():
            raise PromptRenderFailure(f"prompt manifest not found: {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("id") != prompt_id:
            raise PromptRenderFailure(f"prompt id mismatch in {manifest_path}")
        required = list(manifest.get("required_variables", []))
        missing = [name for name in required if name not in variables]
        if missing:
            raise PromptRenderFailure(f"prompt {prompt_id} is missing variables: {missing}")

        prepared: dict[str, str] = {}
        for key, value in variables.items():
            prepared[key] = value if isinstance(value, str) else json.dumps(
                value, ensure_ascii=False, sort_keys=True, indent=2
            )

        def load_and_render(name: str, *, optional: bool = False) -> str | None:
            filename = manifest.get("files", {}).get(name, f"{name}.md")
            path = folder / filename
            if optional and not path.is_file():
                return None
            if not path.is_file():
                raise PromptRenderFailure(f"prompt component not found: {path}")
            try:
                return Template(path.read_text(encoding="utf-8")).substitute(prepared)
            except (KeyError, ValueError) as error:
                raise PromptRenderFailure(f"cannot render {path}: {error}") from error

        system = load_and_render("system") or ""
        user = load_and_render("user") or ""
        retry = load_and_render("retry", optional=True)
        digest_source = "\n\0\n".join([prompt_id, system, user, retry or ""])
        content_hash = hashlib.sha256(digest_source.encode("utf-8")).hexdigest()
        return RenderedPrompt(
            prompt_id=prompt_id,
            system=system,
            user=user,
            retry=retry,
            content_hash=content_hash,
        )

    def fingerprint(self, prompt_id: str) -> str:
        try:
            stage, version = prompt_id.split(".", 1)
        except ValueError as error:
            raise PromptRenderFailure(f"invalid prompt id: {prompt_id!r}") from error
        folder = self._prompts_dir / stage / version
        manifest_path = folder / "manifest.json"
        if not manifest_path.is_file():
            raise PromptRenderFailure(f"prompt manifest not found: {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        parts = [json.dumps(manifest, ensure_ascii=False, sort_keys=True)]
        for name in ("system", "user", "retry"):
            filename = manifest.get("files", {}).get(name, f"{name}.md")
            path = folder / filename
            if path.is_file():
                parts.append(path.read_text(encoding="utf-8"))
        return hashlib.sha256("\n\0\n".join(parts).encode("utf-8")).hexdigest()
