"""Project A: personal bookmark analysis report.

Answers: what do I collect most, which topics actually turn into practice,
and where am I collecting a lot but practicing little.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .records import GRADES, HIGH_VALUE_THRESHOLD, Record

PRACTICED_STATUSES = {"Completed", "已完成"}
MIN_TOPIC_SIZE = 2  # topics with fewer items are too small to rank by rate


def is_practiced(record: Record) -> bool:
    """Practiced = finished AND real hands-on time was spent.

    Reading something to completion is not practice (product-2.0: 阅读完成不等于实践完成).
    """
    return record.get("status") in PRACTICED_STATUSES and (record.get("practice_minutes") or 0) > 0


@dataclass
class TopicStat:
    topic: str
    total: int = 0
    high_value: int = 0
    practiced: int = 0
    high_value_open: int = 0  # high value, not yet practiced, not archived

    @property
    def practice_rate(self) -> float:
        return self.practiced / self.total if self.total else 0.0


@dataclass
class Analysis:
    total: int
    scored: int
    high_value: int
    practiced: int
    reading_minutes: int
    practice_minutes: int
    grades: Counter = field(default_factory=Counter)
    statuses: Counter = field(default_factory=Counter)
    topics: dict[str, TopicStat] = field(default_factory=dict)

    @property
    def most_collected(self) -> list[TopicStat]:
        return sorted(self.topics.values(), key=lambda t: (-t.total, t.topic))

    @property
    def best_converting(self) -> list[TopicStat]:
        ranked = [t for t in self.topics.values() if t.total >= MIN_TOPIC_SIZE and t.practiced]
        return sorted(ranked, key=lambda t: (-t.practice_rate, -t.practiced, t.topic))

    @property
    def collected_not_practiced(self) -> list[TopicStat]:
        ranked = [
            t
            for t in self.topics.values()
            if t.total >= MIN_TOPIC_SIZE and t.practice_rate < 0.25
        ]
        return sorted(ranked, key=lambda t: (-t.total, t.practice_rate, t.topic))

    @property
    def focus_candidate(self) -> TopicStat | None:
        """Topic with the most high-value, still-open items. May be None (0 recs is OK)."""
        candidates = [t for t in self.topics.values() if t.high_value_open > 0]
        if not candidates:
            return None
        return sorted(candidates, key=lambda t: (-t.high_value_open, t.topic))[0]


def analyze(records: list[Record]) -> Analysis:
    topics: dict[str, TopicStat] = defaultdict(lambda: TopicStat(topic=""))
    result = Analysis(
        total=len(records),
        scored=0,
        high_value=0,
        practiced=0,
        reading_minutes=0,
        practice_minutes=0,
    )
    for r in records:
        topic = r.get("category") or "未分类"
        stat = topics[topic]
        stat.topic = topic
        stat.total += 1

        score = r.value_score
        grade = r.grade
        result.grades[grade or "未评分"] += 1
        result.statuses[r.get("status") or "未设置"] += 1
        if score is not None:
            result.scored += 1
        high = score is not None and score >= HIGH_VALUE_THRESHOLD
        practiced = is_practiced(r)
        if high:
            result.high_value += 1
            stat.high_value += 1
            if not practiced and r.get("status") not in ("Archived", "Duplicate"):
                stat.high_value_open += 1
        if practiced:
            result.practiced += 1
            stat.practiced += 1
        result.reading_minutes += r.get("reading_minutes") or 0
        result.practice_minutes += r.get("practice_minutes") or 0
    result.topics = dict(topics)
    return result


def _ranked(lines: list[str], items: list[TopicStat], fmt, limit: int = 3) -> None:
    if not items:
        lines.append("- 暂无（数据不足，不强行给结论）")
        return
    for i, t in enumerate(items[:limit], 1):
        lines.append(f"{i}. {fmt(t)}")


def render_markdown(a: Analysis, source: str = "") -> str:
    pct = lambda n, d: f"{n / d:.0%}" if d else "—"  # noqa: E731
    lines = ["# 个人收藏分析报告", ""]
    if source:
        lines += [f"> 数据来源：`{source}`", ""]
    lines += [
        "## 概览",
        "",
        "| 指标 | 数值 |",
        "| --- | --- |",
        f"| 总资料数量 | {a.total} |",
        f"| 已评分 | {a.scored}（{pct(a.scored, a.total)}） |",
        f"| 高价值资料（≥{HIGH_VALUE_THRESHOLD} 分） | {a.high_value} |",
        f"| 已实践资料 | {a.practiced}（{pct(a.practiced, a.total)}） |",
        f"| 预计阅读 / 实践分钟 | {a.reading_minutes} / {a.practice_minutes} |",
        "",
        "## 分级分布",
        "",
        "| 等级 | 数量 |",
        "| --- | --- |",
    ]
    for _, g in GRADES:
        lines.append(f"| {g} | {a.grades.get(g, 0)} |")
    lines.append(f"| 未评分 | {a.grades.get('未评分', 0)} |")
    lines += ["", "## 最常收藏的主题", ""]
    _ranked(lines, a.most_collected, lambda t: f"{t.topic}（{t.total} 条）")
    lines += ["", "## 实践转化表现最好的主题", ""]
    _ranked(
        lines,
        a.best_converting,
        lambda t: f"{t.topic}（{t.practiced}/{t.total}，{t.practice_rate:.0%}）",
    )
    lines += ["", "## 收藏较多但实践较少的主题", ""]
    _ranked(
        lines,
        a.collected_not_practiced,
        lambda t: f"{t.topic}（{t.total} 条，已实践 {t.practiced}）",
    )
    lines += ["", "## 建议本周重点关注", ""]
    focus = a.focus_candidate
    if focus:
        lines.append(
            f"- {focus.topic}：有 {focus.high_value_open} 条高价值资料尚未实践。"
            "这只是数据提示，是否采纳由本人决定。"
        )
    else:
        lines.append("- 暂无高价值未实践资料。允许推荐 0 条。")
    lines.append("")
    return "\n".join(lines)
