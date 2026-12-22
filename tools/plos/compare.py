"""Experiment 002: compare my Top-N picks with the AI's Top-N picks.

The interesting output is not the overlap score but the disagreements:
why did the AI miss mine, and why did it recommend ones I skipped?
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Comparison:
    mine: list[str]
    ai: list[str]

    @property
    def agreed(self) -> list[str]:
        return [x for x in self.mine if x in self.ai]

    @property
    def missed_by_ai(self) -> list[str]:
        return [x for x in self.mine if x not in self.ai]

    @property
    def extra_from_ai(self) -> list[str]:
        return [x for x in self.ai if x not in self.mine]

    @property
    def hit_rate(self) -> float:
        """Share of my picks the AI also picked (推荐有用率的近似值)."""
        return len(self.agreed) / len(self.mine) if self.mine else 0.0


def parse_ids(text: str) -> list[str]:
    seen: list[str] = []
    for part in text.replace("，", ",").split(","):
        item = part.strip()
        if item and item not in seen:
            seen.append(item)
    return seen


def render_markdown(c: Comparison, titles: dict[str, str] | None = None) -> str:
    titles = titles or {}
    name = lambda x: f"{x} {titles[x]}" if x in titles else x  # noqa: E731
    lines = [
        "# 实验 002 对比结果",
        "",
        f"- 我的选择：{', '.join(c.mine) or '—'}",
        f"- AI 的选择：{', '.join(c.ai) or '—'}",
        f"- 一致率：{len(c.agreed)}/{len(c.mine)}（{c.hit_rate:.0%}）",
        "",
        "## 双方都选了",
        "",
        *([f"- {name(x)}" for x in c.agreed] or ["- 无"]),
        "",
        "## AI 漏掉的（为什么漏掉？配置里缺了什么背景？）",
        "",
        *([f"- {name(x)}：原因 ____" for x in c.missed_by_ai] or ["- 无"]),
        "",
        "## AI 多推荐的（为什么推荐？我是否已经掌握？）",
        "",
        *([f"- {name(x)}：原因 ____" for x in c.extra_from_ai] or ["- 无"]),
        "",
    ]
    return "\n".join(lines)
