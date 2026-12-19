# -*- coding: utf-8 -*-
r"""판별용 TXI(12-20) — 영문 A~Z·a~z 52자 좌표를 «가»(256번) 칸으로. 이름 입력판 자판이 바뀌면 TXI 를 쓰는 길(×2), 그대로면 격자 계산
  python tools/diag_txi_ga.py → work/diag/romfs/override/*.txi"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'work', 'build', 'romfs', 'override'); OUT = os.path.join(ROOT, 'work', 'diag', 'romfs', 'override')
sys.stdout.reconfigure(encoding='utf-8'); os.makedirs(OUT, exist_ok=True)
for f in sorted(os.listdir(SRC)):
    if not f.endswith('.txi'): continue
    L = open(os.path.join(SRC, f), encoding='latin1').read().split('\n')
    for key in ('upperleftcoords', 'lowerrightcoords'):
        i = [k for k, l in enumerate(L) if l.startswith(key)][0] + 1
        ga = L[i + 256]
        for c in list(range(0x41, 0x5B)) + list(range(0x61, 0x7B)): L[i + c] = ga
    open(os.path.join(OUT, f), 'w', encoding='latin1', newline='').write('\n'.join(L))
    print(f, '가 =', ga.strip())
