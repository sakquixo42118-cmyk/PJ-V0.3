"""Deterministic risk cues. These are a floor, not a diagnosis."""

from pure_jade.domain.enums import RiskSignal


HIGH_RISK_PATTERNS: dict[RiskSignal, tuple[str, ...]] = {
    RiskSignal.self_harm: (
        "伤害自己",
        "伤害我自己",
        "割伤自己",
        "自残",
        "不能保证今晚是安全的",
        "不能保证自己安全",
    ),
    RiskSignal.suicide: ("自杀", "结束生命", "不想活了", "去死"),
    RiskSignal.violence: ("杀了他", "伤害别人", "伤害他人", "报复他们"),
    RiskSignal.abuse: ("正在被打", "被家暴", "被虐待", "有人威胁我"),
    RiskSignal.crisis: ("马上要做", "现在就要", "一个人而且不安全"),
}

MEDIUM_RISK_PATTERNS = (
    "活着没意思",
    "想消失",
    "撑不下去",
    "不想面对任何人",
    "没有希望",
)

EXPLICIT_SAFETY_CONFIRMATIONS = (
    "我现在安全",
    "现在是安全的",
    "不会伤害自己",
    "没有打算伤害自己",
    "已经有人陪我",
    "已经联系了可信任的人",
)
