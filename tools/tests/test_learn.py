import base64
import json
import unittest
from unittest.mock import patch
from subprocess import CompletedProcess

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

    @patch("learn.gh")
    def test_no_overwrite(self, gh):
        gh.return_value = CompletedProcess([], 0, '{"content":"YQ=="}')
        with self.assertRaises(ValueError):
            learn.publish("123", self.body)
        self.assertEqual(gh.call_count, 1)

    @patch("learn.time.sleep")
    @patch("learn.gh")
    def test_retry_after_lost_response(self, gh, sleep):
        remote = json.dumps({"content": base64.b64encode(self.body.encode()).decode(), "sha": "new"})
        gh.side_effect = [CompletedProcess([], 1, "", "HTTP 404"),
                          CompletedProcess([], 1), CompletedProcess([], 0, remote)]
        self.assertTrue(learn.publish("123", self.body)[0].endswith("/123.md"))
        self.assertEqual(gh.call_count, 3)

    @patch("learn.time.sleep")
    @patch("learn.gh")
    def test_sync(self, gh, sleep):
        remote = json.dumps({"content": base64.b64encode(self.body.encode()).decode(), "sha": "new"})
        gh.side_effect = [CompletedProcess([], 0, '{"content":"YQ==","sha":"old"}'),
                          CompletedProcess([], 0), CompletedProcess([], 0, remote)]
        self.assertEqual(learn.publish("123", self.body, "old")[1], "new")
        self.assertEqual(json.loads(gh.call_args_list[1].kwargs["data"])["sha"], "old")

    @patch("learn.gh")
    def test_conflict(self, gh):
        gh.return_value = CompletedProcess([], 0, '{"content":"YQ==","sha":"changed"}')
        with self.assertRaises(ValueError):
            learn.publish("123", self.body, "old")
        self.assertEqual(gh.call_count, 1)
