# -*- coding: utf-8 -*-
r"""스위치 2편 동영상 자막 선택 패치 묶음(12-20) — dist/KOTOR2_Switch_KR_Movies_<버전>_Atmosphere.zip · _Emulator.zip(영상이 커서 실기·에뮬 따로)
  · 본 패치(KOTOR2_Switch_KR) 와 따로 받는 선택 패치: 한글 자막을 구운 Bink 4편(KreMov01·ScnMov01·PerMov01·Trailer)
  · 실기: atmosphere/contents/0100B2C016252000/romfs/Localized/English/Movies/*.bik (본 패치와 같은 폴더에 합쳐짐)
  · 에뮬레이터: KOTOR2_KR_Movies/romfs/Localized/English/Movies/*.bik (모드 폴더 하나 더)
  · 넣는 것 = work/build_mov 결과(tools/movsub_ns.py build) — 에덴 KoreanMovies 설치본과 md5 대조
  python tools/make_movdist_ns.py v<버전>"""
import hashlib, os, re, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
assert len(sys.argv) == 2 and re.fullmatch(r'v\d+(\.\d+)+', sys.argv[1]), '버전: python tools/make_movdist_ns.py v0.9'
VER = sys.argv[1]; TID = '0100B2C016252000'; PKG = 'KOTOR2_Switch_KR_Movies_' + VER
SUB = 'romfs/Localized/English/Movies'
B = os.path.join(ROOT, 'work', 'build_mov', *SUB.split('/'))
M = os.path.join(os.environ['APPDATA'], 'eden', 'load', TID, 'KoreanMovies', *SUB.split('/'))
NAMES = ['KreMov01', 'ScnMov01', 'PerMov01', 'Trailer']
README = """스타워즈 구공화국의 기사단 2: 시스 로드 (Nintendo Switch) 한글 패치 — 동영상 자막 선택 패치 {ver}

본 한글 패치(KOTOR2_Switch_KR)와 따로 받는 선택 패치입니다. 동영상 4편에 한글 자막을 넣습니다.
- 오프닝(KreMov01)·크롤(PerMov01)·시스 군주 장면(ScnMov01)·예고편(Trailer)
- 영상에 영어 자막이 구워져 있어서 영상을 통째로 바꿉니다(약 0.9GB). 화면 크기·길이·소리는 원본과 같습니다.
- 실기용(_Atmosphere)과 에뮬레이터용(_Emulator) 압축이 따로 있습니다. 하나만 받으시면 됩니다.

[실기 (Atmosphere 커스텀 펌웨어)]
- 압축 안의 atmosphere 폴더를 SD 카드 최상위에 그대로 덮어 넣으세요.
  본 패치와 같은 atmosphere/contents/0100B2C016252000/romfs/ 폴더에 합쳐집니다.

[에뮬레이터 (Eden 등 yuzu 계열)]
- 게임 목록에서 게임을 오른쪽 클릭 → 모드 데이터 위치 열기(Open Mod Data Location)
- 열린 폴더에 압축 안의 emulator/KOTOR2_KR_Movies 폴더를 통째로 넣으세요(본 패치 KOTOR2_KR 옆).
- 게임 속성의 추가 기능(Add-Ons)에서 KOTOR2_KR 와 KOTOR2_KR_Movies 가 둘 다 켜져 있는지 확인하세요.

잘못된 곳을 알려 주시면 고치겠습니다.
zip sha256 은 배포 페이지에 적습니다.
"""


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    h = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
    fl = []
    for n in NAMES:
        p = os.path.join(B, n + '.bik'); assert os.path.exists(p), ('빌드 없음', n)
        q = os.path.join(M, n + '.bik'); assert os.path.exists(q) and h(p) == h(q), ('에덴 설치본과 다름', n)
        fl.append((p, n + '.bik'))
    os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
    for kind, pre in (('Atmosphere', 'atmosphere/contents/%s/%s' % (TID, SUB)), ('Emulator', 'emulator/KOTOR2_KR_Movies/' + SUB)):
        z = os.path.join(ROOT, 'dist', '%s_%s.zip' % (PKG, kind))
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as Z:      # Bink 는 이미 압축 — 저장만
            Z.writestr(PKG + '/readme.txt', README.format(ver=VER).replace('\n', '\r\n').encode('utf-8-sig'))
            for p, f in fl: Z.write(p, '%s/%s/%s' % (PKG, pre, f))
        hs = hashlib.sha256()
        with open(z, 'rb') as fh:
            for b in iter(lambda: fh.read(1 << 24), b''): hs.update(b)
        print(os.path.basename(z), os.path.getsize(z), 'B · sha256', hs.hexdigest().upper())


if __name__ == '__main__':
    main()
