#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
يبني صور صفحات المصحف (٦٠٤ صفحة) بصيغة webp بمقاس ٨٥٠px و١٦ لون lossless
(نفس الشكل بالظبط، حجم أقل بحوالي ٤٠٪) ويحطها في media/pages/pNNN.webp
بيشتغل جوه GitHub Actions. للاختبار المحلي: PAGES=1-5 python3 pages_build.py
"""
import os
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SVG = 'https://cdn.quran.ws/svg/pages/v1.1.1/hafs-kfqc/%03d.svg'
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
      'Chrome/120.0 Safari/537.36')
WORK = '.work'
OUT = os.environ.get('OUT_DIR') or os.path.join('media', 'pages')
WIDTH = 850
COLORS = '16'

os.makedirs(WORK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('cmd failed: %s\n%s' % (' '.join(cmd), r.stderr[-600:]))
    return r.stdout


def fetch(url, tries=6):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(min(2 ** (i + 1), 30))
    raise RuntimeError('fetch failed %s: %s' % (url, last))


def have_tool(name):
    return subprocess.run(['bash', '-lc', 'command -v %s' % name],
                          capture_output=True).returncode == 0


RSVG = have_tool('rsvg-convert')
IM = 'magick' if have_tool('magick') else 'convert'


def raster(svg, png):
    if RSVG:
        sh(['rsvg-convert', '-w', str(WIDTH), '-o', png, svg])
    else:
        sh([IM, '-density', '300', '-background', 'white', svg,
            '-resize', '%dx' % WIDTH, png])


def page(pg):
    out = os.path.join(OUT, 'p%03d.webp' % pg)
    if not os.environ.get('FORCE') and os.path.exists(out) and os.path.getsize(out) > 5000:
        return pg, os.path.getsize(out), 'skip'
    svg = os.path.join(WORK, 'p%03d.svg' % pg)
    png = os.path.join(WORK, 'p%03d.png' % pg)
    with open(svg, 'wb') as f:
        f.write(fetch(SVG % pg))
    raster(svg, png)
    sh([IM, png, '-colors', COLORS, '-strip',
        '-define', 'webp:lossless=true', '-define', 'webp:method=6',
        '-quality', '100', out])
    for p in (svg, png):
        try:
            os.remove(p)
        except OSError:
            pass
    return pg, os.path.getsize(out), 'ok'


def safe(pg):
    try:
        return page(pg)
    except Exception as e:
        print('ERR p%03d %s' % (pg, e), flush=True)
        return pg, 0, 'err'


def main():
    spec = os.environ.get('PAGES', '').strip()
    if spec:
        pages = []
        for part in spec.split(','):
            part = part.strip()
            if '-' in part:
                a, b = part.split('-')
                pages.extend(range(int(a), int(b) + 1))
            elif part:
                pages.append(int(part))
    else:
        pages = list(range(1, 605))

    total = 0
    done = 0
    errors = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for pg, size, state in pool.map(safe, pages):
            done += 1
            total += size
            if state == 'err':
                errors += 1
            if done % 20 == 0 or state != 'ok':
                print('%d/%d  p%03d %s %.0f KB  (total %.1f MB)'
                      % (done, len(pages), pg, state, size / 1024, total / 1048576),
                      flush=True)
    print('DONE %d pages, %.1f MB, errors %d' % (done, total / 1048576, errors))


if __name__ == '__main__':
    main()
