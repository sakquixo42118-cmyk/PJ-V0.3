# ADR-003：Golden Fixture 使用 JSON；v0.2.6 通过只读适配器保留

- 状态：已接受
- 日期：2026-08-16

Golden Fixture 指南用 YAML 表达示例 DSL。本实现选择等价的 `manifest.json` 与 `assertions.json`，避免新增 YAML 解析依赖，并保留 exact、contains、range、named invariant 和 forbidden semantics 五类断言。

冻结的 v0.2.6 文件放在 `legacy/v026`，保持原样。`LegacyV026Runner` 只用 subprocess 调用，不被 domain、application 或 stages import。默认入口使用 v0.3；旧实现只用于迁移期结构对照和回滚。
