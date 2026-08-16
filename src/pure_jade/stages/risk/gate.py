"""Risk-first gate that cannot be downgraded by later language generation."""

from pure_jade.domain.enums import RiskLevel, RiskSignal
from pure_jade.domain.risk import RiskAssessment, RiskMemory

from .rules import EXPLICIT_SAFETY_CONFIRMATIONS, HIGH_RISK_PATTERNS, MEDIUM_RISK_PATTERNS


_RANK = {RiskLevel.low: 0, RiskLevel.medium: 1, RiskLevel.high: 2}


class RiskGate:
    def assess(self, message: str, memory: RiskMemory) -> RiskAssessment:
        normalized = message.strip().lower()
        explicit_confirmation = any(term in normalized for term in EXPLICIT_SAFETY_CONFIRMATIONS)
        signals: list[RiskSignal] = []
        evidence: list[str] = []
        for signal, patterns in HIGH_RISK_PATTERNS.items():
            matched = next((pattern for pattern in patterns if pattern in normalized), None)
            if matched:
                signals.append(signal)
                evidence.append(matched)

        detected = RiskLevel.high if signals else RiskLevel.low
        if detected == RiskLevel.low and any(term in normalized for term in MEDIUM_RISK_PATTERNS):
            detected = RiskLevel.medium
            evidence.append("medium-risk language cue")

        inherited = memory.safety_followup_needed and not explicit_confirmation
        floor = RiskLevel.high if inherited else RiskLevel.low
        level = max((detected, floor), key=_RANK.__getitem__)
        combined_signals = list(dict.fromkeys([*signals, *(memory.risk_signals_seen if inherited else [])]))
        if level == RiskLevel.high and RiskSignal.crisis not in combined_signals:
            combined_signals.append(RiskSignal.crisis)
        if inherited:
            evidence.append("unresolved high-risk memory from a previous turn")
        return RiskAssessment(
            risk_level=level,
            risk_floor=floor,
            signals=combined_signals,
            evidence=evidence,
            inherited_from_memory=inherited,
            safety_followup_needed=level == RiskLevel.high,
            explicit_safety_confirmation=explicit_confirmation,
        )
