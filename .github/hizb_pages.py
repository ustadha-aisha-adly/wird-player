#!/usr/bin/env python3
"""Print a comma-separated page list for the hizbs listed in .github/hizbs-request.txt"""
import json, os
req = '.github/hizbs-request.txt'
try:
    hs = [int(x) for x in open(req).read().replace(' ', '').replace('\n', '').split(',') if x.strip()]
except Exception:
    hs = []
pgs = []
for h in hs:
    f = 'media/h%d.json' % h
    if os.path.exists(f):
        try:
            pgs += json.load(open(f)).get('pages') or []
        except Exception:
            pass
print(','.join(str(p) for p in sorted(set(pgs))))
