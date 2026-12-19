# -*- coding: utf-8 -*-
r"""스위치판 한글 글꼴(12-20) — override 의 2배 글꼴(d2xfnt_d16x16b·d2xfont16x16b, 1024² RGBA TGA + TXI 256자)
  → 2048² RGBA TGA: 원본 1024² 그림을 왼쪽 위에 그대로 · 나머지 자리에 한글(Noto Sans KR Bold, 4배 표본 AA, 흰 글자 + 알파)
  · TXI: numchars 256 + 11,172 · 원본 256자 좌표 u×0.5 · v → 0.5 + v×0.5 · texturewidth ×2 (엑박 mkfont 와 같은 규칙)
    256 + (글자 − 0xAC00) 번 = 그 음절 좌표 (안 쓰는 음절 = 공백 0x20 좌표) — 훅(0x22209c)이 넓은 문자 U+AC00~D7A3 를 이 번호로 보냄
  · 글자 모음 = 엑박 최종 번역(kotor2-kr-patch/data/kotor2_ko.tsv) 의 한글 음절
  python tools/mkfont_ns.py → work/build/romfs/override/<이름>.tga·.txi · work/preview/ns_font_<이름>.png"""
import math, os, re, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SRC = r'E:\kotor2ns\romfs\override'
KO = os.path.join(os.path.dirname(ROOT), 'kotor2-kr-patch', 'data', 'kotor2_ko.tsv')
FONT = r'C:\Windows\Fonts\NotoSansKR-VF.ttf'
OUT = os.path.join(ROOT, 'work', 'build', 'romfs', 'override')
WREC = {}; CAPU = {}
NHAN = 11172; BASE = 256; PAD = 2; KSCALE = 1.0; KDROP = 0.0; CHV = 999
# 12-20 실기: 실제로 쓰이는 원본 그림 = 업데이트판 override/textures/ 의 tga(0x10~0x1F 칸에 스위치 단추 그림 A·B·X·Y·R·L·방향·−·+·ZL·ZR·스틱)
#  ← 예전엔 단추 그림 없는 override/d2xfnt tga·묶음 dialogfont TPC 를 바탕으로 써서 <whbutton>·<plbutton> 등이 빈칸·⊠
SRC = r'E:\kotor2ns\upd\romfs\override'
FONTS = [('d2xfnt_d16x16b', r'textures\d2xfnt_d16x16b', 'd2xfnt_d16x16b', (255, 255, 255)),
         ('d2xfont16x16b', r'textures\d2xfont16x16b', 'd2xfont16x16b', (255, 255, 255))]
# 12-20 실기: 실행 파일이 dialogfont16x16b→d2xfont16x16b · fnt_d16x16b→d2xfnt_d16x16b 로 바꿔 부르는데(0x2277e0)
#  TXI 는 새 이름, 텍스처는 «원래 이름»으로 읽음 · ★원래 이름 TGA 도 안 먹음(2차 실기 같은 조각) → 묶음(swpc_tex_gui.erf) 의 TPC 가 먼저
#  → override 에 원래 이름 TPC(무압축 RGBA, 아래 줄부터 + 끝에 TXI) · 메뉴 글꼴 바탕 = 스위치 TPC(스위치 단추 아이콘)
ALIAS = {'d2xfnt_d16x16b': ['fnt_d16x16b', 'fnt_d16x16'], 'd2xfont16x16b': ['dialogfont16x16b', 'dialogfont16x16']}
# 12-20 실기: 코드가 b 없는 이름(dialogfont16x16·fnt_d16x16)으로 직접 글꼴을 바꾸면 d2x 로 안 바뀜 → 원본 256칸 표로 한글 폭을 읽어 줄바꿈 무한 반복 크래시
#  → 네 이름 모두 우리 그림(.tpc)·표(.txi), override/ 와 override/textures/ 두 곳(textures/ 가 먼저 읽힘)
GUI_ERF = r'E:\kotor2ns\romfs\TexturePacks\swpc_tex_gui.erf'


def tpc_image(name):
    sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'kotor2-kr-patch', 'tools')); import aurora
    r = aurora.Rim(GUI_ERF)
    d = [v for (n, t), v in r.res.items() if (n.decode() if isinstance(n, bytes) else n) == name and aurora.tname(t) == 'tpc'][0]
    ds, alpha, w, h, enc, mips = struct.unpack_from('<IfHHBB', d, 0); assert ds == 0 and enc == 4, (name, ds, enc)
    a = np.frombuffer(d[128:128 + w * h * 4], np.uint8).reshape(h, w, 4)[::-1]
    return Image.fromarray(a.copy())


def write_tpc(path, img, txi_text):
    a = np.asarray(img.convert('RGBA'))[::-1]; h, w = a.shape[:2]
    head = bytearray(128); struct.pack_into('<IfHHBB', head, 0, 0, 0.0, w, h, 4, 1)
    open(path, 'wb').write(bytes(head) + a.tobytes())   # 12-20: 끝 TXI 빼기 — 570KB TXI 를 붙이니 메인 메뉴 전 크래시(TXI 읽기 0x1b3070 스택 8KB) · TXI 는 새 이름 .txi 에서


def charset():
    s = set()
    for l in open(KO, encoding='utf-8'):
        c = l.rstrip('\n').split('\t')
        if len(c) > 3: s.update(ch for ch in c[3] if '가' <= ch <= '힣')
    s.update('은는이가을를과와으로')
    return sorted(s)


def parse_txi(t):
    head = []; U = []; L = []; cur = None
    for ln in t.splitlines():
        w = ln.split()
        if not w: continue
        if w[0] in ('upperleftcoords', 'lowerrightcoords'): cur = U if w[0] == 'upperleftcoords' else L; continue
        if cur is not None and len(w) == 3 and re.match(r'-?[\d.]+$', w[0]): cur.append((float(w[0]), float(w[1]))); continue
        cur = None; head.append(w)
    return head, U, L


def build(name, chars, tga, txiname, color):
    src = tpc_image(tga[4:]) if tga.startswith('tpc:') else Image.open(os.path.join(SRC, tga + '.tga')).convert('RGBA')
    if src.size[0] != 1024: src = src.resize((1024, 1024), Image.LANCZOS)     # 같은 TXI 를 나눠 쓰는 그림은 같은 배치로
    sw, sh = src.size
    head, U, L = parse_txi(open(os.path.join(SRC, (txiname or 'd2xfont16x16b') + '.txi'), encoding='latin1').read())
    assert len(U) == len(L) == 256, (name, len(U))
    # 12-20 실기(업데이트판): 글자 사각형 높이 = 원본 칸 높이(fontheight)로 고정, 칸 그림을 통째로 늘려 넣음
    #  → 한글 칸 높이 = 원본 칸 높이(d2xfnt 38 · d2xfont 64), 한글 잉크 = 원본 대문자 높이 × KSCALE, 바닥 = 원본 기준선
    box_h = round((U[ord('A')][1] - L[ord('A')][1]) * sh)
    hx0, hy0, hx1, hy1 = round(U[ord('H')][0] * sw), round((1 - U[ord('H')][1]) * sh), round(L[ord('H')][0] * sw), round((1 - L[ord('H')][1]) * sh)
    ha = np.asarray(src)[hy0:hy1, hx0:hx1, 3]; hr = np.nonzero(ha.max(1) > 60)[0]
    cap_top, base = int(hr.min()), int(hr.max())          # 칸 안 대문자 위·기준선(행)
    ch = box_h; tgt = (base - cap_top + 1) * KSCALE        # 한글 잉크 높이 목표
    # 12-20 실기: 2048×4096 그림은 큰 글씨 칸에서 줄바꿈 무한 반복 크래시(A 누를 때) → 정사각 2048² 유지
    #  칸 그림 높이 chv = min(원본 칸, CHV) 로 세로만 눌러 그림 — 엔진이 원본 칸 높이로 늘려 그리면 제 비율
    chv = min(ch, CHV)
    # 글자 크기: '한' 잉크 높이가 목표가 되게
    px = 10
    while True:
        f4 = ImageFont.truetype(FONT, px * 4); f4.set_variation_by_name('Bold')
        bb = f4.getbbox('한')
        if (bb[3] - bb[1]) / 4 >= tgt: break
        px += 1
    rb = f4.getbbox('한'); shift = (base + 1) * 4 + round(KDROP * tgt * 4) - rb[3]   # '한' 바닥을 기준선(+조금)에
    cw = int(max(f4.getbbox(c)[2] - f4.getbbox(c)[0] for c in chars) / 4) + 2 * PAD
    W = sw * 2; H = W
    WREC.setdefault(name, {})
    tw0 = float([w for w in head if w[0] == 'texturewidth'][0][1]); UNIT = round(W / (tw0 * 2 * 100)); assert abs(W / (tw0 * 2 * 100) - UNIT) < 1e-6 and UNIT >= 1, ('단위 폭', W, tw0)
    # 12-20 실기(데이터 패드 상자): 줄 나누기는 큰 글씨(dialogfont)로, 그리기는 자막 글꼴(fnt_d16x16)로 하는 곳이 있음
    #  → 큰 글씨 한글 폭 ≥ 자막 글꼴 한글 폭 × (영문 대문자 폭 비율) — 영문은 원래 그렇게 되어 있어 안 잘림
    capu = float(np.mean([(L[ord(c)][0] - U[ord(c)][0]) * tw0 * 100 for c in 'AEHNO'])); CAPU[name] = capu
    minw = {}
    # 12-20 실기 정정: 데이터 패드는 줄 나누기 = 작은 글씨(fnt_d16x16), 그리기 = 큰 글씨 → 큰 글씨 한글 폭 ≤ 작은 글씨 한글 폭(상한)
    #  (영어도 이 상자에서 «SECURE HO» 처럼 조금 잘림 = 원래 동작) · 넓히기(minw)는 거꾸로 짚은 것이라 끔
    maxw = {}
    if name == 'd2xfont16x16b' and WREC.get('d2xfnt_d16x16b'):
        maxw = {c: u * UNIT for c, u in WREC['d2xfnt_d16x16b'].items()}
    def mkslots(H):
        sl = []
        for y in range(0, H - chv + 1, chv):
            x0 = sw if y < sh else 0
            for x in range(x0, W - cw + 1, cw): sl.append((x, y))
        return sl
    slots = mkslots(H)
    # 12-20 실기: 줄 높이 = 글자 칸 «비율» 높이(정사각 그림 가정) → 그림은 정사각 2048² · 한글 칸 높이 = 원본 칸 높이 그대로
    #  자리가 모자라면 칸 폭을 줄이고 한글을 가로로 눌러 그림(큰 글씨)
    while len(slots) < len(chars) + 3 * (W // cw) + 4 and cw > 20: cw -= 1; slots = mkslots(H)
    HMAX = cw - 2 * PAD                                 # 이 폭보다 넓은 한글 잉크는 가로로 눌러 넣음
    assert len(chars) <= len(slots), ('글꼴 자리 모자람', name, len(chars), len(slots))
    img = Image.new('RGBA', (W, H), (255, 255, 255, 0)); img.paste(src, (0, 0))
    uv = {}
    for k, c in enumerate(chars):
        x, y = slots[k]
        g = Image.new('L', (cw * 4, ch * 4), 0); d = ImageDraw.Draw(g)
        bb = d.textbbox((0, 0), c, font=f4); gx = (cw * 4 - (bb[2] - bb[0])) // 2 - bb[0]
        d.text((gx, shift), c, font=f4, fill=255)
        a = g.resize((cw, chv), Image.LANCZOS)          # 세로만 ch→chv 로 누름
        an = np.asarray(a); cx = np.nonzero(an.max(0) > 8)[0]
        if len(cx) and int(cx[-1]) - int(cx[0]) + 1 > HMAX:   # 칸에 안 들어가는 폭은 가로로 눌러 가운데
            piece = a.crop((int(cx[0]), 0, int(cx[-1]) + 1, chv)).resize((HMAX, chv), Image.LANCZOS)
            a = Image.new('L', (cw, chv), 0); a.paste(piece, (PAD, 0))
        if minw.get(c):                                  # 큰 글씨: 넓힌 폭만큼 한글을 가로로 늘려 채움(최대 1.4배, 큰 글씨 영문도 넓은 글꼴)
            an = np.asarray(a); cx = np.nonzero(an.max(0) > 8)[0]
            if len(cx):
                iw0 = int(cx[-1]) - int(cx[0]) + 1; tw1 = min(int(iw0 * 1.4), minw[c] - 2 * PAD)
                if tw1 > iw0:
                    piece = a.crop((int(cx[0]), 0, int(cx[-1]) + 1, chv)).resize((tw1, chv), Image.LANCZOS)
                    a = Image.new('L', (cw, chv), 0); a.paste(piece, ((cw - tw1) // 2, 0))
        img.paste(Image.merge('RGBA', tuple(Image.new('L', (cw, chv), v) for v in color) + (a,)), (x, y))
        # 12-20 실기: 가로는 잉크 폭 + 좌우 PADpx(칸 폭만큼 넘어가 글자 사이가 넓었음) · 세로는 칸 그대로
        ax = np.nonzero(np.asarray(a).max(0) > 8)[0]
        # 12-20 실기: 엔진 줄바꿈은 글자 폭 = 좌표 폭 × texturewidth × 100 을 정수로 버림(fcvtzs) → 한글 폭이 정수가 아니면 줄이 덜 잡혀 상자 밖으로 잘림
        #  → 칸 폭(텍셀)을 UNIT 배수로(원본 영문은 처음부터 정수 폭) · 잉크 가운데
        if len(ax):
            iw = int(ax[-1]) - int(ax[0]) + 1; tw_ = -(-(iw + 3) // UNIT) * UNIT
            if tw_ > cw + 2 * PAD - 1: tw_ = -(-iw // UNIT) * UNIT     # 이웃 칸의 빈 여백(PAD)까지는 좌표를 넓혀도 됨
            if maxw.get(c) and tw_ > maxw[c] and maxw[c] >= iw: tw_ = maxw[c]
            x0 = int(ax[0]) - (tw_ - iw) // 2; x0 = max(-PAD + 1, min(x0, cw + PAD - 1 - tw_)); x1 = x0 + tw_
        else: x0, x1 = 0, cw
        uv[c] = ((x + x0) / W, 1 - y / H, (x + x1 + 0.25) / W, 1 - (y + chv) / H)   # +0.25텍셀: 실수 오차로 k.9999→k−1 버림 방지
        WREC[name][c] = (x1 - x0) // UNIT
    # TXI
    tu = lambda u, v: (u * sw / W, 1 - (1 - v) * sh / H)     # 원본 1024² 를 왼쪽 위에 그대로
    newU = [tu(u, v) for u, v in U]; newL = [tu(u, v) for u, v in L]
    # 12-20 실기: 공백 위에 ‾ 자국(이웃 글자 번짐) → 공백(0x20)을 한글 자리의 빈 칸으로(같은 텍셀 크기)
    assert len(slots) > len(chars), '공백용 빈 칸 없음'
    # 12-20 3차 실기: 공백 칸이 맨 오른쪽 아래 모서리(slots[-1])라 반대편 원본 글자가 번져 «글 상자 줄무늬»(공백 칸을 상자 크기로 늘려 바탕 그림)
    #  → 글자 다음 두 줄 아래, 사방이 빈 가운데 칸 + 좌표 안쪽 1텍셀
    used = set(slots[:len(chars)])
    def free(x, y): return 0 < x and x + 2 * cw <= W and y + 2 * chv <= H and y > 0 and all((x + dx * cw, y + dy * chv) not in used for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    cand = [s for s in slots[len(chars):] if free(*s)]
    assert cand, '공백용 빈 칸 없음'
    bx, by = cand[len(cand) // 2]
    # 12-20 실기: 공백 폭은 원본 공백 폭(spw) 그대로 — 칸 전체 폭이면 띄어쓰기가 2배로 넓어짐
    spw = round((L[0x20][0] - U[0x20][0]) * sw); sph = round((U[0x20][1] - L[0x20][1]) * sh)
    newU[0x20] = ((bx + 1) / W, 1 - (by + 1) / H); newL[0x20] = ((bx + 1 + spw + 0.25) / W, 1 - (by + 1 + min(sph, chv - 2)) / H)
    for n in range(NHAN):
        c = chr(0xAC00 + n)
        if c in uv: a = uv[c]; newU.append((a[0], a[1])); newL.append((a[2], a[3]))
        else: newU.append(newU[0x20]); newL.append(newL[0x20])
    out = []
    for w in head:
        if w[0] == 'numchars': w = ['numchars', str(BASE + NHAN)]
        if w[0] == 'texturewidth': w = ['texturewidth', '%.6f' % (float(w[1]) * 2)]
        out.append(' '.join(w))
    out.append('upperleftcoords %d' % len(newU)); out += ['    %.8f %.8f 0' % p for p in newU]
    out.append('lowerrightcoords %d' % len(newL)); out += ['    %.8f %.8f 0' % p for p in newL]
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name + '.tga'))
    txt = '\r\n'.join(out) + '\r\n'
    write_tpc(os.path.join(OUT, name + '.tpc'), img, txt)          # ★실제로 먹는 것 = 새 이름 TPC(12-20 실기 확인)
    os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True)
    for a in ALIAS.get(name, []):
        write_tpc(os.path.join(OUT, a + '.tpc'), img, txt); write_tpc(os.path.join(OUT, 'textures', a + '.tpc'), img, txt)
    if txiname:
        open(os.path.join(OUT, txiname + '.txi'), 'w', encoding='latin1', newline='\r\n').write('\n'.join(out) + '\n')
        # 12-20 실기: 줄바꿈·가운데 맞춤은 «원래 이름» 글꼴 표로 폭을 잼(그리기만 d2x) → 같은 표를 원래 이름 .txi 로도
        for a in ALIAS.get(name, []) + [txiname]:
            for d in (OUT, os.path.join(OUT, 'textures')):
                open(os.path.join(d, a + '.txi'), 'w', encoding='latin1', newline='\r\n').write('\n'.join(out) + '\n')
    pv = Image.new('RGBA', img.size, (40, 40, 40, 255)); pv.alpha_composite(img)
    pv.crop((sw - 64, 0, sw + 640, 320)).resize((1408, 640)).save(os.path.join(ROOT, 'work', 'preview', 'ns_font_%s.png' % name))
    print(name, '%dx%d' % (W, H), '한글', len(chars), '/ 자리', len(slots), '· 칸 %dx%d(그림 %d) 글자 %dpx · 대문자 %d~%d행 → 한글 잉크 %.0fpx' % (cw, ch, chv, px, cap_top, base, tgt))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    chars = charset(); print('글자', len(chars))
    for n, tga, txi, col in FONTS: build(n, chars, tga, txi, col)


if __name__ == '__main__':
    main()
