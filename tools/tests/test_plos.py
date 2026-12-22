import csv
import json
import tempfile
import unittest
from pathlib import Path

from plos import analyze, compare, quality
from plos.__main__ import main
from plos.records import load_records, normalize, normalize_url

ROOT = Path(__file__).resolve().parents[2]
SAMPLE = ROOT / "examples" / "sample-bookmarks.json"
FIXTURES = Path(__file__).parent / "fixtures"


def rec(i=1, **fields):
    return normalize(fields, i)


class RecordTests(unittest.TestCase):
    def test_value_score_is_clamped_sum_of_dimensions(self):
        r = rec(goal_fit=35, practicality=25, credibility=15, novelty=10, reusability=10, roi=-3)
        self.assertEqual(r.value_score, 30 + 25 + 15 + 10 + 10 + 0)
        self.assertEqual(r.grade, "S")

    def test_unscored_is_none_not_zero(self):
        self.assertIsNone(rec(goal_fit=20).value_score)
        self.assertIsNone(rec(value_score=95, scoring_status="暂定").value_score)
        self.assertIsNone(rec().grade)

    def test_grade_thresholds(self):
        for score, grade in [(90, "S"), (89, "A"), (80, "A"), (70, "B"), (60, "C"), (40, "D"), (39, "E")]:
            self.assertEqual(rec(value_score=score).grade, grade, score)

    def test_notion_property_names_are_aliased(self):
        r = rec(**{"Name": "T", "Source ID": "x1", "Value Score": "88", "Access Status": "全文可读", "Tags": "a, b"})
        self.assertEqual(r.get("title"), "T")
        self.assertEqual(r.get("source_id"), "x1")
        self.assertEqual(r.value_score, 88)
        self.assertEqual(r.get("tags"), ["a", "b"])

    def test_normalize_url(self):
        self.assertEqual(
            normalize_url("https://twitter.com/a/status/1?s=20&utm_source=x"),
            normalize_url("https://x.com/a/status/1/"),
        )
        self.assertNotEqual(normalize_url("https://e.com/p?id=1"), normalize_url("https://e.com/p?id=2"))

    def test_load_csv_export(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "export.csv"
            with path.open("w", encoding="utf-8-sig", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["Name", "Source ID", "Source URL", "Value Score"])
                w.writerow(["A", "1", "https://x.com/a/status/1", "81"])
            records = load_records(path)
        self.assertEqual(records[0].get("title"), "A")
        self.assertEqual(records[0].value_score, 81)


class AnalyzeTests(unittest.TestCase):
    def test_reading_to_completion_is_not_practice(self):
        self.assertFalse(analyze.is_practiced(rec(status="Completed", practice_minutes=0)))
        self.assertTrue(analyze.is_practiced(rec(status="Completed", practice_minutes=15)))

    def test_sample_report(self):
        a = analyze.analyze(load_records(SAMPLE))
        self.assertEqual(a.total, 20)
        self.assertEqual(a.grades["未评分"], 2)
        self.assertEqual(a.focus_candidate.topic, "Agent Testing")
        md = analyze.render_markdown(a)
        for heading in ["最常收藏的主题", "实践转化表现最好的主题", "收藏较多但实践较少的主题", "建议本周重点关注"]:
            self.assertIn(heading, md)

    def test_zero_recommendations_allowed(self):
        a = analyze.analyze([rec(value_score=50, category="X")])
        self.assertIsNone(a.focus_candidate)
        self.assertIn("允许推荐 0 条", analyze.render_markdown(a))


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.issues = quality.check(load_records(FIXTURES / "dirty-bookmarks.json"))
        self.codes = {i.code for i in self.issues}

    def test_detects_every_problem_class(self):
        self.assertEqual(self.codes, set(quality.CHECKS))

    def test_duplicate_source_id_groups_both_records(self):
        dup = next(i for i in self.issues if i.code == "duplicate_source_id")
        self.assertEqual(len(dup.records), 2)

    def test_same_id_same_url_not_double_reported_as_suspected(self):
        suspected = [i for i in self.issues if i.code == "suspected_duplicate_url"]
        self.assertEqual(len(suspected), 1)

    def test_sample_is_clean(self):
        self.assertEqual(quality.check(load_records(SAMPLE)), [])

    def test_strict_exit_code(self):
        self.assertEqual(main(["quality", str(SAMPLE), "--strict", "-o", "/dev/null"]), 0)
        self.assertEqual(main(["quality", str(FIXTURES / "dirty-bookmarks.json"), "--strict", "-o", "/dev/null"]), 1)
        self.assertEqual(main(["quality", str(FIXTURES / "dirty-bookmarks.json"), "-o", "/dev/null"]), 0)

    def test_json_output(self):
        payload = json.loads(quality.render_json(self.issues, 9))
        self.assertEqual(payload["total"], 9)
        self.assertTrue(payload["issues"])

    def test_checker_does_not_mutate_input(self):
        records = load_records(FIXTURES / "dirty-bookmarks.json")
        before = [dict(r.data) for r in records]
        quality.check(records)
        self.assertEqual(before, [dict(r.data) for r in records])


class CompareTests(unittest.TestCase):
    def test_disagreements(self):
        c = compare.Comparison(compare.parse_ids("A, B，C"), compare.parse_ids("A,C,D"))
        self.assertEqual(c.agreed, ["A", "C"])
        self.assertEqual(c.missed_by_ai, ["B"])
        self.assertEqual(c.extra_from_ai, ["D"])
        self.assertAlmostEqual(c.hit_rate, 2 / 3)
        self.assertIn("原因 ____", compare.render_markdown(c))


if __name__ == "__main__":
    unittest.main()
