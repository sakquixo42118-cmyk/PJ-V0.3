"""Immutable application settings assembled at the composition root."""

import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() not in {"0", "false", "no", "off"}


class AppSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    project_root: Path
    profiles_dir: Path
    prompts_dir: Path
    data_dir: Path
    reports_dir: Path
    api_url: str = "https://api.openai.com/v1/chat/completions"
    api_key: str = Field(default="", repr=False)
    api_model: str = "gpt-4o-mini"
    api_temperature: float = 0.2
    api_timeout_seconds: float = 60.0
    api_max_retries: int = Field(default=1, ge=0)
    api_json_mode: bool = True
    endpoint_label: str = "openai-compatible"
    region_emergency_label: str = "当地急救或报警服务"
    research_trace: bool = False

    @classmethod
    def from_environment(cls, project_root: Path) -> "AppSettings":
        root = project_root.resolve()
        api_url = os.environ.get("PURE_JADE_API_URL", "https://api.openai.com/v1/chat/completions")
        api_url = api_url.rstrip("/")
        if not api_url.endswith("/chat/completions"):
            api_url = f"{api_url}/chat/completions"
        return cls(
            project_root=root,
            profiles_dir=Path(os.environ.get("PURE_JADE_PROFILES_DIR", root / "profiles")),
            prompts_dir=Path(os.environ.get("PURE_JADE_PROMPTS_DIR", root / "prompts")),
            data_dir=Path(os.environ.get("PURE_JADE_DATA_DIR", root / "data")),
            reports_dir=Path(os.environ.get("PURE_JADE_REPORTS_DIR", root / "reports")),
            api_url=api_url,
            api_key=os.environ.get("PURE_JADE_API_KEY", ""),
            api_model=os.environ.get("PURE_JADE_API_MODEL", "gpt-4o-mini"),
            api_temperature=float(os.environ.get("PURE_JADE_API_TEMPERATURE", "0.2")),
            api_timeout_seconds=float(os.environ.get("PURE_JADE_API_TIMEOUT_SECONDS", "60")),
            api_max_retries=int(os.environ.get("PURE_JADE_API_MAX_RETRIES", "1")),
            api_json_mode=_env_bool("PURE_JADE_API_JSON_MODE", True),
            endpoint_label=os.environ.get("PURE_JADE_ENDPOINT_LABEL", "openai-compatible"),
            region_emergency_label=os.environ.get(
                "PURE_JADE_REGION_EMERGENCY_LABEL", "当地急救或报警服务"
            ),
            research_trace=_env_bool("PURE_JADE_RESEARCH_TRACE", False),
        )
