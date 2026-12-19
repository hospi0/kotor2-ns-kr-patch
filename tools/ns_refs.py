# -*- coding: utf-8 -*-
r"""스위치 override(업데이트판 위에) GFF(GUI·DLG·UT?) 의 tlk 번호 참조 모으기(12-20) — STRREF 정수 필드 + CExoLocString 번호
  python tools/ns_refs.py → work/ns_refs.json {번호: [파일…]}"""
import os, struct, json, sys, collections
ROOTS = [r'E:\kotor2ns\upd\romfs\override', r'E:\kotor2ns\romfs\override']
def gff_refs(d):
    if d[4:8] not in (b'V3.2', b'V3.3'): return []
    so, sc, fo, fc, lo, lc, fdo, fdc, fio, fic, lio, lic = struct.unpack_from('<12I', d, 8)
    labels = [d[lo + 16 * i:lo + 16 * i + 16].rstrip(b'\0') for i in range(lc)]
    out = []
    for i in range(fc):
        t, li, v = struct.unpack_from('<III', d, fo + 12 * i)
        if t in (4, 5) and labels[li].upper() in (b'STRREF', b'STRINGREF', b'TEXTSTRREF') and v != 0xFFFFFFFF: out.append(v)
        if t == 12:
            p = fdo + v; sz, ref, cnt = struct.unpack_from('<IiI', d, p)
            if ref >= 0: out.append(ref)
    return out
refs = collections.defaultdict(set); seen = set()
for r in ROOTS:
    for f in os.listdir(r):
        p = os.path.join(r, f)
        if not os.path.isfile(p) or f.lower() in seen: continue
        seen.add(f.lower()); d = open(p, 'rb').read()
        if d[:4] in (b'GUI ', b'DLG ', b'UTI ', b'UTC ', b'UTP ', b'IFO ', b'ARE ', b'GIT ', b'JRL ', b'UTD ', b'UTM '):
            for v in gff_refs(d): refs[v].add(f)
json.dump({k: sorted(v) for k, v in refs.items()}, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'ns_refs.json'), 'w'))
print('파일', len(seen), '참조 번호', len(refs))
