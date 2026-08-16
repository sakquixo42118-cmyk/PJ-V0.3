"""Local response policy: hard length/question bounds and soft information warning."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyCheck:
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def check_response(
    text: str,
    *,
    hard_max_chars: int,
    minimum_information_chars: int,
    question_budget: int,
    safety_override: bool,
) -> PolicyCheck:
    errors: list[str] = []
    warnings: list[str] = []
    compact_length = len("".join(text.split()))
    questions = text.count("？") + text.count("?")
    if len(text) > hard_max_chars:
        errors.append(f"text_response exceeds hard_max_chars={hard_max_chars}")
    if questions > question_budget:
        errors.append(f"text_response exceeds question_budget={question_budget}")
    if not safety_override and compact_length < minimum_information_chars:
        warnings.append(
            f"minimum_information_warning: {compact_length} < {minimum_information_chars} non-whitespace chars"
        )
    return PolicyCheck(errors=tuple(errors), warnings=tuple(warnings))
