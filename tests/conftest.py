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
from PIL import Image

import build_photos

ROOT = Path(__file__).resolve().parent.parent
JEKYLL = shlex.split(os.environ.get("JEKYLL", "bundle exec jekyll"))

# Everything Jekyll reads. Copied to a scratch folder when a test changes the source.
SOURCE_PARTS = ["_config.yml", "_config.staging.yml", "_data", "_includes", "_layouts", "_plugins", "_posts", "assets", "pages",
                "photos", "README.md", "SPEC.md", "site-backup/baseline"]

_PERMALINK = re.compile(r"^permalink:\s*(\S+)\s*$", re.MULTILINE)
_PHOTO_SLOT = re.compile(r"\{%-?\s*include\s+photo-slot\.html\s+what=\"([^\"]*)\"[^%]*%\}")


def build(source: Path, destination: Path, staging: bool, commit: str | None = None, photos: bool = True) -> subprocess.CompletedProcess:
    """Runs a Jekyll build and returns the finished process without raising.

    The build only knows a commit when a test names one, so the tests give the
    same result on a laptop and inside a workflow, where GITHUB_SHA is always set.

    As scripts/build.sh does, the sized copies of the photos are made first. A test
    that wants to see Jekyll meet photos without them passes photos=False.
    """
    if photos:
        build_photos.build(source)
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


def fails_with(source: Path, tmp_path: Path, *messages: str, staging: bool = True, photos: bool = True) -> str:
    """Builds, expects the build to stop, and returns what it printed."""
    process = build(source, tmp_path / "out", staging=staging, photos=photos)
    text = output(process)
    assert process.returncode != 0, "the build should have stopped\n" + text
    for message in messages:
        assert message in text, f"missing {message!r} in:\n{text}"
    assert not (tmp_path / "out" / "index.html").exists(), "a stopped build must not write the site"
    return text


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


def edit_front_matter(file: Path, change) -> None:
    """Lets change() alter the front matter of a page in place, and writes the page back."""
    _, front, body = file.read_text(encoding="utf-8").split("---\n", 2)
    data = yaml.safe_load(front)
    change(data)
    file.write_text("---\n" + yaml.safe_dump(data, sort_keys=False, allow_unicode=True) + "---\n" + body, encoding="utf-8")


def change_record(source: Path, file: str, key: str, value: str, change) -> None:
    """Lets change() alter one record of a data file: the one whose +key+ is +value+."""
    def apply(records):
        change(next(record for record in records if record.get(key) == value))
    edit_yaml(source / "_data" / file, apply)


def kittens_here(source: Path) -> list[dict]:
    """The kitten records that are still with her, read from the data file."""
    kittens = yaml.safe_load((source / "_data" / "kittens.yml").read_text(encoding="utf-8"))
    return [kitten for kitten in kittens if kitten["status"] != "placed"]


def add_photo(source: Path, name: str = "kittens/sample.jpg", size: tuple[int, int] = (1600, 1200), **save) -> Path:
    """Puts a photo into photos/ the way a prepared one arrives: a plain JPEG with no data attached."""
    file = source / "photos" / name
    file.parent.mkdir(parents=True, exist_ok=True)
    picture = Image.linear_gradient("L").resize(size).convert("RGB")
    picture.save(file, "JPEG", quality=80, **save)
    return file


def give_photos(source: Path, name: str = "kittens/sample.jpg") -> None:
    """Her photos arrive: every kitten that is still here gets one, and its sized copies are made."""
    add_photo(source, name)

    def change(kittens):
        for kitten in kittens:
            if kitten["status"] != "placed":
                kitten["photos"] = [name]
    edit_yaml(source / "_data" / "kittens.yml", change)
    problems, _ = build_photos.build(source)
    assert not problems, problems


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


def open_questions(source: Path) -> int:
    """How many facts wait for the owner: in the settings, the site facts, the records and the pages."""
    data = source / "_data"
    config = yaml.safe_load((source / "_config.yml").read_text(encoding="utf-8"))
    facts = yaml.safe_load((data / "site.yml").read_text(encoding="utf-8"))
    count = len(config.get("confirm") or {}) + len(facts.get("confirm") or {})
    for name in ("kittens.yml", "litters.yml"):
        count += sum(1 for record in yaml.safe_load((data / name).read_text(encoding="utf-8")) if record.get("confirm"))
    for file in (source / "pages").glob("*"):
        front = yaml.safe_load(file.read_text(encoding="utf-8").split("---\n", 2)[1])
        count += len(front.get("confirm") or {})
    return count


def kittens_without_photo(source: Path) -> list[str]:
    return [kitten["name"] for kitten in kittens_here(source) if not kitten.get("photos")]


def open_blockers(source: Path) -> int:
    """How many launch blockers a copy of the site has, counted from its source files."""
    return (len(unbuilt(source)) + open_questions(source) + len(photo_slots(source))
            + (1 if kittens_without_photo(source) else 0))


def photos_to_come(source: Path) -> int:
    """How many photos are still to come: the slots on the pages, and one for each kitten here without any."""
    return sum(photo_slots(source).values()) + len(kittens_without_photo(source))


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
    give_photos(source)
    # The owner has answered everything.
    edit_yaml(source / "_config.yml", lambda config: config.pop("confirm", None))
    edit_yaml(source / "_data" / "site.yml", lambda facts: facts.pop("confirm", None))
    for name in ("kittens.yml", "litters.yml"):
        edit_yaml(source / "_data" / name, lambda records: [record.pop("confirm", None) for record in records])
    for file in (source / "pages").glob("*"):
        edit_front_matter(file, lambda front: front.pop("confirm", None))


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
