# -*- coding: utf-8 -*-
r"""스위치 2편 동영상 한글 자막(선택 패치, 12-20 하스피 «2편 동영상은 따로 내려받는 선택 패치»)
  · 자막 글·구간·지울 상자 = 엑스박스 2편 tools/movsub.py 의 table() 그대로(엑박 v0.91 실기 통과 판)
  · 스위치판 = 엑박 화면 640×480 을 2.25배(1440×1080) + 좌우 검은 띠 240 · 크롤 PerMov01 = 640×272 를 3배(1920×816) + 위아래 띠 132
  · 시각: 소리 대조(work/movalign.py·12-20) — KreMov01·ScnMov01·PerMov01 차이 0 · Trailer 만 스위치가 +0.70 초
    → 스위치 프레임 = round((엑박 프레임 / 엑박 fps + 차이) × 스위치 fps)
  · 그리기: 엑박 글꼴 17px·줄 20 을 배율대로(영상 2.25·크롤 2.7) · 구운 영어 자막 상자도 같은 배율로 검게 지움
  · 인코딩: RAD Binkc /V100(Bink 1) · 데이터율 = 원본 크기÷재생시간 × RATE_MUL · 프레임·해상도·소리 트랙 원본과 같음 검사
  python tools/movsub_ns.py preview [영상…] → work/preview/movsub/*.png
  python tools/movsub_ns.py build [영상…]   → work/build_mov/romfs/Localized/English/Movies/<영상>.bik
  python tools/movsub_ns.py install         → 에덴 모드 폴더 KoreanMovies(본 패치 Korean 과 따로 켜고 끔)"""
import hashlib, os, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
XT = os.path.join(os.path.dirname(ROOT), 'kotor2-kr-patch', 'tools'); sys.path.insert(0, XT)
import movsub as XM, movsubscan as SC
SRC = r'E:\kotor2ns\romfs\Localized\English\Movies'
OUT = os.path.join(ROOT, 'work', 'build_mov', 'romfs', 'Localized', 'English', 'Movies')
M = os.path.join(os.environ['APPDATA'], 'eden', 'load', '0100B2C016252000', 'KoreanMovies')
MOVIES = XM.MOVIES
OFF = {'Trailer': 0.70}
RATE_MUL = 1.0
SCALE, XOFF = 2.25, 240            # 일반 영상
CS, CY = 3.0, 132                  # 크롤(원본 배치) · 글자 배율은 띠 높이 132 에 두 줄 맞춰 2.7
CFS = 2.7


def font(k):
    f = ImageFont.truetype(XM.FONT, round(XM.SIZE * k)); f.set_variation_by_name('Bold'); return f


def table():
    """엑박 표 → 스위치 프레임·좌표"""
    out = {}
    for name, rows in XM.table().items():
        xfr, _, _, xfps = SC.info(XM.ORIG(name)); sfr, _, _, sfps = SC.info(os.path.join(SRC, name + '.bik'))
        f = lambda i: max(0, min(sfr - 1, round((i / xfps + OFF.get(name, 0)) * sfps)))
        rr = []
        for s, e, lines, box in rows:
            if box: box = tuple(round(v * SCALE + (XOFF if k % 2 == 0 else 0)) for k, v in enumerate(box))
            rr.append((f(s), f(e), lines, box))
        out[name] = rr
    return out


def draw(img, lines, f, color, band, line_h, stroke):
    d = ImageDraw.Draw(img); tot = line_h * len(lines); y = band[0] + (band[1] - band[0] - tot) // 2
    for ln in lines:
        d.text(((img.width - f.getlength(ln)) / 2, y), ln, font=f, fill=color, stroke_width=stroke, stroke_fill=(0, 0, 0)); y += line_h


def render(name, fm, i, T, color):
    img = Image.fromarray(fm.copy())
    if name == XM.CRAWL:
        f, lh, band, st = font(CFS), round(XM.LINE * CFS), (CY + round(272 * CS), img.height), 2
    else:
        f, lh, st = font(SCALE), round(XM.LINE * SCALE), (5 if color == (255, 255, 255) else 2)
        band = tuple(round(v * SCALE) for v in XM.VOICE[name][0]) if name in XM.VOICE else None
    for s, e, lines, box in T:
        if s <= i <= e:
            if box:
                ImageDraw.Draw(img).rectangle(box, fill=(0, 0, 0))
                draw(img, lines, f, color, (box[1], max(box[3], box[1] + lh * len(lines))), lh, st)
            else:
                draw(img, lines, f, color, band, lh, st)
    return img


def preview(names):
    out = os.path.join(ROOT, 'work', 'preview', 'movsub'); os.makedirs(out, exist_ok=True); T = table()
    for name in names:
        src = os.path.join(SRC, name + '.bik'); fr, W, H, fps = SC.info(src); color = XM.sub_color(name)
        want = {(s + e) // 2: k for k, (s, e, l, b) in enumerate(T[name])}
        for i, fm in enumerate(SC.frames(src, W, H)):
            if i in want: render(name, fm, i, T[name], color).save(os.path.join(out, '%s_%02d.png' % (name, want[i])))
            if i > max(want): break
        print(name, '미리보기', len(want), '장 · 색', color, flush=True)


def build(names):
    T = table(); tmp = os.path.join(ROOT, 'work', 'movtmp')
    for d in (tmp, OUT): os.makedirs(d, exist_ok=True)
    me = hashlib.md5(open(os.path.abspath(__file__), 'rb').read() + open(os.path.join(XT, 'movsub.py'), 'rb').read()).hexdigest()
    for name in names:
        stamp = hashlib.md5((repr(T[name]) + me).encode()).hexdigest(); dst = os.path.join(OUT, name + '.bik'); cs = dst + '.stamp'
        if os.path.exists(dst) and os.path.exists(cs) and open(cs).read() == stamp: print(name, '구워 둔 것 그대로'); continue
        src = os.path.join(SRC, name + '.bik'); fr, W, H, fps = SC.info(src); color = XM.sub_color(name); F0, S0, TR0 = XM.tracks(src)
        rate = int(RATE_MUL * os.path.getsize(src) / (fr / fps)); ar = TR0[0][0]
        avi = os.path.join(tmp, name + '.avi')
        enc = subprocess.Popen([XM.FF, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', '%.6f' % fps, '-i', '-',
                                '-i', src, '-map', '0:v', '-map', '1:a:0', '-c:v', 'rawvideo', '-pix_fmt', 'bgr24', '-c:a', 'pcm_s16le', '-ar', str(ar), '-ac', '2', avi],
                               stdin=subprocess.PIPE)
        for i, fm in enumerate(SC.frames(src, W, H)):
            enc.stdin.write(np.asarray(render(name, fm, i, T[name], color)).tobytes())
        enc.stdin.close(); assert enc.wait() == 0
        XM.rad(['Binkc', avi, dst, '/V100', '/D%d' % rate, '/M2.0', '/K30', '/T0', '/R%d' % ar, '/B16', '/C2', '/L4', '/#'], dst, settle=6)
        F1, S1, TR1 = XM.tracks(dst); ok = abs(F1 - F0) <= 2 and S1 == (W, H) and TR1 == TR0
        print('%-9s 자막 %2d줄 · %d→%d 프레임 · %dx%d · 소리 %s · %.1f→%.1f MB · %s' % (name, len(T[name]), F0, F1, S1[0], S1[1], TR1 == TR0,
              os.path.getsize(src) / 1e6, os.path.getsize(dst) / 1e6, '✅' if ok else '⛔'), flush=True)
        assert ok, (F0, F1, S1, TR0, TR1)
        os.remove(avi); open(cs, 'w').write(stamp)


def install():
    h = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest(); bad = []; n = 0
    for f in os.listdir(OUT):
        if not f.endswith('.bik'): continue
        t = os.path.join(M, 'romfs', 'Localized', 'English', 'Movies', f); os.makedirs(os.path.dirname(t), exist_ok=True)
        shutil.copyfile(os.path.join(OUT, f), t); n += 1; bad += [t] if h(t) != h(os.path.join(OUT, f)) else []
    print('설치', n, '개 →', M, '· 대조 다름', len(bad))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmd = sys.argv[1]; names = sys.argv[2:] or MOVIES
    preview(names) if cmd == 'preview' else build(names) if cmd == 'build' else install()
