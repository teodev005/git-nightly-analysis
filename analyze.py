import argparse
import csv
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter
from uuid import uuid4


VERSION = "0.1.1"
LOCAL_TZ = timezone(timedelta(hours=7))
METRICS = ("commits", "authors", "files_changed", "lines_added", "lines_deleted")


def git(path, *args):
    return subprocess.run(
        ["git", "-C", str(path), *args], check=True,
        capture_output=True, text=True, timeout=30,
    ).stdout.strip()


def analyze(path, ref, day):
    from pydriller import Repository

    if git(path, "rev-parse", "--is-shallow-repository") == "true":
        raise ValueError("Shallow Git history")
    head = git(path, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")
    counts = dict.fromkeys(METRICS, 0)
    authors = set()
    for commit in Repository(str(path), only_in_branch=head, only_no_merge=True).traverse_commits():
        if commit.committer_date.astimezone(LOCAL_TZ).date() != day:
            continue
        counts["commits"] += 1
        authors.add(commit.author.email.strip().casefold() or commit.author.name.strip())
        counts["files_changed"] += commit.files
        counts["lines_added"] += commit.insertions
        counts["lines_deleted"] += commit.deletions
    counts["authors"] = len(authors)
    return {"ref": ref, "commit_sha": head, **counts}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run(config, output, day):
    sources = json.loads(config.read_text(encoding="utf-8"))["sources"]
    if not isinstance(sources, list) or not sources:
        raise ValueError("sources must be a non-empty list")
    seen = set()
    for source in sources:
        group, repository = source["group"], source["repository"]
        if not all(re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", value) for value in (group, repository)):
            raise ValueError("Invalid group or repository identifier")
        if (group, repository) in seen:
            raise ValueError("Duplicate group and repository")
        seen.add((group, repository))

    run_id = uuid4().hex
    run_dir = output / day.isoformat() / run_id
    run_dir.mkdir(parents=True)
    failed = False
    for source in sources:
        group, repository = source["group"], source["repository"]
        entry = run_dir / group / repository
        entry.mkdir(parents=True)
        started = datetime.now(timezone.utc)
        timer = perf_counter()
        report = None
        try:
            path = (config.parent / source["path"]).resolve()
            report = {
                "day": day.isoformat(),
                "group": group,
                "repository": repository,
                "version": VERSION,
                **analyze(path, source.get("ref", "HEAD"), day),
            }
            staging = entry / ".staging"
            staging.mkdir()
            write_json(staging / "report.json", report)
            with (staging / "report.csv").open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(report))
                writer.writeheader()
                writer.writerow(report)
            staging.rename(entry / "reports")
            status, error = "success", None
        except Exception as exc:
            failed = True
            status, error = "failed", type(exc).__name__
        write_json(entry / "audit.json", {
            "run_id": run_id,
            "day": day.isoformat(),
            "started_at": started.isoformat(),
            "finished_at": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": round(perf_counter() - timer, 6),
            "group": group,
            "repository": repository,
            "version": VERSION,
            "status": status,
            "error_type": error,
            "commit_sha": report["commit_sha"] if report else None,
            "report_dir": "reports" if status == "success" else None,
        })
        print(f"{group}/{repository} {status}" + (f" ({error})" if error else ""))
    print(run_dir)
    return int(failed)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--output", default=Path("output"), type=Path)
    parser.add_argument("--date", type=date.fromisoformat,
                        default=datetime.now(LOCAL_TZ).date() - timedelta(days=1))
    args = parser.parse_args()
    try:
        return run(args.config, args.output, args.date)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        print(f"Batch setup or output failed ({type(exc).__name__})", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
