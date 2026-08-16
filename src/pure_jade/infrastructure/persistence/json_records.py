"""Revision-checked JSON conversation repository with one-turn commits."""

import json
import os
import re
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError

from pure_jade.domain.conversation import ConversationRecord, TurnRecord
from pure_jade.domain.errors import PersistenceConflict, PersistenceFailure

from .atomic_file import atomic_write_json


def _safe_component(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    cleaned = cleaned.strip("._")
    if not cleaned:
        raise PersistenceFailure("conversation_id does not contain a safe path component")
    return cleaned[:120]


class JsonConversationRepository:
    def __init__(
        self,
        conversations_dir: Path,
        *,
        now: Callable[[], datetime] | None = None,
        lock_attempts: int = 20,
    ):
        self._dir = conversations_dir.resolve()
        self._now = now or datetime.now
        self._lock_attempts = lock_attempts

    def path_for(self, conversation_id: str) -> Path:
        return self._dir / _safe_component(conversation_id) / "record.json"

    def load(self, conversation_id: str) -> ConversationRecord | None:
        path = self.path_for(conversation_id)
        if not path.is_file():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            record = ConversationRecord.model_validate(payload)
        except (OSError, json.JSONDecodeError, ValidationError) as error:
            raise PersistenceFailure(f"invalid conversation record {path}: {error}") from error
        if record.conversation_id != conversation_id:
            raise PersistenceFailure(
                f"record id mismatch at {path}: expected {conversation_id!r}, got {record.conversation_id!r}"
            )
        return record

    def _acquire_lock(self, lock_path: Path) -> int:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(self._lock_attempts):
            try:
                return os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                time.sleep(0.05)
        raise PersistenceConflict(f"conversation is busy: {lock_path.parent.name}")

    def commit_turn(self, expected_revision: int, turn: TurnRecord) -> ConversationRecord:
        conversation_id = turn.user_state_card.conversation_id
        path = self.path_for(conversation_id)
        lock_path = path.with_suffix(".lock")
        lock_fd = self._acquire_lock(lock_path)
        try:
            os.write(lock_fd, f"pid={os.getpid()}\n".encode("ascii"))
            os.fsync(lock_fd)
            current = self.load(conversation_id)
            if current is None:
                if expected_revision != 0:
                    raise PersistenceConflict(
                        f"expected revision {expected_revision}, but record does not exist"
                    )
                current = ConversationRecord.empty(conversation_id, self._now())
            if current.revision != expected_revision:
                raise PersistenceConflict(
                    f"revision changed: expected {expected_revision}, actual {current.revision}"
                )
            try:
                updated = current.with_turn(turn, self._now())
                updated = ConversationRecord.model_validate(updated.model_dump(mode="json"))
            except (ValueError, ValidationError) as error:
                raise PersistenceFailure(f"cannot commit turn {turn.turn_id}: {error}") from error
            atomic_write_json(path, updated.model_dump(mode="json"))
            return updated
        finally:
            os.close(lock_fd)
            try:
                lock_path.unlink()
            except FileNotFoundError:
                pass
