#!/usr/bin/env python3
"""Remove the casino/betting spam that the hacked live WordPress site carried.

The live ptuganda.org was compromised in mid-2026: an injected account
("administrator_c92f9f") published ~170 casino, betting and "Test Post
Created" posts from 2026-06 onward. The faithful copy (workflow 702) mirrored
them along with the ~70 real posts (2021-2023). This script, run on public/,
is idempotent:

  1. Every top-level post folder whose datePublished is 2026-06 or later is
     spam (verified by hand on 2026-12-20: every one is casino/betting or a
     "test post"). Those folders, the spam author archive, the spam-only
     "public" category, and the HTTrack ?p=N redirect stubs that point at a
     spam post are deleted.
  2. Every remaining page has spam removed from the "Latest Posts" widget
     (refilled with the newest real posts), the home/blog Divi blog modules
     (refilled with the newest real posts after the sticky ones), prev/next
     links, and the one link-spam comment (comment 450, a backlink to
     explorethehorizon.co.uk).
  3. category/uncategorized only ever showed spam in the copy (its real
     posts were on later pages the mirror never fetched), so it is rebuilt
     as one page holding the real uncategorized posts.

Usage: python3 scripts/ptu-remove-spam.py [public]
"""

from __future__ import annotations

import html
import os
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
SPAM_FROM = "2026-06"
SPAM_AUTHOR = "administrator_c92f9f"
SPAM_COMMENT_IDS = {"450"}
LATEST_COUNT = 5

SPAM_WORDS = re.compile(
    r"casino|kazino|kasyno|kaszino|kasino|cassino|казино|bukmeker|betting|1xbet|"
    r"1win|mostbet|vavada|pin-?up|pinco|bahis|kumar|gambl|pokies|jackpot|"
    r"slotsvader|slotoro|vulkan|test post created",
    re.I,
)

ARTICLE_RE = re.compile(r'<article id="post-(\d+)"[^>]*>.*?</article>\s*', re.S)


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="surrogateescape")


def write(p: Path, s: str) -> None:
    p.write_text(s, encoding="utf-8", errors="surrogateescape", newline="")


def slug_of(href: str) -> str:
    h = href.split("#")[0].split("?")[0]
    if h.endswith("index.html"):
        h = h[: -len("index.html")]
    h = h.rstrip("/")
    if h.startswith(("http://", "https://")):
        u = urllib.parse.urlparse(h)
        if u.netloc not in ("ptuganda.org", "www.ptuganda.org"):
            return ""
        h = u.path.rstrip("/")
    return urllib.parse.unquote(h.split("/")[-1]) if h else ""


def depth_prefix(page: Path) -> str:
    rel = page.relative_to(ROOT)
    n = len(rel.parts) - 1
    return "../" * n


# ---------------------------------------------------------------- inventory
posts: dict[str, dict] = {}
for d in sorted(ROOT.iterdir()):
    f = d / "index.html"
    if not d.is_dir() or not f.is_file():
        continue
    s = read(f)
    m = re.search(r'"datePublished":"(\d{4}-\d{2}-\d{2})', s)
    art = re.search(r'<article id="post-(\d+)" class="([^"]*)"', s)
    if not m or not art or "type-post" not in art.group(2):
        continue
    title = re.search(r'<h1 class="entry-title">(.*?)</h1>', s, re.S)
    posts[d.name] = {
        "slug": d.name,
        "id": art.group(1),
        "date": m.group(1),
        "classes": art.group(2),
        "sticky": " sticky " in f" {art.group(2)} ",
        "title": (title.group(1).strip() if title else d.name),
        "spam": m.group(1) >= SPAM_FROM,
    }

spam_slugs = {k for k, v in posts.items() if v["spam"]}
spam_ids = {posts[k]["id"] for k in spam_slugs}
# "casino" and the test posts are dated 2026 too; nothing real is.
for k in spam_slugs:
    t = posts[k]["title"] + " " + k
    if not SPAM_WORDS.search(t) and not re.match(r"(test|tc-check)", k):
        print(f"note: 2026 post without a spam word, still removed: {k}")
real = sorted((v for v in posts.values() if not v["spam"]), key=lambda v: v["date"], reverse=True)


def date_text(iso: str) -> str:
    import datetime

    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%b')} {d.day}, {d.year}"


# Archive markup for each real post, taken from the author/category archives.
archive_html: dict[str, str] = {}
for f in sorted(ROOT.glob("author/**/index.html")) + sorted(ROOT.glob("category/**/index.html")):
    s = read(f)
    for m in ARTICLE_RE.finditer(s):
        pid = m.group(1)
        if pid in spam_ids or pid in archive_html:
            continue
        # normalise relative links to root-relative tokens
        pre = depth_prefix(f)
        block = m.group(0)
        if pre:
            block = block.replace(f'"{pre}', '"@ROOT@')
        block = block.replace('href="./"', 'href="@ROOT@author/peacetogetheruggmail-com/"')
        archive_html[pid] = block


def excerpt_for(p: dict) -> str:
    block = archive_html.get(p["id"], "")
    m = re.search(r"</p>(.*?)</article>", block, re.S)
    txt = m.group(1).strip() if m else ""
    txt = re.sub(r"<[^>]+>", "", txt).strip()
    return txt


def thumb_for(p: dict) -> str:
    s = read(ROOT / p["slug"] / "index.html")
    m = re.search(r'<div class="et_post_meta_wrapper">.*?<img [^>]*src="([^"]+)"', s, re.S)
    if not m:
        return ""
    src = m.group(1)
    if src.startswith("../"):
        src = src[3:]
    return src


# ---------------------------------------------------------------- 1. delete
removed = 0
for k in sorted(spam_slugs):
    shutil.rmtree(ROOT / k, ignore_errors=True)
    removed += 1
for extra in (f"author/{SPAM_AUTHOR}", "category/public"):
    if (ROOT / extra).exists():
        shutil.rmtree(ROOT / extra)
stubs = 0
for f in ROOT.glob("index????.html"):
    s = read(f)
    m = re.search(r'URL=([^"]+?)(?:/index\.html)?"', s)
    if m and urllib.parse.unquote(m.group(1).rstrip("/").split("/")[0]) in spam_slugs:
        f.unlink()
        stubs += 1
    elif "?p=" in s[:400] and SPAM_WORDS.search(s):
        f.unlink()
        stubs += 1
print(f"deleted {removed} spam posts, {stubs} redirect stubs")


# ---------------------------------------------------------------- 2. pages
def latest_list(pre: str) -> str:
    items = [
        f'<li><a class="wp-block-latest-posts__post-title" href="{pre}{p["slug"]}/">{p["title"]}</a></li>\n'
        for p in real[:LATEST_COUNT]
    ]
    return "".join(items)


def module_item(p: dict, idx: int, pre: str) -> str:
    th = thumb_for(p)
    cats = " ".join(c for c in p["classes"].split() if c.startswith("category-"))
    if th:
        img = (
            f'<div class="et_pb_image_container"><a href="{pre}{p["slug"]}/" class="entry-featured-image-url">'
            f'<img decoding="async" src="{pre}{th}" alt="{html.escape(html.unescape(re.sub("<[^>]+>", "", p["title"])), quote=True)}"'
            f' width="400" height="250" style="object-fit:cover;aspect-ratio:400/250" /></a></div>'
        )
        cls = f"et_pb_post clearfix et_pb_blog_item_0_{idx} post-{p['id']} post type-post status-publish format-standard has-post-thumbnail hentry {cats}"
    else:
        img = ""
        cls = f"et_pb_post clearfix et_pb_no_thumb et_pb_blog_item_0_{idx} post-{p['id']} post type-post status-publish format-standard hentry {cats}"
    ex = excerpt_for(p)
    return (
        f'<article id="post-{p["id"]}" class="{cls}">\n\n\t\t\t\t{img}\n'
        f'\t\t\t\t\t\t\t\t\t\t\t\t\t\t<h2 class="entry-title">\n\t\t\t\t\t\t\t\t\t\t\t\t\t<a href="{pre}{p["slug"]}/">{p["title"]}</a>\n\t\t\t\t\t\t\t\t\t\t\t</h2>\n'
        f'\t\t\t\t\n\t\t\t\t\t<p class="post-meta">by <span class="author vcard"><a href="{pre}author/peacetogetheruggmail-com/" rel="author" title="Posts by peacetogetherug@gmail.com"><span>peacetogetherug@gmail.com</span></a></span> | <span class="published">{date_text(p["date"])}</span></p>'
        f'<div class="post-content"><div class="post-content-inner"><p>{ex}</p>\n</div><a href="{pre}{p["slug"]}/" class="more-link">read more</a></div>\t\t\t\n\t\t\t</article>\n'
    )


def is_spam_href(h: str) -> bool:
    sl = slug_of(h)
    return sl in spam_slugs or sl == SPAM_AUTHOR


def clean_page(f: Path) -> bool:
    s0 = s = read(f)
    pre = depth_prefix(f)

    # latest-posts widget: rebuild the whole list
    s = re.sub(
        r'(<ul class="wp-block-latest-posts__list[^"]*"[^>]*>).*?(</ul>)',
        lambda m: m.group(1) + latest_list(pre) + m.group(2),
        s,
        flags=re.S,
    )

    # Divi blog modules (home + /blog/): drop spam items, refill
    pos = 0
    while True:
        k = s.find('<div class="et_pb_salvattore_content" data-columns>', pos)
        if k < 0:
            break
        k = s.find(">", k) + 1
        items = []
        cur = k
        while True:
            m = ARTICLE_RE.match(s, cur + (len(s[cur:]) - len(s[cur:].lstrip())))
            if not m:
                break
            items.append(m)
            cur = m.end()
        pos = cur
        if not items:
            continue
        keep = [it for it in items if it.group(1) not in spam_ids]
        n_spam = len(items) - len(keep)
        if n_spam == 0:
            continue
        have = {it.group(1) for it in keep}
        fill = [p for p in real if p["id"] not in have and not p["sticky"]][:n_spam]
        new_items = [it.group(0) for it in keep]
        base = len(new_items)
        new_items += [module_item(p, base + i, pre) for i, p in enumerate(fill)]
        rep = "".join(new_items)
        s = s[: items[0].start()] + rep + s[items[-1].end():]
        pos = items[0].start() + len(rep)

    # any remaining spam <article> (archives)
    s = ARTICLE_RE.sub(lambda m: "" if m.group(1) in spam_ids else m.group(0), s)

    # latest-comments widget + comment list: link-spam comments
    for cid in SPAM_COMMENT_IDS:
        s = re.sub(
            r'<li class="wp-block-latest-comments__comment">(?:(?!</li>).)*?#comment-' + cid + r'".*?</li>',
            "",
            s,
            flags=re.S,
        )
        s = re.sub(
            r'<li class="comment[^"]*" id="li-comment-' + cid + r'">.*?</li><!-- #comment-## -->',
            "",
            s,
            flags=re.S,
        )
    if "li-comment-" not in s:
        s = re.sub(r'<h1 id="comments" class="page_title">\d+ Comments?</h1>\s*<ol class="commentlist clearfix">\s*</ol>', "", s)

    # hidden link injections (off-screen divs) found on the home page
    s = re.sub(
        r'<div class="mp-mark-\d+">\s*<div style="position: absolute; left: -\d+px;">.*?</div>\s*</div>',
        "", s, flags=re.S)
    s = re.sub(
        r'<div class="cw-manager-wp-front [^"]*" style="position: absolute; left: -\d+px;">.*?</div>\s*',
        "", s, flags=re.S)
    s = re.sub(
        r'<p>!&#8211; /wp:divi/placeholder &#8212;</p>\s*<p>div class=[0-9a-f]+ style=position: absolute;.*?/div</p>',
        "", s, flags=re.S)

    # JSON-LD ItemList entries pointing at spam posts
    def fix_itemlist(m: re.Match) -> str:
        items = re.findall(r'\{"@type":"ListItem","position":"\d+","url":"([^"]*)"\}', m.group(1))
        keep = [u for u in items if not is_spam_href(u.replace("\\/", "/"))]
        if len(keep) == len(items):
            return m.group(0)
        body = ",".join(
            '{"@type":"ListItem","position":"%d","url":"%s"}' % (i + 1, u) for i, u in enumerate(keep)
        )
        return '"itemListElement":[' + body + "]"

    s = re.sub(r'"itemListElement":\[((?:\{"@type":"ListItem"[^}]*\},?)*)\]', fix_itemlist, s)

    # prev/next post navigation and any other stray link to a spam post
    s = re.sub(
        r'<span class="(?:nav-previous|nav-next)">\s*<a href="([^"]+)"[^>]*>.*?</a>\s*</span>',
        lambda m: "" if is_spam_href(m.group(1)) else m.group(0),
        s,
        flags=re.S,
    )
    s = re.sub(
        r'<link rel="(?:prev|next)" href="([^"]+)"[^>]*>',
        lambda m: "" if is_spam_href(m.group(1)) else m.group(0),
        s,
    )
    s = re.sub(
        r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        lambda m: (re.sub(r"<[^>]+>", "", m.group(2)) if not SPAM_WORDS.search(m.group(2)) else "")
        if is_spam_href(m.group(1))
        else m.group(0),
        s,
        flags=re.S,
    )
    if s != s0:
        write(f, s)
        return True
    return False


# ---------------------------------------------------------------- 3. uncategorized
def rebuild_uncategorized() -> None:
    d = ROOT / "category" / "uncategorized"
    first = d / "index.html"
    if not first.is_file():
        return
    s = read(first)
    members = [p for p in real if "category-uncategorized" in p["classes"]]
    arts = []
    for p in members:
        b = archive_html.get(p["id"])
        if b:
            arts.append(b.replace('"@ROOT@', '"../../'))
    if (d / "page").exists():
        shutil.rmtree(d / "page")
    s = ARTICLE_RE.sub("", s)
    marker = re.search(r'<div class="pagination clearfix">.*?</div>\s*</div>', s, re.S)
    block = "".join(arts) if arts else "<p>No posts yet.</p>\n"
    if marker:
        s = s[: marker.start()] + block + s[marker.end():]
    else:
        i = s.find('<div id="left-area">')
        j = s.find(">", i) + 1
        s = s[:j] + block + s[j:]
    write(first, s)
    print(f"category/uncategorized rebuilt with {len(arts)} real posts")


rebuild_uncategorized()
changed = 0
for f in ROOT.rglob("*.html"):
    rel = f.relative_to(ROOT).parts
    if rel[0] in ("wp-content", "wp-includes", "wp-admin", "_ffc-assets"):
        continue
    if clean_page(f):
        changed += 1
print(f"cleaned {changed} pages; {len(real)} real posts kept")

# drop pagination links whose target page no longer exists (spam removal
# shortened the archives, so "Older Entries" / rel=next can point past the end)
PAGE_HREF = re.compile(r'href="([^"]*page/\d+/)"')


def dead_target(f, href):
    if href.startswith(("http:", "https:", "//", "/")):
        return False
    return not (f.parent / href / "index.html").resolve().exists()


fixed = 0
for f in ROOT.rglob("*.html"):
    rel = f.relative_to(ROOT).parts
    if rel[0] in ("wp-content", "wp-includes", "wp-admin", "_ffc-assets"):
        continue
    t = read(f)
    if "page/" not in t:
        continue
    o = t
    t = re.sub(r'<link[^>]*rel="next"[^>]*>\s*',
               lambda m: "" if any(dead_target(f, h) for h in PAGE_HREF.findall(m.group(0))) else m.group(0), t)
    t = re.sub(r'<a [^>]*href="[^"]*page/\d+/"[^>]*>[^<]*</a>',
               lambda m: "" if any(dead_target(f, h) for h in PAGE_HREF.findall(m.group(0))) else m.group(0), t)
    if t != o:
        write(f, t)
        fixed += 1
print(f"dead pagination links removed on {fixed} pages")

# report anything left
left = []
for f in ROOT.rglob("*.html"):
    rel = f.relative_to(ROOT).parts
    if rel[0] in ("wp-content", "wp-includes", "wp-admin", "_ffc-assets"):
        continue
    t = read(f)
    t = re.sub(r"<style.*?</style>", "", t, flags=re.S)
    if SPAM_WORDS.search(t) or SPAM_AUTHOR in t:
        left.append(str(f.relative_to(ROOT)))
print("pages still matching spam words:", len(left))
for x in left[:40]:
    print("  ", x)
