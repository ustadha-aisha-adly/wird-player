#!/usr/bin/env python3
"""Transcode media/h*.mp3 -> media/a<NN>.m4a (AAC 24 kbps mono).
Originals are left untouched as fallback."""
import os, subprocess, sys, json, glob

MEDIA = os.environ.get('MEDIA', 'media')
BITRATE = os.environ.get('BITRATE', '24k')
FORCE = os.environ.get('FORCE') == '1'

srcs = sorted(glob.glob(os.path.join(MEDIA, 'h*.mp3')))
if not srcs:
    print('no source mp3 found'); sys.exit(0)

rows = []
for src in srcs:
    base = os.path.basename(src)[1:-4]          # h14.mp3 -> 14
    dst = os.path.join(MEDIA, 'a%s.m4a' % base)
    before = os.path.getsize(src)
    if os.path.exists(dst) and not FORCE and os.path.getsize(dst) > 0:
        rows.append((base, before, os.path.getsize(dst), 'skip'))
        continue
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', src,
           '-c:a', 'aac', '-b:a', BITRATE, '-ac', '1', '-movflags', '+faststart',
           dst]
    r = subprocess.run(cmd)
    if r.returncode != 0 or not os.path.exists(dst):
        print('FAIL', src); continue
    rows.append((base, before, os.path.getsize(dst), 'ok'))

tb = sum(r[1] for r in rows); ta = sum(r[2] for r in rows)
for base, b, a, st in rows:
    print('h%s: %.2f MB -> %.2f MB (%.0f%% saved) %s' % (base, b/1e6, a/1e6, 100*(1-a/b), st))
print('total: %.2f MB -> %.2f MB (%.1f%% saved)' % (tb/1e6, ta/1e6, 100*(1-ta/tb)))
