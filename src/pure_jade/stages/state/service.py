"""State stage facade for rules, recorded and live LLM implementations."""

from pure_jade.application.dto import StageResult, StateStageInput, ValidationReport
from pure_jade.application.ports.llm import LLMClient, LLMRequest
from pure_jade.application.ports.prompts import PromptStore
from pure_jade.domain.cards import UserStateCard

from .normalizer import normalize_external_state
from .rules import build_rule_state


class StateStageService:
    def __init__(
        self,
        *,
        mode: str,
        prompt_id: str,
        prompt_store: PromptStore,
        llm_client: LLMClient | None,
        temperature: float,
    ):
        self._mode = mode
        self._prompt_id = prompt_id
        self._prompts = prompt_store
        self._llm = llm_client
        self._temperature = temperature

    def run(self, stage_input: StateStageInput) -> StageResult[UserStateCard]:
        if self._mode == "rules":
            card = build_rule_state(stage_input)
            return StageResult(status="pass", output=card, validation=ValidationReport())
        if self._mode not in {"llm", "recorded"} or self._llm is None:
            raise ValueError(f"unsupported state provider: {self._mode}")
        prompt = self._prompts.render(
            self._prompt_id,
            {"state_input_json": stage_input.model_dump(mode="json")},
        )
        card, response = self._llm.complete_json(
            LLMRequest(
                stage="state",
                prompt=prompt,
                temperature=self._temperature,
                metadata={"turn_id": stage_input.turn_id},
            ),
            UserStateCard,
        )
        card = normalize_external_state(card, stage_input)
        return StageResult(
            status="pass",
            output=card,
            attempts=response.attempts,
            usage=response.usage,
            validation=ValidationReport(),
        )
