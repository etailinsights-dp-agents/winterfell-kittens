"""Shared pieces for the tests.

The tests build the real site with Jekyll, so they prove what the build does and
not what a stand-in would do. The Jekyll command comes from the JEKYLL environment
variable and defaults to the Bundler one used in the workflows.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
JEKYLL = shlex.split(os.environ.get("JEKYLL", "bundle exec jekyll"))

# Everything Jekyll reads. Copied to a scratch folder when a test changes the source.
SOURCE_PARTS = ["_config.yml", "_config.staging.yml", "_data", "_includes", "_layouts", "_plugins", "_posts", "assets", "pages",
                "README.md", "SPEC.md", "site-backup/baseline"]

_PERMALINK = re.compile(r"^permalink:\s*(\S+)\s*$", re.MULTILINE)
_PHOTO_SLOT = re.compile(r"\{%-?\s*include\s+photo-slot\.html\s+what=\"([^\"]*)\"[^%]*%\}")


def build(source: Path, destination: Path, staging: bool, commit: str | None = None) -> subprocess.CompletedProcess:
    """Runs a Jekyll build and returns the finished process without raising.

    The build only knows a commit when a test names one, so the tests give the
    same result on a laptop and inside a workflow, where GITHUB_SHA is always set.
    """
    configs = [source / "_config.yml"] + ([source / "_config.staging.yml"] if staging else [])
    command = JEKYLL + [
        "build", "--source", str(source), "--destination", str(destination),
        "--config", ",".join(str(config) for config in configs), "--disable-disk-cache",
    ]
    environment = {key: value for key, value in os.environ.items() if key != "GITHUB_SHA"}
    if commit:
        environment["GITHUB_SHA"] = commit
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=300, env=environment)


def output(process: subprocess.CompletedProcess) -> str:
    return process.stdout + process.stderr


def copy_source(target: Path) -> Path:
    """Copies the site's source to a scratch folder and returns it."""
    target.mkdir(parents=True, exist_ok=True)
    for part in SOURCE_PARTS:
        item = ROOT / part
        if item.is_dir():
            shutil.copytree(item, target / part)
        elif item.is_file():
            shutil.copy2(item, target / part)
    return target


def edit_yaml(path: Path, change) -> None:
    """Loads a YAML file, lets change() alter the data in place, and writes it back."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def add_page(source: Path, permalink: str, name: str = "", body: str = "<h1>A finished page</h1>\n<p>Its text.</p>") -> Path:
    """Adds a real page at an address, the way a later chunk will."""
    pages = source / "pages"
    pages.mkdir(exist_ok=True)
    file = pages / ((name or permalink.strip("/").replace("/", "-") or "home") + ".md")
    file.write_text(
        f"---\nlayout: default\ntitle: Page at {permalink}\ndescription: What the page at {permalink} is about.\n"
        f"permalink: {permalink}\n---\n{body}\n", encoding="utf-8")
    return file


def page_addresses(source: Path) -> set[str]:
    """The address of every page that has a source file in pages/."""
    return {match.group(1) for file in (source / "pages").glob("*") for match in [_PERMALINK.search(file.read_text(encoding="utf-8"))] if match}


def unbuilt(source: Path) -> list[str]:
    """Kept addresses that still have no page of their own, the blog post included."""
    legacy = yaml.safe_load((source / "_data" / "legacy_urls.yml").read_text(encoding="utf-8"))
    built = page_addresses(source)
    waiting = []
    for item in legacy:
        if item["action"] != "keep":
            continue
        if item["path"].startswith("/post/"):
            post = next((source / "_posts").glob(f"*-{item['path'].rsplit('/', 1)[1]}.md"))
            if "placeholder: true" in post.read_text(encoding="utf-8"):
                waiting.append(item["path"])
        elif item["path"] not in built and item["path"] + "/" not in built:
            waiting.append(item["path"])
    return waiting


def photo_slots(source: Path) -> dict[str, int]:
    """How many photos are still to come, for each page that waits for any."""
    found = {}
    for file in (source / "pages").glob("*"):
        text = file.read_text(encoding="utf-8")
        count = len(_PHOTO_SLOT.findall(text))
        if count:
            found[_PERMALINK.search(text).group(1)] = count
    return found


def open_blockers(source: Path) -> int:
    """How many launch blockers a copy of the site has, counted from its source files."""
    config = yaml.safe_load((source / "_config.yml").read_text(encoding="utf-8"))
    return len(unbuilt(source)) + len(config.get("confirm") or {}) + len(photo_slots(source))


def finish_everything(source: Path) -> None:
    """Clears every launch blocker in a scratch copy: all kept pages built, every
    photo in place and nothing left to confirm."""
    legacy = yaml.safe_load((source / "_data" / "legacy_urls.yml").read_text(encoding="utf-8"))
    built = page_addresses(source)
    for item in legacy:
        address = item["path"] + ("/" if item.get("folder_style") else "")
        if item["action"] == "keep" and not item["path"].startswith("/post/") and address not in built:
            add_page(source, address)
    for post in (source / "_posts").glob("*.md"):
        text = post.read_text(encoding="utf-8")
        text = text.replace("layout: placeholder", "layout: default")
        text = text.replace("placeholder: true", "placeholder: false\ndescription: What the post is about.")
        post.write_text(text.rstrip("\n") + "\n\n# The post\n\nIts text.\n", encoding="utf-8")
    # Her photos arrive: each waiting slot becomes a picture.
    for file in (source / "pages").glob("*"):
        text = file.read_text(encoding="utf-8")
        picture = "<img src=\"{{ '/assets/img/share.jpg' | relative_url }}\" alt=\"\\1\" width=\"1200\" height=\"630\">"
        file.write_text(_PHOTO_SLOT.sub(picture, text), encoding="utf-8")
    edit_yaml(source / "_config.yml", lambda config: config.pop("confirm", None))


@pytest.fixture(scope="session")
def preview_site(tmp_path_factory) -> Path:
    """The repo's own preview build, built once for the whole test run."""
    destination = tmp_path_factory.mktemp("preview") / "site"
    process = build(ROOT, destination, staging=True)
    assert process.returncode == 0, output(process)
    return destination


@pytest.fixture(scope="session")
def launch_ready(tmp_path_factory) -> tuple[Path, Path]:
    """A scratch copy with every blocker cleared, built for production: (source, site)."""
    work = tmp_path_factory.mktemp("launch")
    source = copy_source(work / "source")
    finish_everything(source)
    process = build(source, work / "site", staging=False)
    assert process.returncode == 0, output(process)
    return source, work / "site"


@pytest.fixture
def scratch(tmp_path) -> Path:
    """A private copy of the site's source that a test may change."""
    return copy_source(tmp_path / "source")
