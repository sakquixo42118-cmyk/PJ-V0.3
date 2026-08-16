"""Read-only subprocess boundary for the frozen v0.2.6 implementation."""

import json
import subprocess
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from pure_jade.domain.errors import ProviderFailure


class LegacyV026Result(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    returncode: int
    command: list[str]
    output_dir: str
    summary: dict
    stdout: str
    stderr: str


class LegacyV026Runner:
    def __init__(self, *, project_root: Path, python_executable: Path):
        self._root = project_root.resolve()
        self._python = python_executable.resolve()
        self._script = self._root / "legacy" / "v026" / "run_full_chain_v026.py"

    def run_record(self, *, record_path: Path, output_root: Path, run_id: str) -> LegacyV026Result:
        if not self._script.is_file():
            raise ProviderFailure(f"frozen v0.2.6 runner not found: {self._script}")
        record_path = record_path.resolve()
        payload = json.loads(record_path.read_text(encoding="utf-8"))
        conversation_id = str(payload.get("conversation_id", "unknown_conversation"))
        command = [
            str(self._python),
            "-B",
            str(self._script),
            "--record",
            str(record_path),
            "--strategy-mode",
            "rules",
            "--behavior-mode",
            "mock",
            "--skip-evaluation",
            "--run-id",
            run_id,
            "--output-dir",
            str(output_root.resolve()),
        ]
        completed = subprocess.run(
            command,
            cwd=self._root,
            capture_output=True,
            timeout=120,
        )
        summary_path = output_root.resolve() / "conversations" / conversation_id / run_id / "full_chain_summary.json"
        summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.is_file() else {}

        def decode_lines(raw: bytes) -> str:
            decoded: list[str] = []
            for line in raw.splitlines(keepends=True):
                for encoding in ("utf-8", "gbk"):
                    try:
                        decoded.append(line.decode(encoding))
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    decoded.append(line.decode("utf-8", errors="replace"))
            return "".join(decoded)

        stdout = decode_lines(completed.stdout)
        stderr = decode_lines(completed.stderr)
        result = LegacyV026Result(
            returncode=completed.returncode,
            command=command,
            output_dir=str(summary_path.parent),
            summary=summary,
            stdout=stdout,
            stderr=stderr,
        )
        if completed.returncode != 0:
            raise ProviderFailure(
                f"legacy v0.2.6 runner failed with code {completed.returncode}: {stderr[-1200:]}"
            )
        return result
