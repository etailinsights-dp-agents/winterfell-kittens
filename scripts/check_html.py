#!/usr/bin/env python3
"""Checks the markup of every page in a built site.

    python3 scripts/check_html.py --site _site

Rules for every page that is not a redirect stub:
  it names its language and has a title
  it has exactly one top heading, and no heading level is skipped
  every image has alt text, and no alt text is a file name

Rules for the pages a search engine may index (every kept address):
  every finished page has a description
  no two pages share a title, and no two finished pages share a description
  every page carries the tags that prove who owns the site to Google, Bing and
  Facebook, so that access to their consoles survives the move

One top heading and an unbroken heading order are rules for screen readers. Google
does not rank by them (SPEC.md, "SEO facts checked").
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from page_facts import PageFacts, read_page
from site_config import ROOT

# Alt text that is the name of a file, or a camera's number for one.
_FILE_NAME = re.compile(r"\.(avif|gif|heic|jpe?g|png|svg|webp)\s*$|^(dsc|img|pxl)[-_ ]?\d+\b", re.IGNORECASE)


@dataclass
class HtmlReport:
    pages: int = 0
    stubs: int = 0
    images: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def verification_tags(root: Path) -> dict[str, str]:
    config = yaml.safe_load((root / "_config.yml").read_text(encoding="utf-8"))
    return {str(name).lower(): str(value) for name, value in (config.get("verification") or {}).items()}


def page_problems(facts: PageFacts) -> list[str]:
    """The problems on one page, whatever kind of page it is."""
    problems = []
    if not facts.lang:
        problems.append("the page does not name its language (<html lang>).")
    if not (facts.title or "").strip():
        problems.append("the page has no title.")

    tops = facts.headings_at(1)
    if len(tops) != 1:
        listed = ", ".join(repr(text) for text in tops) or "none"
        problems.append(f"a page needs exactly one top heading (h1). This one has {len(tops)}: {listed}.")
    previous = 0
    for level, text in facts.headings:
        if level > previous + 1:
            before = f"an h{previous}" if previous else "the start of the page"
            problems.append(f"the h{level} {text!r} follows {before}, which skips a heading level.")
        previous = level

    for image in facts.images:
        name = image["src"].rsplit("/", 1)[-1] or "an image"
        if image["alt"] is None:
            problems.append(f"{name} has no alt attribute. Describe the picture, or use alt=\"\" if it is decoration.")
        elif _FILE_NAME.search(image["alt"].strip()):
            problems.append(f"{name} has the alt text {image['alt']!r}, which is a file name. Describe the picture.")
    return problems


def check_html(site: Path, tags: dict[str, str]) -> HtmlReport:
    report = HtmlReport()
    if not site.is_dir():
        report.problems.append(f"{site} is not a folder. Build the site first.")
        return report

    titles: dict[str, list[str]] = {}
    descriptions: dict[str, list[str]] = {}
    for file in sorted(site.rglob("*.html")):
        name = file.relative_to(site).as_posix()
        facts = read_page(file.read_text(encoding="utf-8"))
        if facts.refresh:
            report.stubs += 1  # a stub only forwards, so nobody reads it
            continue
        report.pages += 1
        report.images += len(facts.images)
        report.problems += [f"{name}: {problem}" for problem in page_problems(facts)]

        if facts.canonical is None:
            continue  # a preview-only page: never indexed, so the rules below do not apply
        finished = facts.marker("data-placeholder") is None
        titles.setdefault((facts.title or "").strip(), []).append(name)
        if finished:
            description = " ".join((facts.description or "").split())
            if description:
                descriptions.setdefault(description, []).append(name)
            else:
                report.problems.append(f"{name}: a finished page needs a description.")
        for tag, value in tags.items():
            found = facts.meta_values(tag)
            if found != [value]:
                report.problems.append(f"{name}: the ownership tag {tag} should appear once with the value in _config.yml. Found: {found or 'nothing'}.")

    for what, groups in (("title", titles), ("description", descriptions)):
        for text, names in groups.items():
            if text and len(names) > 1:
                report.problems.append(f"{', '.join(names)}: these pages share the {what} {text!r}. Each page needs its own.")
    return report


def markdown(report: HtmlReport) -> str:
    lines = ["## Markup check", ""]
    lines.append(("**Passed.** " if report.ok else f"**Failed: {len(report.problems)} problem{'' if len(report.problems) == 1 else 's'}.** ")
                 + f"{report.pages} pages and {report.images} images read, {report.stubs} redirect stubs skipped.")
    if report.problems:
        lines += [""] + [f"- {problem}" for problem in report.problems]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, default=ROOT / "_site", help="the built site folder")
    parser.add_argument("--report", type=Path, help="write the report here as Markdown")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    report = check_html(args.site, verification_tags(args.root))
    text = markdown(report)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding="utf-8")
    print(text)
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
