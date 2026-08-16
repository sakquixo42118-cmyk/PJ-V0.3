# ADR-001：采用模块化单体与显式依赖注入

- 状态：已接受
- 日期：2026-08-16

## 决策

v0.3 使用一个 `pure_jade` package。所有入口只调用 `PipelineService`；具体 provider、Prompt、仓储和报告写入器在 `bootstrap/container.py` 组装。

不引入微服务、消息队列、运行时插件扫描或 `sys.path` 注入。profile 只选择静态注册的 `rules`、`recorded`、`llm` 实现。

## 原因

当前规模下，模块化单体最利于本地演示、断点调试、无网络回放与依赖审计，同时避免把实验差异继续编码为复制目录。
