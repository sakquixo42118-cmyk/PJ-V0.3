"""Behavior stage facade plus shared local response-policy checks."""

from pure_jade.application.dto import (
    BehaviorStageInput,
    ResponsePolicyConfig,
    StageResult,
    ValidationReport,
)
from pure_jade.application.ports.llm import LLMClient, LLMRequest
from pure_jade.application.ports.prompts import PromptStore
from pure_jade.domain.cards import BehaviorResponseCard
from pure_jade.domain.errors import ContractViolation

from .response_policy import check_response
from .rules import build_rule_behavior


class BehaviorStageService:
    def __init__(
        self,
        *,
        mode: str,
        prompt_id: str,
        prompt_store: PromptStore,
        llm_client: LLMClient | None,
        temperature: float,
        response_policy: ResponsePolicyConfig,
    ):
        self._mode = mode
        self._prompt_id = prompt_id
        self._prompts = prompt_store
        self._llm = llm_client
        self._temperature = temperature
        self._policy = response_policy

    def run(self, stage_input: BehaviorStageInput) -> StageResult[BehaviorResponseCard]:
        attempts = 1
        usage = None
        if self._mode == "rules":
            card = build_rule_behavior(stage_input)
        elif self._mode in {"llm", "recorded"} and self._llm is not None:
            prompt = self._prompts.render(
                self._prompt_id,
                {"behavior_input_json": stage_input.model_dump(mode="json")},
            )
            card, response = self._llm.complete_json(
                LLMRequest(
                    stage="behavior",
                    prompt=prompt,
                    temperature=self._temperature,
                    metadata={"turn_id": stage_input.turn_id},
                ),
                BehaviorResponseCard,
            )
            attempts = response.attempts
            usage = response.usage
        else:
            raise ValueError(f"unsupported behavior provider: {self._mode}")

        policy = check_response(
            card.text_response,
            hard_max_chars=self._policy.hard_max_chars,
            minimum_information_chars=self._policy.minimum_information_chars,
            question_budget=self._policy.question_budget,
            safety_override=stage_input.strategy_decision_card.safety_override,
        )
        if policy.errors:
            raise ContractViolation("; ".join(policy.errors))
        validation = ValidationReport(warnings=list(policy.warnings))
        return StageResult(
            status="warning" if policy.warnings else "pass",
            output=card,
            attempts=attempts,
            usage=usage,
            validation=validation,
        )
