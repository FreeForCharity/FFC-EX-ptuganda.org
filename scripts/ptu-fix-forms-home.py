#!/usr/bin/env python3
"""Static-site fixes for the ptuganda.org copy (idempotent, run on public/).

1. Forminator forms (home "Get Into Touch", /contact/, /volunteer/) post to
   WordPress, which a static host does not have. Each becomes an email/phone
   block, as Clarke chose for the other Hostinger copies ("Email and phone
   links now", 2026-12-14).
2. GiveWP pages (donation form in test mode, donor dashboard, confirmation,
   failed) are not linked from the site and cannot work without WordPress;
   they redirect to /donate/, which lists the real ways to give (Venmo, Zelle).
3. The live home page shows WordPress markup as literal text ("h1
   class=gutentor-titleNews Feeds/h1", "pa href=tel:..."), damage from the
   hack. The handful of mangled strings are restored to real HTML, using
   the same words.

Usage: python3 scripts/ptu-fix-forms-home.py [public]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
EMAIL = "info@peacetogetheruganda.org"
PHONES = [("+256 782 756 190", "+256782756190"), ("+256 703 617 484", "+256703617484")]


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="surrogateescape")


def write(p: Path, s: str) -> None:
    p.write_text(s, encoding="utf-8", errors="surrogateescape", newline="")


def contact_block(subject: str, intro: str) -> str:
    phones = " &nbsp;|&nbsp; ".join(f'<a href="tel:{t}">{d}</a>' for d, t in PHONES)
    subj = subject.replace(" ", "%20")
    return (
        '<div class="ffc-contact-alt" style="padding:24px;background:#f4f4f4;border-radius:4px;text-align:center">'
        f'<p style="margin-bottom:16px">{intro}</p>'
        f'<p><a class="et_pb_button ffc-contact-alt-btn" href="mailto:{EMAIL}?subject={subj}">Email {EMAIL}</a></p>'
        f'<p style="margin-top:16px">Phone: {phones}</p>'
        "</div>"
    )


FORM_RE = re.compile(r'<form\s+id="forminator-module-(\d+)".*?</form>', re.S)
CSS = (
    '<style id="ffc-contact-alt-css">.ffc-contact-alt .et_pb_button.ffc-contact-alt-btn{'
    "display:inline-block;color:#fff!important;background:#1e73be!important;border-color:#1e73be!important;"
    "font-size:16px;padding:.4em 1em!important;overflow-wrap:anywhere}"
    ".ffc-contact-alt .et_pb_button.ffc-contact-alt-btn:after{display:none}</style>"
)


def fix_forms(f: Path) -> bool:
    s0 = s = read(f)
    vol = "volunteer" in str(f.relative_to(ROOT))

    def rep(m: re.Match) -> str:
        if m.group(1) == "164" or vol:
            return contact_block(
                "Volunteering with Peace Together Uganda",
                "To volunteer with Peace Together Uganda, email us with your name, how you would like to help, and how to reach you.",
            )
        return contact_block(
            "Message from the website",
            "Send us a message by email or call us. We would love to hear from you.",
        )

    s = FORM_RE.sub(rep, s)
    if vol:
        s = s.replace("Fill the\u00a0Form", "Email us below.")
    if s != s0 and "ffc-contact-alt-css" not in s:
        s = s.replace("</head>", CSS + "</head>", 1)
    if s != s0:
        write(f, s)
        return True
    return False


def redirect_page(depth: int) -> str:
    up = "../" * depth
    return (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<title>Donate | Peace Together Uganda</title>"
        '<meta name="robots" content="noindex">'
        f'<meta http-equiv="refresh" content="0; url={up}donate/">'
        f'<link rel="canonical" href="{up}donate/"></head><body>'
        f'<p>This page has moved. <a href="{up}donate/">Go to the Donate page</a>.</p></body></html>\n'
    )


GIVE_PAGES = [
    "give/donation-form/index.html",
    "donations/donation-form/index.html",
    "donor-dashboard/index.html",
    "donation-confirmation/index.html",
    "donation-failed/index.html",
]

HOME_FIXES = [
    ("<p>!&#8211; wp:divi/placeholder &#8212;</p>", ""),
    ("<p>!&#8211; /wp:divi/placeholder &#8212;</p>", ""),
    ("pCOMMUNITY PEACE, OUR DESTINY/p", "<p>COMMUNITY PEACE, OUR DESTINY</p>"),
    ("pContact Us/p", "<p>Contact Us</p>"),
    ("h1Our Programs/h1", "<h1>Our Programs</h1>"),
    (
        "h1 class=gutentor-single-item-titleCommunity Peace Our Destiny/h1",
        '<h1 class="gutentor-single-item-title">Community Peace Our Destiny</h1>',
    ),
]


def fix_home(f: Path) -> bool:
    s0 = s = read(f)
    for a, b in HOME_FIXES:
        s = s.replace(a, b)
    s = re.sub(r"h1 class=(gutentor-title)([^<>]*?)/h1", r'<h1 class="\1">\2</h1>', s)
    s = re.sub(r"(?<=>)pspan([^<>]*?)/span/p", r"<p><span>\1</span></p>", s)
    s = re.sub(
        r"pa href=/index\.php/programs/spanREAD MORE→/span/a/p",
        '<p><a href="programs/"><span>READ MORE→</span></a></p>',
        s,
    )
    s = re.sub(r"(?<=>)p(PTU Peace conference[^<>]*?)/p(?=<)", r"<p>\1</p>", s)
    s = re.sub(
        r"(?<=>)p style=text-align: left;span([^<>]*?)/span/p",
        r'<p style="text-align: left;"><span>\1</span></p>',
        s,
    )
    # contact blurbs
    s = re.sub(
        r'(<h4 class="et_pb_module_header"><span>E-mail</span></h4>\s*<div class="et_pb_blurb_description">).*?(</div>)',
        lambda m: m.group(1) + f'<p><a href="mailto:{EMAIL}">{EMAIL}</a></p>' + m.group(2),
        s,
        flags=re.S,
    )
    s = re.sub(
        r'(<h4 class="et_pb_module_header"><span>Phone</span></h4>\s*<div class="et_pb_blurb_description">).*?(</div>)',
        lambda m: m.group(1)
        + "".join(f'<p><a href="tel:{t}">{t}</a></p>' for _, t in PHONES)
        + m.group(2),
        s,
        flags=re.S,
    )
    s = re.sub(
        r'(<h4 class="et_pb_module_header"><span>Office</span></h4>\s*<div class="et_pb_blurb_description">).*?(</div>)',
        lambda m: m.group(1)
        + '<p><a href="https://www.google.com/maps/search/?api=1&amp;query=Pader%2C%20Uganda" target="_blank" rel="noopener">'
        "<span>Peace Together Uganda</span><br /><span>P.o. Box 21 Pader</span></a></p>"
        + m.group(2),
        s,
        flags=re.S,
    )
    # meta description carried the same mangled text
    s = re.sub(
        r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")!-- wp:divi/placeholder -- [^"]*(")',
        r"\1Peace Together Uganda (PTU) is a not-for-profit organization in Pader, Uganda, building a community where every person engages in the lobby for sustainable peace and unity.\2",
        s,
    )
    if s != s0:
        write(f, s)
        return True
    return False


n = 0
for f in ROOT.rglob("*.html"):
    if f.relative_to(ROOT).parts[0] in ("wp-content", "wp-includes", "wp-admin", "_ffc-assets"):
        continue
    n += fix_forms(f)
print(f"forms replaced on {n} pages")
for rel in GIVE_PAGES:
    p = ROOT / rel
    if p.is_file():
        write(p, redirect_page(len(Path(rel).parts) - 1))
for p in ROOT.glob("give/*.html"):
    p.unlink()
for p in ROOT.glob("index????.html"):
    if "give-embed" in read(p)[:600]:
        p.unlink()
print("home fixed:", fix_home(ROOT / "index.html"))
