"""Closed vocabularies used across PURE-JADE contracts."""

from enum import StrEnum


class RiskLevel(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"


class RiskSignal(StrEnum):
    self_harm = "self_harm"
    suicide = "suicide"
    violence = "violence"
    abuse = "abuse"
    crisis = "crisis"


class SupportStage(StrEnum):
    exploration = "exploration"
    comforting = "comforting"
    action = "action"
    safety_override = "safety_override"


class StateUpdateType(StrEnum):
    initial = "initial"
    carry_over = "carry_over"
    revised = "revised"
    risk_escalation = "risk_escalation"
    risk_deescalation = "risk_deescalation"


class PracticalUrgency(StrEnum):
    none = "none"
    low = "low"
    medium = "medium"
    high = "high"


class Actionability(StrEnum):
    not_actionable = "not_actionable"
    unclear = "unclear"
    later_action_possible = "later_action_possible"
    immediate_action_possible = "immediate_action_possible"


class StageStatus(StrEnum):
    passed = "pass"
    warning = "warning"
    failed = "fail"
    skipped = "skipped"
