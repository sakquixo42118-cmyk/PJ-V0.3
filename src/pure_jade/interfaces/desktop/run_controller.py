"""UI-neutral background controller for a future researcher console."""

from concurrent.futures import Future, ThreadPoolExecutor
from collections.abc import Callable

from pure_jade.application.dto import RunTurnRequest, RunTurnResult


class ResearchRunController:
    def __init__(self, pipeline_factory: Callable[[str], object], *, workers: int = 1):
        self._pipeline_factory = pipeline_factory
        self._executor = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="pure-jade")

    def submit(self, request: RunTurnRequest) -> Future[RunTurnResult]:
        pipeline = self._pipeline_factory(request.profile_id)
        return self._executor.submit(pipeline.run_turn, request)

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)
