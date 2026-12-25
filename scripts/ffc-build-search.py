#!/usr/bin/env python3
"""Give the static copy the site search WordPress had.

WordPress answered /?s=word on its server, so on the copy the sidebar search box
only reloaded the home page. This writes public/search/ (a results page in the
site's own design plus a list of every post and page) and points each search box
at it. public/search/ffc-search.js does the matching in the visitor's browser.

Run again after adding or changing pages:
    python3 scripts/ffc-build-search.py
"""
import html
import json
import os
import re

SHELL = 'projects'  # any page with the site's normal sidebar layout
SITE = 'Peace Together Uganda'
SKIP = {'search', '404', '_ffc-assets'}
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public')
FORM = re.compile(r'(<form role="search" method="get" action=")([^"]*)(")')


def read(path):
    with open(path, encoding='utf-8', errors='surrogateescape', newline='') as fh:
        return fh.read()


def write(path, text):
    with open(path, 'w', encoding='utf-8', errors='surrogateescape', newline='') as fh:
        fh.write(text)


def plain(fragment):
    fragment = re.sub(r'<(script|style|form|nav|figcaption)\b.*?</\1>', ' ', fragment, flags=re.S | re.I)
    text = html.unescape(re.sub(r'<[^>]+>', ' ', fragment))
    return re.sub(r'\s+', ' ', text).strip()


def content(text):
    start = text.find('id="main-content"')
    if start < 0:
        return ''
    start = text.index('>', start) + 1
    ends = [text.find(mark, start) for mark in ('<div id="sidebar"', '<section id="comment-wrap"', '<footer', 'class="et-l et-l--footer"')]
    return text[start:min([e for e in ends if e > 0] or [len(text)])]


def pages():
    out = []
    for folder, _dirs, files in os.walk(ROOT):
        url = os.path.relpath(folder, ROOT).replace(os.sep, '/')
        if 'index.html' not in files or url.split('/')[0] in SKIP:
            continue
        text = read(os.path.join(folder, 'index.html'))
        body = re.search(r'<body[^>]*class="([^"]*)"', text)
        kind = set(body.group(1).split()) if body else set()
        if not kind & {'post-template-default', 'page-template-default', 'project-template-default', 'page-template'}:
            continue
        if re.search(r'http-equiv=["\']refresh', text, re.I):
            continue
        main = content(text)
        head = re.search(r'<h1[^>]*class="[^"]*(?:entry-title|main_title)[^"]*"[^>]*>(.*?)</h1>', main, re.S)
        title = plain(head.group(1)) if head else ''
        if not title:
            tag = plain(re.search(r'<title[^>]*>(.*?)</title>', text, re.S).group(1))
            title = re.split(r'\s[|\u2013-]\s', tag)[0]
        entry = {'url': '' if url == '.' else url + '/', 'title': title}
        when = ''
        if 'post-template-default' in kind:
            meta = re.search(r'<p class="post-meta">(.*?)</p>', main, re.S)
            meta = meta.group(1) if meta else ''
            by = re.search(r'class="author vcard">(.*?)</a>', meta, re.S)
            day = re.search(r'class="published">([^<]+)<', meta)
            if day:
                entry['date'] = day.group(1).strip()
                entry['by'] = plain(by.group(1)) if by else ''
            when = (re.search(r'article:published_time" content="([^"]+)', text) or [None, ''])[1]
            pic = re.search(r'</p>\s*<img[^>]*src="(?:\.\./)+([^"]+)"', main)
            if pic:
                entry['image'] = pic.group(1)
        inner = re.search(r'<div class="entry-content">(.*)', main, re.S)
        entry['text'] = plain(inner.group(1) if inner else main)
        out.append((when or sortable(entry.get('date', '')), entry))
    out.sort(key=lambda pair: pair[0], reverse=True)
    return [entry for _when, entry in out]


def sortable(day):
    m = re.match(r'(\w{3}) (\d+), (\d{4})', day)
    if not m:
        return ''
    month = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split().index(m.group(1)) + 1
    return f'{m.group(3)}-{month:02d}-{int(m.group(2)):02d}'


def results_page():
    text = read(os.path.join(ROOT, SHELL, 'index.html'))
    left = re.search(r'<div id="left-area">', text)
    side = text.index('<div id="sidebar"')
    box = (
        f'<div id="ffc-results" data-root="../" data-site="{html.escape(SITE)}" data-size="7">'
        '<p>Searching...</p></div><noscript><p>Search needs JavaScript. Please turn it on, or use the menu above.</p>'
        '</noscript></div>\n'
    )
    text = text[:left.end()] + box + text[side:]
    text = re.sub(r'<title[^>]*>.*?</title>', lambda _m: f'<title>Search | {html.escape(SITE)}</title><meta name="robots" content="noindex">', text, count=1, flags=re.S)
    text = re.sub(r'<link\b[^>]*rel=["\'](?:canonical|shortlink)["\'][^>]*>', '', text, flags=re.I)
    text = re.sub(r'<meta\b[^>]*(?:property|name)=["\'](?:og:[a-z:_]+|twitter:[a-z:]+|description|article:[a-z_]+)["\'][^>]*>', '', text, flags=re.I)
    text = re.sub(r'\b(?:current-menu-item|current_page_item|current-menu-ancestor|current-menu-parent|current_page_parent|current_page_ancestor)\b ?', '', text)
    text = re.sub(r' aria-current="page"', '', text)
    text = re.sub(r'(<body[^>]*class=")(?:wp-singular )?([^"]*)', lambda m: m.group(1) + 'search search-results ' + ' '.join(c for c in m.group(2).split() if not re.match(r'page($|-)', c)), text, count=1)
    return text.replace('</body>', '<script src="ffc-search.js"></script></body>')


def main():
    os.makedirs(os.path.join(ROOT, 'search'), exist_ok=True)
    write(os.path.join(ROOT, 'search', 'index.html'), results_page())
    boxes = 0
    for folder, _dirs, files in os.walk(ROOT):
        rel = os.path.relpath(folder, ROOT)
        up = '' if rel == '.' else '../' * (rel.count(os.sep) + 1)
        for name in files:
            if name.endswith('.html'):
                path = os.path.join(folder, name)
                old = read(path)
                new = FORM.sub(lambda m: m.group(1) + up + 'search/' + m.group(3), old)
                if new != old:
                    write(path, new)
                    boxes += 1
    found = pages()
    write(os.path.join(ROOT, 'search', 'index.json'), json.dumps(found, ensure_ascii=False, indent=1) + '\n')
    print(f'{len(found)} pages listed, {boxes} files with a search box updated')


if __name__ == '__main__':
    main()
