"""Shared pieces for the tests.

The tests build the real site with Jekyll, so they prove what the build does and
not what a stand-in would do. The Jekyll command comes from the JEKYLL environment
variable and defaults to the Bundler one used in the workflows.
"""

from __future__ import annotations

import os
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
                "README.md", "SPEC.md"]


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


def add_page(source: Path, permalink: str, name: str = "", body: str = "A finished page.") -> Path:
    """Adds a real page at an address, the way a later chunk will."""
    pages = source / "pages"
    pages.mkdir(exist_ok=True)
    file = pages / ((name or permalink.strip("/").replace("/", "-") or "home") + ".md")
    file.write_text(f"---\nlayout: default\ntitle: Page at {permalink}\npermalink: {permalink}\n---\n{body}\n", encoding="utf-8")
    return file


def finish_everything(source: Path) -> None:
    """Clears every launch blocker in a scratch copy: all kept pages built, nothing to confirm."""
    legacy = yaml.safe_load((source / "_data" / "legacy_urls.yml").read_text(encoding="utf-8"))
    for item in legacy:
        if item["action"] == "keep" and not item["path"].startswith("/post/"):
            add_page(source, item["path"] + ("/" if item.get("folder_style") else ""))
    for post in (source / "_posts").glob("*.md"):
        text = post.read_text(encoding="utf-8")
        post.write_text(text.replace("layout: placeholder", "layout: default").replace("placeholder: true", "placeholder: false"), encoding="utf-8")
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
