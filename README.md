# 스타워즈 구공화국의 기사단 2: 시스 로드 (KOTOR 2, Nintendo Switch) 한글 패치

Star Wars: Knights of the Old Republic II - The Sith Lords(Nintendo Switch, 북미판 0100B2C016252000)의 한글 패치입니다. 배포 묶음은 릴리즈에 있습니다.

- 적용 대상: 본편 + 업데이트 v1.0.4 (실행 파일 빌드 ID 4F74555E341A5F33081F86952D1CF229FB567BD6)
- 실기는 Atmosphere(`atmosphere/contents`·`atmosphere/exefs_patches`), 에뮬레이터는 Eden 등 yuzu 계열 모드 폴더로 넣습니다.

## 방식

- 글: 업데이트판 `dialog.tlk`(UTF-8)에 엑스박스판 한글 번역을 같은 번호로 옮기고, 같은 영어 줄에 번역을 퍼뜨리고, 스위치에만 있는 줄(조작 안내·DLC·HK 공장 퀘스트 등)은 새로 번역합니다.
- 글자: 실행 파일은 통째로 바꾸지 않고 IPS 로 훅 두 곳만 덧씌웁니다. 글자→글꼴 칸 함수에서 한글(U+AC00~D7A3)을 256번 이후 칸으로 보내고, 한글 글꼴은 2배 글꼴(`d2xfnt_d16x16b`·`d2xfont16x16b`) 텍스처와 TXI 를 바꿉니다. 원래 이름 글꼴과 `override/textures/` 쪽도 같은 표로 맞춥니다.
- 크기: 엔진이 글자 사각형 높이를 원본 칸 높이로 고정해 그리므로 한글 칸 높이를 원본 칸에 맞추고, 줄바꿈 폭(정수 버림)이 정확히 맞도록 한글 칸 폭을 정수 폭 단위로 맞춥니다.
- 조사: 이름 토큰 뒤 «은(는)·이(가)·을(를)·과(와)»는 표식으로 넣고, 글을 그릴 때 훅이 이름의 마지막 글자 받침을 보고 고릅니다.

## 폴더

- `data/` — 스위치 전용 줄 번역(`ns_ko_extra.tsv`, id·한글). 나머지 번역은 엑스박스판 저장소(hospi0/kotor2-kr-patch)의 것을 씁니다.
- `tools/` — 대사 파일·IPS 빌드(`build_ns.py`)·글꼴(`mkfont_ns.py`)·설치(`install_ns.py`)·배포(`make_dist_ns.py`)·NSO 풀기(`nso.py`)·조사 도구
- `docs/` — 조사·작업 기록

원본 게임 데이터(실행 파일·대사 원문·글꼴·영상)는 들어 있지 않습니다.
