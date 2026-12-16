# Tailless Display
Tailless Display is a heavyweight display face derived from the Tailless project wordmarks. The canonical wordmark guides the proportions, crisp stem tops, generous counters, and tapered terminal cut-ins. The static development build includes prototype coverage for A–Z, a–z, digits, and the punctuation listed in [glyphs.json](glyphs.json). Caps and numerals still need individual art direction. Typographic punctuation, additional symbols, and accented characters need coverage and optical review.

## Source and build
- `sources/TaillessDisplay-Regular.ufo/` is the editable source. One GLIF file per glyph holds the outline and advance. Kern pairs and OpenType features have their own files. [UFO specification](https://unifiedfontobject.org/versions/ufo3/)
- `references/originals/` preserves the canonical wordmark, supplied standalone studies, and the earlier approved i mask. `references/candidates/` holds new individual PNGs awaiting review. [Artwork review](references/README.md) · [Lowercase image prompts](references/prompt.md)
- [glyphs.json](glyphs.json) tracks the artwork decision, links the references, and records outline progress and optical validation independently. The artwork state is `missing`, `exploratory`, or `approved`. Outline state is empty, `prototype`, or `vectorized`. Set `validated` only after someone has compared the outline, weight, side bearings, and spacing against the reference and specimen.

The build uses locked Python packages through uv. fontmake compiles static CFF OTF and TrueType TTF directly from the UFO. fontTools converts the TTF to WOFF2 and validates package tables. HarfBuzz checks glyph substitution in all three formats and shapes the specimen. [fontmake](https://github.com/googlefonts/fontmake) · [fontTools WOFF2](https://fonttools.readthedocs.io/en/stable/ttLib/woff2.html) · [HarfBuzz](https://harfbuzz.github.io/harfbuzz-hb-shape.html)

```sh
uv sync --locked
uv run --locked python scripts/build_font.py
uv run --locked python scripts/check_font.py
uv run --locked python scripts/render_specimens.py
```

The build writes desktop fonts, the WOFF2, and license notices under `dist/`. The type specimen shows guide lines, spacing in words, several display sizes, and contextual forms. The artwork sheets present the separate PNGs by family. Use the same locked environment and compare builds in two output directories to check reproducibility. Add the FontBakery universal profile when preparing a public release. [FontBakery CLI](https://fontbakery.readthedocs.io/en/latest/user/USAGE.html)

## Raster review and outline editing
Review individual PNGs alongside the full wordmark. The logo's lowercase a is slightly wider than it is tall. The ascenders, bowl widths, and counters should be judged together at a common baseline and x-height. Preserve hard corners on straight crowns and crossbars, and keep rounded terminals and incision tips distinct.

Use a trace as a starting point for an approved silhouette. The optional VTracer helper separates the light silhouette from its background, preserves counters, and fits cubic curves. It updates the selected UFO glyph. Inspect the resulting contours and remove excess points by hand. Check extrema, tangent continuity, joins, corner sharpness, and how cut-ins reproduce at several sizes. Fontra can edit the UFO locally in a browser. FontForge is useful for manual inspection or editing and is optional for the automated build. [VTracer](https://github.com/visioncortex/vtracer) · [Fontra](https://github.com/fontra/fontra) · [FontForge](https://fontforge.org/docs/)

```sh
uv run --locked --group artwork python scripts/trace_reference.py references/originals/b.png b --height 705 --bottom -5 --sidebearing 32
```

## OpenType behavior
The canonical first s has the lower-left incision. The second s has the upper-right incision. With `calt` enabled, `ssss` alternates lower, upper, lower, upper. A new run starts with the lower form. `salt` offers explicit alternates. `ss01` selects the upper-cut s, and `ss02` and `ss03` select the two developmental c forms. `cv01` presents both c forms as choices under one character variant. A second l in the wordmark provides a candidate for subtler variation. Reserve `liga` for visually approved standard ligatures and `dlig` for approved decorative designs. [Registered OpenType features](https://learn.microsoft.com/en-us/typography/opentype/spec/featurelist)

## Possible variable design
For future weight, width, optical size, roundness, or cut-in depth, add compatible UFO masters through Designspace. Keep glyph names, contour order and direction, point types, component references, and anchor names aligned between masters. Start a roundness or cut-in master from a duplicate of the static outline. Deepening a notch that exists in both masters interpolates cleanly. If a zero-depth cut needs a topology change, use a designated alternate or test a compatible shallow contour first. Test extreme instances and combinations before exposing a custom axis. [Designspace specification](https://fonttools.readthedocs.io/en/stable/designspaceLib/xml.html)

## Distribution
This font carries the [SIL Open Font License 1.1](OFL.txt) and [credits](CREDITS.txt). For a public GitHub release, tag the source and attach the OTF, TTF, WOFF2, specimen, and notices. Review which original logo artwork and unpublished studies are intended for public distribution. The font license covers the font software. Keep separately distributed brand artwork's terms clear. [SIL distribution guidance](https://openfontlicense.org/ofl-faq/)

The official Tail Editor theme tracks this repository as the `fonts/tailless-display/` submodule. Work inside that directory, publish the font commit first, and record that commit in the theme. The app pins the official theme separately and uses the bundled WOFF2 for the editor. Initialize the nested submodule when you want the font source. [Official Tail Editor theme](https://github.com/jcklpe/tailless-tail-editor-theme)
