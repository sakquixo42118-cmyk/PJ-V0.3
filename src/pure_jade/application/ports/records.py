"""Conversation persistence port."""

from pathlib import Path
from typing import Protocol

from pure_jade.domain.conversation import ConversationRecord, TurnRecord


class ConversationRepository(Protocol):
    def load(self, conversation_id: str) -> ConversationRecord | None: ...

    def commit_turn(self, expected_revision: int, turn: TurnRecord) -> ConversationRecord: ...

    def path_for(self, conversation_id: str) -> Path: ...
