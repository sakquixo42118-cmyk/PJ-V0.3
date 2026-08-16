"""Thin FastAPI adapter. All business work remains in PipelineService."""

from functools import lru_cache

from fastapi import FastAPI, HTTPException

from pure_jade.application.dto import RunTurnRequest, RunTurnResult
from pure_jade.bootstrap.container import build_pipeline, build_settings
from pure_jade.domain.errors import PureJadeError
from pure_jade.infrastructure.config.settings import AppSettings


def create_app(settings: AppSettings | None = None) -> FastAPI:
    resolved = settings or build_settings()
    app = FastAPI(title="PURE-JADE", version="0.3.0")

    @lru_cache(maxsize=8)
    def pipeline(profile_id: str):
        return build_pipeline(settings=resolved, profile_id=profile_id)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "version": "0.3.0"}

    @app.post("/v1/turns", response_model=RunTurnResult)
    def run_turn(request: RunTurnRequest) -> RunTurnResult:
        try:
            return pipeline(request.profile_id).run_turn(request)
        except PureJadeError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    return app


app = create_app()
