import csv
import json
import unittest
from datetime import date
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import analyze
from demo import commit, git

DAY = date(2026, 12, 6)


class BatchTests(unittest.TestCase):
    def test_reports_partial_failure_and_repeat(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "sources.json"
            config.write_text(
                json.dumps(
                    {
                        "sources": [
                            {"group": "good", "repository": "demo", "path": "good"},
                            {"group": "bad", "repository": "demo", "path": "bad"},
                            {"group": "empty", "repository": "demo", "path": "empty"},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            def fixture_result(path, ref, day):
                self.assertEqual(day, DAY)
                if path.name == "bad":
                    raise ValueError("secret-like detail")
                values = (3, 2, 3, 3, 0) if path.name == "good" else (0, 0, 0, 0, 0)
                return {
                    "ref": ref,
                    "commit_sha": "a" * 40,
                    **dict(zip(analyze.METRICS, values)),
                }

            output = root / "output"
            with patch.object(analyze, "analyze", side_effect=fixture_result):
                self.assertEqual(analyze.run(config, output, DAY), 1)
                self.assertEqual(analyze.run(config, output, DAY), 1)

            runs = sorted((output / str(DAY)).iterdir())
            self.assertEqual(len(runs), 2)
            previous = None
            for run in runs:
                good = run / "good" / "demo"
                bad = run / "bad" / "demo"
                empty = run / "empty" / "demo"
                report = (good / "reports" / "report.json").read_bytes()
                if previous is not None:
                    self.assertEqual(report, previous)
                previous = report
                audit = json.loads((good / "audit.json").read_text())
                self.assertEqual(
                    (audit["run_id"], audit["status"]), (run.name, "success")
                )
                with (good / "reports" / "report.csv").open(
                    newline="", encoding="utf-8"
                ) as stream:
                    self.assertEqual(next(csv.DictReader(stream))["commits"], "3")
                empty_report = json.loads(
                    (empty / "reports" / "report.json").read_text()
                )
                self.assertEqual(
                    [empty_report[key] for key in analyze.METRICS], [0] * 5
                )
                error_audit = (bad / "audit.json").read_text()
                self.assertEqual(json.loads(error_audit)["status"], "failed")
                self.assertNotIn("secret-like detail", error_audit)
                self.assertFalse((bad / "reports").exists())


@unittest.skipUnless(
    find_spec("pydriller"), "PyDriller is required for the integration test"
)
class GitIntegrationTests(unittest.TestCase):
    def test_committer_day_and_deleted_line(self):
        with TemporaryDirectory() as directory:
            repo = Path(directory)
            git(repo, "init", "-q", "-b", "main")
            sample = repo / "sample.txt"
            sample.write_bytes(b"first\nsecond\n")
            git(repo, "add", "sample.txt")
            commit(repo, "Previous day", "2026-12-05T16:59:59+00:00", "alice")
            sample.write_bytes(b"first\n")
            git(repo, "add", "sample.txt")
            commit(repo, "Target day", "2026-12-05T17:00:00+00:00", "bob")

            git(repo, "checkout", "-qb", "topic")
            (repo / "topic.txt").write_bytes(b"topic\n")
            git(repo, "add", "topic.txt")
            commit(repo, "Topic commit", "2026-12-06T12:00:01+07:00", "alice")
            git(repo, "checkout", "-q", "main")
            git(
                repo,
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "-c",
                "commit.gpgsign=false",
                "merge",
                "--no-ff",
                "-qm",
                "Merge topic",
                "topic",
                GIT_AUTHOR_DATE="2026-12-06T12:00:02+07:00",
                GIT_COMMITTER_DATE="2026-12-06T12:00:02+07:00",
            )

            result = analyze.analyze(repo, "refs/heads/main", DAY)
            self.assertEqual([result[key] for key in analyze.METRICS], [2, 2, 2, 1, 1])
            self.assertEqual(
                analyze.analyze(repo, result["commit_sha"], DAY)["commits"], 2
            )
            empty = analyze.analyze(repo, result["commit_sha"], date(2026, 12, 7))
            self.assertEqual([empty[key] for key in analyze.METRICS], [0] * 5)

    def test_counts_same_file_once_per_commit(self):
        from demo import create_fixture

        with TemporaryDirectory() as temp_dir:
            fixture_dir = Path(temp_dir) / "fixture"
            create_fixture(fixture_dir, DAY, commits=2, groups=1)

            result = analyze.analyze(fixture_dir / "repo-1", "refs/heads/main", DAY)

            self.assertEqual(result["commits"], 2)
            self.assertEqual(result["files_changed"], 2)
            self.assertEqual(result["lines_added"], 2)


if __name__ == "__main__":
    unittest.main()
