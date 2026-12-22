"""CLI entry point: ``python -m plos <command>`` (run from ``tools/``)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, analyze, compare, quality
from .records import load_records


def _write(text: str, out: str | None) -> None:
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"已写入 {out}", file=sys.stderr)
    else:
        sys.stdout.write(text)


def cmd_analyze(args: argparse.Namespace) -> int:
    records = load_records(args.input)
    _write(analyze.render_markdown(analyze.analyze(records), args.input), args.out)
    return 0


def cmd_quality(args: argparse.Namespace) -> int:
    records = load_records(args.input)
    issues = quality.check(records)
    if args.format == "json":
        text = quality.render_json(issues, len(records)) + "\n"
    else:
        text = quality.render_markdown(issues, len(records), args.input)
    _write(text, args.out)
    return 1 if args.strict and quality.has_errors(issues) else 0


def cmd_compare(args: argparse.Namespace) -> int:
    titles: dict[str, str] = {}
    if args.input:
        for r in load_records(args.input):
            sid = r.get("source_id")
            if sid:
                titles[str(sid)] = r.get("title") or ""
    c = compare.Comparison(compare.parse_ids(args.mine), compare.parse_ids(args.ai))
    _write(compare.render_markdown(c, titles), args.out)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="plos", description="Personal Learning OS 工具")
    p.add_argument("--version", action="version", version=f"plos {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("analyze", help="项目 A：个人收藏分析报告")
    a.add_argument("input", help="Resource Inbox 导出（.json 或 .csv）")
    a.add_argument("-o", "--out", help="输出 Markdown 路径（默认打印）")
    a.set_defaults(func=cmd_analyze)

    q = sub.add_parser("quality", help="只读数据质量检查")
    q.add_argument("input", help="Resource Inbox 导出（.json 或 .csv）")
    q.add_argument("-o", "--out", help="输出路径（默认打印）")
    q.add_argument("--format", choices=["md", "json"], default="md")
    q.add_argument("--strict", action="store_true", help="发现错误级问题时返回非零退出码")
    q.set_defaults(func=cmd_quality)

    c = sub.add_parser("compare", help="实验 002：我的 Top N 与 AI 的 Top N 对比")
    c.add_argument("--mine", required=True, help="我的选择，逗号分隔 Source ID")
    c.add_argument("--ai", required=True, help="AI 的选择，逗号分隔 Source ID")
    c.add_argument("--input", help="可选：样本文件，用于显示标题")
    c.add_argument("-o", "--out", help="输出 Markdown 路径（默认打印）")
    c.set_defaults(func=cmd_compare)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
