"""Best-effort source revision metadata without import-time subprocesses."""

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RepositoryRevision:
    revision: str = "unknown"
    dirty: bool = False


def inspect_repository(project_root: Path) -> RepositoryRevision:
    try:
        revision = subprocess.run(
            ["git", "-C", str(project_root), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
        dirty = bool(
            subprocess.run(
                ["git", "-C", str(project_root), "status", "--porcelain"],
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout.strip()
        )
        return RepositoryRevision(revision=revision, dirty=dirty)
    except (OSError, subprocess.SubprocessError):
        return RepositoryRevision()
