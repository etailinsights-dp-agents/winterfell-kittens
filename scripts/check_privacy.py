#!/usr/bin/env python3
"""Fails if the repo holds a line that names a buyer.

The Wix site labels a placed kitten with the buyer's first name, last initial and
often a town, written after the status and a dash. This repo is public, so no
such label may ever be committed: not in a page, a data file, a backup or a test.

  python3 scripts/check_privacy.py

It reads every file git tracks, looking inside .gz files too. A hit is reported
as file and line number only, because the output of a public workflow is public.

The labels are free text, so this check is a safety net and not a proof. Text
from the Wix site still gets read by a person before it is committed.
"""

from __future__ import annotations

import gzip
import re
import subprocess
import sys
from pathlib import Path

from site_config import ROOT

_GAP = r"(?:\s|&nbsp;|\u00a0|\u200b)*"
_DASH = r"[-\u2013\u2014]"
# The word "Reserved", a dash and a capitalized word: the status the site puts in front of a buyer.
_RESERVED = rf"\b(?i:reserved){_GAP}{_DASH}{_GAP}[A-Z][a-z]"
# The other statuses count only when a second dash follows, so that a Wix page title made
# of a status, a dash and a litter name is not taken for a buyer.
_OTHER = rf"\b(?i:sold|pending|adopted){_GAP}{_DASH}{_GAP}[^-\u2013\u2014\n<>\"]{{1,60}}?{_GAP}{_DASH}{_GAP}[A-Z][a-z]"
BUYER_LABEL = re.compile(f"{_RESERVED}|{_OTHER}")

# Folders that are never part of the repo, for a copy of the tree without git.
_UNTRACKED = {".git", "_site", "_site-production", "_reports", "vendor", ".bundle", ".jekyll-cache",
              "__pycache__", ".pytest_cache", "node_modules"}


def repo_files(root: Path) -> list[Path]:
    """Every file git tracks, or every file in the tree where there is no git."""
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True)
    if listed.returncode == 0:
        return [root / name for name in listed.stdout.decode("utf-8").split("\0") if name]
    private = root / "site-backup" / "snapshot"
    return [file for file in sorted(root.rglob("*"))
            if file.is_file() and not _UNTRACKED.intersection(file.relative_to(root).parts) and private not in file.parents]


def buyer_lines(text: str) -> list[int]:
    """The numbers of the lines that carry a buyer label."""
    return [number for number, line in enumerate(text.splitlines(), start=1) if BUYER_LABEL.search(line)]


def check(files: list[Path], root: Path) -> list[str]:
    problems = []
    for file in files:
        if not file.is_file():
            continue
        data = file.read_bytes()
        if file.suffix == ".gz":
            try:
                data = gzip.decompress(data)
            except OSError:
                continue
        if b"\0" in data[:8192]:
            continue  # a binary file, such as a photo
        lines = buyer_lines(data.decode("utf-8", errors="replace"))
        if lines:
            shown = ", ".join(str(number) for number in lines[:5]) + (" and more" if len(lines) > 5 else "")
            where = "line" if len(lines) == 1 else "lines"
            problems.append(f"{file.relative_to(root).as_posix()}: a buyer is named on {where} {shown}.")
    return problems


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[0]).resolve() if argv else ROOT
    files = repo_files(root)
    problems = check(files, root)
    for problem in problems:
        print(problem)
    print(f"Privacy check: {len(files)} files read, "
          + ("no buyer is named." if not problems else f"buyers are named in {len(problems)} of them."))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
