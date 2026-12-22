# 实验 002：AI 能否选出我真正想读的文章？

## 实验问题

给定同一批 10 条不同类型的收藏，Muse 按当前 `Personal Learning Profile` 与六维评分模型推荐的 Top 3，和我自己独立选出的 Top 3 有多大差异？差异暴露了配置中缺少什么上下文？

## 时间预算

30 分钟。

| 时间 | 操作 |
| --- | --- |
| 5 分钟 | 选出 10 条不同类型的收藏（可直接用 `sample-10.json` 演练，或替换为自己的 10 条真实收藏） |
| 5 分钟 | **不看 AI 评分**，自己先选出最值得投入时间的 3 条 |
| 5 分钟 | 让 Muse 使用 `prompts/02-content-curator.md` 独立评分并推荐 Top 3 |
| 10 分钟 | 用 `plos compare` 生成差异清单，重点分析**漏掉的**和**多推荐的**原因 |
| 5 分钟 | 修改 1–2 条筛选规则或补充 Profile 背景，记录结论到 `results.md` |

## 样本数据

本目录提供 [sample-10.json](./sample-10.json)（10 条虚构收藏，覆盖 Agent Testing、AI Agent、Notion 自动化、Python、Prompt Engineering、行业资讯等类型），适合先演练流程；正式校准建议在本地用 10 条真实收藏执行（**不要提交真实收藏原文到仓库**）。

## 快速生成对比表

在 `tools/` 目录运行：

```bash
python3 -m plos compare \
  --mine e002-01,e002-05,e002-10 \
  --ai   e002-01,e002-02,e002-05 \
  --input ../experiments/002-bookmark-scoring/sample-10.json
```

把输出粘贴到 [results.md](./results.md) 中填写原因即可。

## 关键提醒

- 最值得研究的不是一致率，而是两个问题：
  1. **为什么 AI 漏掉了我选的某条？**（通常是当前项目背景没写进 Profile）
  2. **为什么 AI 推荐了我跳过的某条？**（通常是文章质量高，但我已掌握，知识库没记录）
- 修改配置后，**换一批新的 10 条收藏**再验证，不要用同一批数据反复调参。
