"""Read-only data quality checks for Resource Inbox records.

Lists problems; never modifies data. Decide manually which fixes to automate
later (Notion design 18.5: 先让程序列出问题，不直接修改数据库).
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict, dataclass

from .records import HIGH_VALUE_THRESHOLD, SCORE_CAPS, Record, normalize_url

ERROR = "error"
WARNING = "warning"

FULL_ACCESS = {"全文可读", "full"}
NO_BODY_ACCESS = {"仅标题", "读取失败", "title_only", "failed"}
SELECTED_STATUSES = {"Selected", "Learning", "已精选", "学习中"}
DEEP_RECOMMENDATIONS = {"精读", "实践"}


@dataclass
class Issue:
    code: str
    severity: str
    message: str
    records: list[str]


CHECKS: dict[str, tuple[str, str]] = {
    "missing_source_id": (ERROR, "缺少 Source ID，无法去重"),
    "duplicate_source_id": (ERROR, "Source ID 重复"),
    "missing_source": (ERROR, "缺少来源链接（Source URL 与 External URL 都为空）"),
    "score_out_of_range": (ERROR, "评分维度超出上限或为负数"),
    "suspected_duplicate_url": (WARNING, "规范化后链接相同，疑似重复"),
    "selected_title_only": (WARNING, "精选/精读资料只有标题，没有正文或摘要"),
    "high_score_partial_access": (WARNING, "内容未完整读取却给出高分（≥80）"),
    "collected_equals_published": (WARNING, "收藏时间等于发布时间，可能用发布时间代替了收藏时间"),
}


def _issue(code: str, records: list[Record], detail: str = "") -> Issue:
    severity, message = CHECKS[code]
    return Issue(
        code=code,
        severity=severity,
        message=message + (f"：{detail}" if detail else ""),
        records=[r.label for r in records],
    )


def check(records: list[Record]) -> list[Issue]:
    issues: list[Issue] = []

    by_id: dict[str, list[Record]] = defaultdict(list)
    by_url: dict[str, list[Record]] = defaultdict(list)
    missing_id: list[Record] = []
    missing_source: list[Record] = []
    title_only: list[Record] = []
    partial_high: list[Record] = []
    date_copy: list[Record] = []

    for r in records:
        sid = r.get("source_id")
        if sid:
            by_id[str(sid)].append(r)
        else:
            missing_id.append(r)

        url = normalize_url(r.get("external_url") or r.get("source_url"))
        if url:
            by_url[url].append(r)
        else:
            missing_source.append(r)

        for dim, cap in SCORE_CAPS.items():
            v = r.get(dim)
            if v is not None and not 0 <= v <= cap:
                issues.append(_issue("score_out_of_range", [r], f"{dim}={v}（上限 {cap}）"))

        selected = (
            r.get("status") in SELECTED_STATUSES
            or r.get("recommendation") in DEEP_RECOMMENDATIONS
        )
        if selected and (r.get("access_status") in NO_BODY_ACCESS or not r.get("ai_summary")):
            title_only.append(r)

        score = r.value_score
        access = r.get("access_status")
        if score is not None and score >= HIGH_VALUE_THRESHOLD and access and access not in FULL_ACCESS:
            partial_high.append(r)

        collected, published = r.get("collected_date"), r.get("published_date")
        if collected and published and str(collected)[:10] == str(published)[:10]:
            date_copy.append(r)

    if missing_id:
        issues.append(_issue("missing_source_id", missing_id))
    for sid, group in sorted(by_id.items()):
        if len(group) > 1:
            issues.append(_issue("duplicate_source_id", group, sid))
    if missing_source:
        issues.append(_issue("missing_source", missing_source))
    for url, group in sorted(by_url.items()):
        ids = {r.get("source_id") for r in group}
        # Same Source ID is already reported above; only flag distinct IDs here.
        if len(group) > 1 and len(ids) > 1:
            issues.append(_issue("suspected_duplicate_url", group, url))
    if title_only:
        issues.append(_issue("selected_title_only", title_only))
    if partial_high:
        issues.append(_issue("high_score_partial_access", partial_high))
    if date_copy:
        issues.append(_issue("collected_equals_published", date_copy))
    return issues


def has_errors(issues: list[Issue]) -> bool:
    return any(i.severity == ERROR for i in issues)


def render_markdown(issues: list[Issue], total: int, source: str = "") -> str:
    errors = sum(1 for i in issues if i.severity == ERROR)
    warnings = len(issues) - errors
    lines = ["# 数据质量检查报告（只读）", ""]
    if source:
        lines += [f"> 数据来源：`{source}`", ""]
    lines += [f"检查 {total} 条记录：{errors} 个错误，{warnings} 个警告。本报告不修改任何数据。", ""]
    if not issues:
        lines += ["✅ 未发现问题。", ""]
        return "\n".join(lines)
    for sev, title in ((ERROR, "## ❌ 错误"), (WARNING, "## ⚠️ 警告")):
        group = [i for i in issues if i.severity == sev]
        if not group:
            continue
        lines += [title, ""]
        for i in group:
            lines.append(f"- **{i.code}** — {i.message}")
            lines += [f"  - {label}" for label in i.records]
        lines.append("")
    return "\n".join(lines)


def render_json(issues: list[Issue], total: int) -> str:
    return json.dumps(
        {"total": total, "issues": [asdict(i) for i in issues]},
        ensure_ascii=False,
        indent=2,
    )
