"""scripts/check_privacy.py: no line that names a buyer may be committed.

Every label below is put together from parts, so that this file never holds one
itself and the check can read the whole repo without an exception list. The
names are made up.
"""

from __future__ import annotations

import gzip

import pytest

import check_privacy
from check_privacy import buyer_lines, check, repo_files
from conftest import ROOT

NBSP = "&" + "nbsp;"


def label(status: str, rest: str, dash: str = " - ") -> str:
    return status + dash + rest


@pytest.mark.parametrize("text", [
    label("Reserved", "Jordan P - Cary, NC"),
    label("Reserved", "Jordan"),
    label("RESERVED", "Jordan P. - Cary, NC"),
    label("Reserved", "Jordan P & Sam Q - Cary, NC"),
    label("Reserved", "Jordan P - moving to Cary, NC"),
    label("Reserved", "Jordan P - Cary, NC", dash=" \u2013 "),
    label("Reserved", "Jordan P - Cary, NC", dash=" \u2014 "),
    label("Reserved", "Jordan P - Cary, NC", dash="-"),
    label("Reserved", "Jordan P - Cary, NC", dash=f" -{NBSP} "),
    label("Reserved", "Jordan P - Cary, NC", dash=f"{NBSP} - "),
    label("Reserved", "Jordan P - Cary, NC", dash="\u00a0-\u00a0"),
    label("Sold", "Jordan P - Cary, NC"),
    label("Pending", "Jordan P - Cary, NC"),
    "<span>" + label("Reserved", "Jordan P - Cary, NC") + "</span>",
    '{"label":"' + label("Reserved", "Jordan P - Cary, NC") + '"}',
    "Luna, blue and white female. " + label("Reserved", "Jordan P - Cary, NC") + " Go Home Jan. 3",
], ids=lambda text: text[:44])
def test_a_buyer_label_is_caught(text):
    assert buyer_lines(text) == [1]


@pytest.mark.parametrize("text", [
    "Reserved",
    "Status: Reserved. Go Home Jan. 3, 2027",
    "Reserved for waitlist families first",
    label("All kittens in this litter are reserved", "see the waitlist"),
    label("Available", "Christmas Eve"),
    label("Sold", "Litter A"),  # a Wix page title, on every raw page
    '"title":"' + label("Sold", "Litter A") + '","pageUriSEO":"sold-litter-a"',
    "The form is `" + label("Reserved", "<name> - <town>") + "`",
    "reserved-kittens.html",
    label("Pending", "deposit due in 48 hours"),
], ids=lambda text: text[:44])
def test_ordinary_text_is_not_taken_for_a_buyer(text):
    assert buyer_lines(text) == []


def test_line_numbers_are_reported():
    text = "\n".join(["Luna", label("Reserved", "Jordan P - Cary, NC"), "Milo", "Available", label("Sold", "Sam Q - Apex, NC")])
    assert buyer_lines(text) == [2, 5]


def test_a_report_gives_the_place_and_never_the_name(tmp_path):
    (tmp_path / "pages").mkdir()
    (tmp_path / "pages" / "kittens.md").write_text("Luna\n" + label("Reserved", "Jordan P - Cary, NC") + "\n", encoding="utf-8")
    (tmp_path / "clean.md").write_text("Luna\nReserved\n", encoding="utf-8")
    packed = "\n".join(label("Reserved", f"Buyer{letter} - Cary, NC") for letter in "ABCDEFG")
    (tmp_path / "page.html.gz").write_bytes(gzip.compress(packed.encode("utf-8")))
    (tmp_path / "broken.gz").write_bytes(b"not gzip at all")
    (tmp_path / "photo.jpg").write_bytes(b"\xff\xd8\x00\x00" + label("Reserved", "Jordan P - Cary").encode())
    files = sorted(file for file in tmp_path.rglob("*") if file.is_file())
    problems = check(files, tmp_path)
    assert problems == [
        "page.html.gz: a buyer is named on lines 1, 2, 3, 4, 5 and more.",
        "pages/kittens.md: a buyer is named on line 2.",
    ]
    assert "Jordan" not in "".join(problems) and "Cary" not in "".join(problems)


def test_without_git_the_whole_tree_is_read_except_what_is_never_committed(tmp_path):
    for name in ("README.md", "pages/kittens.md", "_site/kittens.html", "vendor/bundle/x.rb",
                 "site-backup/snapshot/text/kittens.txt", "site-backup/README.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("text", encoding="utf-8")
    found = sorted(file.relative_to(tmp_path).as_posix() for file in repo_files(tmp_path))
    assert found == ["README.md", "pages/kittens.md", "site-backup/README.md"]


def test_command_line_fails_on_a_named_buyer_and_keeps_the_name_out_of_its_output(tmp_path, capsys):
    (tmp_path / "data.yml").write_text("note: " + label("Reserved", "Jordan P - Cary, NC") + "\n", encoding="utf-8")
    assert check_privacy.main([str(tmp_path)]) == 1
    printed = capsys.readouterr().out
    assert "data.yml: a buyer is named on line 1." in printed and "buyers are named in 1 of them." in printed
    assert "Jordan" not in printed


def test_this_repo_names_no_buyer(capsys):
    assert check_privacy.main([]) == 0
    assert "no buyer is named." in capsys.readouterr().out


def test_the_snapshot_folder_is_never_committed():
    assert "/site-backup/snapshot/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
