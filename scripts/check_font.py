"""Check package coverage, metadata, and actual HarfBuzz substitutions."""

import argparse
from io import BytesIO
import json
from pathlib import Path
from string import ascii_uppercase, digits
import unittest

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from PIL import Image
import uharfbuzz as hb

from build_font import ROOT, SOURCE, STEM


def as_sfnt(font):
    buffer = BytesIO()
    font.flavor = None
    font.save(buffer)
    return buffer.getvalue()


def shape(font, sfnt, text, features=None):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(sfnt)), buffer, features)
    return [font.getGlyphName(item.codepoint) for item in buffer.glyph_infos]


class FontChecks(unittest.TestCase):
    def test_artwork_inventory(self):
        references = ROOT / "references"
        groups = json.loads((references / "coverage.json").read_text())
        for group, expected in (("uppercase", ascii_uppercase), ("numerals", digits)):
            self.assertEqual({study["glyph"] for study in groups[group]["studies"]}, set(expected))
        listed = set()
        for group in groups.values():
            for study in group["studies"]:
                path = references / study["file"]
                with self.subTest(study=study["file"]), Image.open(path) as image:
                    self.assertNotIn(path, listed)
                    listed.add(path)
                    self.assertIn(study["artwork"], {"exploratory", "approved", "rejected"})
                    self.assertEqual(image.format, "PNG")
                    self.assertGreaterEqual(min(image.size), 800)
                    image.verify()
        self.assertEqual(listed, set((references / "candidates").glob("*/*.png")))

    def test_inventory_references_and_outlines(self):
        from ufoLib2 import Font

        inventory = json.loads((ROOT / "glyphs.json").read_text())
        source = Font.open(SOURCE)
        for name, entry in inventory["glyphs"].items():
            with self.subTest(glyph=name):
                for reference in entry.get("references", []):
                    self.assertTrue((ROOT / reference).is_file(), reference)
                if entry.get("outline"):
                    self.assertIn(name, source)
                if entry.get("validated"):
                    self.assertEqual(entry["outline"], "vectorized")
                    self.assertEqual(entry["artwork"], "approved")

    def test_all_output_formats(self):
        expected = set(map(ord, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -.,:;!?'\"/()_+&@"))
        for format_name in ("otf", "ttf", "woff2"):
            with self.subTest(format=format_name), TTFont(OUTPUT / f"{STEM}.{format_name}") as font:
                self.assertTrue(expected.issubset(font.getBestCmap()))
                self.assertEqual(font["name"].getDebugName(1), "Tailless Display")
                self.assertIn("SIL Open Font License", font["name"].getDebugName(13))
                self.assertTrue({"kern", "calt", "salt", "ss01", "ss02", "ss03", "cv01"}.issubset(
                    {record.FeatureTag for table in ("GPOS", "GSUB") for record in font[table].table.FeatureList.FeatureRecord}
                ))
                glyph_set = font.getGlyphSet()
                for name in ("a", "b", "c", "d", "e", "l", "s", "s.upper", "t", "c.upper", "c.lower"):
                    pen = BoundsPen(glyph_set)
                    glyph_set[name].draw(pen)
                    self.assertIsNotNone(pen.bounds, name)
                for name in ("b", "d", "e"):
                    contours = RecordingPen()
                    glyph_set[name].draw(contours)
                    self.assertEqual(sum(operation == "closePath" for operation, _ in contours.value), 2, name)
                self.assertNotIn("s.upper", font.getBestCmap().values())
                sfnt = as_sfnt(font)
                self.assertEqual(shape(font, sfnt, "s"), ["s"])
                self.assertEqual(shape(font, sfnt, "ss"), ["s", "s.upper"])
                self.assertEqual(shape(font, sfnt, "sss"), ["s", "s.upper", "s"])
                self.assertEqual(shape(font, sfnt, "ssss"), ["s", "s.upper", "s", "s.upper"])
                self.assertEqual(shape(font, sfnt, "ss ss"), ["s", "s.upper", "space", "s", "s.upper"])
                self.assertEqual(shape(font, sfnt, "ssss", {"calt": False}), ["s"] * 4)
                self.assertEqual(shape(font, sfnt, "ss", {"ss01": True}), ["s.upper"] * 2)
                self.assertEqual(shape(font, sfnt, "s", {"salt": True}), ["s.upper"])
                self.assertEqual(shape(font, sfnt, "c", {"ss02": True}), ["c.upper"])
                self.assertEqual(shape(font, sfnt, "c", {"ss03": True}), ["c.lower"])
                self.assertEqual(shape(font, sfnt, "c", {"cv01": 1}), ["c.upper"])
                self.assertEqual(shape(font, sfnt, "c", {"cv01": 2}), ["c.lower"])
                self.assertEqual(shape(font, sfnt, "fi fl", {"liga": True, "dlig": True}),
                                 ["f", "i", "space", "f", "l"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    OUTPUT = parser.parse_args().output
    unittest.main(argv=[__file__], verbosity=2)
