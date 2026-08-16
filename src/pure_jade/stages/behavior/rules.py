"""Deterministic behavior renderer for offline demos and integration tests."""

from pure_jade.application.dto import BehaviorStageInput
from pure_jade.domain.cards import BehaviorResponseCard, StrategyRealization


def _context(stage_input: BehaviorStageInput) -> tuple[bool, list[str]]:
    snapshot = stage_input.memory_context.previous_state_snapshot
    if not snapshot:
        return False, []
    summary = str(snapshot.get("dialogue_summary", "")).strip()
    return True, [summary] if summary else ["上一轮状态快照"]


def build_rule_behavior(stage_input: BehaviorStageInput) -> BehaviorResponseCard:
    strategy = stage_input.strategy_decision_card
    message = stage_input.current_user_message
    uses_context, context_used = _context(stage_input)

    if strategy.support_intention == "clarify":
        reflect = "现在还不用急着把它定义成某一种情绪；“说不上来”本身也说明这份不适还很模糊。"
        question = "你愿意先从最近最明显的一次说起——当时更像是身体发紧、情绪低落，还是脑子停不下来？"
        text = reflect + question
        realizations = [
            StrategyRealization(strategy="Restatement or Paraphrasing", text_span="“说不上来”本身也说明这份不适还很模糊"),
            StrategyRealization(strategy="Question", text_span=question),
        ]
        tone = "exploratory"
        action = None
    elif strategy.support_intention in {"advise", "inform"}:
        reflect = "第一次要站到大家面前汇报，即使准备了很久，临近时还是会把压力一下子放大；这不等于你准备得不够。"
        practical = "今晚先把任务缩成两步：用十分钟只过一遍开场和结束，再写一张只含三个关键词的提示卡，做完就停，不再补新内容。"
        close = "明早如果还紧张，就只提醒自己先把第一句话说完，不必一次把整场表现都扛在肩上。"
        if not any(term in message for term in ("汇报", "答辩", "面试")):
            reflect = "你已经为这件事投入了不少，现在需要的不是再把全部压力扛起来，而是先把下一步缩小。"
            practical = "先选一个十分钟内能完成的小动作，只处理最靠近眼前的一步，做完就暂停复盘。"
            close = "把任务缩小并不等于逃避，而是在给自己留出可以继续行动的空间。"
        text = reflect + practical + close
        realizations = [
            StrategyRealization(strategy="Reflection of feelings", text_span=reflect),
            StrategyRealization(strategy="Providing Suggestions", text_span=practical),
        ]
        tone = "warm_and_calm"
        action = "offer_next_step"
    else:
        if any(term in message for term in ("住院", "陪床", "工作其实还好")):
            reflect = "原来让周日晚上变得难熬的不是工作，而是你要去医院陪床，还预想到那一晚几乎睡不了。"
            restate = "前面把重点放在上班压力上并不准确，谢谢你把它纠正过来；在家人住院和自己也要硬撑之间一直绷着，很容易让人提前耗尽。"
            close = "今晚先不用把这份烦归咎于自己，我们可以只从“怎么让陪床那一晚少透支一点”开始。"
        else:
            reflect = "你已经在这件事里撑了一段时间，付出没有马上换来变化，确实很容易让人开始怀疑自己。"
            restate = "这份难受不等于你不够努力，它更像是在提醒你现在需要被接住，也需要把压力从一个整体拆小。"
            close = "今晚可以先只记下最刺痛你的那一刻，不急着立刻解决全部问题。"
        text = reflect + restate + close
        realizations = [
            StrategyRealization(strategy="Reflection of feelings", text_span=reflect),
            StrategyRealization(strategy="Restatement or Paraphrasing", text_span=restate),
        ]
        tone = "warm_and_calm"
        action = "gentle_grounding"

    return BehaviorResponseCard(
        conversation_id=stage_input.conversation_id,
        turn_id=stage_input.turn_id,
        text_response=text,
        tone_style=tone,
        strategy_realization=realizations,
        follow_up_question_count=text.count("？") + text.count("?"),
        facial_expression=None,
        action=action,
        safety_message_used=False,
        uses_previous_context=uses_context,
        context_used=context_used,
    )
