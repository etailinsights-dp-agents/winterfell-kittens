#!/usr/bin/env python3
"""Checks that each rebuilt page still says to search engines what the Wix page said.

    python3 scripts/check_parity.py --site _site

Keeping her rankings is the owner's first concern, so a page goes live with the
address, title, description and text it has today. site-backup/baseline/ holds one
file per rebuilt page with what the Wix page said, written by the chunk that
rebuilds the page. This script compares the built page with that file:

  title and description     the same, word for word
  canonical                 the same address
  top headings (h1)         the same, and still a heading on the page
  business markup           every kind of block the Wix page carried
  text                      at least 90% of the distinct words

A deliberate difference is allowed only when the baseline lists it under changes,
with the reason, so that every difference is a decision somebody can read. Words
the baseline lists under not_carried_over are left out of the count.

A Wix page can have several top headings, and the new page has one. Each of the
others must still be a heading on the new page, word for word, unless a change of
the kind "heading" says what it became: another heading, or ordinary text.

A kept page that is built without a baseline fails the check, so no page can be
rebuilt without this comparison.

The file format, by example (site-backup/baseline/index.yml):

    path: /
    captured: 2026-12-26
    source: where the facts were read from
    title: ...
    description: ...
    canonical: https://www.example.com
    h1: [First top heading, Second top heading]
    structured_data: [WebSite, LocalBusiness]
    changes:
      - what: h1                  # title, description, h1 or heading
        was: First top heading    # for h1: which one changes
        now: "{title}"            # {title} and {location} are read from _config.yml
        why: ...
      - what: heading             # a top heading of the Wix page that is reworded or demoted
        was: Second top heading
        now: What it says now
        as: heading               # heading (the default) or text
        why: ...
    not_carried_over:
      - text: Words that were left out on purpose
        why: ...
    text: |
      The page's own text, without the site-wide menu and footer.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from check_urls import same_address
from page_facts import PageFacts, read_page, words_in
from site_config import ROOT, Entry, load_legacy, output_file

BASELINES = "site-backup/baseline"
WORDS_KEPT = 0.90
CHANGEABLE = ("title", "description", "h1", "heading")
HEADING_AS = ("heading", "text")


@dataclass
class PageResult:
    path: str
    lines: list[str] = field(default_factory=list)  # what was compared, for the report
    problems: list[str] = field(default_factory=list)


@dataclass
class ParityReport:
    pages: list[PageResult] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)  # baselines whose page is not built yet
    problems: list[str] = field(default_factory=list)  # problems that belong to no single page

    @property
    def all_problems(self) -> list[str]:
        return self.problems + [f"{page.path}: {problem}" for page in self.pages for problem in page.problems]

    @property
    def ok(self) -> bool:
        return not self.all_problems


def squeeze(text: str | None) -> str:
    """A text with every run of spaces and line breaks as one space."""
    return " ".join((text or "").split())


def business_values(root: Path) -> dict[str, str]:
    """The values a baseline may name instead of repeating them."""
    config = yaml.safe_load((root / "_config.yml").read_text(encoding="utf-8"))
    return {"title": str(config["title"]), "location": str(config["location"])}


def block_types(structured_data: list) -> set[str]:
    """The @type of every block of business markup on a page."""
    found: set[str] = set()
    for block in structured_data:
        for item in block if isinstance(block, list) else [block]:
            if not isinstance(item, dict):
                continue
            kind = item.get("@type")
            found.update(kind if isinstance(kind, list) else [kind] if kind else [])
            found.update(block_types(item.get("@graph", [])) if isinstance(item.get("@graph"), list) else set())
    return found


def load_baseline(file: Path) -> tuple[dict, list[str]]:
    """Reads one baseline and says what is wrong with the file itself."""
    try:
        data = yaml.safe_load(file.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        return {}, [f"{file.name} is not valid YAML: {error}"]
    if not isinstance(data, dict):
        return {}, [f"{file.name} must be a list of named facts."]

    problems = []
    for key in ("path", "captured", "source", "title", "canonical", "text"):
        if not squeeze(str(data.get(key) or "")):
            problems.append(f"{file.name} has no {key}.")
    if not isinstance(data.get("h1", []), list):
        problems.append(f"{file.name}: h1 must be a list, even with one heading.")
    for change in data.get("changes") or []:
        if not isinstance(change, dict) or change.get("what") not in CHANGEABLE:
            problems.append(f"{file.name}: each change needs what: {', '.join(CHANGEABLE[:-1])} or {CHANGEABLE[-1]}. Found {change!r}.")
        elif not squeeze(str(change.get("now") or "")) or not squeeze(str(change.get("why") or "")):
            problems.append(f"{file.name}: the change to {change['what']} needs both now and why.")
        elif change["what"] == "heading":
            tops = {squeeze(str(top)).lower() for top in data.get("h1") or []} if isinstance(data.get("h1", []), list) else set()
            if squeeze(str(change.get("was") or "")).lower() not in tops:
                problems.append(f"{file.name}: the heading change names {change.get('was')!r}, which is not one of the top headings under h1.")
            if change.get("as", "heading") not in HEADING_AS:
                problems.append(f"{file.name}: a heading change is as: {' or '.join(HEADING_AS)}. Found {change.get('as')!r}.")
    for item in data.get("not_carried_over") or []:
        if not isinstance(item, dict) or not squeeze(str(item.get("text") or "")) or not squeeze(str(item.get("why") or "")):
            problems.append(f"{file.name}: each entry under not_carried_over needs text and why. Found {item!r}.")
    return data, problems


def compare(baseline: dict, facts: PageFacts, values: dict[str, str]) -> PageResult:
    result = PageResult(path=baseline["path"])
    lines, problems = result.lines, result.problems
    changes: dict[str, list[dict]] = {}
    for change in baseline.get("changes") or []:
        changes.setdefault(change["what"], []).append(change)

    def now(change: dict) -> str:
        try:
            return squeeze(str(change["now"]).format(**values))
        except (KeyError, IndexError, ValueError):
            problems.append(f"the change to {change['what']} names a value that _config.yml does not have: {change['now']!r}.")
            return squeeze(str(change["now"]))

    # Title and description: word for word, unless a change is listed.
    for what, built in (("title", facts.title), ("description", facts.description)):
        was = squeeze(baseline.get(what))
        built = squeeze(built)
        listed = changes.get(what, [])
        if listed:
            wanted = now(listed[0])
            if built == wanted:
                lines.append(f"{what}: changed on purpose. {squeeze(listed[0]['why'])}")
            else:
                problems.append(f"the {what} is {built!r}, but the baseline says it changes to {wanted!r}.")
        elif built == was:
            lines.append(f"{what}: unchanged" if was else f"{what}: none, as on the Wix page")
        else:
            problems.append(f"the {what} changed from {was!r} to {built!r}. Restore it, or list the change in the baseline with the reason.")

    # Canonical: the same address.
    if same_address(facts.canonical, baseline["canonical"]):
        lines.append("canonical: unchanged")
    else:
        problems.append(f"the canonical address is {facts.canonical!r}, expected {baseline['canonical']!r}.")

    # Top headings. The Wix pages have none, one or several. The new page has one.
    headings = {squeeze(text).lower() for _, text in facts.headings}
    built_tops = [squeeze(text) for text in facts.headings_at(1)]
    replaced = {squeeze(str(change.get("was") or "")).lower(): change for change in changes.get("h1", [])}
    for change in changes.get("h1", []):
        wanted = now(change)
        if built_tops == [wanted]:
            lines.append(f"h1: changed on purpose to {wanted!r}. {squeeze(change['why'])}")
        else:
            problems.append(f"the top heading is {built_tops!r}, but the baseline says it changes to {wanted!r}.")
    # A top heading of the Wix page that was reworded, or that is ordinary text now.
    moved = {squeeze(str(change.get("was") or "")).lower(): change for change in changes.get("heading", [])}
    text = squeeze(facts.main_text).lower()
    for change in moved.values():
        wanted = now(change)
        kind = change.get("as", "heading")
        found = wanted.lower() in (text if kind == "text" else headings)
        if found:
            lines.append(f"h1: {squeeze(change['was'])!r} is now the {kind} {wanted!r}. {squeeze(change['why'])}")
        else:
            where = "in the page's text" if kind == "text" else "a heading on the page"
            problems.append(f"the baseline says the top heading {squeeze(change['was'])!r} becomes {wanted!r}, but that is not {where}.")
    for was in baseline.get("h1") or []:
        key = squeeze(was).lower()
        if key in replaced or key in moved:
            continue
        if not changes.get("h1") and [text.lower() for text in built_tops] == [key]:
            lines.append("h1: unchanged")
        elif key in headings:
            lines.append(f"h1: {squeeze(was)!r} is still a heading on the page")
        else:
            problems.append(f"the top heading {squeeze(was)!r} is no longer a heading on the page. Keep it, or list the change in the baseline.")

    # Business markup: every kind of block the Wix page carried.
    wanted_types = set(baseline.get("structured_data") or [])
    missing_types = sorted(wanted_types - block_types(facts.structured_data))
    if missing_types:
        problems.append(f"the page no longer carries this business markup: {', '.join(missing_types)}.")
    elif wanted_types:
        lines.append(f"business markup: {', '.join(sorted(wanted_types))} kept")

    # Text: the distinct words, apart from what was left out on purpose.
    dropped = {word for item in baseline.get("not_carried_over") or [] for word in words_in(str(item["text"]))}
    before = set(words_in(baseline["text"]))
    after = set(words_in(facts.main_text))
    counted = before - (dropped - after)  # a word left out on purpose only stops counting if it is really gone
    missing = sorted(counted - after)
    share = 1.0 if not counted else (len(counted) - len(missing)) / len(counted)
    # Rounded down, so that a share just under the limit never reads as the limit.
    summary = f"text: {math.floor(share * 100)}% of {len(counted)} distinct words kept"
    if missing:
        summary += f". Not on the new page: {', '.join(missing)}"
    if share < WORDS_KEPT:
        problems.append(f"{summary}. At least {WORDS_KEPT:.0%} must stay.")
    else:
        lines.append(summary)
    return result


def check_parity(site: Path, root: Path, entries: list[Entry]) -> ParityReport:
    report = ParityReport()
    if not site.is_dir():
        report.problems.append(f"{site} is not a folder. Build the site first.")
        return report

    values = business_values(root)
    kept = {entry.path: entry for entry in entries if entry.keep}
    folder = root / BASELINES
    baselines: dict[str, dict] = {}
    for file in sorted(folder.glob("*.yml")) if folder.is_dir() else []:
        data, problems = load_baseline(file)
        report.problems += problems
        if problems:
            continue
        path = data["path"]
        if path not in kept:
            report.problems.append(f"{file.name} is the baseline for {path}, which is not a kept address in _data/legacy_urls.yml.")
        elif path in baselines:
            report.problems.append(f"{file.name} is a second baseline for {path}.")
        else:
            baselines[path] = data

    for path, entry in kept.items():
        file = site / output_file(entry.url)
        if not file.is_file():
            report.problems.append(f"{path}: {file.relative_to(site)} was not built.")
            continue
        facts = read_page(file.read_text(encoding="utf-8"))
        finished = facts.marker("data-placeholder") is None
        if path in baselines and finished:
            report.pages.append(compare(baselines[path], facts, values))
        elif path in baselines:
            report.waiting.append(path)
        elif finished:
            report.problems.append(f"{path} is built, but {BASELINES}/ has no baseline for it. Write what the Wix page said before the page is rebuilt.")
    return report


def markdown(report: ParityReport) -> str:
    problems = report.all_problems
    lines = ["## Ranking parity", ""]
    lines.append(("**Passed.** " if report.ok else f"**Failed: {len(problems)} problem{'' if len(problems) == 1 else 's'}.** ")
                 + f"{len(report.pages)} rebuilt page{'' if len(report.pages) == 1 else 's'} compared with what the Wix page said.")
    for page in report.pages:
        lines += ["", f"**{page.path}**", ""] + [f"- {line}" for line in page.lines]
    if report.waiting:
        lines += ["", "A baseline is ready for these pages, which are not built yet: " + ", ".join(report.waiting) + "."]
    if problems:
        lines += ["", "Problems:", ""] + [f"- {problem}" for problem in problems]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, default=ROOT / "_site", help="the built site folder")
    parser.add_argument("--report", type=Path, help="write the report here as Markdown")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    report = check_parity(args.site, args.root, load_legacy(args.root))
    text = markdown(report)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding="utf-8")
    print(text)
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
