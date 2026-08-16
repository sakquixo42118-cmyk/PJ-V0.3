"""TOML experiment profiles and a transparent static registry."""

import tomllib
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from pure_jade.application.dto import ResponsePolicyConfig
from pure_jade.domain.errors import ProfileNotFound


class ProviderSelection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    state: str
    strategy: str
    behavior: str
    evaluation: str = "diagnostic_v022"


class PromptSelection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    state: str
    strategy: str
    behavior: str
    evaluation: str = "evaluation.v022_diagnostic"


class MemoryPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    recent_turns: int = Field(default=3, ge=1, le=10)
    preserve_risk_memory: bool = True
    support_record: bool = False


class RetryPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_attempts: int = Field(default=2, ge=1, le=5)
    retry_parse_failure: bool = True
    retry_contract_failure: bool = True


class ExperimentProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    description: str = ""
    pipeline_variant: str
    contract_bundle: str
    fixture_version: str | None = None
    reference_set_version: str | None = None
    providers: ProviderSelection
    prompts: PromptSelection
    response_policy: ResponsePolicyConfig = Field(default_factory=ResponsePolicyConfig)
    memory_policy: MemoryPolicy = Field(default_factory=MemoryPolicy)
    retry_policy: RetryPolicy = Field(default_factory=RetryPolicy)


class ProfileRegistry:
    def __init__(self, profiles_dir: Path):
        self._profiles_dir = profiles_dir.resolve()
        self._cache: dict[str, ExperimentProfile] = {}

    def available(self) -> list[str]:
        if not self._profiles_dir.exists():
            return []
        return sorted(path.stem for path in self._profiles_dir.glob("*.toml"))

    def get(self, profile_id: str) -> ExperimentProfile:
        if profile_id in self._cache:
            return self._cache[profile_id]
        path = self._profiles_dir / f"{profile_id}.toml"
        if not path.is_file():
            raise ProfileNotFound(
                f"unknown profile {profile_id!r}; available profiles: {', '.join(self.available())}"
            )
        with path.open("rb") as handle:
            raw = tomllib.load(handle)
        profile = ExperimentProfile.model_validate(raw)
        if profile.id != profile_id:
            raise ValueError(f"profile id mismatch in {path}: {profile.id!r}")
        self._cache[profile_id] = profile
        return profile
