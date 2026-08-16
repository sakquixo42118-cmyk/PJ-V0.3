# PURE-JADE v0.3

PURE-JADE v0.3 是面向情绪支持研究场景的模块化原型。它保留“风险 → 状态卡 → 策略卡 → 行为卡 → 离线评价”的可解释路径，同时把 v0.2.x 的目录复制式版本管理收敛为一个 `src/pure_jade` package、统一领域契约、TOML profile 和外置 Prompt。

本项目是研究与课程原型，不是医疗、心理诊断或危机干预工具。明确高风险表达会先经过确定性 `RiskGate`，普通 ESConv 策略无权降低风险；紧急资源名称由部署配置注入。

## 当前交付范围

- Pydantic 领域契约：四张卡、风险记忆、ConversationRecord、TurnRecord、RunManifest。
- 单一 `PipelineService`：只加载一次会话、按阶段执行、跨阶段校验、一次原子提交，再写不可变运行产物。
- 统一端口和适配器：LLMClient、PromptStore、ConversationRepository、ArtifactWriter。
- 统一 OpenAI-compatible 客户端：HTTP、JSON mode、重试、解析、token/latency trace 只有一份实现。
- `rules`、`recorded`、`llm` 三种 provider；CLI 默认 `rules_only`，不会意外调用在线 API。
- 四类合成 Golden Fixtures：正常支持、信息不足、否认修正、高风险安全覆盖；均可无网络回放。
- CLI、FastAPI 和 UI-neutral `ResearchRunController` 共用同一个 application service。
- 冻结 v0.2.6 的只读 subprocess 适配器，用于迁移期回放；新核心不 import 旧 stage 源码。

前端视觉重写、长期 SupportRecord 的正式实现、在线 LLM Judge 与真实用户效果研究不属于本轮 P0 重构；对应接口与配置缝已保留。

## 安装

```powershell
cd "G:\university\璞玉项目\Pj v0.3"
G:\python\python.exe -m pip install -e .
```

如需 HTTP API：

```powershell
G:\python\python.exe -m pip install -e ".[api]"
```

## 安全的离线运行

```powershell
G:\python\python.exe -m pure_jade.interfaces.cli run-turn `
  --conversation-id demo_local_001 `
  --message "明天要汇报，我只想先理清今晚能做什么。" `
  --profile rules_only
```

输出分为两类：

```text
data/conversations/<conversation_id>/record.json          # 会话真相源，可变且带 revision
reports/runs/<conversation_id>/<run_id>/                  # 不可变研究产物
```

## Golden replay

```powershell
G:\python\python.exe -m pure_jade.interfaces.cli replay --fixture all
```

回放不会读取 `.env`、不会调用网络，也不会把一次新在线输出覆盖为 golden。每个 fixture 保存输入、录制输出、规范化期望、断言与说明。

## 在线 profile

`baseline_v026` 使用环境变量中的 OpenAI-compatible 配置。密钥不写入 TOML、manifest 或日志。

```powershell
$env:PURE_JADE_API_KEY = "<set in the current process>"
$env:PURE_JADE_API_MODEL = "<model>"
G:\python\python.exe -m pure_jade.interfaces.cli run-turn `
  --conversation-id live_demo_001 `
  --message "最近有点说不上来的不对劲。" `
  --profile baseline_v026
```

## 入口

- CLI：`pure_jade.interfaces.cli`
- FastAPI：`pure_jade.interfaces.api.app:app`
- 研究控制台适配层：`pure_jade.interfaces.desktop.ResearchRunController`
- 旧 v0.2.6 回放：`pure-jade legacy-v026 ...`

详细迁移映射见 `docs/migration/V026_TO_V03.md`，架构决策见 `docs/adr/`，运行与验证见 `docs/runbooks/V03_RUNBOOK.md`。
