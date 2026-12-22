# Personal Learning OS

少收藏焦虑，多实践成果。

一套把 X 收藏转化为能力与成果的个人学习闭环：

```text
X 收藏 → AI 筛选评分 → Notion 学习管理 → GitHub 实践沉淀 → 每周复盘校准
```

## 四个平台的职责

| 平台 | 角色 | 职责 |
| --- | --- | --- |
| X | 信息入口 | 发现什么值得学 |
| Muse Agent | AI 学习助理 | 采集、分析、筛选、规划 |
| Notion | 学习操作系统 | 管理正在学什么、已经学会什么 |
| GitHub（本仓库） | 实践与成果中心 | 存放可复用、可运行、可验证的成果与 Prompt 版本 |

## 五条原则

1. 允许绝大多数收藏永远不被精读。收藏是保留选择，不是布置作业。
2. 学习时间决定任务数量，不由收藏数量决定。每天 1 个核心任务 + 最多 1 个可选任务。
3. 同一主题只维护一个知识入口，不把十篇文章变成十个任务。
4. 没有明确用途的知识，先作资料保存，需要时再唤醒。
5. 学习完成的标准是产出，不是读完。

## 仓库结构

```text
docs/               系统架构、流程图、产品 2.0、路线图、Notion 数据结构与协同规范
prompts/            Agent 工作流 Prompt 全文（00–08，以本仓库为唯一版本源）
experiments/        实践实验目录（每个实验含 README.md 与 results.md）
tools/              只读 Python CLI（项目 A 收藏分析、数据质量检查、实验 002 对比）与单元测试
examples/           虚构样例数据（供工具与 CI 验证使用）
templates/          实验记录、项目 README、知识卡片、学习任务、每日简报、周复盘模板
config/             学习配置示例（不含个人数据与凭据）
.github/workflows/  只读 CI（单元测试 + 样例数据质量检查与分析报告）
CHANGELOG.md        仓库与 Prompt 变更记录
```

## 快速开始（本地工具）

需要 Python 3.12+，无需安装第三方包：

```bash
cd tools
python3 -m unittest discover -s tests -v
python3 -m plos analyze ../examples/sample-bookmarks.json
python3 -m plos quality ../examples/sample-bookmarks.json --strict
```

更多用法见 [tools/README.md](./tools/README.md)。

## 安全边界

- 不提交个人收藏全文、凭据、令牌或公司内部资料（Cadence 内部代码、客户数据、测试用例、日志、内部文档不进个人 GitHub）。
- 示例数据全部使用虚构内容；实验记录只写自己的结论与可复用方法，引用外部内容给链接即可。
- AI 生成的知识不得直接标记为本人掌握；能力等级只凭证据升级。

## 当前状态

- **Notion 端**：驾驶舱（Learning OS 2.0）与 8 个数据库已建成。
- **Prompt 版本化**：00–08 全部 9 份工作流 Prompt 已迁入 [prompts/](./prompts/README.md)（`v1.0.0`），以 GitHub 为准。
- **实验进展**：
  - [实验 001](./experiments/001-x-to-notion/results.md)：X 收藏读取与写入 Notion 已通过（10 条，失败 0），增量去重待二次运行验证。
  - [实验 002](./experiments/002-bookmark-scoring/README.md)：推荐质量校准脚手架已就绪，待执行。
- **工具与 CI**：项目 A 收藏分析工具与只读数据质量检查已落地并通过单元测试与 GitHub Actions CI（样例数据）。
