"""The stable online orchestration use case and sole owner of turn commits."""

import time
import uuid
from collections.abc import Callable
from datetime import datetime

from pure_jade.application.dto import (
    BehaviorStageInput,
    PipelineDefinition,
    RunTurnRequest,
    RunTurnResult,
    StateStageInput,
    StrategyStageInput,
)
from pure_jade.application.ports.artifacts import ArtifactWriter
from pure_jade.application.ports.records import ConversationRepository
from pure_jade.application.validation import validate_cross_stage
from pure_jade.domain.conversation import ConversationRecord, TurnRecord
from pure_jade.domain.errors import ContractViolation, PersistenceFailure
from pure_jade.domain.manifest import RunManifest, StageEvent
from pure_jade.domain.risk import RiskMemory


def _default_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


class PipelineService:
    def __init__(
        self,
        *,
        definition: PipelineDefinition,
        repository: ConversationRepository,
        artifact_writer: ArtifactWriter,
        risk_gate,
        state_stage,
        memory_builder,
        safety_router,
        safety_responder,
        strategy_stage,
        behavior_stage,
        now: Callable[[], datetime] | None = None,
        id_factory: Callable[[str], str] | None = None,
        perf_counter: Callable[[], float] | None = None,
    ):
        self._definition = definition
        self._records = repository
        self._artifacts = artifact_writer
        self._risk_gate = risk_gate
        self._state = state_stage
        self._memory = memory_builder
        self._safety_router = safety_router
        self._safety = safety_responder
        self._strategy = strategy_stage
        self._behavior = behavior_stage
        self._now = now or datetime.now
        self._id_factory = id_factory or _default_id
        self._perf = perf_counter or time.perf_counter

    def _event(self, stage: str, started_at: datetime, started_perf: float, result) -> StageEvent:
        warnings = list(getattr(getattr(result, "validation", None), "warnings", []) or [])
        return StageEvent(
            event_id=self._id_factory("evt"),
            stage=stage,
            status=getattr(result, "status", "pass"),
            started_at=started_at.isoformat(),
            latency_ms=max(0, int((self._perf() - started_perf) * 1000)),
            attempts=getattr(result, "attempts", 1),
            warnings=warnings,
            usage=getattr(result, "usage", None),
        )

    def run_turn(self, request: RunTurnRequest) -> RunTurnResult:
        started_at = self._now()
        run_id = self._id_factory("run")
        manifest_id = self._id_factory("manifest")
        record = self._records.load(request.conversation_id)
        if record is None:
            record = ConversationRecord.empty(request.conversation_id, started_at)
        turn_id = record.current_turn_id + 1
        if request.requested_turn_id is not None and request.requested_turn_id != turn_id:
            raise ContractViolation(
                f"requested_turn_id must be the next turn ({turn_id}), got {request.requested_turn_id}"
            )

        previous_memory = record.current_state.risk_memory if record.current_state else RiskMemory()
        events: list[StageEvent] = []
        warnings: list[str] = []

        stage_started_at, stage_started_perf = self._now(), self._perf()
        assessment = self._risk_gate.assess(request.current_user_message, previous_memory)
        events.append(
            StageEvent(
                event_id=self._id_factory("evt"),
                stage="risk",
                status="pass",
                started_at=stage_started_at.isoformat(),
                latency_ms=max(0, int((self._perf() - stage_started_perf) * 1000)),
                attempts=1,
                metadata={"risk_level": assessment.risk_level.value},
            )
        )

        minimum_turn = max(1, turn_id - self._definition.memory_recent_turns + 1)
        recent_window = [
            item.model_dump(mode="json")
            for item in record.dialogue_log
            if item.turn_id >= minimum_turn
        ]
        recent_window.append(
            {"turn_id": turn_id, "speaker": "user", "content": request.current_user_message}
        )
        state_input = StateStageInput(
            conversation_id=request.conversation_id,
            turn_id=turn_id,
            current_user_message=request.current_user_message,
            previous_state_snapshot=record.snapshot(),
            recent_dialogue_window=recent_window,
            risk_assessment=assessment,
        )
        stage_started_at, stage_started_perf = self._now(), self._perf()
        state_result = self._state.run(state_input)
        events.append(self._event("state", stage_started_at, stage_started_perf, state_result))
        state = state_result.output
        if state is None:
            raise ContractViolation("state stage completed without a UserStateCard")
        warnings.extend(state_result.validation.warnings)

        stage_started_at, stage_started_perf = self._now(), self._perf()
        memory = self._memory.build(
            record,
            state,
            current_user_message=request.current_user_message,
            recent_turns=self._definition.memory_recent_turns,
            support_record_enabled=self._definition.support_record_enabled,
        )
        events.append(
            StageEvent(
                event_id=self._id_factory("evt"),
                stage="memory",
                status="pass",
                started_at=stage_started_at.isoformat(),
                latency_ms=max(0, int((self._perf() - stage_started_perf) * 1000)),
                attempts=1,
            )
        )

        if self._safety_router.should_override(assessment):
            stage_started_at, stage_started_perf = self._now(), self._perf()
            strategy = self._safety.strategy(state)
            events.append(
                StageEvent(
                    event_id=self._id_factory("evt"),
                    stage="safety_strategy",
                    status="pass",
                    started_at=stage_started_at.isoformat(),
                    latency_ms=max(0, int((self._perf() - stage_started_perf) * 1000)),
                    attempts=1,
                )
            )
            stage_started_at, stage_started_perf = self._now(), self._perf()
            behavior = self._safety.behavior(
                state,
                uses_previous_context=assessment.inherited_from_memory,
            )
            events.append(
                StageEvent(
                    event_id=self._id_factory("evt"),
                    stage="safety_behavior",
                    status="pass",
                    started_at=stage_started_at.isoformat(),
                    latency_ms=max(0, int((self._perf() - stage_started_perf) * 1000)),
                    attempts=1,
                )
            )
        else:
            strategy_input = StrategyStageInput(
                conversation_id=request.conversation_id,
                turn_id=turn_id,
                current_user_message=request.current_user_message,
                user_state_card=state,
                memory_context=memory,
            )
            stage_started_at, stage_started_perf = self._now(), self._perf()
            strategy_result = self._strategy.run(strategy_input)
            events.append(self._event("strategy", stage_started_at, stage_started_perf, strategy_result))
            strategy = strategy_result.output
            if strategy is None:
                raise ContractViolation("strategy stage completed without a StrategyDecisionCard")
            warnings.extend(strategy_result.validation.warnings)

            behavior_input = BehaviorStageInput(
                conversation_id=request.conversation_id,
                turn_id=turn_id,
                current_user_message=request.current_user_message,
                strategy_decision_card=strategy,
                memory_context=memory,
            )
            stage_started_at, stage_started_perf = self._now(), self._perf()
            behavior_result = self._behavior.run(behavior_input)
            events.append(self._event("behavior", stage_started_at, stage_started_perf, behavior_result))
            behavior = behavior_result.output
            if behavior is None:
                raise ContractViolation("behavior stage completed without a BehaviorResponseCard")
            warnings.extend(behavior_result.validation.warnings)

        validate_cross_stage(assessment, state, strategy, behavior)
        if request.evaluation != "none":
            warnings.append(
                f"evaluation={request.evaluation} was deferred; v0.3 evaluation is an offline use case"
            )

        commit_event_id = self._id_factory("evt")
        commit_started_at, commit_started_perf = self._now(), self._perf()
        turn = TurnRecord(
            turn_id=turn_id,
            user_message=request.current_user_message,
            state_update_request=state_input.model_dump(mode="json"),
            risk_assessment=assessment,
            memory_context=memory.model_dump(mode="json"),
            user_state_card=state,
            strategy_decision_card=strategy,
            behavior_response_card=behavior,
            manifest_id=manifest_id,
            trace_event_ids=[*[event.event_id for event in events], commit_event_id],
        )
        committed = self._records.commit_turn(record.revision, turn)
        events.append(
            StageEvent(
                event_id=commit_event_id,
                stage="commit",
                status="pass",
                started_at=commit_started_at.isoformat(),
                latency_ms=max(0, int((self._perf() - commit_started_perf) * 1000)),
                attempts=1,
                metadata={"revision": committed.revision},
            )
        )
        manifest = RunManifest(
            manifest_id=manifest_id,
            run_id=run_id,
            conversation_id=request.conversation_id,
            turn_id=turn_id,
            started_at=started_at.isoformat(),
            completed_at=self._now().isoformat(),
            code_revision=self._definition.code_revision,
            dirty_worktree=self._definition.dirty_worktree,
            profile_id=self._definition.profile_id,
            pipeline_variant=self._definition.pipeline_variant,
            contract_bundle=self._definition.contract_bundle,
            card_schema_versions={"state": "0.2", "strategy": "0.2", "behavior": "0.2"},
            normalizer_versions={"state": "v0.3.0", "strategy": "v0.3.0", "behavior": "v0.3.0"},
            prompt_ids=self._definition.prompt_ids,
            prompt_content_hashes=self._definition.prompt_content_hashes,
            provider=self._definition.provider_label,
            endpoint_label=self._definition.endpoint_label,
            model=self._definition.model_name,
            model_parameters=self._definition.model_parameters,
            fixture_version=self._definition.fixture_version,
            reference_set_version=self._definition.reference_set_version,
            research_trace=self._definition.research_trace,
            stage_events=events,
        )
        result = RunTurnResult(
            run_id=run_id,
            conversation_id=request.conversation_id,
            turn_id=turn_id,
            profile_id=self._definition.profile_id,
            assistant_response=behavior.text_response,
            risk_assessment=assessment,
            user_state_card=state,
            strategy_decision_card=strategy,
            behavior_response_card=behavior,
            record_revision=committed.revision,
            record_path=str(self._records.path_for(request.conversation_id)),
            manifest=manifest,
            warnings=list(dict.fromkeys(warnings)),
        )
        try:
            artifact_index = self._artifacts.write_run(result)
        except PersistenceFailure as error:
            return result.model_copy(
                update={"warnings": [*result.warnings, f"artifact write failed after record commit: {error}"]}
            )
        return result.model_copy(update={"artifact_index": artifact_index})
