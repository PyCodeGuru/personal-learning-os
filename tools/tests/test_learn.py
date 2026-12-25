from pathlib import Path
import tempfile
import unittest

import learn


class LearnTests(unittest.TestCase):
    url = "https://x.com/a/status/123"
    body = "# title\n" + "".join(f"## {s}\ntext\n" for s in learn.SECTIONS) + url

    def test_share(self):
        self.assertEqual(learn.source("https://twitter.com/a/status/123?s=1"), ("123", self.url))

    def test_bad_domain(self):
        with self.assertRaises(ValueError):
            learn.source("https://x.com.evil/a/status/123")

    def test_bad_source(self):
        with self.assertRaises(ValueError):
            learn.validate(self.body, "12")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        self.repo = root / "repo"
        self.repo.mkdir()
        learn.git(self.repo, "init", "-q")
        self.package = root / "package"
        self.package.mkdir()
        (self.package / "README.md").write_text("source\n> 抓取时间：2026-12-25T10:20:00+08:00")

    def stage(self, body=None, previous=None):
        return learn.stage(self.repo, "123", body or self.body, previous,
                           self.package, dict(date="2026-12-25", images=0))

    def test_no_overwrite(self):
        note = self.stage()
        note.write_text("manual")
        with self.assertRaises(ValueError):
            self.stage()

    def test_replay(self):
        note = self.stage()
        self.stage()
        self.assertEqual((note.parent / "README.md").read_text().count("123.md"), 1)
        self.assertIn("originals/123/README.md", note.read_text())

    def test_verify_missing_asset(self):
        (self.package / "README.md").write_text(
            "[原帖](https://x.com/a/status/123)\n![图](assets/a.jpg)\n"
            "> 抓取时间：2026-12-25T10:20:00+08:00")
        folder = self.stage().parent / "originals/123/assets"
        with self.assertRaises(FileNotFoundError):
            learn.verify_files(self.repo, "123")
        folder.mkdir()
        (folder / "a.jpg").write_bytes(b"fixture")
        self.assertEqual(learn.verify_files(self.repo, "123"), 1)

    def test_sync(self):
        note = self.stage()
        sha = learn.git(self.repo, "hash-object", str(note))
        self.stage(self.body + " updated", sha)
        self.assertIn("updated", note.read_text())

    def test_conflict(self):
        self.stage()
        with self.assertRaises(ValueError):
            self.stage(self.body + " updated", "old")

    def test_snapshot_conflict(self):
        self.stage()
        (self.package / "README.md").write_text("different")
        with self.assertRaises(ValueError):
            self.stage()

    def test_recent_and_month_boundary(self):
        homepage = self.repo / "README.md"
        homepage.write_text("intro\n<!-- recent:start -->\n<!-- recent:end -->\nfooter")
        folder = self.stage().parent
        (folder / "originals/123/recorded.txt").write_text("2026-12-25T03:48:30+00:00")
        for n in range(6):
            snapshot = folder / "originals" / str(n)
            snapshot.mkdir()
            (snapshot / "README.md").write_text(f"> 抓取时间：2026-12-31T16:0{n}:00+00:00")
            (folder / f"{n}.md").write_text(f"# lesson {n}")
        learn.refresh_index(self.repo)
        home = homepage.read_text()
        index = (folder / "README.md").read_text()
        self.assertEqual(home.count("[lesson "), 5)
        self.assertTrue(home.endswith("footer"))
        self.assertEqual(index.count("[lesson "), 6)
        self.assertIn("11:48", index)
        self.assertLess(index.index("2027 年 01 月"), index.index("2026 年 12 月"))
        self.assertLess(index.index("00:05"), index.index("00:00"))
