# -*- coding: utf-8 -*-
r"""GUI 칸 크기 고치기(12-20) — 업데이트판 override 의 GUI(GFF) 에서 지정한 칸 EXTENT 값만 바꿔 work/build/romfs/override/ 에 씀
  · 데이터 패드(datapad_x, 큰 글씨 dialogfont16x16): 엔진이 줄을 상자보다 약 3%(13단위) 넓게 잡아 오른쪽 잘림(영어도 «SECURE HO» 잘림)
    → 글 칸 LB_MESSAGE·PROTOITEM 폭 326 → 310 (스샷 측정: GUI 1단위 ≈ 4K 4.63px, 잘림 경계까지 ≈ 317)
    · data/Gui.bif 의 datapad_x 는 override 것과 같은 바이트 — override 가 먼저라 override 만 넣음
  python tools/build_gui_ns.py"""
import os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r'E:\kotor2ns\upd\romfs\override'
OUT = os.path.join(ROOT, 'work', 'build', 'romfs', 'override')
# 12-20 07:48 실기: 둘 다 310 → 잘림 경계도 같이 줄어듦(잘림 = 글 시작 + 폭×4.48px, 한계 = 폭×약 4.57px)
#  → 목록 상자(LB_MESSAGE)는 원래 326, 줄 칸(PROTOITEM)만 310 ⏳실기(잘림·꺾임 중 어느 쪽이 어느 칸을 따르는지 확정)
#  ✗07:54 실기: PROTOITEM 은 꺾임·잘림 둘 다 무관(둘 다 LB_MESSAGE 폭) → 데이터로는 못 가름, 원래대로(코드 훅으로)
# 12-20 08:04 실기: 답 목록 LB_REPLIES 높이 57(19×3줄) → 두 줄 선택지가 있으면 줄 단위로 밀려 선택 엉킴(훅 C 무관 확인)
#  → 5줄(95) · 스크롤바 같이 · 패널 66→101(378+101=479, 화면 480 안쪽)
EDITS = {'dialog_x.GUI': {('LB_REPLIES', 'HEIGHT'): (57, 95), ('SCROLLBAR', 'HEIGHT'): (57, 95), ('TGuiPanel', 'HEIGHT'): (66, 101)},
# 12-21 하스피 제보 «A 버튼과 글자 사이가 너무 넓다»: 카메라 화면 LBL_RETURN(74~570) 오른쪽 정렬(20) → 왼쪽(17)·단추(83~105) 바로 옆 108(INNEROFFSET 8) — 엑박 2편 12차와 같음
         'computercam_x.GUI': {('LBL_RETURN', 'LEFT'): (74, 108), ('LBL_RETURN', 'WIDTH'): (496, 462), ('LBL_RETURN', 'ALIGNMENT'): (20, 17)}}


def patch(d, edits):
    d = bytearray(d)
    so, sc, fo, fc, lo, lc, fdo, fdl, fio, fil, lio, lil = struct.unpack_from('<12I', d, 8)
    labels = [bytes(d[lo + 16 * i:lo + 16 * i + 16]).rstrip(b'\0').decode() for i in range(lc)]
    def fields(si):
        t, o, n = struct.unpack_from('<iII', d, so + 12 * si)
        return [o] if n == 1 else list(struct.unpack_from('<%dI' % n, d, fio + o))
    def get(fi): return struct.unpack_from('<III', d, fo + 12 * fi)
    done = {}
    def walk(si, tag):
        fl = fields(si)
        mytag = tag
        for fi in fl:
            t, l, v = get(fi)
            if labels[l] == 'TAG' and t == 10:
                n = struct.unpack_from('<I', d, fdo + v)[0]; mytag = bytes(d[fdo + v + 4:fdo + v + 4 + n]).decode('latin1')
        for fi in fl:
            t, l, v = get(fi)
            if t == 14:
                if labels[l] in ('EXTENT', 'TEXT'):                 # 12-21: TEXT 안 ALIGNMENT 도
                    for fj in fields(v):
                        t2, l2, v2 = get(fj)
                        key = (mytag, labels[l2])
                        if key in edits:
                            old, new = edits[key]; assert t2 == 5 and v2 == old, (key, t2, v2)
                            struct.pack_into('<i', d, fo + 12 * fj + 8, new); done[key] = done.get(key, 0) + 1
                else: walk(v, mytag)
            elif t == 15:
                n = struct.unpack_from('<I', d, lio + v)[0]
                for x in struct.unpack_from('<%dI' % n, d, lio + v + 4): walk(x, mytag)
    walk(0, '')
    assert set(done) == set(edits) and all(c == 1 for c in done.values()), done
    return bytes(d)


def main():
    sys.stdout.reconfigure(encoding='utf-8'); os.makedirs(OUT, exist_ok=True)
    for name, ed in EDITS.items():
        src = open(os.path.join(SRC, name), 'rb').read(); out = patch(src, ed)
        diff = sum(a != b for a, b in zip(src, out)); assert len(src) == len(out)
        open(os.path.join(OUT, name), 'wb').write(out); print(name, '고침', len(ed), '칸 · 바뀐 바이트', diff)


if __name__ == '__main__':
    main()
