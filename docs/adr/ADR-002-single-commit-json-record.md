# ADR-002：JSON 会话真相源与单次原子提交

- 状态：已接受
- 日期：2026-08-16

`PipelineService` 是 turn 事务的唯一所有者。stage 不接收 record 路径，也不写 JSON。`JsonConversationRepository.commit_turn` 在锁内校验 `expected_revision`，构造完整新记录，并通过同目录临时文件加 `os.replace` 原子替换。

`dialogue_log` 与 `turn_records` 是完整历史；`current_state` 是可重建缓存，且提交前必须等于最新完整 `UserStateCard`。
