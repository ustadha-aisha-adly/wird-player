#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
يبني ميديا تطبيق «وردي» جوه الريبو:
  media/h<hizb>.mp3   — صوت الحزب كامل، ٣٢ كيلو mono (مضغوط من ٦٤ كيلو)
  media/h<hizb>.json  — {hizb, pages, file, dur, verses:[{k,t}]}
  media/p<page>.webp  — صورة الصفحة، عرض ١٠٠٠px، جودة ٨٠
بيشتغل جوه GitHub Actions (عنده إنترنت). شغّله بـ HIZBS=22,21,15
"""
import json, os, subprocess, sys, time, urllib.request, urllib.error

IA = 'https://archive.org/download/64kb---ayat--alhosary--moratal--by----qasr--almonfasel----radio--recording----'
API = 'https://api.quran.com/api/v4/verses/by_page/%d?per_page=60&fields=verse_key,juz_number'
SVG = 'https://cdn.quran.ws/svg/pages/v1.1.1/hafs-kfqc/%03d.svg'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36'

RUBP = [1,5,7,9,11,14,17,19,22,24,27,29,32,34,37,39,42,44,46,49,51,54,56,59,62,64,67,69,72,74,77,79,82,84,87,89,92,94,97,100,102,104,106,109,112,114,117,119,121,124,126,129,132,134,137,140,142,144,146,148,151,154,156,158,162,164,167,170,173,175,177,179,182,184,187,189,192,194,196,199,201,204,206,209,212,214,217,219,222,224,226,228,231,233,236,238,242,244,247,249,252,254,256,259,262,264,267,270,272,275,277,280,282,284,287,289,292,295,297,299,302,304,306,309,312,315,317,319,322,324,326,329,332,334,336,339,342,344,347,350,352,354,356,359,362,364,367,369,371,374,377,379,382,384,386,389,392,394,396,399,402,404,407,410,413,415,418,420,422,425,426,429,431,433,436,439,442,444,446,449,451,454,456,459,462,464,467,469,472,474,477,479,482,484,486,488,491,493,496,499,502,505,507,510,513,515,517,519,522,524,526,529,531,534,536,539,542,544,547,550,553,554,558,560,562,564,566,569,572,575,577,579,582,585,587,589,591,594,596,600]

WORK = '.work'
MEDIA = 'media'


def pages_of(h):
    a = RUBP[4 * (h - 1)]
    b = RUBP[4 * h] - 1
    return list(range(a, b + 1))


def fetch(url, tries=7, what=''):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:
            last = e
            time.sleep(min(2 ** (i + 1), 45))
    raise RuntimeError('failed %s %s: %s' % (what, url, last))


def fetch_cached(url, path, what=''):
    if os.path.exists(path) and os.path.getsize(path) > 200:
        return open(path, 'rb').read()
    data = fetch(url, what=what)
    with open(path, 'wb') as f:
        f.write(data)
    return data


def dur_of(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                          '-of', 'default=nw=1:nk=1', path], capture_output=True, text=True)
    return float(out.stdout.strip() or 0)


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('cmd failed: %s\n%s' % (' '.join(cmd), r.stderr[-800:]))
    return r.stdout


def p3(n):
    return str(n).zfill(3)


def build_hizb(h):
    pages = pages_of(h)
    mp3 = os.path.join(MEDIA, 'h%d.mp3' % h)
    meta = os.path.join(MEDIA, 'h%d.json' % h)
    imgs = [os.path.join(MEDIA, 'p%d.webp' % p) for p in pages]
    if os.path.exists(mp3) and os.path.exists(meta) and all(os.path.exists(i) for i in imgs):
        print('hizb %d: already built, skip' % h, flush=True)
        return {'hizb': h, 'status': 'skipped'}

    # ١) الآيات
    verses = []
    for pg in pages:
        pj = os.path.join(WORK, 'page_%d.json' % pg)
        raw = fetch_cached(API % pg, pj, 'page %d' % pg)
        j = json.loads(raw)
        for v in j.get('verses', []):
            verses.append({'k': v['verse_key'], 'juz': v.get('juz_number')})
    if not verses:
        raise RuntimeError('no verses for pages %s' % pages)

    # ٢) الصوت: نزّل كل آية مرة واحدة وخزّنها
    files = []
    offsets = []
    t = 0.0
    for v in verses:
        s, a = v['k'].split(':')
        name = p3(s) + p3(a) + '.mp3'
        path = os.path.join(WORK, name)
        url = '%s/%02d.zip/%s' % (IA, int(v['juz']), name)
        fetch_cached(url, path, 'audio %s' % name)
        d = dur_of(path)
        offsets.append(round(t, 2))
        t += d
        files.append(path)
    total = round(t, 2)

    # ٣) دمج + ضغط ٣٢ كيلو mono
    lst = os.path.join(WORK, 'list_%d.txt' % h)
    with open(lst, 'w', encoding='utf-8') as f:
        for p in files:
            f.write("file '%s'\n" % os.path.abspath(p))
    sh(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst,
        '-ac', '1', '-ar', '22050', '-b:a', '32k', mp3])

    with open(meta, 'w', encoding='utf-8') as f:
        json.dump({'hizb': h, 'pages': pages, 'file': 'h%d.mp3' % h, 'dur': total,
                   'verses': [{'k': v['k'], 't': offsets[i]} for i, v in enumerate(verses)]},
                  f, ensure_ascii=False, separators=(',', ':'))

    # ٤) صور الصفحات
    for pg in pages:
        out = os.path.join(MEDIA, 'p%d.webp' % pg)
        if os.path.exists(out):
            continue
        svg = os.path.join(WORK, 'p%d.svg' % pg)
        fetch_cached(SVG % pg, svg, 'svg %d' % pg)
        png = os.path.join(WORK, 'p%d.png' % pg)
        try:
            sh(['rsvg-convert', '-w', '1000', '-o', png, svg])
        except Exception:
            sh(['convert', '-density', '400', '-background', 'white', svg,
                '-resize', '1000x', png])
        try:
            sh(['cwebp', '-q', '80', '-quiet', png, '-o', out])
        except Exception:
            sh(['convert', png, '-quality', '80', out])
        os.remove(png)

    mb = os.path.getsize(mp3) / 1048576.0
    print('hizb %d: ok  %d pages  %d verses  %.2f MB audio  %.0f s' % (
        h, len(pages), len(verses), mb, total), flush=True)
    return {'hizb': h, 'status': 'built', 'pages': pages, 'verses': len(verses),
            'audio_bytes': os.path.getsize(mp3), 'dur': total,
            'img_bytes': sum(os.path.getsize(i) for i in imgs)}


def main():
    os.makedirs(MEDIA, exist_ok=True)
    os.makedirs(WORK, exist_ok=True)
    raw = os.environ.get('HIZBS', '').strip()
    if not raw:
        try:
            raw = open('.github/media-request.txt', encoding='utf-8').read()
        except Exception:
            raw = '22'
    hizbs = [int(x) for x in raw.replace('\n', ',').replace(' ', ',').split(',') if x.strip()]
    print('hizbs: %s' % hizbs, flush=True)

    report = []
    for h in hizbs:
        try:
            report.append(build_hizb(h))
        except Exception as e:
            print('hizb %d FAILED: %s' % (h, e), flush=True)
            report.append({'hizb': h, 'status': 'failed', 'error': str(e)[:400]})
    with open(os.path.join(MEDIA, '_status.json'), 'w', encoding='utf-8') as f:
        json.dump({'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'report': report},
                  f, ensure_ascii=False, indent=1)
    bad = [r for r in report if r.get('status') == 'failed']
    print('done. failed: %s' % [r['hizb'] for r in bad], flush=True)
    # منفشلش الشغل كله لو حزب واحد وقع — بنكمّل اللي نفع
    return 0


if __name__ == '__main__':
    sys.exit(main())
