"""scripts/launch_report.py: what still blocks a production build."""

from __future__ import annotations

import launch_report
from conftest import ROOT, add_page


def test_the_repo_today_is_blocked_and_says_by_what():
    state, markdown = launch_report.report(ROOT)
    assert state == "blocked"
    assert "**Not ready: 20 blockers.** A production build stops while any remain: 19 pages to build, 1 fact to confirm." in markdown
    assert "- Unconfirmed in _config.yml: title. Gate G1: the one business name used everywhere" in markdown
    assert "- Not built yet: /availablekittens (Available Kittens, chunk 2)" in markdown
    assert "The site was not built" not in markdown


def test_blocked_only_fails_when_strict(capsys, tmp_path):
    assert launch_report.main(["--report", str(tmp_path / "launch.md")]) == 0
    assert launch_report.main(["--strict"]) == 1
    assert (tmp_path / "launch.md").read_text().startswith("## Launch readiness")
    assert "Not ready: 20 blockers." in capsys.readouterr().out


def test_a_finished_site_is_ready(launch_ready):
    state, markdown = launch_report.report(launch_ready[0])
    assert state == "ready"
    assert "**Ready.** The production build succeeds and every address checks out." in markdown
    assert launch_report.main(["--strict", "--root", str(launch_ready[0])]) == 0


def test_a_build_that_breaks_for_another_reason_always_fails(scratch):
    add_page(scratch, "/book-online")
    state, markdown = launch_report.report(scratch)
    assert state == "broken"
    assert "not because of an open launch blocker" in markdown
    assert "/book-online is retired, but pages/book-online.md answers at /book-online" in markdown
    assert launch_report.main(["--root", str(scratch)]) == 1


def test_a_production_build_that_passes_but_fails_the_url_check_is_broken(launch_ready, tmp_path):
    import shutil
    source = shutil.copytree(launch_ready[0], tmp_path / "source")
    (source / "pages" / "kittens.md").write_text(
        "---\nlayout: default\ntitle: Kittens\npermalink: /kittens\n---\n<a href=\"/nowhere\">A broken link</a>\n", encoding="utf-8")
    state, markdown = launch_report.report(source)
    assert state == "broken"
    assert "the URL check finds 1 problem." in markdown and "link to /nowhere is broken" in markdown
