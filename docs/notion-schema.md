# Notion 数据库结构与双平台协同规范

> 本文件记录 Notion 端的数据模型、评分公式以及 Notion 与 GitHub 的职责边界，作为开发工具（`tools/plos`）和编写 Prompt 时的统一字段参考。真实个人数据只保存在 Notion，不提交本仓库。

## 一、Notion 与 GitHub 协同边界

避免在两个平台重复维护同一批信息：

| 内容 | 以哪里为准（Source of Truth） | 另一个平台保存什么 |
| --- | --- | --- |
| 今天做什么、什么时候做 | Notion `03 Learning Tasks` | GitHub 通常不建对应 Issue |
| 项目目标与进度 | Notion `04 Projects` | 仓库 `README.md` 简述用途 |
| Prompt 当前版本 | **GitHub `prompts/`** | Notion 保存链接与版本号 |
| 实验步骤、测试结果、代码 | **GitHub `experiments/` & `tools/`** | Notion 保存 1–3 句结论与成果链接 |
| 个人理解与掌握程度 | Notion `02 Knowledge Base` & `07 Skills` | GitHub 不重复维护 |
| 需单独跟踪的技术问题 | GitHub Issue | Notion 关联阻塞任务的 Issue 链接 |

---

## 二、核心数据库字段

### 01 Resource Inbox｜信息与资料库

收藏原文入口，也是 Muse 与程序工具的数据交接点。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| Name 标题 | Title | 清晰的中文标题 |
| Source ID | Text | X 帖子唯一 ID，去重主键 |
| Source URL / External URL | URL | X 原帖链接 / 外部原始文章或仓库链接 |
| Author / Source | Text / Select | 原作者 / 来源（X、GitHub、Blog、YouTube 等） |
| Published Date / Collected Date | Date | 发布时间 / 收藏时间（不可获取时留空，不得用发布时间代替） |
| Category / Tags / Content Type | Select / Multi-select | 一级分类、主题标签、内容类型 |
| AI Summary / Key Insights | Text | 100–200 字摘要 / 核心知识点 |
| Goal Fit / Practicality / Credibility / Novelty / Reusability / ROI | Number | 六维评分（上限 30 / 25 / 15 / 10 / 10 / 10） |
| Scoring Status | Select | 未分析 / 暂定 / 已完成（避免未评分被当成 0 分） |
| Value Score / Grade | Formula | 自动计算总分（0–100）与等级（S/A/B/C/D/E） |
| Reading Minutes / Practice Minutes | Number | 预计阅读 / 实践分钟数 |
| Access Status | Select | 全文可读 / 部分可读 / 仅标题 / 读取失败 |
| Recommendation | Select | 精读 / 速读 / 实践 / 参考 / 归档 |
| Status | Status | `Inbox → Analyzed → Selected → Learning → Completed`（分支：`Reference` / `Archived` / `Duplicate` / `Failed`） |
| My Rating | Select | 有用 / 一般 / 无用 / 待评价 |

#### 自动评分公式（与 `tools/plos/records.py` 口径一致）

```javascript
// Value Score
min(30, max(0, prop("Goal Fit"))) +
min(25, max(0, prop("Practicality"))) +
min(15, max(0, prop("Credibility"))) +
min(10, max(0, prop("Novelty"))) +
min(10, max(0, prop("Reusability"))) +
min(10, max(0, prop("ROI")))
```

```javascript
// Grade
ifs(
  prop("Scoring Status") != "已完成", "⚪ 待确认",
  prop("Value Score") >= 90, "🔥 S - 核心学习",
  prop("Value Score") >= 80, "⭐ A - 重点学习",
  prop("Value Score") >= 70, "📖 B - 摘要学习",
  prop("Value Score") >= 60, "📚 C - 长期参考",
  prop("Value Score") >= 40, "📦 D - 普通归档",
  "💤 E - 低优先级"
)
```

### 02 Knowledge Base｜个人知识库

只存「自己真正理解并能复用的知识」，与资料库严格区分。

- 关键字段：`Knowledge Title`、`Category`、`Tags`、`Type`（概念/方法/专题/工作流/个人思考）、`Core Summary`、`My Understanding`、`Application`、`Mastery`（L1–L5）、`Verification`（AI 草稿 / 本人确认 / 实践验证）、`Last Reviewed` / `Next Review`、`Sources`、`Projects`。
- 硬规则：AI 生成的草稿不得直接标记为本人掌握。

### 03 Learning Tasks｜学习任务库

- 关键字段：`Task Name`、`Status`（待开始/进行中/待验证/完成/暂停）、`Priority`（P0–P3）、`Task Type`、`学习类型`（技术实践/知识理解/工具使用/观点启发）、`Estimated Minutes` / `Actual Minutes`、`Energy`、`Scheduled Date`、`Definition of Done`、`Deliverable`、`GitHub URL`、`Result`、`Blocker`、`Source`、`Knowledge`、`Project`。
- 每天最多 1 个核心任务 + 1 个可选任务。

### 04 Projects｜实践项目库

- 关键字段：`Project Name`、`Status`、`Priority`、`Problem`、`Objective`、`MVP`、`Success Criteria`、`GitHub Repo`、`Tech Stack`、`Progress`、`Lessons Learned`、`Tasks`、`Resources`、`Knowledge`。
- 并发上限：核心实践项目 1 个 + 次要探索项目 1 个 + 等待启动最多 3 个。

### 05 Reviews｜学习复盘库

- 关键字段：`Review Name`、`Review Type`（日/周/月/季度）、`Date`、`New Resources`、`Selected Resources`、`Completed Tasks`、`Learning Minutes`、`Practice Minutes`、`Knowledge Created`、`Biggest Gain`、`Problems`、`Next Focus`、`AI Suggestions`、`My Feedback`。

### 06 Sources / 07 Skills / Daily Briefs / Run Log

- **06 Sources**：信息来源质量评估（高价值率、实践转化率、是否保留关注）。
- **07 Skills**：L1–L5 能力等级，必须绑定可验证证据（实验记录或项目链接）才能升级。
- **Daily Briefs**：每日一页学习简报，不覆盖历史记录。
- **Run Log**：自动化运行记录（Run ID、Workflow、状态、Read/Created/Updated/Skipped/Failed、Retry Items、Last Successful Cursor）。
