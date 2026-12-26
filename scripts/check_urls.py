#!/usr/bin/env python3
"""Checks that the site answers on every address in _data/legacy_urls.yml.

  built   Reads a built site folder. Runs on every pull request.
            python3 scripts/check_urls.py built --site _site --staging

  live    Requests every address from a running site. Runs after each deploy.
            python3 scripts/check_urls.py live --staging

Each address is checked in the form it is listed. In live mode it is also
requested with a trailing slash and with .html, and those answers are reported
without being judged, because they describe the host and not the build.

Exit status 0 means every listed address answers as the list says.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from page_facts import PageFacts, read_page
from site_config import (ROOT, Entry, Settings, load_legacy, load_settings, load_spike,
                         output_file, target_url)

USER_AGENT = "winterfell-url-check/1.0 (+https://github.com/etailinsights-dp-agents/winterfell-kittens)"
MISSING_ADDRESS = "/this-address-does-not-exist"

# The only kinds of file a built site may hold. Anything else means that a source
# file, a script or the Wix backup is about to be published.
PUBLISHABLE = {".html", ".css", ".js", ".xml", ".txt", ".json", ".webmanifest", ".ico", ".svg", ".png",
               ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".woff2", ".pdf"}
PRIVATE_FOLDERS = {"site-backup", "scripts", "tests", "_reports", "_data", "_plugins", "vendor"}

# Attributes that hold an address the browser will request.
_URL_ATTRIBUTE = re.compile(
    r"""\s(?:href|src|action|poster|data-src)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
_SRCSET = re.compile(r"""\ssrcset\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.IGNORECASE)
_CSS_URL = re.compile(r"""url\(\s*['"]?([^'")\s]+)""", re.IGNORECASE)


def canonical_for(settings: Settings, url: str) -> str:
    return settings.production_url + url


def same_address(a: str | None, b: str) -> bool:
    """Compares two absolute addresses, treating a bare origin and origin/ as equal."""
    if a is None:
        return False
    return a.rstrip("/") == b.rstrip("/") if urlsplit(b).path in ("", "/") else a == b


# ---------------------------------------------------------------------------
# Built site
# ---------------------------------------------------------------------------

@dataclass
class BuiltReport:
    kept: int = 0
    built: int = 0
    placeholders: int = 0
    stubs: int = 0
    html_files: int = 0
    links_checked: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def _resolves(site: Path, path: str) -> str | None:
    """Says why a site-relative path would not answer directly, or None if it does."""
    if path in ("", "/"):
        return None if (site / "index.html").is_file() else "there is no home page"
    relative = path.lstrip("/")
    if path.endswith("/"):
        return None if (site / relative / "index.html").is_file() else "no index file in that folder"
    if (site / relative).is_file() or (site / f"{relative}.html").is_file():
        return None
    if (site / relative / "index.html").is_file():
        return "it needs a trailing slash, so the host would redirect"
    return "no such file"


def _addresses_in(html: str) -> list[str]:
    found = [a or b for a, b in _URL_ATTRIBUTE.findall(html)]
    for a, b in _SRCSET.findall(html):
        found += [part.strip().split(" ")[0] for part in (a or b).split(",") if part.strip()]
    return found


def check_built(site: Path, settings: Settings, entries: list[Entry]) -> BuiltReport:
    report = BuiltReport()
    problems = report.problems
    base = settings.baseurl

    if not site.is_dir():
        problems.append(f"{site} is not a folder. Build the site first.")
        return report

    for entry in entries:
        file = site / output_file(entry.url if entry.keep else entry.path)
        if not file.is_file():
            problems.append(f"{entry.path}: {file.relative_to(site)} was not built.")
            continue
        facts = read_page(file.read_text(encoding="utf-8"))

        if entry.keep:
            report.kept += 1
            other = site / output_file(entry.path if entry.folder_style else f"{entry.path}/")
            if entry.path != "/" and other.is_file():
                problems.append(f"{entry.path}: both {file.relative_to(site)} and {other.relative_to(site)} were built. One address needs one file.")
            wanted = canonical_for(settings, entry.url)
            if not same_address(facts.canonical, wanted):
                problems.append(f"{entry.path}: canonical is {facts.canonical!r}, expected {wanted}.")
            if facts.refresh:
                problems.append(f"{entry.path}: a kept page must not forward anywhere, but it refreshes to {facts.refresh[1]}.")
            if facts.marker("data-placeholder") is not None:
                report.placeholders += 1
                if not settings.staging:
                    problems.append(f"{entry.path}: still a placeholder in a production build.")
            else:
                report.built += 1
        else:
            report.stubs += 1
            target = target_url(entry, entries)
            if facts.refresh != (0, base + target):
                problems.append(f"{entry.path}: should forward at once to {base + target}, but its refresh is {facts.refresh!r}.")
            wanted = canonical_for(settings, target)
            if not same_address(facts.canonical, wanted):
                problems.append(f"{entry.path}: canonical is {facts.canonical!r}, expected {wanted}.")
            clash = site / entry.path.lstrip("/") / "index.html"
            if clash.is_file():
                problems.append(f"{entry.path}: {clash.relative_to(site)} was built next to the stub.")

    for file in sorted(site.rglob("*.html")):
        report.html_files += 1
        name = file.relative_to(site).as_posix()
        html = file.read_text(encoding="utf-8")
        facts = read_page(html)
        if settings.staging and not facts.noindex:
            problems.append(f"{name}: no noindex tag in a preview build.")
        if not settings.staging and facts.noindex:
            problems.append(f"{name}: carries noindex in a production build.")

        folder = "/" + name.rsplit("/", 1)[0] + "/" if "/" in name else "/"
        addresses = _addresses_in(html)
        if facts.refresh:
            addresses.append(facts.refresh[1])
        for address in dict.fromkeys(addresses):  # each address once per file
            parts = urlsplit(address)
            if parts.scheme or parts.netloc or address.startswith(("#", "?")) or not parts.path:
                continue  # another site, or a spot on this page
            report.links_checked += 1
            if parts.path.startswith("/"):
                if base and parts.path != base and not parts.path.startswith(base + "/"):
                    problems.append(f"{name}: {address} is a hard-coded root path. Use the relative_url filter so it works under {base}.")
                    continue
                path = parts.path[len(base):] or "/"
            else:
                path = urlsplit(urljoin("http://site" + folder, parts.path)).path
            why = _resolves(site, path)
            if why:
                problems.append(f"{name}: link to {address} is broken: {why}.")

    for file in sorted(item for item in site.rglob("*") if item.is_file()):
        name = file.relative_to(site).as_posix()
        if name.split("/")[0] in PRIVATE_FOLDERS:
            problems.append(f"{name}: this folder must never be published.")
        elif file.suffix.lower() not in PUBLISHABLE:
            problems.append(f"{name}: not a website file. Add it to exclude in _config.yml.")

    for file in sorted(site.rglob("*.css")):
        for address in _CSS_URL.findall(file.read_text(encoding="utf-8")):
            if address.startswith("/") and not address.startswith("//"):
                problems.append(f"{file.relative_to(site).as_posix()}: url({address}) is a root path. Use a relative path so it works under any base.")
    return report


def built_markdown(report: BuiltReport, settings: Settings) -> str:
    kind = "preview" if settings.staging else "production"
    lines = [f"## URL check: built {kind} site", ""]
    lines.append(("**Passed.** " if report.ok else f"**Failed: {len(report.problems)} problem{'' if len(report.problems) == 1 else 's'}.** ")
                 + f"{report.kept} kept addresses ({report.built} built, {report.placeholders} placeholders), "
                 f"{report.stubs} redirect stubs, {report.html_files} HTML files, {report.links_checked} internal links.")
    if report.problems:
        lines += [""] + [f"- {problem}" for problem in report.problems]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Live site
# ---------------------------------------------------------------------------

@dataclass
class Answer:
    request: str  # the path asked for, relative to the site's base
    status: int | None = None
    location: str | None = None
    canonical: str | None = None
    forwards_to: str | None = None  # target of an instant meta refresh
    noindex: bool = False
    placeholder: bool = False
    spike_file: str | None = None
    title: str | None = None
    error: str | None = None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401 - urllib hook
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def ask(base: str, request: str, timeout: float = 20.0) -> Answer:
    """Requests base + request once, without following a redirect."""
    answer = Answer(request=request)
    call = urllib.request.Request(base + request, headers={"User-Agent": USER_AGENT})
    try:
        with _OPENER.open(call, timeout=timeout) as response:
            answer.status = response.status
            body = response.read()
            content_type = response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        answer.status = error.code
        answer.location = error.headers.get("Location")
        body = error.read()
        content_type = error.headers.get("Content-Type", "")
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        answer.error = str(getattr(error, "reason", error))
        return answer
    if "html" in content_type:
        facts: PageFacts = read_page(body.decode("utf-8", errors="replace"))
        answer.canonical = facts.canonical
        answer.noindex = facts.noindex
        answer.placeholder = facts.marker("data-placeholder") is not None
        answer.spike_file = facts.marker("data-spike-file")
        answer.title = facts.title
        if facts.refresh and facts.refresh[0] == 0:
            answer.forwards_to = facts.refresh[1]
    return answer


def published_commit(base: str) -> str | None:
    """The commit the published preview says it was built from, read from its map."""
    call = urllib.request.Request(base + "/preview-map", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(call, timeout=20) as response:
            return read_page(response.read().decode("utf-8", errors="replace")).marker("data-build-commit")
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def wait_for_commit(base: str, commit: str, patience: float, pause: float = 10.0) -> str | None:
    """Waits until the published preview is the build from this commit.

    A host can go on serving the previous build for some minutes after a deploy.
    Returns None once the right build answers, or what was found when patience ran out.
    """
    deadline = time.monotonic() + patience
    while True:
        found = published_commit(base)
        if found == commit:
            return None
        if time.monotonic() >= deadline:
            return found or "no build at all"
        time.sleep(pause)


def forms_of(path: str) -> list[str]:
    """The three ways an address gets requested: as written, with a slash, with .html."""
    if path == "/":
        return ["/", "/index.html"]
    return [path, f"{path}/", f"{path}.html"]


@dataclass
class Row:
    entry: Entry
    answers: dict[str, Answer]  # by form: "written", "slash", "html"
    problem: str | None = None

    @property
    def own(self) -> Answer:
        """The answer on the address the page is built at."""
        return self.answers["slash" if self.entry.folder_style else "written"]


def judge(entry: Entry, entries: list[Entry], answer: Answer, settings: Settings, origin_path: str) -> str | None:
    """Says what is wrong with the answer on an entry's own address, or None."""
    if answer.error:
        return f"no answer ({answer.error})"
    if entry.keep:
        if answer.status != 200:
            return f"answered {answer.status}, expected 200"
        wanted = canonical_for(settings, entry.url)
        if not same_address(answer.canonical, wanted):
            return f"served a page whose canonical is {answer.canonical!r}, expected {wanted}"
        if answer.noindex != settings.staging:
            return "carries noindex on the live site" if answer.noindex else "has no noindex on the preview"
        return None
    target = target_url(entry, entries)
    if answer.status == 200:
        if answer.forwards_to != settings.baseurl + target:
            return f"should forward to {settings.baseurl + target}, but forwards to {answer.forwards_to!r}"
        return None
    if answer.status in (301, 308):
        landed = urlsplit(urljoin("http://host" + origin_path + entry.path, answer.location or "")).path
        if landed != origin_path + target:
            return f"redirects to {answer.location}, expected {origin_path + target}"
        return None
    return f"answered {answer.status}, expected a redirect to {target}"


def check_live(base: str, settings: Settings, entries: list[Entry], spike: list[str], asker=ask) -> dict:
    """Requests every address and returns the rows, the spike answers and the extras."""
    origin_path = urlsplit(base).path.rstrip("/")
    rows: list[Row] = []
    for entry in entries:
        answers = {}
        for form, request in zip(("written", "slash", "html"), forms_of(entry.path)):
            answers[form] = asker(base, request)
        if entry.path == "/":
            answers["html"] = answers.pop("slash")  # the home page has no slash form
        row = Row(entry, answers)
        row.problem = judge(entry, entries, row.own, settings, origin_path)
        rows.append(row)

    spike_requests: list[str] = []
    for permalink in spike:
        bare = permalink.rstrip("/")
        for request in (bare, f"{bare}/", f"{bare}.html"):
            if request not in spike_requests:
                spike_requests.append(request)
    spike_answers = [asker(base, request) for request in spike_requests]

    extras: list[tuple[str, Answer, str | None]] = []
    missing = asker(base, MISSING_ADDRESS)
    extras.append(("An address that does not exist", missing,
                   None if missing.status == 404 else f"answered {missing.status}, expected 404"))

    return {"rows": rows, "spike": spike_answers, "extras": extras, "stylesheets": _stylesheets(base, rows, asker)}


def _stylesheets(base: str, rows: list[Row], asker) -> list[tuple[str, Answer, str | None]]:
    """Requests the stylesheet of the first kept page, to prove asset paths work under the base."""
    for row in rows:
        if not row.entry.keep:
            continue
        if row.own.status != 200:
            continue
        page = base + row.own.request
        call = urllib.request.Request(page, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(call, timeout=20) as response:
                facts = read_page(response.read().decode("utf-8", errors="replace"))
        except (urllib.error.URLError, TimeoutError, OSError):
            return []
        found = []
        for href in facts.stylesheets:
            absolute = urljoin(page, href)
            if not absolute.startswith(base):
                continue
            answer = asker(base, absolute[len(base):])
            found.append((href, answer, None if answer.status == 200 else f"answered {answer.status}, expected 200"))
        return found
    return []


def describe(answer: Answer, row: Row | None, settings: Settings) -> str:
    """One table cell: what came back for a request."""
    if answer.error:
        return f"no answer ({answer.error})"
    if answer.status in (301, 302, 303, 307, 308):
        return f"{answer.status} to `{answer.location}`"
    if answer.status != 200:
        return str(answer.status)
    if answer.forwards_to:
        return f"200, forwards to `{answer.forwards_to}`"
    if answer.spike_file:
        return f"200, file `{answer.spike_file}`"
    text = "200"
    if row is not None and row.entry.keep:
        if not same_address(answer.canonical, canonical_for(settings, row.entry.url)):
            text += f", a different page (canonical `{answer.canonical}`)"
        elif answer.placeholder:
            text += ", placeholder"
    return text


def live_markdown(result: dict, base: str, settings: Settings, commit: str | None) -> str:
    rows: list[Row] = result["rows"]
    failed = [row for row in rows if row.problem]
    failed_extras = [item for item in result["extras"] + result["stylesheets"] if item[2]]
    kept = [row for row in rows if row.entry.keep]
    placeholders = sum(1 for row in kept if row.own.placeholder)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [f"## URL check: {'preview' if settings.staging else 'live'} site", ""]
    lines.append(f"Base `{base}`, checked {stamp}" + (f", commit `{commit[:7]}`" if commit else "") + ".")
    lines.append("")
    ok = len(rows) - len(failed)
    verdict = "**Passed.**" if not failed and not failed_extras else "**Failed.**"
    lines.append(f"{verdict} {ok} of {len(rows)} addresses answer as the list says: {len(kept)} kept "
                 f"({len(kept) - placeholders} built, {placeholders} placeholders) and {len(rows) - len(kept)} that forward.")
    for row in failed:
        lines.append(f"- `{row.entry.path}`: {row.problem}")
    for label, _, problem in failed_extras:
        lines.append(f"- {label}: {problem}")

    lines += ["", "### Every listed address, in three forms", "",
              "| Address | Becomes | As written | With trailing slash | With .html |", "|---|---|---|---|---|"]
    for row in rows:
        becomes = row.entry.name if row.entry.keep else f"forwards to `{target_url(row.entry, [r.entry for r in rows])}`"
        cells = [describe(row.answers[form], row, settings) if form in row.answers else "n/a"
                 for form in ("written", "slash", "html")]
        lines.append(f"| `{row.entry.path}` | {becomes} | {cells[0]} | {cells[1]} | {cells[2]} |")

    lines += ["", "### What the host does with the other forms", ""]
    lines += _findings(rows, settings)

    if result["spike"]:
        lines += ["", "### Address test pages", "", "| Request | Answer |", "|---|---|"]
        for answer in result["spike"]:
            lines.append(f"| `{answer.request}` | {describe(answer, None, settings)} |")

    lines += ["", "### Other requests", ""]
    for label, answer, problem in result["extras"] + result["stylesheets"]:
        lines.append(f"- {label} (`{answer.request}`): {describe(answer, None, settings)}" + (f". Problem: {problem}" if problem else ""))
    return "\n".join(lines) + "\n"


def _findings(rows: list[Row], settings: Settings) -> list[str]:
    def tally(form: str, chosen: list[Row]) -> str:
        counts: dict[str, int] = {}
        for row in chosen:
            answer = row.answers.get(form)
            if answer is None:
                continue
            if answer.error:
                key = "no answer"
            elif answer.status == 200 and row.entry.keep and not same_address(answer.canonical, canonical_for(settings, row.entry.url)):
                key = "200 with a different page"
            elif answer.status in (301, 302, 307, 308):
                key = f"{answer.status} redirect"
            else:
                key = str(answer.status)
            counts[key] = counts.get(key, 0) + 1
        return ", ".join(f"{count} answered {key}" for key, count in sorted(counts.items())) or "none requested"

    plain = [row for row in rows if row.entry.path != "/"]
    lines = [
        f"- With a trailing slash: {tally('slash', plain)}.",
        f"- With .html: {tally('html', rows)}.",
    ]
    for row in rows:
        inside = [other for other in rows if other.entry.path.startswith(row.entry.path + "/")]
        if row.entry.path == "/" or not inside:
            continue
        lines.append(f"- `{row.entry.path}` is also the folder of {', '.join(f'`{other.entry.path}`' for other in inside)}. "
                     f"It answered {describe(row.own, row, settings)}, and the page(s) inside answered "
                     + ", ".join(describe(other.own, other, settings) for other in inside) + ".")
    return lines


def live_json(result: dict, base: str, commit: str | None) -> dict:
    return {
        "base": base,
        "commit": commit,
        "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "addresses": [
            {"path": row.entry.path, "action": row.entry.action, "problem": row.problem,
             "answers": {form: asdict(answer) for form, answer in row.answers.items()}}
            for row in result["rows"]
        ],
        "spike": [asdict(answer) for answer in result["spike"]],
        "other": [{"label": label, "problem": problem, "answer": asdict(answer)}
                  for label, answer, problem in result["extras"] + result["stylesheets"]],
    }


# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("built", "live"))
    parser.add_argument("--staging", action="store_true", help="check against the preview settings in _config.staging.yml")
    parser.add_argument("--site", type=Path, default=ROOT / "_site", help="built: the built site folder")
    parser.add_argument("--base", help="live: where the site is served, if not the address in the settings")
    parser.add_argument("--commit", help="live: the commit that was deployed")
    parser.add_argument("--wait", type=float, default=0, metavar="SECONDS",
                        help="live: wait this long for the preview to show the build from --commit")
    parser.add_argument("--report", type=Path, help="write the report here as Markdown")
    parser.add_argument("--json", type=Path, help="live: write every answer here as JSON")
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    settings = load_settings(args.root, staging=args.staging)
    entries = load_legacy(args.root)

    if args.mode == "built":
        report = check_built(args.site, settings, entries)
        markdown = built_markdown(report, settings)
        ok = report.ok
    else:
        base = (args.base or settings.base).rstrip("/")
        if args.wait and args.commit and settings.staging:
            found = wait_for_commit(base, args.commit, args.wait)
            if found:
                print(f"After {args.wait:.0f} seconds {base} still serves another build ({found}), not commit {args.commit}.")
                return 1
        result = check_live(base, settings, entries, load_spike(args.root) if settings.staging else [])
        markdown = live_markdown(result, base, settings, args.commit)
        ok = not any(row.problem for row in result["rows"]) and not any(
            problem for _, _, problem in result["extras"] + result["stylesheets"])
        if args.json:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(live_json(result, base, args.commit), indent=2) + "\n", encoding="utf-8")

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(markdown, encoding="utf-8")
    print(markdown)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
