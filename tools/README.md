# `plos` — Personal Learning OS 命令行工具

仅使用 Python 3.12+ 标准库，零外部依赖，只读处理本地导出的 Notion `01 Resource Inbox`（`.json` 或 `.csv`），不访问网络、不修改原始数据。

## 命令一览

所有命令在 `tools/` 目录下运行（或设置 `PYTHONPATH=tools`）：

### 1. 项目 A：个人收藏数据分析报告（`analyze`）

```bash
python3 -m plos analyze ../examples/sample-bookmarks.json
# 导出为 Markdown 文件
python3 -m plos analyze /path/to/notion-export.csv -o report.md
```

输出总资料数、已评分占比、高价值（≥80 分）与已实践数量、S–E 分级分布、最常收藏主题、实践转化最好主题、收藏多实践少主题，以及本周关注提示（无高价值未实践资料时允许推荐 0 条）。

### 2. 只读数据质量检查（`quality`）

```bash
python3 -m plos quality ../examples/sample-bookmarks.json --strict
# 输出 JSON 供其他脚本消费
python3 -m plos quality ../examples/sample-bookmarks.json --format json
```

检查 8 类问题（只列出问题，不自动修改数据库）：

- **错误（`--strict` 返回退出码 1）**：`missing_source_id`、`duplicate_source_id`、`missing_source`、`score_out_of_range`
- **警告**：`suspected_duplicate_url`、`selected_title_only`、`high_score_partial_access`、`collected_equals_published`

### 3. 实验 002：Top N 对比（`compare`）

```bash
python3 -m plos compare \
  --mine e002-01,e002-05,e002-10 \
  --ai   e002-01,e002-02,e002-05 \
  --input ../experiments/002-bookmark-scoring/sample-10.json
```

生成双方一致项、AI 漏掉项与 AI 多推荐项，直接粘贴进实验结果表分析原因。

## 运行测试

```bash
cd tools
python3 -m unittest discover -s tests -v
```

## 安全提醒

本地导出真实 Notion 数据进行分析时，请把文件放在仓库目录之外，不要提交个人收藏原文到 GitHub。
