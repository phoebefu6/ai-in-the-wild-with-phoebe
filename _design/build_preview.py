#!/usr/bin/env python3
"""Bake each mockup into a single self-contained file for review.

The mockups in `_design/mockups/` load `assets/posts-data.js` and the card PNGs
the way the real site will. That needs a server. This script produces a twin in
`_design/preview/` with the data inlined and the cards embedded as downscaled
JPEG data URIs, so every direction can be opened straight from file:// and
clicked through - search included.

Preview files are throwaway. Edit the mockups, re-run this.
"""

from __future__ import annotations

import base64
import io
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MOCKUPS = ROOT / "_design" / "mockups"
PREVIEW = ROOT / "_design" / "preview"
DATA_JS = ROOT / "assets" / "posts-data.js"
CARDS = ROOT / "assets" / "cards"

THUMB_WIDTH = 520
QUALITY = 62


def thumb_uri(path: Path) -> str:
    with Image.open(path) as im:
        im = im.convert("RGB")
        ratio = THUMB_WIDTH / im.width
        im = im.resize((THUMB_WIDTH, round(im.height * ratio)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=QUALITY, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def main() -> None:
    PREVIEW.mkdir(parents=True, exist_ok=True)
    uris = {p.name: thumb_uri(p) for p in sorted(CARDS.glob("*.png"))}
    data_js = DATA_JS.read_text(encoding="utf-8")

    inline_js = data_js
    shim = (
        "\n// preview shim: swap card filenames for embedded thumbnails\n"
        "window.__THUMBS = " + "{" + ",".join(
            f'"{name}":"{uri}"' for name, uri in uris.items()
        ) + "};\n"
        "document.addEventListener('DOMContentLoaded',function(){\n"
        "  var fix=function(){document.querySelectorAll('img[src]').forEach(function(img){\n"
        "    var m=img.getAttribute('src').match(/([^/]+\\.png)$/);\n"
        "    if(m&&window.__THUMBS[m[1]]) img.src=window.__THUMBS[m[1]];});};\n"
        "  fix(); new MutationObserver(fix).observe(document.body,{childList:true,subtree:true});\n"
        "});\n"
    )

    written = []
    for src in sorted(MOCKUPS.glob("*.html")):
        html = src.read_text(encoding="utf-8")
        html = re.sub(
            r'<script src="\.\./\.\./assets/posts-data\.js"></script>',
            "<script>\n" + inline_js + shim + "</script>",
            html,
        )
        out = PREVIEW / src.name
        out.write_text(html, encoding="utf-8")
        written.append((out.name, out.stat().st_size // 1024))

    for name, kb in written:
        print(f"{name:28} {kb} KB")


if __name__ == "__main__":
    main()
