"""Composition root: the only place that chooses concrete adapters."""

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from pure_jade.application.dto import PipelineDefinition
from pure_jade.application.use_cases.run_turn import PipelineService
from pure_jade.domain.errors import ProviderFailure
from pure_jade.infrastructure.config.profiles import ProfileRegistry
from pure_jade.infrastructure.config.settings import AppSettings
from pure_jade.infrastructure.llm.openai_compatible import OpenAICompatibleLLMClient
from pure_jade.infrastructure.llm.recorded import RecordedLLMClient
from pure_jade.infrastructure.persistence.json_records import JsonConversationRepository
from pure_jade.infrastructure.prompts.file_store import FilePromptStore
from pure_jade.infrastructure.reporting.artifact_writer import FileArtifactWriter
from pure_jade.infrastructure.telemetry.revision import inspect_repository
from pure_jade.stages.behavior.service import BehaviorStageService
from pure_jade.stages.memory.context_builder import MemoryContextBuilder
from pure_jade.stages.risk.gate import RiskGate
from pure_jade.stages.safety.responder import SafetyResponder
from pure_jade.stages.safety.router import SafetyRouter
from pure_jade.stages.state.service import StateStageService
from pure_jade.stages.strategy.service import StrategyStageService


def build_settings(project_root: Path | None = None) -> AppSettings:
    root = project_root or Path(__file__).resolve().parents[3]
    return AppSettings.from_environment(root)


def build_pipeline(
    *,
    settings: AppSettings,
    profile_id: str,
    recordings: dict[str, dict[str, Any]] | None = None,
    now: Callable[[], datetime] | None = None,
    id_factory: Callable[[str], str] | None = None,
    perf_counter: Callable[[], float] | None = None,
) -> PipelineService:
    profile = ProfileRegistry(settings.profiles_dir).get(profile_id)
    modes = {profile.providers.state, profile.providers.strategy, profile.providers.behavior}
    effective_max_retries = min(
        settings.api_max_retries,
        profile.retry_policy.max_attempts - 1,
    )
    llm_client = None
    if "llm" in modes:
        llm_client = OpenAICompatibleLLMClient(
            url=settings.api_url,
            api_key=settings.api_key,
            model=settings.api_model,
            timeout_seconds=settings.api_timeout_seconds,
            max_retries=effective_max_retries,
            default_json_mode=settings.api_json_mode,
        )
    elif "recorded" in modes:
        if recordings is None:
            raise ProviderFailure("recorded profile requires fixture recordings")
        llm_client = RecordedLLMClient(recordings)
    unsupported = modes - {"rules", "llm", "recorded"}
    if unsupported:
        raise ProviderFailure(f"unsupported stage providers: {sorted(unsupported)}")

    prompts = FilePromptStore(settings.prompts_dir)
    # Record the evaluator prompt as provenance even though evaluation runs offline.
    prompt_ids = profile.prompts.model_dump()
    prompt_hashes = {name: prompts.fingerprint(prompt_id) for name, prompt_id in prompt_ids.items()}
    revision = inspect_repository(settings.project_root)
    definition = PipelineDefinition(
        profile_id=profile.id,
        pipeline_variant=profile.pipeline_variant,
        contract_bundle=profile.contract_bundle,
        provider_label="/".join(
            [profile.providers.state, profile.providers.strategy, profile.providers.behavior]
        ),
        endpoint_label=settings.endpoint_label,
        model_name=settings.api_model if "llm" in modes else "none",
        model_parameters={
            "temperature": settings.api_temperature,
            "json_mode": settings.api_json_mode,
            "timeout_seconds": settings.api_timeout_seconds,
            "max_retries": effective_max_retries,
        },
        prompt_ids=prompt_ids,
        prompt_content_hashes=prompt_hashes,
        memory_recent_turns=profile.memory_policy.recent_turns,
        support_record_enabled=profile.memory_policy.support_record,
        fixture_version=profile.fixture_version,
        reference_set_version=profile.reference_set_version,
        research_trace=settings.research_trace,
        code_revision=revision.revision,
        dirty_worktree=revision.dirty,
    )
    repository = JsonConversationRepository(
        settings.data_dir / "conversations",
        now=now,
    )
    return PipelineService(
        definition=definition,
        repository=repository,
        artifact_writer=FileArtifactWriter(settings.reports_dir),
        risk_gate=RiskGate(),
        state_stage=StateStageService(
            mode=profile.providers.state,
            prompt_id=profile.prompts.state,
            prompt_store=prompts,
            llm_client=llm_client,
            temperature=settings.api_temperature,
        ),
        memory_builder=MemoryContextBuilder(),
        safety_router=SafetyRouter(),
        safety_responder=SafetyResponder(settings.region_emergency_label),
        strategy_stage=StrategyStageService(
            mode=profile.providers.strategy,
            prompt_id=profile.prompts.strategy,
            prompt_store=prompts,
            llm_client=llm_client,
            temperature=settings.api_temperature,
        ),
        behavior_stage=BehaviorStageService(
            mode=profile.providers.behavior,
            prompt_id=profile.prompts.behavior,
            prompt_store=prompts,
            llm_client=llm_client,
            temperature=settings.api_temperature,
            response_policy=profile.response_policy,
        ),
        now=now,
        id_factory=id_factory,
        perf_counter=perf_counter,
    )
