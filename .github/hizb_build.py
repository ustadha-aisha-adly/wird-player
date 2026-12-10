#!/usr/bin/env python3
"""Build continuous hizb recitation files (Husary 64kbps) + verse timings + m4a.
Usage: HIZBS=5,6,7 python3 .github/hizb_build.py
Outputs media/h<NN>.mp3, media/h<NN>.m4a, media/h<NN>.json
"""
import os, sys, json, subprocess, tempfile, urllib.request, shutil

RUBP = [1,5,7,9,11,14,17,19,22,24,27,29,32,34,37,39,42,44,46,49,51,54,56,59,62,64,67,69,72,74,77,79,82,84,87,89,92,94,97,100,102,104,106,109,112,114,117,119,121,124,126,129,132,134,137,140,142,144,146,148,151,154,156,158,162,164,167,170,173,175,177,179,182,184,187,189,192,194,196,199,201,204,206,209,212,214,217,219,222,224,226,228,231,233,236,238,242,244,247,249,252,254,256,259,262,264,267,270,272,275,277,280,282,284,287,289,292,295,297,299,302,304,306,309,312,315,317,319,322,324,326,329,332,334,336,339,342,344,347,350,352,354,356,359,362,364,367,369,371,374,377,379,382,384,386,389,392,394,396,399,402,404,407,410,413,415,418,420,422,425,426,429,431,433,436,439,442,444,446,449,451,454,456,459,462,464,467,469,472,474,477,479,482,484,486,488,491,493,496,499,502,505,507,510,513,515,517,519,522,524,526,529,531,534,536,539,542,544,547,550,553,554,558,560,562,564,566,569,572,575,577,579,582,585,587,589,591,594,596,600,605]
EVERYAYAH = 'https://everyayah.com/data/Husary_64kbps/%s%s.mp3'
API = 'https://api.quran.com/api/v4/verses/by_page/%d?per_page=60&fields=verse_key,juz_number'
MEDIA = os.environ.get('MEDIA', 'media')

def pages_of(h):
    return list(range(RUBP[4*(h-1)], RUBP[4*h]))

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36'

def get(url, tries=4):
    import time
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': '*/*'})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            print('retry %d %s: %s' % (i+1, url[:70], e))
            if i == tries-1:
                raise
            time.sleep(1.5*(i+1))

def verses_of(h):
    out, seen = [], set()
    for p in pages_of(h):
        try:
            j = json.loads(get(API % p).decode('utf-8'))
        except Exception as e:
            print('page %d failed: %s' % (p, e)); continue
        for v in j.get('verses') or []:
            k = v.get('verse_key')
            if k and k not in seen:
                seen.add(k); out.append((k, p))
    return out

def dur_of(path):
    r = subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1', path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return 0.0

def build(h):
    keys = verses_of(h)
    if len(keys) < 10:
        raise SystemExit('hizb %d: only %d verses found - aborting' % (h, len(keys)))
    tmp = tempfile.mkdtemp()
    parts, times, acc = [], [], 0.0
    for i, kp in enumerate(keys):
        k, page = kp
        s, a = k.split(':')
        url = EVERYAYAH % (s.zfill(3), a.zfill(3))
        f = os.path.join(tmp, '%04d.mp3' % i)
        try:
            with open(f, 'wb') as fh:
                fh.write(get(url))
        except Exception as e:
            print('verse %s failed: %s' % (k, e)); continue
        d = dur_of(f)
        times.append({'k': k, 't': round(acc, 2), 'p': page})
        acc += d
        parts.append(f)
    if len(parts) < 10:
        raise SystemExit('hizb %d: only %d audio files - aborting' % (h, len(parts)))
    lst = os.path.join(tmp, 'list.txt')
    with open(lst, 'w') as fh:
        for p in parts:
            fh.write("file '%s'\n" % p)
    mp3 = os.path.join(MEDIA, 'h%d.mp3' % h)
    m4a = os.path.join(MEDIA, 'a%d.m4a' % h)
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',lst,
                    '-c:a','libmp3lame','-b:a','64k','-ac','1','-ar','44100','-write_xing','0',mp3], check=True)
    # m4a is only an error-fallback in the app (it swaps to it if the mp3 fails to load),
    # so it is not built by default: keeps the site lean. Set MAKE_M4A=1 to build it.
    if os.environ.get('MAKE_M4A'):
        subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',mp3,'-c:a','aac','-b:a','24k','-ac','1','-movflags','+faststart',m4a], check=True)
    meta = {'hizb': h, 'pages': pages_of(h), 'file': 'h%d.mp3' % h,
            'dur': round(dur_of(mp3), 2), 'verses': times}
    with open(os.path.join(MEDIA, 'h%d.json' % h), 'w') as fh:
        json.dump(meta, fh, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True)
    print('hizb %d: %d verses, %.1f MB mp3, %.1f min' % (h, len(times), os.path.getsize(mp3)/1e6, meta['dur']/60))
    return meta

if __name__ == '__main__':
    hs = [int(x) for x in (os.environ.get('HIZBS') or '').replace(' ', '').split(',') if x]
    if not hs:
        print('no HIZBS'); sys.exit(0)
    for h in hs:
        build(h)
