"""Render a type specimen and a contact sheet from the original raster candidates."""

import argparse
from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
import uharfbuzz as hb

from build_font import ROOT, STEM

PAPER = "#fffbf2"
INK = "#231442"
RULE = "#baaeda"
MUTED = "#64547e"


def type_specimen(output):
    font_path = output / f"{STEM}.ttf"
    shaper = hb.Font(hb.Face(font_path.read_bytes()))
    canvas = Image.new("RGB", (1500, 1240), PAPER)
    draw = ImageDraw.Draw(canvas)
    small = ImageFont.load_default(size=22)
    heading = ImageFont.load_default(size=32)
    draw.text((64, 40), "Tailless Display", fill=INK, font=heading)
    draw.text((64, 84), "Development specimen · Glyph contours, spacing, and contextual forms", fill=MUTED, font=small)

    def sample(text, baseline, size, options=None):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(shaper, buffer, options)
        face = ImageFont.truetype(BytesIO(specimen_font.getvalue()), size, layout_engine=ImageFont.Layout.BASIC)
        x = 64
        scale = size / upm
        for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
            draw.text(
                (x + position.x_offset * scale, baseline - position.y_offset * scale),
                chr(0xE000 + info.codepoint), anchor="ls", font=face, fill=INK,
            )
            x += position.x_advance * scale

    # Temporary private-use mappings let Pillow draw exactly the glyphs chosen by HarfBuzz.
    specimen_font = BytesIO()
    with TTFont(font_path) as font:
        upm = font["head"].unitsPerEm
        os2 = font["OS/2"]
        guides = [
            ("Ascender", font["hhea"].ascent, 1260), ("Cap height", os2.sCapHeight, 1160),
            ("x-height", os2.sxHeight, 1160), ("Baseline", 0, 1160), ("Descender", font["hhea"].descent, 1160),
        ]
        for table in font["cmap"].tables:
            if table.isUnicode():
                table.cmap.update({0xE000 + index: name for index, name in enumerate(font.getGlyphOrder())})
        font.save(specimen_font)
    baseline = 305
    for label, value, label_x in guides:
        y = baseline - value * 133 / upm
        draw.line((55, y, label_x - 10, y), fill=RULE, width=1)
        draw.text((label_x, y), label, anchor="lm", fill=MUTED, font=ImageFont.load_default(size=14))
    sample("tailless  bdgoj", baseline, 133)
    sample("abcdefghijklmnopqrstuvwxyz", 440, 79)
    sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 540, 72)
    sample("0123456789  - . , : ; ! ? ' \" / ( ) _ + & @", 638, 60)

    draw.text((64, 698), "Contextual alternates on", fill=MUTED, font=small)
    sample("s  ss  sss  ssss  tailless", 792, 76)
    draw.text((64, 828), "Contextual alternates off", fill=MUTED, font=small)
    sample("s  ss  sss  ssss  tailless", 922, 76, {"calt": False})
    draw.text((64, 959), "Word samples · 52, 40, and 30 pixels", fill=MUTED, font=small)
    sample("Bolder ideas, smaller details.", 1048, 52)
    sample("Cool tools, good code, and a little attitude.", 1110, 40)
    sample("Jackalope patterns, optical spacing, volumetric terminals", 1172, 30)
    canvas.save(output / "specimen.png")


def comparison_sheet(output):
    candidates = sorted((ROOT / "references" / "candidates").glob("*.png"))
    if not candidates:
        return
    columns, tile_width, tile_height = 6, 220, 261
    rows = (len(candidates) + columns - 1) // columns
    canvas = Image.new("RGB", (columns * tile_width, 66 + rows * tile_height), PAPER)
    draw = ImageDraw.Draw(canvas)
    draw.text((14, 12), "Tailless Display · lowercase artwork for review", fill=INK, font=ImageFont.load_default(size=27))
    for index, path in enumerate(candidates):
        x = (index % columns) * tile_width
        y = (index // columns) * tile_height + 60
        with Image.open(path) as source:
            thumbnail = source.convert("RGB")
            thumbnail.thumbnail((tile_width - 12, tile_height - 35), Image.Resampling.LANCZOS)
            canvas.paste(thumbnail, (x + (tile_width - thumbnail.width) // 2, y))
        draw.text((x + 14, y + tile_height - 31), path.stem, fill=INK, font=ImageFont.load_default(size=20))
    canvas.save(output / "artwork-review.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    output = parser.parse_args().output
    type_specimen(output)
    comparison_sheet(output)
