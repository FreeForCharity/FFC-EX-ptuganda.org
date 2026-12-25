#!/usr/bin/env python3
"""Faults the readiness check found before the domain switch (idempotent).

- The site named an address at peacetogetheruganda.org, a domain nobody owns any
  more, so that mail bounces and anyone could register it. The site's own forms
  delivered to info@ptuganda.org, so every contact link now uses that.
- Two font files were rewritten to local paths but never saved; they load from
  the same host as the other weights.
- "[MEC id=187]" is a calendar plugin's code that WordPress never rendered.
"""
import os
import re
import shutil

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
FONTS = re.compile(r'(?:\.\./|\./)*(?<!https://)fonts\.gstatic\.com/(s/(?:opensans|raleway)/)')


def main():
    files = [os.path.join(ROOT, 'src/lib/site.config.ts'), os.path.join(ROOT, 'scripts/ptu-fix-forms-home.py')]
    for folder, _dirs, names in os.walk(os.path.join(ROOT, 'public')):
        files += [os.path.join(folder, n) for n in names if n.endswith(('.html', '.json', '.txt'))]
    for path in files:
        with open(path, encoding='utf-8', errors='surrogateescape', newline='') as fh:
            old = fh.read()
        new = old.replace('info@peacetogetheruganda.org', 'info@ptuganda.org')
        if path.endswith('.html'):
            new = FONTS.sub(r'https://fonts.gstatic.com/\1', new)
        new = re.sub(r'\[MEC id=(?:&#8221;|\u201d)187(?:&#8243;|\u2033)\]\s*', '', new)
        if new != old:
            with open(path, 'w', encoding='utf-8', errors='surrogateescape', newline='') as fh:
                fh.write(new)
    junk = os.path.join(ROOT, 'public', 'Moment Timezone requires Moment.js. See https_')
    if os.path.isdir(junk):
        shutil.rmtree(junk)


if __name__ == '__main__':
    main()
