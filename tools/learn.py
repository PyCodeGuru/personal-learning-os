"""Local X capture and version-checked GitHub mirror. Notion is handled by the agent."""
import argparse
import base64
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


def capture(folder, url):
    # A failed extraction may leave partial files. Only reuse completed conversions.
    pointer = folder / "capture.txt"
    if pointer.exists() and Path(pointer.read_text()).is_file():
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


def gh(*args, data=None):
    return subprocess.run(["gh", "api", *args], input=data, text=True,
                          capture_output=True, timeout=60)


def publish(key, body, previous=None):
    validate(body, key)
    name = f"knowledge/x/{key}.md"
    endpoint = f"repos/{REPO}/contents/{name}"
    encoded = base64.b64encode(body.encode()).decode()
    # Update only the exact version verified by a previous publish.
    for attempt in range(4):
        try:
            read = gh(endpoint + "?ref=main")
            payload = dict(message=f"Learn from X {key}", content=encoded, branch="main")
            if not read.returncode:
                remote = json.loads(read.stdout)
                if base64.b64decode(remote["content"]) == body.encode():
                    return f"https://github.com/{REPO}/blob/main/{name}", remote["sha"]
                if not previous or remote.get("sha") != previous:
                    raise ValueError("已有不同版本，保留远端并检查 Notion")
                payload["sha"] = previous
            elif "HTTP 404" not in read.stderr or previous:
                time.sleep(attempt + 1)
                continue
            if attempt < 3:
                gh(endpoint, "--method", "PUT", "--input", "-", data=json.dumps(payload))
        except subprocess.TimeoutExpired:
            pass
        time.sleep(attempt + 1)
    raise RuntimeError("GitHub 未验证，重跑 publish 可续传")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "publish", "status", "sync"])
    parser.add_argument("url")
    parser.add_argument("--page")
    args = parser.parse_args()
    key, url = source(args.url)
    folder = CACHE / key
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = folder / "state.json"
    note = folder / "note.md"
    state = json.loads(path.read_text()) if path.exists() else dict(id=key, url=url, draft=str(note))

    def save():
        with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False) as tmp:
            json.dump(state, tmp, ensure_ascii=False)
        Path(tmp.name).replace(path)

    if args.action == "prepare" and not state.get("github"):
        state["raw"] = capture(folder, url)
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
        state["github"], state["sha"] = publish(key, note.read_text(), previous)
        state.update(status="verified")
        save()
    print(json.dumps(state, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc))
