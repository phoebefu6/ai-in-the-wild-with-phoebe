#!/usr/bin/env python3
"""Web-size the system cards.

The masters in assets/cards/ are 2912x2160 PNGs (~500 KB each) - correct for a
LinkedIn upload, far too heavy for a nine-card grid. This writes two derivatives
and leaves the masters untouched, because the master is what the download link
hands people.

    assets/thumbs/*.jpg   720 px wide  - the grid
    assets/views/*.jpg   1600 px wide  - the opened card
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / "assets" / "cards"
SIZES = {
    ROOT / "assets" / "thumbs": (720, 78),
    ROOT / "assets" / "views": (1600, 84),
}


def main() -> None:
    total = {}
    for out_dir, (width, quality) in SIZES.items():
        out_dir.mkdir(parents=True, exist_ok=True)
        written = 0
        for src in sorted(CARDS.glob("*.png")):
            dst = out_dir / (src.stem + ".jpg")
            with Image.open(src) as im:
                im = im.convert("RGB")
                if im.width > width:
                    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
                im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
            written += dst.stat().st_size
        total[out_dir.name] = (len(list(out_dir.glob("*.jpg"))), written // 1024)

    for name, (count, kb) in total.items():
        print(f"{name:8} {count} files  {kb} KB total")


if __name__ == "__main__":
    main()
