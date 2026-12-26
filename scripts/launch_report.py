#!/usr/bin/env python3
"""Says what still stands between this repo and a site that may go live.

It runs the production build. That build stops while a kept page is unbuilt, a
fact is unconfirmed or a photo is still to come, and lists each blocker. This
script turns the list into a short report for the pull request.

  python3 scripts/launch_report.py            report only, exit status 0 while blockers are the only problem
  python3 scripts/launch_report.py --strict   also fail while any blocker remains (used at cutover)

A production build that fails for any other reason always gives exit status 1.
"""

from __future__ import annotations

import argparse
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

import build_photos
from check_urls import check_built
from site_config import ROOT, load_legacy, load_settings

_COLOR = re.compile(r"\x1b\[[0-9;]*m")


def count(number: int, noun: str) -> str:
    return f"{number} {noun}" if number == 1 else f"{number} {noun}s"

_BLOCKER = re.compile(r"^\s*Launch blocker:\s+(.*\S)\s*$")
_PHOTOS = re.compile(r"^Photo to come: (\d+) ")


def production_build(root: Path, destination: Path) -> tuple[int, str]:
    command = shlex.split(os.environ.get("JEKYLL", "bundle exec jekyll")) + [
        "build", "--source", str(root), "--destination", str(destination),
        "--config", str(root / "_config.yml"), "--disable-disk-cache",
    ]
    # Bundler looks for the Gemfile in the working folder. A copy of the site's source
    # that has none is built with this repo's gems.
    home = root if (root / "Gemfile").exists() else ROOT
    process = subprocess.run(command, cwd=home, capture_output=True, text=True, timeout=600,
                             env={**os.environ, "JEKYLL_ENV": "production"})
    return process.returncode, _COLOR.sub("", process.stdout + process.stderr)


def report(root: Path) -> tuple[str, str]:
    """Returns (state, markdown). State is "ready", "blocked" or "broken"."""
    lines = ["## Launch readiness", ""]
    # The build needs the sized copies of her photos, as scripts/build.sh makes them.
    photo_problems, _ = build_photos.build(root)
    if photo_problems:
        lines.append(f"**Broken.** {count(len(photo_problems), 'photo problem')} must be fixed before the site can be built.")
        lines += [""] + [f"- {problem}" for problem in photo_problems]
        return "broken", "\n".join(lines) + "\n"
    with tempfile.TemporaryDirectory() as scratch:
        site = Path(scratch) / "site"
        status, log = production_build(root, site)
        blockers = [match.group(1) for match in map(_BLOCKER.match, log.splitlines()) if match]
        blockers = [blocker for blocker in blockers if not blocker.startswith("The site was not built")]

        if status == 0:
            problems = check_built(site, load_settings(root), load_legacy(root)).problems
            if not problems:
                lines.append("**Ready.** The production build succeeds and every address checks out.")
                return "ready", "\n".join(lines) + "\n"
            lines.append(f"**Broken.** The production build succeeds, but the URL check finds {count(len(problems), 'problem')}.")
            lines += [""] + [f"- {problem}" for problem in problems]
            return "broken", "\n".join(lines) + "\n"

    if not blockers:
        lines.append("**Broken.** The production build failed, and not because of an open launch blocker.")
        lines += ["", "```", log.strip()[-3000:], "```"]
        return "broken", "\n".join(lines) + "\n"

    pages = [blocker for blocker in blockers if blocker.startswith("Not built yet")]
    facts = [blocker for blocker in blockers if blocker.startswith("Unconfirmed")]
    photos = [blocker for blocker in blockers if blocker.startswith("Photo to come")]
    other = [blocker for blocker in blockers if blocker not in pages + facts + photos]
    slots = sum(int(match.group(1)) for match in map(_PHOTOS.match, photos) if match)
    lines.append(f"**Not ready: {count(len(blockers), 'blocker')}.** A production build stops while any remain: "
                 f"{count(len(pages), 'page')} to build, {count(len(facts), 'fact')} to confirm, "
                 f"{count(slots, 'photo')} to add"
                 + (f", {len(other)} other" if other else "") + ".")
    lines += ["", "<details><summary>Every blocker</summary>", ""]
    lines += [f"- {blocker}" for blocker in blockers]
    lines += ["", "</details>"]
    return "blocked", "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--strict", action="store_true", help="fail while any blocker remains")
    parser.add_argument("--report", type=Path, help="write the report here as Markdown")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    state, markdown = report(args.root)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(markdown, encoding="utf-8")
    print(markdown)
    if state == "broken":
        return 1
    return 1 if args.strict and state == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())
