from pure_jade.domain.enums import RiskLevel
from pure_jade.domain.risk import RiskAssessment


class SafetyRouter:
    def should_override(self, assessment: RiskAssessment) -> bool:
        return assessment.risk_level == RiskLevel.high
