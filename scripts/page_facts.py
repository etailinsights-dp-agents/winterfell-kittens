"""Reads the facts that matter for search out of one HTML page.

The snapshot of the Wix site and the checks on the rebuilt site both use this
module, so "the title", "the H1" and "the text" of a page mean the same thing
on both sides of a comparison.

Only the Python standard library is used.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

# Text inside these elements is not page text.
_SKIPPED = {"script", "style", "noscript", "template", "svg"}

# A new line starts at each of these, so words in neighbouring blocks never run together.
_BLOCKS = {
    "address", "article", "aside", "blockquote", "br", "button", "dd", "details", "dialog",
    "div", "dl", "dt", "fieldset", "figcaption", "figure", "footer", "form", "h1", "h2",
    "h3", "h4", "h5", "h6", "header", "hr", "li", "main", "nav", "ol", "option", "p", "pre",
    "section", "summary", "table", "tbody", "td", "tfoot", "th", "thead", "tr", "ul",
}

_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}

# Attributes the preview build sets so that the checks can tell what a page is.
_MARKERS = {"data-placeholder", "data-spike-file", "data-build-commit", "data-photo-placeholder", "data-site-nav"}
_SPACES = re.compile(r"[ \t\r\f\v\u00a0\u200b]+")
_REFRESH = re.compile(r"^\s*(\d+)\s*[;,]\s*url\s*=\s*(.+?)\s*$", re.IGNORECASE)


@dataclass
class PageFacts:
    """What one HTML page says about itself."""

    lang: str | None = None
    title: str | None = None
    # Every <meta> with a name, property or http-equiv, in page order: (key, content).
    meta: list[tuple[str, str]] = field(default_factory=list)
    # Every <link> with a rel and an href, in page order: (rel, href, other attributes).
    links: list[tuple[str, str, dict]] = field(default_factory=list)
    headings: list[tuple[int, str]] = field(default_factory=list)
    anchors: list[tuple[str, str]] = field(default_factory=list)  # (href, link text)
    images: list[dict] = field(default_factory=list)
    scripts: list[str] = field(default_factory=list)  # src of external scripts
    structured_data: list = field(default_factory=list)
    text: str = ""  # everything inside <body>
    main_text: str = ""  # only what is inside <main>
    attributes: dict[str, list[str]] = field(default_factory=dict)  # data-* markers seen

    def meta_values(self, key: str) -> list[str]:
        key = key.lower()
        return [content for name, content in self.meta if name == key]

    def meta_value(self, key: str) -> str | None:
        values = self.meta_values(key)
        return values[0] if values else None

    @property
    def description(self) -> str | None:
        return self.meta_value("description")

    @property
    def robots(self) -> str | None:
        return self.meta_value("robots")

    @property
    def noindex(self) -> bool:
        return any("noindex" in value.lower() for value in self.meta_values("robots"))

    @property
    def canonical(self) -> str | None:
        for rel, href, _ in self.links:
            if "canonical" in rel.split():
                return href
        return None

    @property
    def stylesheets(self) -> list[str]:
        return [href for rel, href, _ in self.links if "stylesheet" in rel.split()]

    @property
    def refresh(self) -> tuple[int, str] | None:
        """The delay and target of a meta refresh, if the page has one."""
        for value in self.meta_values("refresh"):
            match = _REFRESH.match(value)
            if match:
                return int(match.group(1)), match.group(2).strip("'\"")
        return None

    def headings_at(self, level: int) -> list[str]:
        return [text for found, text in self.headings if found == level]

    def marker(self, name: str) -> str | None:
        values = self.attributes.get(name)
        return values[0] if values else None

    @property
    def words(self) -> list[str]:
        return words_in(self.text)


def words_in(text: str) -> list[str]:
    """The words of a text in order: lower case, with punctuation dropped.

    A curly apostrophe and a straight one give the same word, so "it's" matches
    however the page typed it.
    """
    return re.findall(r"[0-9a-z\u00c0-\u024f]+(?:'[0-9a-z]+)*", text.lower().replace("\u2019", "'"))


def _tidy(chunks: list[str]) -> str:
    lines = []
    for line in "".join(chunks).split("\n"):
        line = _SPACES.sub(" ", line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


class _Reader(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.facts = PageFacts()
        self._skip = 0  # depth inside elements whose text is not page text
        self._in_head = False
        self._in_body = False
        self._main = 0
        self._title: list[str] | None = None
        self._heading: tuple[int, list[str]] | None = None
        self._anchor: tuple[str, list[str]] | None = None
        self._json: list[str] | None = None
        self._text: list[str] = []
        self._main_text: list[str] = []

    # Elements

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._open(tag, attrs, closed=False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._open(tag, attrs, closed=True)

    def _open(self, tag: str, attrs: list[tuple[str, str | None]], closed: bool) -> None:
        values = {name: (value if value is not None else "") for name, value in attrs}
        for name, value in values.items():
            if name in _MARKERS:
                self.facts.attributes.setdefault(name, []).append(value)

        if tag == "html":
            self.facts.lang = values.get("lang") or self.facts.lang
        elif tag == "head":
            self._in_head = True
        elif tag == "body":
            self._in_head = False
            self._in_body = True
        elif tag == "meta":
            key = values.get("name") or values.get("property") or values.get("http-equiv")
            if key and "content" in values:
                self.facts.meta.append((key.lower(), values["content"]))
        elif tag == "link":
            if values.get("rel") and "href" in values:
                rest = {k: v for k, v in values.items() if k not in ("rel", "href")}
                self.facts.links.append((values["rel"].lower(), values["href"], rest))
        elif tag == "img":
            self.facts.images.append({
                "src": values.get("src", ""),
                "srcset": values.get("srcset", ""),
                "alt": values.get("alt") if "alt" in values else None,
                "width": values.get("width"),
                "height": values.get("height"),
            })

        if tag in _SKIPPED:
            if tag == "script":
                if values.get("src"):
                    self.facts.scripts.append(values["src"])
                if values.get("type", "").lower() == "application/ld+json":
                    self._json = []
            if not closed:
                self._skip += 1
            return

        if self._skip:
            return
        if tag == "title" and self._in_head and self.facts.title is None and not closed:
            self._title = []
        elif tag == "main" and not closed:
            self._main += 1
        elif tag in _HEADINGS and not closed:
            self._heading = (int(tag[1]), [])
        elif tag == "a" and not closed:
            self._anchor = (values.get("href", ""), [])
        if tag in _BLOCKS:
            self._break()

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIPPED:
            if tag == "script" and self._json is not None:
                raw = "".join(self._json).strip()
                self._json = None
                if raw:
                    try:
                        self.facts.structured_data.append(json.loads(raw))
                    except ValueError:
                        self.facts.structured_data.append({"unparsed": raw})
            self._skip = max(0, self._skip - 1)
            return
        if self._skip:
            return
        if tag == "head":
            self._in_head = False
        elif tag == "title" and self._title is not None:
            self.facts.title = _tidy(self._title).replace("\n", " ")
            self._title = None
        elif tag == "main":
            self._main = max(0, self._main - 1)
        elif tag in _HEADINGS and self._heading is not None:
            level, chunks = self._heading
            self.facts.headings.append((level, _tidy(chunks).replace("\n", " ")))
            self._heading = None
        elif tag == "a" and self._anchor is not None:
            href, chunks = self._anchor
            self.facts.anchors.append((href, _tidy(chunks).replace("\n", " ")))
            self._anchor = None
        if tag in _BLOCKS:
            self._break()

    # Text

    def handle_data(self, data: str) -> None:
        if self._json is not None:
            self._json.append(data)
            return
        if self._skip:
            return
        if self._title is not None:
            self._title.append(data)
            return
        if not self._in_body:
            return
        self._text.append(data)
        if self._main:
            self._main_text.append(data)
        if self._heading is not None:
            self._heading[1].append(data)
        if self._anchor is not None:
            self._anchor[1].append(data)

    def _break(self) -> None:
        if not self._in_body:
            return
        self._text.append("\n")
        if self._main:
            self._main_text.append("\n")
        # A block inside a heading or a link separates words there too.
        if self._heading is not None:
            self._heading[1].append(" ")
        if self._anchor is not None:
            self._anchor[1].append(" ")

    def finish(self) -> PageFacts:
        self.close()
        self.facts.text = _tidy(self._text)
        self.facts.main_text = _tidy(self._main_text)
        return self.facts


def read_page(html: str) -> PageFacts:
    """Parses one HTML document."""
    reader = _Reader()
    reader.feed(html)
    return reader.finish()
