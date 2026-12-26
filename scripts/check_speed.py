#!/usr/bin/env python3
"""Measures the pages that matter most with Lighthouse, as a mid-range phone would load them.

    python3 scripts/check_speed.py --site _site --staging

Home, Available Kittens and Adoption are each loaded three times, and the middle
value of each measure is held against the limits in SPEC.md ("Acceptance criteria
and checks"):

  performance score          90 or higher
  accessibility, SEO scores  95 or higher
  largest paint              within 2.5 s
  layout shift               0.1 or lower
  page weight                Home 1 MB or less, Available Kittens 1.5 MB or less
  JavaScript                 50 KB or less for all script files in the site together

A page that is still a placeholder is not measured; the report says so. On the
preview, Lighthouse's "is the page indexable" audit is left out, because every
preview page carries noindex on purpose.

The pages are served by scripts/ghpages_emulator.py on this computer, so the
numbers show the weight and structure of the pages, not the speed of the real
host. Needs Google Chrome and Lighthouse from "npm ci".
"""

from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from ghpages_emulator import serve
from page_facts import read_page
from site_config import ROOT, load_settings, output_file

# The limits. SPEC.md states them in words; this is their one home in the code.
SCORES = {"performance": 0.90, "accessibility": 0.95, "seo": 0.95}
LARGEST_PAINT_MS = 2500
LAYOUT_SHIFT = 0.1
SCRIPT_BYTES = 50_000
# The pages to measure, each with the most it may transfer on first load, if it has a limit.
PAGES: dict[str, int | None] = {"/": 1_000_000, "/availablekittens": 1_500_000, "/adoptionapplication": None}

RUNS = 3
LIGHTHOUSE = "node_modules/.bin/lighthouse"
# Chrome runs without its sandbox because it only opens this repo's own pages from
# this computer, and the sandbox is not available to every user a workflow runs as.
CHROME_FLAGS = "--headless=new --no-sandbox"


@dataclass
class Measured:
    """The middle values of several Lighthouse runs of one page."""

    path: str
    scores: dict[str, float]
    largest_paint_ms: float
    layout_shift: float
    bytes: int
    runs: int


@dataclass
class SpeedReport:
    measured: list[Measured] = field(default_factory=list)
    waiting: list[str] = field(default_factory=list)  # pages that are still placeholders
    script_bytes: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def middle(results: list[dict], path: str) -> Measured:
    """Takes the median of each measure across the runs of one page."""
    def audit(name: str) -> float:
        return statistics.median(result["audits"][name]["numericValue"] for result in results)

    return Measured(
        path=path,
        scores={name: statistics.median(result["categories"][name]["score"] or 0 for result in results) for name in SCORES},
        largest_paint_ms=audit("largest-contentful-paint"),
        layout_shift=audit("cumulative-layout-shift"),
        bytes=int(audit("total-byte-weight")),
        runs=len(results),
    )


def judge(measured: Measured) -> list[str]:
    problems = []
    for name, least in SCORES.items():
        if measured.scores[name] < least:
            problems.append(f"{measured.path}: the {name} score is {measured.scores[name] * 100:.0f}, under the limit of {least * 100:.0f}.")
    if measured.largest_paint_ms > LARGEST_PAINT_MS:
        problems.append(f"{measured.path}: the largest paint takes {measured.largest_paint_ms / 1000:.1f} s, over the limit of {LARGEST_PAINT_MS / 1000:.1f} s.")
    if measured.layout_shift > LAYOUT_SHIFT:
        problems.append(f"{measured.path}: the layout shifts by {measured.layout_shift:.2f}, over the limit of {LAYOUT_SHIFT}.")
    limit = PAGES.get(measured.path)
    if limit is not None and measured.bytes > limit:
        problems.append(f"{measured.path}: the page transfers {measured.bytes:,} bytes, over its limit of {limit:,}.")
    return problems


def script_bytes(site: Path) -> int:
    return sum(file.stat().st_size for file in site.rglob("*.js"))


def run_lighthouse(root: Path, url: str, out: Path, staging: bool) -> dict:
    command = [str(root / LIGHTHOUSE), url, "--quiet", "--output=json", f"--output-path={out}",
               f"--only-categories={','.join(SCORES)}", f"--chrome-flags={CHROME_FLAGS}"]
    if staging:
        command.append("--skip-audits=is-crawlable")
    process = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=300)
    if process.returncode != 0 or not out.is_file():
        raise RuntimeError(f"Lighthouse could not measure {url}:\n{(process.stderr or process.stdout).strip()[-1500:]}")
    result = json.loads(out.read_text(encoding="utf-8"))
    if result.get("runtimeError"):
        raise RuntimeError(f"Lighthouse could not load {url}: {result['runtimeError'].get('message')}")
    return result


def check_speed(site: Path, root: Path, base_path: str, staging: bool, runs: int = RUNS, measure=run_lighthouse) -> SpeedReport:
    report = SpeedReport()
    if not site.is_dir():
        report.problems.append(f"{site} is not a folder. Build the site first.")
        return report

    report.script_bytes = script_bytes(site)
    if report.script_bytes > SCRIPT_BYTES:
        report.problems.append(f"The site's JavaScript files total {report.script_bytes:,} bytes, over the limit of {SCRIPT_BYTES:,}.")

    ready = []
    for path in PAGES:
        file = site / output_file(path)
        if not file.is_file():
            # The address may be built folder-style (see folder_style in _data/legacy_urls.yml).
            file = site / output_file(path + "/")
        if not file.is_file():
            report.problems.append(f"{path}: the page was not built.")
        elif read_page(file.read_text(encoding="utf-8")).marker("data-placeholder") is not None:
            report.waiting.append(path)
        else:
            ready.append(path)
    if not ready:
        return report
    if not (root / LIGHTHOUSE).is_file():
        report.problems.append(f"{LIGHTHOUSE} is missing. Run \"npm ci\" first.")
        return report

    with serve(site, base_path) as base, tempfile.TemporaryDirectory() as scratch:
        for path in ready:
            try:
                results = [measure(root, base + path, Path(scratch) / f"run-{index}.json", staging) for index in range(runs)]
            except RuntimeError as error:
                report.problems.append(str(error))
                continue
            measured = middle(results, path)
            report.measured.append(measured)
            report.problems += judge(measured)
    return report


def markdown(report: SpeedReport) -> str:
    lines = ["## Speed check", ""]
    lines.append(("**Passed.** " if report.ok else f"**Failed: {len(report.problems)} problem{'' if len(report.problems) == 1 else 's'}.** ")
                 + "Lighthouse on a simulated phone, middle value of the runs. Pages are served from this computer, "
                 "so the numbers show page weight and structure, not the speed of the real host.")
    if report.measured:
        lines += ["", "| Page | Runs | Performance | Accessibility | SEO | Largest paint | Layout shift | Transferred |",
                  "|---|---|---|---|---|---|---|---|"]
        for item in report.measured:
            limit = PAGES.get(item.path)
            weight = f"{item.bytes / 1000:,.0f} KB" + (f" of {limit / 1000:,.0f} KB" if limit else "")
            lines.append(f"| `{item.path}` | {item.runs} | {item.scores['performance'] * 100:.0f} | {item.scores['accessibility'] * 100:.0f} "
                         f"| {item.scores['seo'] * 100:.0f} | {item.largest_paint_ms / 1000:.1f} s | {item.layout_shift:.2f} | {weight} |")
    lines += ["", f"Limits: performance {SCORES['performance'] * 100:.0f}, accessibility and SEO {SCORES['seo'] * 100:.0f}, "
                  f"largest paint {LARGEST_PAINT_MS / 1000:.1f} s, layout shift {LAYOUT_SHIFT}. "
                  f"JavaScript in the site: {report.script_bytes / 1000:.1f} KB of {SCRIPT_BYTES / 1000:.0f} KB."]
    if report.waiting:
        lines += ["", "Not measured yet, because the page is still a placeholder: " + ", ".join(f"`{path}`" for path in report.waiting) + "."]
    if report.problems:
        lines += [""] + [f"- {problem}" for problem in report.problems]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, default=ROOT / "_site", help="the built site folder")
    parser.add_argument("--staging", action="store_true", help="the site was built with the preview settings")
    parser.add_argument("--runs", type=int, default=RUNS, help=f"how many times to load each page (default {RUNS})")
    parser.add_argument("--report", type=Path, help="write the report here as Markdown")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    settings = load_settings(args.root, staging=args.staging)
    report = check_speed(args.site, args.root, settings.baseurl, staging=args.staging, runs=args.runs)
    text = markdown(report)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding="utf-8")
    print(text)
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
