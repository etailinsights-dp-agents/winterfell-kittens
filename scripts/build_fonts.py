#!/usr/bin/env python3
"""Makes the two font files in assets/fonts from the typefaces' published sources.

The site serves its own fonts, so no page asks another company's server for one.
This script records exactly how the two files were made. It is run by hand when a
typeface is updated, never during a build, and its output is committed.

    pip install fonttools brotli
    git clone --depth 1 https://github.com/google/fonts
    python3 scripts/build_fonts.py fonts/ofl

What it does to each typeface:

  Jost                keeps the upright weights 400 to 600 as one variable file
  Cormorant Garamond  keeps the single weight 600

Both lose every character outside the Latin set below (the set Google Fonts serves
as "latin"), which is what keeps the two files near 40 KB together. Both are
licensed under the SIL Open Font License; the license texts sit next to the files.

The files in the repo were made from github.com/google/fonts at commit d50d12f.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "fonts"

LATIN = (
    "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,"
    "U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
)

# The typographic features that are kept: kerning, ligatures, accents, fractions,
# the three kinds of figures (lining, old-style, tabular) and capital-height
# punctuation. Small capitals, swashes and the other extras are dropped.
FEATURES = ["calt", "case", "ccmp", "frac", "kern", "liga", "lnum", "locl", "mark", "mkmk", "onum", "tnum"]

FONTS = [
    {
        "source": "jost/Jost[wght].ttf",
        "license": "jost/OFL.txt",
        "out": "jost-400-600.woff2",
        "license_out": "OFL-Jost.txt",
        "weight": (400, 600),
    },
    {
        "source": "cormorantgaramond/CormorantGaramond[wght].ttf",
        "license": "cormorantgaramond/OFL.txt",
        "out": "cormorant-garamond-600.woff2",
        "license_out": "OFL-Cormorant-Garamond.txt",
        "weight": 600,
    },
]


def subset(font) -> None:
    from fontTools import subset as ft_subset

    options = ft_subset.Options()
    options.layout_features = FEATURES
    options.notdef_outline = True
    options.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14, 16, 17, 25]
    subsetter = ft_subset.Subsetter(options)
    subsetter.populate(unicodes=ft_subset.parse_unicodes(LATIN))
    subsetter.subset(font)


def build(source: Path, weight, out: Path) -> None:
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    # The source file's own date is kept, so that the same sources always give the
    # same bytes.
    font = TTFont(source, recalcTimestamp=False)
    if isinstance(weight, tuple):
        # A range: cut the characters first, then narrow the weight axis. The other
        # order fails inside fontTools on a font whose axis was already narrowed.
        subset(font)
        font = instancer.instantiateVariableFont(font, {"wght": weight})
    else:
        font = instancer.instantiateVariableFont(font, {"wght": weight}, updateFontNames=True)
        subset(font)
    font.recalcTimestamp = False
    font.flavor = "woff2"
    font.save(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("sources", type=Path, help="the ofl folder of a google/fonts checkout")
    parser.add_argument("--out", type=Path, default=OUT, help="where to write (default: assets/fonts)")
    args = parser.parse_args(argv)

    missing = [f["source"] for f in FONTS if not (args.sources / f["source"]).is_file()]
    if missing:
        print("These source files are missing under " + str(args.sources) + ":", file=sys.stderr)
        for name in missing:
            print("  " + name, file=sys.stderr)
        return 2

    args.out.mkdir(parents=True, exist_ok=True)
    for font in FONTS:
        target = args.out / font["out"]
        build(args.sources / font["source"], font["weight"], target)
        (args.out / font["license_out"]).write_bytes((args.sources / font["license"]).read_bytes())
        print(f"{font['out']}: {target.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
