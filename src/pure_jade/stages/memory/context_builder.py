"""Build a small, source-traceable working context for downstream stages."""

from pure_jade.application.dto import MemoryContext
from pure_jade.domain.cards import UserStateCard
from pure_jade.domain.conversation import ConversationRecord


class MemoryContextBuilder:
    def build(
        self,
        record: ConversationRecord,
        state: UserStateCard,
        *,
        current_user_message: str,
        recent_turns: int,
        support_record_enabled: bool,
    ) -> MemoryContext:
        minimum_turn = max(1, state.turn_id - recent_turns + 1)
        recent = [
            entry.model_dump(mode="json")
            for entry in record.dialogue_log
            if entry.turn_id >= minimum_turn
        ]
        recent.append({"turn_id": state.turn_id, "speaker": "user", "content": current_user_message})
        return MemoryContext(
            recent_dialogue_window=recent,
            previous_state_snapshot=record.snapshot(),
            risk_memory=state.risk_memory,
            rolling_summary=state.dialogue_summary,
            support_records=[] if not support_record_enabled else [],
        )
