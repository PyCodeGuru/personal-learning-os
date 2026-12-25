"""Local X capture and version-checked GitHub mirror. Notion is handled by the agent."""
import argparse
from datetime import datetime, timedelta, timezone
from itertools import groupby
import sys
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path.home() / ".local/share/learning-os"
REPO = "PyCodeGuru/personal-learning-os"
SECTIONS = ("核心观点", "底层原理", "借鉴经验", "个人应用", "最小实践", "局限与风险", "原始来源")


def source(url):
    match = re.fullmatch(
        r"https://(?:(?:www|mobile)\.)?(?:x\.com|twitter\.com)/"
        r"([A-Za-z0-9_]{1,15}/status|i/web/status|i/article)/([1-9][0-9]{0,19})"
        r"(?:/(?:photo|video)/[0-9]+)?/?(?:[?#].*)?", url)
    if not match:
        raise ValueError("需要单条 X 帖子或文章的 HTTPS 链接")
    path, key = match.groups()
    return key, f"https://x.com/{path}/{key}"


def capture(folder, url, refresh=False):
    # A failed extraction may leave partial files. Only reuse completed conversions.
    pointer = folder / "capture.txt"
    if not refresh and pointer.exists() and Path(pointer.read_text()).is_file():
        return pointer.read_text()
    out = tempfile.mkdtemp(dir=folder)
    subprocess.run([ROOT.parent / "x2doc/.venv/bin/x2doc", url, "--out", out,
                    "--format", "md", "--images", "local"], check=True, timeout=240)
    note, = Path(out).rglob("index.md")
    pointer.write_text(str(note))
    return str(note)


def validate(body, key):
    if not body.startswith("# ") or not re.search(
            rf"https://x\.com/(?:\w+/status|i/web/status|i/article)/{key}\b", body):
        raise ValueError("缺标题或对应来源")
    for title in SECTIONS:
        if not re.search(rf"^## {title}\n\s*[^#\s]", body, re.M):
            raise ValueError("缺少内容 " + title)
    if len(body) > 12000 or re.search(
            r"(?i)!\[|/Users/|cadence\.com|github_pat_|ghp_|sk-[a-z0-9]{16}|Bearer\s+\S+", body):
        raise ValueError("请检查全文、附件及敏感信息")


def git(directory, *args):
    return subprocess.run(["git", *args], cwd=directory, check=True, timeout=150,
                          stdout=subprocess.PIPE).stdout.decode().strip()


def refresh_index(root):
    folder = root / "knowledge/x"
    entries = []
    # Rebuild from the saved captures so edits never change the original order.
    for file in (folder / "originals").glob("*/README.md"):
        key = file.parent.name
        if not key.isdigit():
            continue
        raw = file.read_text()
        stamp = raw.rsplit("> 抓取时间：", 1)[-1].strip()
        recorded = file.parent / "recorded.txt"
        if recorded.is_file():
            stamp = recorded.read_text().strip()
        when = datetime.fromisoformat(stamp).astimezone(timezone(timedelta(hours=8)))
        title = (folder / f"{key}.md").read_text().splitlines()[0][2:]
        title = title.translate(str.maketrans("|[]<>", "｜［］＜＞"))
        count = len(re.findall(r"!\[.*?\]\(assets/", raw))
        entries.append((when, key, title, count))
    entries.sort(reverse=True)

    def row(entry, prefix="", fmt="%H:%M"):
        when, key, title, count = entry
        label = f"原文 · {count} 图" if count else "原文"
        return (f"| {when:{fmt}} | [{title}]({prefix}{key}.md) | "
                f"[{label}]({prefix}originals/{key}/README.md) |")

    table = "| 收录时间 | 学习笔记 | 图文存档 |\n| --- | --- | --- |"
    lines = ["# 学习记录", "", "[学习中心](../../README.md)　·　[实践实验](../../experiments/)", "",
             f"共 **{len(entries)}** 篇　·　按北京时间收录，最新在前"]
    for month, group in groupby(entries, lambda e: e[0].strftime("%Y 年 %m 月")):
        lines.extend(["", f"## {month}"])
        for day, items in groupby(group, lambda e: e[0].day):
            lines.extend(["", f"### {day:02d} 日", "", table])
            lines.extend(row(item) for item in items)
    (folder / "README.md").write_text("\n".join(lines) + "\n")
    home = root / "README.md"
    if home.exists():
        text = home.read_text()
        start, end = "<!-- recent:start -->", "<!-- recent:end -->"
        if text.count(start) != 1 or text.count(end) != 1 or text.index(start) >= text.index(end):
            raise ValueError("首页自动更新区域缺失")
        latest = ["## 最近收录", "", table]
        latest.extend(row(item, "knowledge/x/", "%Y-%m-%d %H:%M") for item in entries[:5])
        home.write_text(text.split(start)[0] + start + "\n" + "\n".join(latest)
                        + "\n" + end + text.split(end)[1])


def stage(root, key, body, previous, package, meta):
    # Only use a disposable checkout. Keep manual remote edits intact.
    folder = root / "knowledge/x"
    note = folder / f"{key}.md"
    snapshot = folder / "originals" / key
    index = folder / "README.md"
    for path in (index, note, snapshot):
        if path.resolve() != path:
            raise ValueError("unexpected symlink in archive")
    title, rest = body.split("\n", 1)
    link = f"[阅读原文与配图](originals/{key}/README.md) · [学习目录](README.md)"
    rendered = f"{title}\n\n{link}\n{rest}"
    if note.exists():
        if note.read_text() != rendered and (
                not previous or git(root, "hash-object", str(note)) != previous):
            raise ValueError("笔记冲突，请核对 GitHub 和 Notion")
    elif previous:
        raise ValueError("远端笔记已移除")
    for src in package.rglob("*"):
        if not src.is_file():
            continue
        target = snapshot / src.relative_to(package)
        if target.resolve() != target or (target.exists() and target.read_bytes() != src.read_bytes()):
            raise ValueError("原文版本冲突，保留旧版")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(src.read_bytes())
    note.write_text(rendered)
    # A cached article can predate the learning session by months.
    recorded = snapshot / "recorded.txt"
    if not recorded.exists() and not previous:
        recorded.write_text(datetime.now(timezone.utc).isoformat() + "\n")
    refresh_index(root)
    if (root / "README.md").exists():
        git(root, "add", "--", "README.md")
    git(root, "add", "--", str(snapshot), str(note), str(index))
    return note


def publish(key, body, raw, previous=None):
    validate(body, key)
    origin = f"https://github.com/{REPO}.git"
    private = subprocess.check_output(["gh", "api", f"repos/{REPO}", "--jq", ".private"],
                                      text=True, timeout=60).strip()
    if private != "true":
        raise ValueError("仅允许发布至私有学习仓库")
    with tempfile.TemporaryDirectory() as tmp:
        package = Path(tmp).resolve() / "package"
        script = ROOT.parent / "x2doc/scripts/github_snapshot.py"
        meta = json.loads(subprocess.check_output([sys.executable, script, raw, key, package]))
        for attempt in range(3):
            root = package.parent / str(attempt)
            try:
                git(package.parent, "clone", "-q", "--depth=1", "-b", "main", origin, str(root))
                note = stage(root, key, body, previous, package, meta)
                if git(root, "diff", "--cached", "--name-only"):
                    git(root, "commit", "-qm", f"学习记录 · {body.splitlines()[0][2:80]}")
                    git(root, "push", "-q", "origin", "HEAD:main")
                # Verify the exact committed tree reached GitHub, including every asset.
                if git(root, "ls-remote", "origin", "refs/heads/main").split()[0] == git(root, "rev-parse", "HEAD"):
                    return git(root, "hash-object", str(note)), meta
            except subprocess.SubprocessError:
                if attempt == 2:
                    raise
            time.sleep(attempt + 1)
    raise RuntimeError("GitHub 版本未核验，请重试")


def verify_files(root, key):
    folder = root / "knowledge/x"
    note = (folder / f"{key}.md").read_text()
    validate(note, key)
    archive = folder / "originals" / key
    raw = (archive / "README.md").read_text()
    refs = re.findall(r"!\[.*?\]\(([^)]+)\)", raw)
    if not re.search(rf"https://x\.com/[\w/]+/{key}\)", raw):
        raise ValueError("原文来源不匹配")
    for ref in refs:
        if not re.fullmatch(r"assets/[\w.-]+", ref) or not (archive / ref).stat().st_size:
            raise ValueError("图片未归档")
    index = (folder / "README.md").read_text()
    if index.count(f"]({key}.md)") != 1 or f"](originals/{key}/README.md)" not in index:
        raise ValueError("日期目录缺失或重复")
    return len(refs)


def verify_remote(key):
    # Read all files from a single main revision, independent of local state.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        git(root, "clone", "-q", "--depth=1", "-b", "main",
            f"https://github.com/{REPO}.git", ".")
        count = verify_files(root, key)
        base = f"https://github.com/{REPO}/blob/main/knowledge/x"
        return dict(status="verified", images=count, github=f"{base}/{key}.md",
                    original=f"{base}/originals/{key}/README.md", revision=git(root, "rev-parse", "HEAD"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "publish", "status", "sync", "verify"])
    parser.add_argument("url")
    parser.add_argument("--page")
    parser.add_argument("--refresh", action="store_true", help="重新抓取未完成的图文归档")
    args = parser.parse_args()
    key, url = source(args.url)
    if args.action == "verify":
        print(json.dumps(verify_remote(key)))
        return
    folder = CACHE / key
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = folder / "state.json"
    note = folder / "note.md"
    state = json.loads(path.read_text()) if path.exists() else dict(id=key, url=url, draft=str(note))

    def save():
        with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False) as tmp:
            json.dump(state, tmp, ensure_ascii=False)
        Path(tmp.name).replace(path)

    if args.action == "prepare" and not state.get("original"):
        state["raw"] = capture(folder, url, args.refresh)
        if state.get("github"):
            state["status"] = "pending"
        save()
    if args.action in ("publish", "sync"):
        previous = state.get("sha") if args.action == "sync" else None
        if args.action == "sync" and not previous:
            parser.error("请先回读并核验首次发布版本")
        page = args.page or state.get("notion", "")
        if not re.fullmatch(r"https://app\.notion\.com/p/[0-9a-f]{32}", page):
            parser.error("需要已回读的 Notion 卡片 URL")
        if state.get("notion", page) != page:
            parser.error("该来源已关联不同卡片")
        state.update(notion=page, status="pending")
        save()
        if not state.get("raw") or not Path(state["raw"]).is_file():
            state["raw"] = capture(folder, url)
            save()
        state["sha"], meta = publish(key, note.read_text(), state["raw"], previous)
        base = f"https://github.com/{REPO}/blob/main/knowledge/x"
        state.update(github=f"{base}/{key}.md", original=f"{base}/originals/{key}/README.md",
                     images=meta["images"], index=f"{base}/README.md")
        state.update(status="verified")
        save()
    print(json.dumps(state, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc))
