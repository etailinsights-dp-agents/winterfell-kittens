#!/usr/bin/env python3
"""Opens every page of a built site in Chrome and checks what a visitor would meet.

    python3 scripts/check_layout.py --site _site --staging

At each of seven window widths (360, 390, 768, 1024, 1280, 1440 and 1920 px), on
every page that is not a redirect stub:

  no sideways scroll      the page is never wider than the window
  text size               no text under 14 px, and under 16 px only labels
                          (the elements that assets/css/site.css marks with --label)
  tap targets             every link, button and form field is at least 44 px wide
                          and 44 px tall. A link inside a sentence is exempt.
  header                  at most 64 px tall on a phone (under 600 px wide)

On the home page the menu is opened as well, and each of its groups, and the same
rules are applied to what appears. A page that keeps part of its content folded
away, such as the earlier litters on Available Kittens, is measured a second time
with everything unfolded.

At 390 and 1280 px every page is also read by axe-core for failures of WCAG 2.1
level A and AA.

The pages are served by scripts/ghpages_emulator.py. Needs Google Chrome, the
Python package playwright, and axe-core from "npm ci".
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

from ghpages_emulator import serve
from page_facts import read_page
from site_config import ROOT, load_settings

WIDTHS = [360, 390, 768, 1024, 1280, 1440, 1920]
AXE_WIDTHS = [390, 1280]
HEIGHT = 900
PHONE_BELOW = 600  # the first breakpoint
PHONE_HEADER = 64  # the most the header may take on a phone
MENU_PAGE = "/"  # the menu is the same on every page, so its states are checked once
AXE_FILE = "node_modules/axe-core/axe.min.js"
AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]

# Runs inside the page and returns what breaks the three layout rules.
MEASURE = """() => {
  const describe = (el) => {
    let name = el.tagName.toLowerCase();
    if (el.id) name += '#' + el.id;
    else if (typeof el.className === 'string' && el.className.trim()) name += '.' + el.className.trim().split(/\\s+/).join('.');
    return name;
  };
  const shown = (el) => {
    // checkVisibility is false inside display:none and inside a closed <details>.
    if (!el.checkVisibility({ visibilityProperty: true })) return false;
    const box = el.getBoundingClientRect();
    return box.width > 1 || box.height > 1;  // 1 px boxes hold words for screen readers only
  };

  const small = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const words = node.nodeValue.trim();
    const el = node.parentElement;
    if (!words || !el || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(el.tagName) || !shown(el)) continue;
    const style = getComputedStyle(el);
    const size = parseFloat(style.fontSize);
    const label = style.getPropertyValue('--label').trim() === '1';
    if (size < 13.99 || (size < 15.99 && !label)) {
      small.push({ words: words.slice(0, 50), size: Math.round(size * 100) / 100, where: describe(el), label });
    }
  }

  const targets = [];
  for (const el of document.querySelectorAll('a[href], button, summary, input:not([type=hidden]), select, textarea, [role=button]')) {
    if (!shown(el)) continue;
    if (el.tagName === 'A' && getComputedStyle(el).display === 'inline') continue;  // a link inside a sentence
    const box = el.getBoundingClientRect();
    if (box.width < 43.5 || box.height < 43.5) {
      targets.push({
        what: describe(el),
        words: (el.innerText || el.getAttribute('aria-label') || el.getAttribute('name') || '').trim().slice(0, 40),
        width: Math.round(box.width), height: Math.round(box.height),
      });
    }
  }

  const header = document.querySelector('body > header');
  return {
    pageWidth: document.documentElement.scrollWidth,
    windowWidth: document.documentElement.clientWidth,
    headerHeight: header ? Math.round(header.getBoundingClientRect().height * 10) / 10 : 0,
    small, targets,
  };
}"""

RUN_AXE = """async (tags) => {
  const results = await axe.run(document, { runOnly: { type: 'tag', values: tags }, resultTypes: ['violations'] });
  return results.violations.map(v => ({
    id: v.id, impact: v.impact, help: v.help, count: v.nodes.length,
    first: v.nodes[0] ? v.nodes[0].target.join(' ') : '',
    detail: v.nodes[0] ? (v.nodes[0].failureSummary || '').replace(/\\s+/g, ' ').slice(0, 200) : '',
  }));
}"""


@dataclass
class Finding:
    """One broken rule in one view. Findings with the same key are reported together."""

    key: tuple
    where: str  # the page, the width and the menu state
    message: str
    size: float = 0.0  # what makes one sighting worse than another, when that matters


@dataclass
class LayoutReport:
    pages: int = 0
    views: int = 0  # page, width and menu state combinations measured
    axe_runs: int = 0
    findings: list[Finding] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)  # reasons the check could not run

    @property
    def problems(self) -> list[str]:
        """One line per broken rule, with where it was seen, worst sighting first."""
        groups: dict[tuple, list[Finding]] = {}
        for finding in self.findings:
            groups.setdefault(finding.key, []).append(finding)
        lines = list(self.errors)
        for found in groups.values():
            worst = max(found, key=lambda finding: finding.size)
            places = [finding.where for finding in found]
            seen = f"Seen in {len(places)} view{'' if len(places) == 1 else 's'}: " + "; ".join(places[:3])
            if len(places) > 3:
                seen += f"; and {len(places) - 3} more"
            lines.append(f"{worst.message} {seen}.")
        return lines

    @property
    def ok(self) -> bool:
        return not self.findings and not self.errors


def pages_in(site: Path) -> list[str]:
    """The address of every page in a built site, apart from redirect stubs."""
    found = []
    for file in sorted(site.rglob("*.html")):
        if read_page(file.read_text(encoding="utf-8")).refresh:
            continue
        name = file.relative_to(site).as_posix()
        if name == "index.html":
            found.append("/")
        elif name.endswith("/index.html"):
            found.append("/" + name[: -len("index.html")])
        else:
            found.append("/" + name[: -len(".html")])
    return found


def judge(measured: dict, path: str, where: str) -> list[Finding]:
    """Turns one measurement into findings."""
    findings = []
    if measured["pageWidth"] > measured["windowWidth"]:
        over = measured["pageWidth"] - measured["windowWidth"]
        findings.append(Finding(("scroll", path), where, size=over, message=(
            f"Sideways scroll: {path} is {measured['pageWidth']} px wide in a {measured['windowWidth']} px window.")))
    if measured["windowWidth"] < PHONE_BELOW and measured["headerHeight"] > PHONE_HEADER + 0.5:
        findings.append(Finding(("header",), where, size=measured["headerHeight"], message=(
            f"Tall header: the header is {measured['headerHeight']:g} px tall on a phone. It may take {PHONE_HEADER} px at most.")))
    for item in measured["small"]:
        limit = "A label may not go under 14 px." if item["label"] else "Only a label may be under 16 px."
        findings.append(Finding(("text", item["where"], item["label"], item["words"]), where, size=-item["size"], message=(
            f"Small text: {item['size']:g} px in {item['where']} ({item['words']!r}). {limit}")))
    for item in measured["targets"]:
        findings.append(Finding(("target", item["what"], item["words"]), where,
                                size=-min(item["width"], item["height"]), message=(
            f"Small tap target: {item['what']} ({item['words']!r}) is {item['width']} by {item['height']} px. It needs 44 by 44.")))
    # One sighting of each per view is enough.
    unique: dict[tuple, Finding] = {}
    for finding in findings:
        unique.setdefault(finding.key, finding)
    return list(unique.values())


def menu_states(page, width: int):
    """Opens the menu, then each of its groups, and yields a name for each state."""
    button = page.locator("[data-menu-button]")
    if button.count() and button.first.is_visible():
        button.first.click()
        yield "menu open"
        prefix = "menu open, "
    else:
        prefix = ""
    groups = page.locator("[data-site-nav] details > summary")
    for index in range(groups.count()):
        summary = groups.nth(index)
        if not summary.is_visible():
            continue
        name = summary.inner_text().strip()
        summary.click()
        yield f"{prefix}{name} open"


# Opens everything a page keeps folded away outside the menu, and says how much that was.
UNFOLD = """() => {
  const folded = document.querySelectorAll("main details:not([open])");
  folded.forEach((item) => { item.open = true; });
  return folded.length;
}"""


def check_layout(site: Path, base_path: str, pages: list[str] | None = None, widths: list[int] | None = None,
                 axe_file: Path | None = None, axe_widths: list[int] | None = None) -> LayoutReport:
    from playwright.sync_api import sync_playwright

    report = LayoutReport()
    if not site.is_dir():
        report.errors.append(f"{site} is not a folder. Build the site first.")
        return report
    pages = pages_in(site) if pages is None else pages
    widths = WIDTHS if widths is None else widths
    axe_widths = AXE_WIDTHS if axe_widths is None else axe_widths
    axe_source = None
    if axe_file is not None:
        if not axe_file.is_file():
            report.errors.append(f"{axe_file} is missing. Run \"npm ci\" first, or pass --no-axe to skip the accessibility check.")
            return report
        axe_source = axe_file.read_text(encoding="utf-8")
    report.pages = len(pages)

    def measure(page, path: str, where: str, with_axe: bool) -> None:
        report.views += 1
        report.findings += judge(page.evaluate(MEASURE), path, where)
        if with_axe:
            report.axe_runs += 1
            page.evaluate(axe_source)
            for found in page.evaluate(RUN_AXE, AXE_TAGS):
                report.findings.append(Finding(("axe", found["id"], found["first"]), where, size=found["count"], message=(
                    f"Accessibility ({found['impact']}): {found['help']} [{found['id']}], on {found['count']} "
                    f"element{'' if found['count'] == 1 else 's'}, first {found['first']}. {found['detail']}")))

    with serve(site, base_path) as base, sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        try:
            for width in widths:
                context = browser.new_context(viewport={"width": width, "height": HEIGHT}, device_scale_factor=1,
                                              reduced_motion="reduce")
                page = context.new_page()
                with_axe = axe_source is not None and width in axe_widths
                for path in pages:
                    answer = page.goto(base + path, wait_until="load")
                    if answer is None or answer.status != 200:
                        report.errors.append(f"{path}: answered {answer.status if answer else 'nothing'} from the local server.")
                        continue
                    page.evaluate("document.fonts.ready")
                    where = f"{path} at {width} px"
                    measure(page, path, where, with_axe)
                    if path == MENU_PAGE:
                        for state in menu_states(page, width):
                            measure(page, path, f"{where}, {state}", with_axe)
                    # What a visitor unfolds must hold up too: the earlier litters, a question's answer.
                    if page.evaluate(UNFOLD):
                        measure(page, path, f"{where}, everything unfolded", with_axe)
                context.close()
        finally:
            browser.close()
    return report


def markdown(report: LayoutReport, widths: list[int]) -> str:
    lines = ["## Layout and accessibility check", ""]
    problems = report.problems
    lines.append(("**Passed.** " if report.ok else f"**Failed: {len(problems)} problem{'' if len(problems) == 1 else 's'}.** ")
                 + f"{report.pages} pages at {len(widths)} widths ({', '.join(str(width) for width in widths)} px): "
                 f"{report.views} views measured for sideways scroll, text size, tap targets and header height, "
                 f"{report.axe_runs} read by axe-core for WCAG 2.1 A and AA.")
    if problems:
        lines += [""] + [f"- {problem}" for problem in problems]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, default=ROOT / "_site", help="the built site folder")
    parser.add_argument("--staging", action="store_true", help="the site was built with the preview settings, so it is served under their base path")
    parser.add_argument("--page", action="append", metavar="PATH", help="check only this page (may be given more than once)")
    parser.add_argument("--width", action="append", type=int, metavar="PX", help="check only this width (may be given more than once)")
    parser.add_argument("--no-axe", action="store_true", help="skip the accessibility check")
    parser.add_argument("--report", type=Path, help="write the report here as Markdown")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    settings = load_settings(args.root, staging=args.staging)
    widths = args.width or WIDTHS
    report = check_layout(args.site, settings.baseurl, pages=args.page, widths=widths,
                          axe_file=None if args.no_axe else args.root / AXE_FILE,
                          axe_widths=[width for width in widths if width in AXE_WIDTHS] if args.width else None)
    text = markdown(report, widths)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding="utf-8")
    print(text)
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
