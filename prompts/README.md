# Agent 工作流提示词（Prompts）

本目录保存 Personal Learning OS 全部 Agent 工作流 Prompt 的**完整正文**。

- **GitHub `prompts/` 是 Prompt 文本的唯一事实来源（source of truth）。**
  依据 Notion 设计文档第 11.2 节：「Prompt 的当前版本以 GitHub prompts/ 为准，Notion 保存链接和版本号」。
  Notion「Agent Settings｜AI 配置中心」只保留指向本目录文件的链接与当前版本号，不再维护全文。
- **修改学习方向时，仍然只改 Notion 的 Personal Learning Profile，不改 Prompt。**
  Prompt 描述的是职责、流程和权限边界；目标、方向、时间预算、筛选偏好都从 Profile 读取。

## 版本规则

每个 Prompt 文件顶部的 frontmatter 记录 `version`（语义化版本 `vMAJOR.MINOR.PATCH`）和 `updated`（YYYY-MM-DD）。

| 变更类型 | 版本号 | 示例 |
| --- | --- | --- |
| PATCH | `v1.0.0 → v1.0.1` | 措辞修正、错别字、格式调整，不改变行为 |
| MINOR | `v1.0.0 → v1.1.0` | 新增规则、新增步骤或输出项 |
| MAJOR | `v1.0.0 → v2.0.0` | 职责范围变化，或读写/执行权限变化 |

每次修改 Prompt 都必须：

1. 按上表递增 frontmatter 中的 `version`，并更新 `updated`。
2. 在仓库根目录 `CHANGELOG.md` 中追加一行，说明文件、新版本号和变更摘要。
3. 同步更新 Notion「Agent Settings」中对应链接旁的版本号。

## 索引

| 编号 | 工作流 | 文件 | 版本 | 职责 |
| --- | --- | --- | --- | --- |
| 00 | Orchestrator 总控 | [00-orchestrator.md](./00-orchestrator.md) | v1.0.0 | 统一调度、决策规则、权限边界 |
| 01 | Collector 采集 | [01-x-collector.md](./01-x-collector.md) | v1.0.0 | X 收藏增量采集与去重 |
| 02 | Curator 筛选 | [02-content-curator.md](./02-content-curator.md) | v1.0.0 | 六维评分与分级 |
| 03 | Researcher 研究 | [03-topic-researcher.md](./03-topic-researcher.md) | v1.0.0 | 专题聚合与深度研究 |
| 04 | Planner 规划 | [04-daily-planner.md](./04-daily-planner.md) | v1.0.0 | 每日简报与任务生成 |
| 05 | Practice Coach 教练 | [05-practice-coach.md](./05-practice-coach.md) | v1.0.0 | 知识转最小实验 |
| 06 | Reviewer 复盘 | [06-weekly-reviewer.md](./06-weekly-reviewer.md) | v1.0.0 | 每周五指标复盘 |
| 07 | Historical Research | [07-historical-research.md](./07-historical-research.md) | v1.0.0 | 历史收藏考古 |
| 08 | 复习教练 | [08-review-coach.md](./08-review-coach.md) | v1.0.0 | 主动回忆与间隔复习 |
