"""Create controlled Git histories for correctness checks or benchmarks."""
import argparse
from datetime import date
import json
import os
from pathlib import Path
import subprocess


def git(repo, *args, **metadata):
    subprocess.run(["git", "-C", str(repo), *args], check=True,
                   stdout=subprocess.DEVNULL, env={**os.environ, **metadata})


def commit(repo, text, stamp, author):
    git(repo, "-c", "core.hooksPath=.no-hooks", "-c", "commit.gpgsign=false",
        "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", text, GIT_AUTHOR_NAME=author,
        GIT_AUTHOR_EMAIL=f"{author}@example.invalid",
        GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)


def create_fixture(root, day, commits, groups):
    root.mkdir(parents=True)
    sources = []
    for index in range(1, groups + 1):
        repo = root / f"repo-{index}"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        for number in range(commits):
            filename = repo / "sample.txt"
            with filename.open("a", encoding="utf-8", newline="\n") as stream:
                stream.write(f"line {number + 1}\n")
            git(repo, "-c", "core.autocrlf=false", "add", "sample.txt")
            commit(repo, f"Fixture {number + 1}", f"{day}T12:00:00+07:00",
                   "alice" if number % 2 == 0 else "bob")
        sources.append({"group": f"group-{index}", "repository": "demo", "path": repo.name,
                        "ref": "refs/heads/main"})
    (root / "sources.json").write_text(json.dumps({"sources": sources}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("fixture"))
    parser.add_argument("--date", type=date.fromisoformat, default=date(2026, 12, 6))
    parser.add_argument("--commits", type=int, default=3)
    parser.add_argument("--groups", type=int, default=2)
    args = parser.parse_args()
    if args.commits < 1 or args.groups < 1:
        parser.error("commits and groups must both be positive")
    create_fixture(args.root, args.date, args.commits, args.groups)
