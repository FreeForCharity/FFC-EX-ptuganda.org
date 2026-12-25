#!/usr/bin/env python3
"""Restore the home page to the charity's own version (run once, idempotent).

The intruders' July 2026 edit of the live home page stripped every quote mark
and tag bracket from its source, so WordPress cut each setting at its first
space: "Donate Now" became "Donate", the font Work Sans became "Work", and two
background gradients became invalid. The copy captured that damaged page. The
words and settings below come from the site's own backup of October 26, 2022.
"""
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public')
HOME = os.path.join(ROOT, 'index.html')
CSS = os.path.join(ROOT, 'wp-content/et-cache/10/et-core-unified-tb-198-deferred-10.mind665.css')
WORK = "font-family:'Work Sans',Helvetica,Arial,Lucida,sans-serif"


def edit(path, changes):
    with open(path, encoding='utf-8', errors='surrogateescape', newline='') as fh:
        text = fh.read()
    for old, new, count in changes:
        found = text.count(old)
        if found == 0 and new in text:
            continue
        assert found == count, f'{path}: expected {count} of {old!r}, found {found}'
        text = text.replace(old, new)
    with open(path, 'w', encoding='utf-8', errors='surrogateescape', newline='') as fh:
        fh.write(text)


def main():
    slide = '<div class="et_pb_slide_content">'
    head = '<h4 class="et_pb_module_header"><span>'
    with open(HOME, encoding='utf-8', errors='surrogateescape', newline='') as fh:
        text = fh.read()
    text = re.sub(re.escape(slide) + r'p([A-Z][^<]*)/p</div>', slide + r'<p>\1</p></div>', text)
    with open(HOME, 'w', encoding='utf-8', errors='surrogateescape', newline='') as fh:
        fh.write(text)

    edit(HOME, [
        ('et_pb_slide_title"><a href="donate/">Peace</a>', 'et_pb_slide_title"><a href="donate/">Peace ToGether uganda</a>', 1),
        ('et_pb_more_button" href="donate/">Donate</a>', 'et_pb_more_button" href="donate/">Donate Now</a>', 6),
        # WordPress left this button without a page, so it went nowhere.
        ('et_pb_button_0 et_pb_bg_layout_light" href="#">Read</a>', 'et_pb_button_0 et_pb_bg_layout_light" href="about/">Read More</a>', 1),
        (head + 'Peace</span>', head + 'Peace Building</span>', 1),
        (head + 'Child</span>', head + 'Child Protection</span>', 1),
        (head + 'Economic</span>', head + 'Economic Development</span>', 1),
        (head + 'Office</span>', head + 'Office Location</span>', 1),
        ('<h3 class="title">Years</h3>', '<h3 class="title">Years PTU prospered in Love and friendship</h3>', 1),
        ('<h3 class="title">Schools</h3>', '<h3 class="title">Schools Built</h3>', 1),
        ('<h3 class="title">Happy</h3>', '<h3 class="title">Happy Children</h3>', 1),
        ("{font-family:'Work',sans-serif!important;line-height:1.4em!important}",
         '{' + WORK + '!important;font-weight:700!important;text-transform:uppercase!important;line-height:1.4em!important}', 1),
        ("{font-family:'Work',sans-serif!important;font-size:26px!important;",
         '{' + WORK + '!important;font-weight:600!important;font-size:26px!important;', 1),
    ])
    edit(CSS, [
        ("font-family:'Work',sans-serif", WORK, 7),
        ('linear-gradient(180deg,#ffffff)!important', 'linear-gradient(180deg,#ffffff 59%,rgba(255,255,255,0) 59%)!important', 1),
        ('linear-gradient(270deg,#f2f2f2)!important', 'linear-gradient(270deg,#f2f2f2 40%,#ffffff 40%)!important', 1),
        ('linear-gradient(180deg,#ffffff),url(', 'linear-gradient(180deg,#ffffff 35%,#1e93ca 35%),url(', 1),
    ])
    weights = '.et_pb_text_0 h1,.et_pb_text_3 h1,.et_pb_text_4 h1,.et_pb_text_5{font-weight:700}.et_pb_text_1 h1{font-weight:600}'
    with open(CSS, encoding='utf-8', newline='') as fh:
        css = fh.read()
    if weights not in css:
        with open(CSS, 'w', encoding='utf-8', newline='') as fh:
            fh.write(css + weights)


if __name__ == '__main__':
    main()
