# -*- coding: utf-8 -*-
r"""스위치판 글꼴 TPC 를 텍스처 묶음 안에서 바꾸기(12-20) — 실기: 글자 «그림»은 TexturePacks/swpc_tex_gui.erf 가 override 보다 먼저(override TGA·TPC 다 안 먹음),
  글자 «표(TXI)»는 override(d2x*.txi) 가 먹음 → 묶음 안 dialogfont16x16b·fnt_d16x16b TPC 를 한글판(mkfont_ns 결과, 무압축 RGBA 아래 줄부터)으로
  · 끝 TXI = 원본 TPC 의 것 그대로(11KB — 570KB 를 붙이면 TXI 읽기 스택 8KB 넘쳐 크래시)
  · 묶음 다시 쓰기 = kotor2-kr-patch build_data.erf_replace(원래 순서·사이 바이트 유지)
  python tools/build_erf_ns.py → work/build/romfs/TexturePacks/swpc_tex_gui.erf"""
import importlib.util, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
K2 = os.path.join(os.path.dirname(ROOT), 'kotor2-kr-patch', 'tools'); sys.path.insert(0, K2)
import aurora
spec = importlib.util.spec_from_file_location('bd', os.path.join(K2, 'build_data.py')); bd = importlib.util.module_from_spec(spec); spec.loader.exec_module(bd)
SRC = r'E:\kotor2ns\romfs\TexturePacks\swpc_tex_gui.erf'
OV = os.path.join(ROOT, 'work', 'build', 'romfs', 'override')
OUT = os.path.join(ROOT, 'work', 'build', 'romfs', 'TexturePacks')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    r = aurora.Rim(SRC); repl = {}
    # 12-20 판별 빌드: 묶음 안 b 글꼴(dialogfont16x16b·fnt_d16x16b) 그림은 화면에 안 쓰임(색 판별) → 원본 그대로
    #  이름 입력판 = 그림 d2xfnt_d16x16b + «안 줄인 원본 격자» 좌표 → b 없는 fnt_d16x16 TPC 꼬리 TXI 가 override .txi 를 덮음(추정)
    #  → b 없는 두 글꼴 TPC 의 꼬리 TXI 만 뺌(그림·머리 원본 그대로)
    for nm in ('fnt_d16x16', 'dialogfont16x16', 'fnt_d16x16b', 'dialogfont16x16b'):   # 12-20 메모리 판독: d2xfnt 텍스처 객체가 원본 256칸 TXI 를 붙듦 → 넷 다 꼬리 뺌
        orig = [v for (n, t), v in r.res.items() if (n.decode() if isinstance(n, bytes) else n) == nm and aurora.tname(t) == 'tpc'][0]
        ds, al, w, h, enc, mips = struct.unpack_from('<IfHHBB', orig, 0); assert mips == 1, (nm, mips)
        body = 128 + (ds if ds else w * h * 4)
        repl[nm + '.tpc'] = orig[:body]
        print(nm, '%dx%d enc %d' % (w, h, enc), '꼬리 TXI', len(orig) - body, 'B 뺌')
    os.makedirs(OUT, exist_ok=True)
    n, sz = bd.erf_replace(SRC, os.path.join(OUT, 'swpc_tex_gui.erf'), repl=repl)
    print('swpc_tex_gui.erf 바꾼 자원', n, '·', sz, 'B (원본', os.path.getsize(SRC), ')')


if __name__ == '__main__':
    main()
