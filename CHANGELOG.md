# Changelog

本文件记录 `personal-learning-os` 仓库与 Prompt 的重要变更。
版本号遵循语义化版本（`MAJOR.MINOR.PATCH`）。

## [Unreleased]

### Added
- **Prompt 版本化（以 GitHub 为准）**：从 Notion「Agent Settings｜AI 配置中心」迁移 `00`–`08` 全部 9 份工作流 Prompt 至 `prompts/`（初始版本 `v1.0.0`），并更新 `prompts/README.md` 版本规范。
- **项目 A：个人收藏数据分析工具（`tools/plos`）**：零外部依赖 Python CLI，支持读取 Notion 导出的 JSON/CSV 并输出收藏分析报告（`analyze`）、实验 002 对比报告（`compare`）。
- **只读数据质量检查与 CI（`tools/plos quality` + `.github/workflows/ci.yml`）**：检测缺 Source ID、重复 ID、缺来源链接、评分越界、疑似重复链接、精选仅标题、部分可读给高分、收藏时间疑似照抄发布时间 8 类问题；CI 在每次 push/PR 自动跑单元测试与样例数据校验。
- **实验 002 脚手架（`experiments/002-bookmark-scoring/`）**：提供实验说明、结果记录模板与 10 条虚构对照样本。
- **文档与模板补齐**：新增 `docs/roadmap.md`、`docs/notion-schema.md`、`templates/experiment.md`、`templates/project-readme.md`、`tools/README.md`、`examples/sample-bookmarks.json`。

### Changed
- 将实验 001 从单文件 `experiments/001-x-to-notion.md` 重构为目录结构 `experiments/001-x-to-notion/{README.md,results.md}`，保留全部已验证记录。
- 更新根目录 `README.md`，同步目录结构、工具用法与双平台职责边界。

## [0.2.0] - 2026-12-22

### Added
- 记录实验 001 首次真实 X 收藏同步验证结果（读取 10 条、写入 10 条、失败 0）。
- 新增 `docs/product-2.0.md`（北极星指标、自适应六模式、推荐优先级、安全边界）。
- 新增 `docs/flowchart.md`（严格执行逻辑流程图与节点落实对照）。

## [0.1.0] - 2026-12-21

### Added
- 初始化仓库：架构与工作流说明、模板、配置示例、Prompt 索引及实验 001。
