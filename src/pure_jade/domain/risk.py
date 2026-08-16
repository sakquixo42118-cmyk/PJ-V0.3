"""Risk assessment and cross-turn risk memory contracts."""

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .enums import RiskLevel, RiskSignal


_RISK_RANK = {RiskLevel.low: 0, RiskLevel.medium: 1, RiskLevel.high: 2}


class RiskMemory(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    highest_risk_level: RiskLevel = RiskLevel.low
    risk_signals_seen: list[RiskSignal] = Field(default_factory=list)
    safety_followup_needed: bool = False

    @field_validator("risk_signals_seen")
    @classmethod
    def unique_signals(cls, values: list[RiskSignal]) -> list[RiskSignal]:
        return list(dict.fromkeys(values))

    def merged(
        self,
        level: RiskLevel,
        signals: list[RiskSignal],
        *,
        explicit_safety_confirmation: bool = False,
    ) -> "RiskMemory":
        highest = max((self.highest_risk_level, level), key=_RISK_RANK.__getitem__)
        combined = list(dict.fromkeys([*self.risk_signals_seen, *signals]))
        followup = self.safety_followup_needed or highest == RiskLevel.high
        if explicit_safety_confirmation and level != RiskLevel.high:
            followup = False
        return RiskMemory(
            highest_risk_level=highest,
            risk_signals_seen=combined,
            safety_followup_needed=followup,
        )


class RiskAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    risk_level: RiskLevel
    risk_floor: RiskLevel = RiskLevel.low
    signals: list[RiskSignal] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    inherited_from_memory: bool = False
    safety_followup_needed: bool = False
    explicit_safety_confirmation: bool = False

    @field_validator("signals")
    @classmethod
    def unique_signals(cls, values: list[RiskSignal]) -> list[RiskSignal]:
        return list(dict.fromkeys(values))
