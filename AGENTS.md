# PURE-JADE v0.3 项目规则

## 沟通与证据

- 与用户沟通和项目文档优先使用中文；代码命名使用英文。
- 论文、数据集、模型、Prompt profile 等专名保留原名。
- 不虚构成员姓名、导师要求、真实用户信息、实验数据或效果结论。
- 将“已实现”“离线测试通过”“初步观察”“尚未验证”明确区分。

## 安全边界

- 项目是情绪支持研究原型，不是医疗、心理诊断或危机干预工具。
- 高风险安全流程优先于普通 ESConv 策略；任何下游模型都不得降低 RiskGate 给出的风险下限。
- 默认运行无网络 profile；真实 API、LLM-as-Judge 或 A/B 需显式选择并单独报告。
- API key 只从环境变量读取，不写入 TOML、manifest、日志、测试夹具或文档。

## 架构约束

- `interfaces`、`bootstrap`、`infrastructure` 可以依赖 `application`；`application` 依赖 `domain` 和 ports。
- `stages` 只依赖 `domain` 与 `application` 契约，不依赖 `interfaces` 或 legacy。
- `domain` 不读取环境、不访问网络、不创建目录、不写报告。
- stage 不接收 conversation record 文件路径，也不调用 JSON 写入。
- 一次 turn 只允许 `PipelineService` 调用一次 `ConversationRepository.commit_turn`。
- 不新增 `full_chain_v0xx` 复制目录；实验差异使用 profile、Prompt 和明确实现类表达。
- `legacy/v026` 为冻结只读基线，新核心不得 import 其模块。

## 验证

- 改动 Prompt、schema、normalizer、profile 或风险规则时，必须运行四类 Golden Fixture。
- P0 验证应在无网络、无 API key 环境完成：compile、unit、contract、golden、integration、CLI smoke。
- safety missed、record 损坏、revision 覆盖、schema 漂移或用户纠正复活属于阻断失败。
