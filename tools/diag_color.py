# -*- coding: utf-8 -*-
r"""판별용 색 글꼴(12-20) — 어느 그림 파일이 화면에 쓰이는지 색으로 가림. override TPC 4개 + 묶음(erf) 안 TPC 2개를 서로 다른 색으로
  python tools/diag_color.py → work/diag/romfs/... (설치는 손으로)"""
import importlib.util, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
K2 = os.path.join(os.path.dirname(ROOT), 'kotor2-kr-patch', 'tools'); sys.path.insert(0, K2)
spec = importlib.util.spec_from_file_location('bd', os.path.join(K2, 'build_data.py')); bd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bd)
OV = os.path.join(ROOT, 'work', 'build', 'romfs', 'override'); OUT = os.path.join(ROOT, 'work', 'diag', 'romfs')
COL = {'fnt_d16x16b': (255, 40, 40), 'd2xfnt_d16x16b': (40, 255, 40), 'dialogfont16x16b': (60, 90, 255), 'd2xfont16x16b': (255, 255, 0)}
ERFCOL = {'fnt_d16x16b': (255, 0, 255), 'dialogfont16x16b': (0, 255, 255)}   # 묶음 안 = 자홍·하늘


# 12-20: 화면이 글자 그림에 청록을 곱해 색만으론 못 가림 → 무늬(알파 0 줄)도: 가로줄·세로줄·체크·대각·없음·굵은 가로
PAT = {'fnt_d16x16b': 'h', 'd2xfnt_d16x16b': 'v', 'dialogfont16x16b': 'c', 'd2xfont16x16b': None, 'erf:fnt_d16x16b': 'd', 'erf:dialogfont16x16b': 'H'}


def tint(data, col, pat=None):
    b = bytearray(data); w, h = struct.unpack_from('<HH', b, 8)
    a = np.frombuffer(b, np.uint8, offset=128, count=w * h * 4).reshape(h, w, 4).copy()
    for i in range(3): a[..., i] = col[i]
    y, x = np.mgrid[0:h, 0:w]
    m = {'h': y % 8 < 3, 'v': x % 8 < 3, 'c': ((x // 6) + (y // 6)) % 2 == 0, 'd': (x + y) % 10 < 4, 'H': y % 16 < 8}.get(pat)
    if m is not None: a[..., 3][m] = 0
    b[128:128 + a.size] = a.tobytes(); return bytes(b)


def main():
    sys.stdout.reconfigure(encoding='utf-8'); os.makedirs(os.path.join(OUT, 'override'), exist_ok=True); os.makedirs(os.path.join(OUT, 'TexturePacks'), exist_ok=True)
    for n, c in COL.items():
        open(os.path.join(OUT, 'override', n + '.tpc'), 'wb').write(tint(open(os.path.join(OV, n + '.tpc'), 'rb').read(), c, PAT[n])); print(n, c, PAT[n])
    repl = {n + '.tpc': tint(open(os.path.join(OV, n + '.tpc'), 'rb').read(), c, PAT['erf:' + n]) for n, c in ERFCOL.items()}
    print(bd.erf_replace(r'E:\kotor2ns\romfs\TexturePacks\swpc_tex_gui.erf', os.path.join(OUT, 'TexturePacks', 'swpc_tex_gui.erf'), repl=repl))


if __name__ == '__main__':
    main()
