"""Compile the checked-in UFO with the locked OpenType toolchain."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

from fontTools.ttLib import woff2

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources" / "TaillessDisplay-Regular.ufo"
STEM = "TaillessDisplay-Regular"


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    environment = {**os.environ, "SOURCE_DATE_EPOCH": "1797379200"}
    for format_name in ("otf", "ttf"):
        subprocess.run(
            [
                sys.executable, "-m", "fontmake", "-u", str(SOURCE), "-o", format_name,
                "--output-path", str(output / f"{STEM}.{format_name}"),
                "--no-production-names", "--validate-ufo",
            ],
            check=True,
            env=environment,
        )
    woff2.compress(output / f"{STEM}.ttf", output / f"{STEM}.woff2")
    for filename in ("OFL.txt", "CREDITS.txt"):
        shutil.copyfile(ROOT / filename, output / filename)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    build(parser.parse_args().output)
