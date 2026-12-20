#!/usr/bin/env python3
"""Mirror-damage fixes for the ptuganda.org copy (idempotent, run on public/).

1. HTTrack sometimes writes more "../" than a page is deep (for example
   "../../fonts.googleapis.com/..." on /about/). On the custom domain a
   browser clamps that at the root, but on the github.io project preview it
   climbs out of /FFC-EX-ptuganda.org/ and 404s. Clamp to the page depth.
2. The mirror rewrote "new URL(p,window.location.href)" inside an inline
   script as "new URL(p%2cwindow.location.html)", a syntax error on every page.
3. wp-includes/js/dist/blocks.min57e6.js was mangled the same way
   (url(easter-messages/index.html){ inside the JS); its un-hashed sibling
   blocks.min.js is intact, so it is copied over.

Usage: python3 scripts/ptu-static-paths.py [public]
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
SKIP = ("wp-content", "wp-includes", "wp-admin", "_ffc-assets", "fonts.googleapis.com", "fonts.gstatic.com")

UP = re.compile(r"(?<=[\"'(\s,=])((?:\.\./)+|(?:\.\.\\/)+)")


def fix(f: Path) -> bool:
    s0 = s = f.read_text(encoding="utf-8", errors="surrogateescape")
    depth = len(f.relative_to(ROOT).parts) - 1

    def clamp(m: re.Match) -> str:
        seg = m.group(1)
        esc = "\\/" in seg
        n = seg.count("..")
        if n <= depth:
            return seg
        if depth == 0:
            return "./" if not esc else ".\\/"
        return ("..\\/" if esc else "../") * depth

    s = UP.sub(clamp, s)
    s = s.replace("p%2cwindow.location.html", "p,window.location.href")
    if s != s0:
        f.write_text(s, encoding="utf-8", errors="surrogateescape", newline="")
        return True
    return False


n = sum(fix(f) for f in ROOT.rglob("*.html") if f.relative_to(ROOT).parts[0] not in SKIP)
print(f"paths fixed on {n} pages")
dist = ROOT / "wp-includes/js/dist"
if (dist / "blocks.min.js").is_file() and (dist / "blocks.min57e6.js").is_file():
    shutil.copyfile(dist / "blocks.min.js", dist / "blocks.min57e6.js")
