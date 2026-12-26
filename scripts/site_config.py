"""Reads the settings and lists that the scripts share with the Jekyll build.

Nothing is repeated here: the live address comes from _config.yml, the preview
address from _config.staging.yml, and the addresses from _data/legacy_urls.yml.
The build (_plugins/legacy_redirects.rb) is what validates the list.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    production_url: str  # https://www.example.com, no trailing slash
    url: str  # the origin this build is served from
    baseurl: str  # "" or "/sub-path"
    staging: bool

    @property
    def base(self) -> str:
        """Where this build's home page lives, with no trailing slash."""
        return self.url + self.baseurl


@dataclass(frozen=True)
class Entry:
    """One address from _data/legacy_urls.yml."""

    path: str
    action: str  # "keep" or "redirect"
    name: str | None = None
    chunk: int | None = None
    to: str | None = None
    was: str | None = None
    folder_style: bool = False

    @property
    def keep(self) -> bool:
        return self.action == "keep"

    @property
    def url(self) -> str:
        """The address the built page answers on."""
        return f"{self.path}/" if self.folder_style else self.path


def load_settings(root: Path = ROOT, staging: bool = False) -> Settings:
    config = yaml.safe_load((root / "_config.yml").read_text(encoding="utf-8"))
    if staging:
        config.update(yaml.safe_load((root / "_config.staging.yml").read_text(encoding="utf-8")))
    return Settings(
        production_url=config["production_url"],
        url=config["url"],
        baseurl=config.get("baseurl") or "",
        staging=config.get("staging") is True,
    )


def load_legacy(root: Path = ROOT) -> list[Entry]:
    data = yaml.safe_load((root / "_data" / "legacy_urls.yml").read_text(encoding="utf-8"))
    return [
        Entry(
            path=item["path"],
            action=item["action"],
            name=item.get("name"),
            chunk=item.get("chunk"),
            to=item.get("to"),
            was=item.get("was"),
            folder_style=item.get("folder_style") is True,
        )
        for item in data
    ]


def load_spike(root: Path = ROOT) -> list[str]:
    """The permalinks of the address test pages, or nothing once they are removed."""
    path = root / "_data" / "spike.yml"
    if not path.exists():
        return []
    return [item["permalink"] for item in yaml.safe_load(path.read_text(encoding="utf-8")) or []]


def output_file(url: str) -> str:
    """The file a page at this address is built to, relative to the site folder."""
    if url == "/":
        return "index.html"
    return f"{url[1:]}index.html" if url.endswith("/") else f"{url[1:]}.html"


def target_url(entry: Entry, entries: list[Entry]) -> str:
    """The address a retired entry forwards to, in the form the kept page answers on."""
    for other in entries:
        if other.path == entry.to:
            return other.url
    raise KeyError(f"{entry.path} forwards to {entry.to}, which is not in the list")


if __name__ == "__main__":
    # Prints where a build is served, for the workflows: python3 scripts/site_config.py [--staging]
    import sys

    print(load_settings(staging="--staging" in sys.argv[1:]).base)
