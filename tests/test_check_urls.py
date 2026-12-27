"""scripts/check_urls.py: the check on a built folder and the check on a running site."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

import check_urls
from check_urls import Answer, check_built, check_live, forms_of, same_address
from conftest import ROOT, build, output, unbuilt
from ghpages_emulator import serve
from site_config import load_legacy, load_settings, load_spike, output_file

PREVIEW = load_settings(ROOT, staging=True)
PRODUCTION = load_settings(ROOT, staging=False)
LEGACY = load_legacy(ROOT)
BASE = "/winterfell-kittens"
WAITING = len(unbuilt(ROOT))  # kept pages that are still placeholders, counted from the source files
DONE = 19 - WAITING


@pytest.fixture
def site(preview_site, tmp_path) -> Path:
    """A private copy of the preview build that a test may damage."""
    return Path(shutil.copytree(preview_site, tmp_path / "site"))


def rewrite(file: Path, old: str, new: str) -> None:
    text = file.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {file.name}"
    file.write_text(text.replace(old, new), encoding="utf-8")


# Small helpers

def test_settings_come_from_the_config_files():
    assert PRODUCTION.base == "https://www.winterfellsiberiankittens.com"
    assert PRODUCTION.staging is False
    assert PREVIEW.base == "https://etailinsights-dp-agents.github.io/winterfell-kittens"
    assert PREVIEW.production_url == PRODUCTION.production_url
    assert PREVIEW.staging is True


@pytest.mark.parametrize("url, file", [
    ("/", "index.html"), ("/kittens", "kittens.html"), ("/litter/a-litter---available", "litter/a-litter---available.html"),
    ("/adoptionapplication/", "adoptionapplication/index.html"),
])
def test_output_file(url, file):
    assert output_file(url) == file


def test_forms_of_an_address():
    assert forms_of("/kittens") == ["/kittens", "/kittens/", "/kittens.html"]
    assert forms_of("/") == ["/", "/index.html"]


def test_same_address_treats_the_bare_origin_like_the_home_page():
    assert same_address("https://www.example.com", "https://www.example.com/")
    assert same_address("https://www.example.com/", "https://www.example.com/")
    assert not same_address("https://www.example.com/kittens/", "https://www.example.com/kittens")
    assert not same_address(None, "https://www.example.com/")


# Built site

def test_built_check_passes_on_the_preview_build(preview_site):
    report = check_built(preview_site, PREVIEW, LEGACY)
    assert report.problems == []
    assert (report.kept, report.built, report.placeholders, report.stubs) == (19, DONE, WAITING, 8)
    assert report.links_checked > 50


def test_built_check_passes_on_a_finished_production_build(launch_ready):
    report = check_built(launch_ready[1], PRODUCTION, LEGACY)
    assert report.problems == []
    assert (report.kept, report.built, report.placeholders, report.stubs) == (19, 19, 0, 8)


def test_built_check_refuses_a_preview_build_as_production(preview_site):
    problems = check_built(preview_site, PRODUCTION, LEGACY).problems
    assert any("still a placeholder in a production build" in problem for problem in problems)
    assert any("carries noindex in a production build" in problem for problem in problems)


@pytest.mark.parametrize("damage, message", [
    (lambda site: (site / "kittens.html").unlink(), "/kittens: kittens.html was not built."),
    (lambda site: (site / "sold-litter-a.html").unlink(), "/sold-litter-a: sold-litter-a.html was not built."),
    (lambda site: rewrite(site / "faqs.html", "winterfellsiberiankittens.com/faqs", "winterfellsiberiankittens.com/faq"),
     "/faqs: canonical is 'https://www.winterfellsiberiankittens.com/faq'"),
    (lambda site: rewrite(site / "contact.html", '<meta name="robots" content="noindex, nofollow">', ""),
     "contact.html: no noindex tag in a preview build."),
    (lambda site: rewrite(site / "book-online.html", "url=/winterfell-kittens/adoptionapplication", "url=/winterfell-kittens/contact"),
     "/book-online: should forward at once to /winterfell-kittens/adoptionapplication"),
    (lambda site: rewrite(site / "book-online.html", 'content="0; url=', 'content="5; url='),
     "/book-online: should forward at once"),
    (lambda site: rewrite(site / "blog.html", "<main", '<a href="/contact">Contact</a><main'),
     "blog.html: /contact is a hard-coded root path."),
    (lambda site: rewrite(site / "blog.html", "<main", '<img src="/winterfell-kittens/assets/img/missing.jpg" alt=""><main'),
     "blog.html: link to /winterfell-kittens/assets/img/missing.jpg is broken: no such file."),
    (lambda site: rewrite(site / "blog.html", "<main", '<a href="/winterfell-kittens/spike/folder">x</a><main'),
     "is broken: it needs a trailing slash, so the host would redirect."),
    (lambda site: rewrite(site / "litter" / "a-litter---available.html", "<body>", '<body><a href="../nowhere">x</a>'),
     "litter/a-litter---available.html: link to ../nowhere is broken"),
    (lambda site: ((site / "kittens").mkdir(), (site / "kittens" / "index.html").write_text((site / "kittens.html").read_text())),
     "/kittens: both kittens.html and kittens/index.html were built."),
    (lambda site: rewrite(site / "assets" / "css" / "preview.css", ".preview-banner {", ".preview-banner { background: url(/assets/img/x.png);"),
     "assets/css/preview.css: url(/assets/img/x.png) is a root path."),
    (lambda site: rewrite(site / "kittens.html", "</head>", '<meta http-equiv="refresh" content="0; url=/winterfell-kittens/blog"></head>'),
     "/kittens: a kept page must not forward anywhere"),
], ids=["kept-missing", "stub-missing", "wrong-canonical", "noindex-missing", "stub-wrong-target", "stub-delayed",
        "root-path", "broken-image", "link-needs-slash", "broken-relative-link", "two-files-one-address", "css-root-path",
        "kept-page-forwards"])
def test_built_check_catches(site, damage, message):
    damage(site)
    problems = check_built(site, PREVIEW, LEGACY).problems
    assert any(message in problem for problem in problems), problems


def test_built_check_accepts_relative_links_and_links_to_other_sites(site):
    rewrite(site / "litter" / "a-litter---available.html", "<body>",
            '<body><a href="../kittens">a</a><a href="https://tica.org/x">b</a><a href="#top">c</a><a href="mailto:a@b.co">d</a>')
    assert check_built(site, PREVIEW, LEGACY).problems == []


def test_command_line_reports_and_sets_the_exit_status(site, tmp_path, capsys):
    report = tmp_path / "reports" / "built.md"
    assert check_urls.main(["built", "--site", str(site), "--staging", "--report", str(report)]) == 0
    assert f"**Passed.** 19 kept addresses ({DONE} built, {WAITING} placeholders), 8 redirect stubs" in report.read_text()
    (site / "kittens.html").unlink()
    assert check_urls.main(["built", "--site", str(site), "--staging"]) == 1
    printed = capsys.readouterr().out
    # The missing page, plus each file that links to it: the six stubs that forward
    # there and every page, through its menu.
    assert "- /kittens: kittens.html was not built." in printed
    linking = [file for file in site.rglob("*.html") if '"/winterfell-kittens/kittens"' in file.read_text(encoding="utf-8")
               or "url=/winterfell-kittens/kittens\"" in file.read_text(encoding="utf-8")]
    assert len(linking) == 6 + 26
    assert printed.count("link to /winterfell-kittens/kittens is broken: no such file.") == len(linking)
    assert f"**Failed: {len(linking) + 1} problems.**" in printed


# Running site

def test_live_check_passes_against_the_local_stand_in(preview_site):
    with serve(preview_site, BASE) as base:
        result = check_live(base, PREVIEW, LEGACY, load_spike(ROOT))
    rows = {row.entry.path: row for row in result["rows"]}
    assert len(rows) == 27
    assert [row.problem for row in rows.values() if row.problem] == []

    waiting = rows["/faqs"].answers
    assert (waiting["written"].status, waiting["slash"].status, waiting["html"].status) == (200, 404, 200)
    assert waiting["written"].placeholder and waiting["written"].noindex

    kittens = rows["/kittens"].answers["written"]
    assert kittens.status == 200 and not kittens.placeholder and kittens.noindex, "built in Chunk 2, and still a preview"
    assert kittens.title == "Kittens (List) | Winterfellcats"

    home = rows["/"].answers
    assert set(home) == {"written", "html"} and home["html"].request == "/index.html"

    stub = rows["/sold-litters-b-i"].answers["written"]
    assert stub.status == 200 and stub.forwards_to == "/winterfell-kittens/kittens"
    assert rows["/sold-litters-b-i/kittensocialziation"].answers["written"].status == 200

    spike = {answer.request: answer for answer in result["spike"]}
    assert spike["/spike/both"].spike_file == "spike/both.html"
    assert spike["/spike/both/"].spike_file == "spike/both/index.html"
    assert (spike["/spike/folder"].status, spike["/spike/folder"].location) == (301, f"{BASE}/spike/folder/")
    assert spike["/spike/parent/"].status == 404

    assert [(answer.status, problem) for _, answer, problem in result["extras"]] == [(404, None)]
    assert [(href, answer.status) for href, answer, _ in result["stylesheets"]] == [
        (f"{BASE}/assets/css/site.css", 200), (f"{BASE}/assets/css/preview.css", 200)]


def test_live_report_has_a_row_for_every_address_and_form(preview_site):
    with serve(preview_site, BASE) as base:
        result = check_live(base, PREVIEW, LEGACY, load_spike(ROOT))
    markdown = check_urls.live_markdown(result, "https://example.test" + BASE, PREVIEW, "abc1234def")
    assert f"**Passed.** 27 of 27 addresses answer as the list says: 19 kept ({DONE} built, {WAITING} placeholders) and 8 that forward." in markdown
    assert "| `/faqs` | FAQ | 200, placeholder | 404 | 200, placeholder |" in markdown
    assert "| `/kittens` | Kitten gallery | 200 | 404 | 200 |" in markdown
    assert "| `/sold-litter-a` | forwards to `/kittens` | 200, forwards to `/winterfell-kittens/kittens` | 404 |" in markdown
    assert "| `/` | Home | 200 | n/a | 200 |" in markdown, "the home page is built, so it is no placeholder"
    assert "- With a trailing slash: 26 answered 404." in markdown
    assert "`/adoptionapplication` is also the folder of `/adoptionapplication/waitlist`. It answered 200, placeholder" in markdown
    assert "| `/spike/both/` | 200, file `spike/both/index.html` |" in markdown
    assert "commit `abc1234`" in markdown
    assert len([line for line in markdown.splitlines() if line.startswith("| `/")]) == 27 + 15

    record = check_urls.live_json(result, base, "abc1234def")
    assert len(record["addresses"]) == 27 and record["addresses"][0]["answers"]["written"]["status"] == 200


def test_live_check_fails_when_a_parent_address_only_answers_as_a_folder(preview_site):
    acting = {"/adoptionapplication": (301, f"{BASE}/adoptionapplication/")}
    with serve(preview_site, BASE, overrides=acting) as base:
        result = check_live(base, PREVIEW, LEGACY, [])
    problems = {row.entry.path: row.problem for row in result["rows"] if row.problem}
    assert problems == {"/adoptionapplication": "answered 301, expected 200"}


def test_live_check_accepts_a_server_side_redirect_for_a_retired_address(preview_site):
    acting = {"/book-online": (301, f"{BASE}/adoptionapplication"), "/coming-soon-02": (308, "kittenpickup")}
    with serve(preview_site, BASE, overrides=acting) as base:
        result = check_live(base, PREVIEW, LEGACY, [])
    assert [row.problem for row in result["rows"] if row.problem] == []


def test_live_check_rejects_a_redirect_to_the_wrong_place(preview_site):
    acting = {"/book-online": (301, f"{BASE}/contact"), "/sold-litter-a": (302, f"{BASE}/kittens")}
    with serve(preview_site, BASE, overrides=acting) as base:
        result = check_live(base, PREVIEW, LEGACY, [])
    problems = {row.entry.path: row.problem for row in result["rows"] if row.problem}
    assert problems["/book-online"] == f"redirects to {BASE}/contact, expected {BASE}/adoptionapplication"
    assert problems["/sold-litter-a"] == "answered 302, expected a redirect to /kittens"


def test_live_check_rejects_the_wrong_page_and_a_dead_host(preview_site):
    def asker(base: str, request: str) -> Answer:
        if request == "/faqs":
            return Answer(request=request, status=200, canonical="https://www.winterfellsiberiankittens.com/contact", noindex=True)
        if request == "/contact":
            return Answer(request=request, error="timed out")
        if request == "/blog":
            return Answer(request=request, status=200, canonical="https://www.winterfellsiberiankittens.com/blog", noindex=False)
        return check_urls.ask(base, request)

    with serve(preview_site, BASE) as base:
        result = check_live(base, PREVIEW, LEGACY, [], asker=asker)
    problems = {row.entry.path: row.problem for row in result["rows"] if row.problem}
    assert problems == {
        "/faqs": "served a page whose canonical is 'https://www.winterfellsiberiankittens.com/contact', expected https://www.winterfellsiberiankittens.com/faqs",
        "/contact": "no answer (timed out)",
        "/blog": "has no noindex on the preview",
    }
    markdown = check_urls.live_markdown(result, base, PREVIEW, None)
    assert "**Failed.** 24 of 27 addresses answer as the list says" in markdown
    assert "| `/faqs` | FAQ | 200, a different page (canonical `https://www.winterfellsiberiankittens.com/contact`) |" in markdown


def test_live_check_of_a_finished_production_build(launch_ready):
    with serve(launch_ready[1], "") as base:
        result = check_live(base, PRODUCTION, LEGACY, [])
    assert [row.problem for row in result["rows"] if row.problem] == []
    assert not result["rows"][1].answers["written"].placeholder
    assert result["rows"][-1].answers["written"].forwards_to == "/kittenpickup"


def test_live_check_notices_noindex_on_the_live_site(preview_site):
    with serve(preview_site, "") as base:
        result = check_live(base, PRODUCTION, LEGACY, [])
    assert result["rows"][1].problem == "carries noindex on the live site"


def test_command_line_live_mode_writes_both_reports(preview_site, tmp_path):
    with serve(preview_site, BASE) as base:
        status = check_urls.main(["live", "--staging", "--base", base, "--commit", "0123456789",
                                  "--report", str(tmp_path / "live.md"), "--json", str(tmp_path / "live.json")])
    assert status == 0
    assert "## URL check: preview site" in (tmp_path / "live.md").read_text()
    assert '"commit": "0123456789"' in (tmp_path / "live.json").read_text()


# Only website files may be published

@pytest.mark.parametrize("name, message", [
    ("site-backup/index.html", "site-backup/index.html: this folder must never be published."),
    ("scripts/check_urls.py", "scripts/check_urls.py: this folder must never be published."),
    ("Gemfile.lock", "Gemfile.lock: not a website file."),
    ("requirements.txt.bak", "requirements.txt.bak: not a website file."),
    ("notes/plan.md", "notes/plan.md: not a website file."),
], ids=["backup", "scripts", "lockfile", "stray-file", "markdown"])
def test_built_check_refuses_to_publish_anything_but_website_files(site, name, message):
    (site / name).parent.mkdir(parents=True, exist_ok=True)
    (site / name).write_text('<meta name="robots" content="noindex">', encoding="utf-8")
    problems = check_built(site, PREVIEW, LEGACY).problems
    assert any(message in problem for problem in problems), problems


def test_the_real_build_publishes_nothing_from_the_repo_but_the_site(preview_site):
    top = sorted(item.name for item in preview_site.iterdir())
    for private in ("site-backup", "scripts", "tests", "README.md", "SPEC.md", "Gemfile", "requirements.txt", "pytest.ini", "_reports"):
        assert private not in top
    assert {file.suffix for file in preview_site.rglob("*") if file.is_file()} == {".html", ".css", ".js", ".woff2", ".jpg", ".png", ".txt"}
    assert sorted(file.name for file in preview_site.rglob("*.txt")) == ["OFL-Cormorant-Garamond.txt", "OFL-Jost.txt"]


# Waiting for the right build after a deploy

def test_the_preview_map_names_its_commit_when_built_by_a_workflow(scratch, tmp_path):
    process = build(scratch, tmp_path / "site", staging=True, commit="0123456789abcdef0123456789abcdef01234567")
    assert process.returncode == 0, output(process)
    with serve(tmp_path / "site", BASE) as base:
        assert check_urls.published_commit(base) == "0123456789abcdef0123456789abcdef01234567"
        assert check_urls.wait_for_commit(base, "0123456789abcdef0123456789abcdef01234567", patience=0) is None
        assert check_urls.wait_for_commit(base, "f" * 40, patience=0.2, pause=0.05) == "0123456789abcdef0123456789abcdef01234567"
        status = check_urls.main(["live", "--staging", "--base", base, "--commit", "f" * 40, "--wait", "0.2"])
    assert status == 1


def test_a_build_outside_a_workflow_names_no_commit(preview_site):
    with serve(preview_site, BASE) as base:
        assert check_urls.published_commit(base) is None
        assert check_urls.wait_for_commit(base, "f" * 40, patience=0) == "no build at all"
    assert check_urls.published_commit("http://127.0.0.1:9") is None
