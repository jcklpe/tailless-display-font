"""Propose editable Bézier contours for a flat, light-on-dark raster reference."""

import argparse
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
import numpy as np
from PIL import Image
from scipy import ndimage
from ufoLib2 import Font
import vtracer

from build_font import SOURCE


def silhouette(path, left=None):
    with Image.open(path) as source:
        rgb = np.asarray(source.convert("RGB"))
    ink = (rgb[:, :, 0] > 130) & (rgb[:, :, 1] > 130)
    if left is not None:
        labels, _ = ndimage.label(ink)
        for label, bounds in enumerate(ndimage.find_objects(labels), 1):
            y, x = bounds
            if abs(x.start - left) <= 2 and y.stop - y.start > 140:
                return labels[bounds] == label
        raise ValueError(f"No letter found near x={left} in {path}")
    y, x = np.where(ink)
    if not y.size:
        raise ValueError(f"No light silhouette found in {path}")
    return ink[y.min():y.max() + 1, x.min():x.max() + 1]


def trace(glyph, ink, *, height, bottom, sidebearing):
    # Give the tracer breathing room, and use alpha to distinguish the silhouette from its counters.
    alpha = Image.fromarray(np.pad(ink, 5).astype(np.uint8) * 255)
    rgba = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    rgba.paste((0, 0, 0, 255), (0, 0), alpha)
    png = BytesIO()
    rgba.save(png, format="PNG")
    svg = vtracer.convert_raw_image_to_svg(
        png.getvalue(), img_format="png", colormode="binary", mode="spline",
        filter_speckle=6, corner_threshold=55, length_threshold=8, splice_threshold=48,
        max_iterations=16, path_precision=2,
    )
    recording = RecordingPen()
    for path in ElementTree.fromstring(svg).findall("{*}path"):
        translation = path.get("transform", "translate(0,0)")
        if not translation.startswith("translate("):
            raise ValueError(f"Unexpected VTracer transform {translation}")
        x, y = map(float, translation.removeprefix("translate(").removesuffix(")").split(","))
        parse_path(path.attrib["d"], TransformPen(recording, (1, 0, 0, 1, x, y)))
    bounds = BoundsPen(None)
    recording.replay(bounds)
    if bounds.bounds is None:
        raise ValueError(f"Empty trace for {glyph.name}")
    x_min, y_min, x_max, y_max = bounds.bounds
    scale = height / (y_max - y_min)
    transform = (scale, 0, 0, -scale, sidebearing - x_min * scale, bottom + y_max * scale)
    glyph.clearContours()
    recording.replay(TransformPen(ReverseContourPen(glyph.getPen()), transform))
    glyph.width = round((x_max - x_min) * scale + 2 * sidebearing)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("glyph", help="Name of an existing glyph in the UFO")
    parser.add_argument("--height", type=float, required=True)
    parser.add_argument("--bottom", type=float, default=0)
    parser.add_argument("--sidebearing", type=float, default=24)
    parser.add_argument("--wordmark-left", type=int)
    parser.add_argument("--source", type=Path, default=SOURCE)
    args = parser.parse_args()
    font = Font.open(args.source)
    trace(font[args.glyph], silhouette(args.image, args.wordmark_left), height=args.height,
          bottom=args.bottom, sidebearing=args.sidebearing)
    font.save(overwrite=True)
