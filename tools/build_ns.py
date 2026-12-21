# -*- coding: utf-8 -*-
r"""스위치판 KOTOR 2 한글 빌드(12-20 업데이트판 v1.0.4 기준 — 에덴·실기 모두 업데이트가 깔린 상태로 돈다)
  ① exefs: 업데이트판 main(빌드 ID 4F74555E…) 에 IPS 패치 — 실행 파일 통째 교체 금지(기본판 main 을 넣으면 업데이트가 기본판으로 되돌아가 상자 줄무늬·UI 크기 깨짐)
     · 훅 A 0x1cff7c(글자→기록): U+AC00~D7A3 → 칸 0 · 번호 256+(글자−0xAC00) · 1 반환
     · 훅 B 0x1cfba0(기록 만들기 글자 읽기): 조사 표식 U+E000~E003 → 바로 앞 글자 받침으로 은/는·이/가·을/를·과/와
       (이름 토큰이 실제 이름으로 바뀐 뒤의 글이라 «Leoni Harik은(는)» 같은 짝이 제대로 골라짐)
  ② dialog.tlk: 업데이트판 영어 tlk 위에 — 엑박 최종 번역(영어가 같은 줄) + 같은 영어 번역 퍼뜨리기 + 스위치 전용 번역(data/ns_ko_extra.tsv)
     · 조사 짝: 앞 글자를 알면 빌드 때 고름, 토큰 뒤(짝·맨 조사)는 표식 → 훅 B
  ③ 글꼴 = tools/mkfont_ns.py
  python tools/build_ns.py → work/build/exefs_ips/<빌드ID>.ips · work/build/romfs/Localized/English/dialog.tlk"""
import os, re, struct, sys
from keystone import Ks, KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); import nso
K2 = os.path.join(os.path.dirname(ROOT), 'kotor2-kr-patch'); sys.path.insert(0, os.path.join(K2, 'tools')); import aurora
MAIN = r'E:\kotor2ns\upd\exefs\main'; TLK = r'E:\kotor2ns\upd\romfs\Localized\English\dialog.tlk'
XTLK = os.path.join(K2, 'work', 'disc', 'dialog.tlk'); KO = os.path.join(K2, 'data', 'kotor2_ko.tsv')
EXTRA = os.path.join(ROOT, 'data', 'ns_ko_extra.tsv')
OUT = os.path.join(ROOT, 'work', 'build')
SITE_A = 0x1CFF7C; SITE_B = 0x1CFBA0; CAVE = 0x5F0AB0
# 12-20 훅 C: 줄 나누기 함수 0x1d68e0 — 글자 폭 합(w27)과 비교할 한계 w21 = sxth(w20)
#  실기 측정: 한계 = GUI 폭×1.45, 화면 잘림 = GUI 폭×1.41(데이터 패드 326·310 두 판, 영어도 «SECURE HO» 잘림) → 한계를 약 3.9% 줄임(양수일 때만)
SITE_C = 0x1D6A4C
USE_HOOK_C = True    # 12-20 08:04 실기: 훅 빼도 선택지 이상 같음(원인 = 답 상자 3줄) → 다시 켬(끄면 «없고...» 끝 잘림)
HOOK_C = """
 sxth w21, w20
 cmp w21, #0
 b.le c_skip
 add w16, w21, w21, lsl #2
 sub w21, w21, w16, asr #7
c_skip:
 b {c_back}
"""
# 받침 있는 영문 끝 글자(소리 기준): b c d g j k l m n p q t — 엑박은 l·m·n 만이었음(«Harik는»이 됨)
LETTER_BAT = 'bcdgjklmnpqt'
LMASK = sum(1 << (ord(c) - 97) for c in LETTER_BAT)
DMASK = sum(1 << d for d in (0, 1, 3, 6, 7, 8))
HOOK_A = """
 mov w16, #0xac00
 sub w16, w0, w16
 mov w17, #0x2ba4
 cmp w16, w17
 b.hs {a_orig}
 strb wzr, [x1]
 add x16, x16, #0x100
 str x16, [x1, #8]
 mov w0, #1
 ret
"""
HOOK_B = """
 ldr w0, [x27]
 mov w16, #0xe000
 sub w16, w0, w16
 cmp w16, #4
 b.lo dojosa
 b {b_back}
dojosa:
 ldur w17, [x27, #-4]
 mov w9, #0
 mov w10, #0xac00
 sub w10, w17, w10
 mov w11, #0x2ba4
 cmp w10, w11
 b.hs nothan
 mov w11, #28
 udiv w12, w10, w11
 msub w12, w12, w11, w10
 cmp w12, #0
 cset w9, ne
 b pick
nothan:
 sub w10, w17, #0x30
 cmp w10, #9
 b.hi notdig
 mov w11, #{dmask}
 lsr w11, w11, w10
 and w9, w11, #1
 b pick
notdig:
 orr w10, w17, #0x20
 sub w10, w10, #0x61
 cmp w10, #25
 b.hi pick
 movz w11, #{lmask_lo}
 movk w11, #{lmask_hi}, lsl #16
 lsr w11, w11, w10
 and w9, w11, #1
pick:
 eor w9, w9, #1
 add w16, w9, w16, lsl #1
 adr x10, tbl
 ldrh w0, [x10, w16, uxtw #1]
 b {b_back}
tbl:
"""
JTAB = '은는이가을를과와'


def asm(src, at):
    return bytes(Ks(KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN).asm(src, at)[0])


def build_ips():
    d = open(MAIN, 'rb').read(); bid = d[0x40:0x54].hex().upper(); assert bid == '4F74555E341A5F33081F86952D1CF229FB567BD6', bid
    img, S = nso.unpack(d)
    assert img[SITE_A:SITE_A + 4] == bytes.fromhex('ff8301d1'), '훅 A 자리 첫 명령이 sub sp,sp,#0x60 아님'
    assert img[SITE_B:SITE_B + 4] == asm(' ldr w0, [x27]', SITE_B), '훅 B 자리가 ldr w0,[x27] 아님'
    assert S[0]['sz'] <= CAVE and not any(img[CAVE:0x5F1000]), '동굴 자리가 비어 있지 않음'
    a = CAVE; a_orig = a + 0x40; b = a + 0x48
    # 훅 B 길이를 먼저 재서 표 자리를 정함
    def hb(table=0): return HOOK_B.format(b_back=SITE_B + 4, dmask=DMASK, lmask_lo=LMASK & 0xFFFF, lmask_hi=LMASK >> 16)
    nb = len(asm(hb(), b)); table = b + nb          # 표는 훅 B 바로 뒤(이름표 tbl)
    code_a = asm(HOOK_A.format(a_orig=a_orig), a); code_a += b'\x1f\x20\x03\xd5' * ((0x40 - len(code_a)) // 4); assert len(code_a) == 0x40
    code_a += asm(' sub sp, sp, #0x60\n b %d' % (SITE_A + 4), a_orig)
    code_b = asm(hb(), b); assert len(code_b) == nb
    tab = b''.join(struct.pack('<H', ord(c)) for c in JTAB)
    assert img[SITE_C:SITE_C + 4] == asm(' sxth w21, w20', SITE_C), '훅 C 자리가 sxth w21,w20 아님'
    cave = code_a + code_b + b'\0' * (table - b - nb) + tab
    cave += b'\0' * (-len(cave) % 4); c = CAVE + len(cave)
    code_c = asm(HOOK_C.format(c_back=SITE_C + 4), c); cave += code_c
    assert CAVE + len(cave) <= 0x5F1000
    patches = [(SITE_A, asm(' b %d' % a, SITE_A)), (SITE_B, asm(' b %d' % b, SITE_B))] + ([(SITE_C, asm(' b %d' % c, SITE_C))] if USE_HOOK_C else []) + [(CAVE, cave)]
    new = bytearray(img)
    for o, p in patches: new[o:o + len(p)] = p
    branch_check(bytes(new), CAVE, table - CAVE, SITE_A, SITE_B)
    branch_check(bytes(new), c, len(code_c), SITE_C)
    sim(bytes(new))
    ips = b'PATCH' + b''.join(struct.pack('>I', o + 0x100)[1:] + struct.pack('>H', len(p)) + p for o, p in patches) + b'EOF'
    p = os.path.join(OUT, 'exefs_ips'); os.makedirs(p, exist_ok=True)
    for f in os.listdir(p): os.remove(os.path.join(p, f))
    open(os.path.join(p, bid + '.ips'), 'wb').write(ips)
    print('IPS', bid, len(ips), 'B · 동굴', hex(CAVE), len(cave), 'B')


def branch_check(img, start, n, *backs):
    """동굴 안 모든 분기 대상이 «동굴 안» 또는 «돌아갈 자리»인지 — keystone 은 ±1MB 넘는 b.cond 를 오류 없이 엉뚱하게 만든다(12-20 부팅 크래시)"""
    import capstone
    ok_t = {b + 4 for b in backs}; bad = []
    for i in capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM).disasm(img[start:start + n], start):
        if i.mnemonic.startswith('b') and i.op_str.startswith('#'):
            t = int(i.op_str[1:], 16)
            if not (start <= t < start + n or t in ok_t): bad.append((hex(i.address), i.mnemonic, hex(t)))
    assert not bad, ('동굴 분기 대상 이상', bad)
    print('분기 검사 통과')


def sim(img):
    """unicorn: 훅 A(한글→256+n, 그 밖은 원래 길) · 훅 B(표식 → 앞 글자 받침별 조사, 그 밖은 그대로)"""
    from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
    from unicorn.arm64_const import UC_ARM64_REG_W0, UC_ARM64_REG_X1, UC_ARM64_REG_SP, UC_ARM64_REG_PC, UC_ARM64_REG_X30, UC_ARM64_REG_X27
    def mu0():
        mu = Uc(UC_ARCH_ARM64, UC_MODE_ARM); mu.mem_map(0, 0x600000); mu.mem_write(0, img[:0x600000])
        mu.mem_map(0x10000000, 0x10000); mu.mem_map(0x20000000, 0x10000); return mu
    ok = n = 0
    for ch, want in (('가', 256), ('힣', 256 + 11171), ('한', 256 + ord('한') - 0xAC00), ('A', None), ('ぁ', None), ('\uABFF', None), ('\uD7A4', None)):
        mu = mu0(); mu.mem_write(0x10000000, b'\xaa' * 16)
        mu.reg_write(UC_ARM64_REG_W0, ord(ch)); mu.reg_write(UC_ARM64_REG_X1, 0x10000000); mu.reg_write(UC_ARM64_REG_SP, 0x20008000); mu.reg_write(UC_ARM64_REG_X30, 0)
        try: mu.emu_start(SITE_A, SITE_A + 4 if want is None else 0, count=20)
        except Exception: pass
        pc = mu.reg_read(UC_ARM64_REG_PC); rec = bytes(mu.mem_read(0x10000000, 16))
        good = (pc == SITE_A + 4 and rec == b'\xaa' * 16) if want is None else (pc == 0 and rec[0] == 0 and struct.unpack_from('<Q', rec, 8)[0] == want and mu.reg_read(UC_ARM64_REG_W0) == 1)
        ok += good; n += 1
    # 훅 B: (앞 글자, 표식, 기대 결과) — 일부러 틀린 기대 1개를 넣어 검출되는지도 봄
    cases = [('k', 0, '은'), ('i', 0, '는'), ('n', 1, '이'), ('a', 1, '가'), ('t', 2, '을'), ('e', 2, '를'), ('m', 3, '과'), ('o', 3, '와'),
             ('한', 0, '은'), ('하', 0, '는'), ('3', 1, '이'), ('2', 1, '가'), ('0', 2, '을'), ('9', 3, '와'), ('K', 0, '은'), (')', 1, '가'), (' ', 2, '를')]
    for prev, k, w in cases:
        mu = mu0(); mu.mem_write(0x10000000, struct.pack('<II', ord(prev), 0xE000 + k))
        mu.reg_write(UC_ARM64_REG_X27, 0x10000004)
        mu.emu_start(SITE_B, SITE_B + 4, count=60)
        got = chr(mu.reg_read(UC_ARM64_REG_W0)); good = got == w and mu.reg_read(UC_ARM64_REG_PC) == SITE_B + 4; ok += good; n += 1
        if not good: print('  X 훅 B', repr(prev), k, got, '기대', w, hex(mu.reg_read(UC_ARM64_REG_PC)))
    for ch in ('A', '한', '\uE004', '\uDFFF'):
        mu = mu0(); mu.mem_write(0x10000000, struct.pack('<II', ord('k'), ord(ch))); mu.reg_write(UC_ARM64_REG_X27, 0x10000004)
        mu.emu_start(SITE_B, SITE_B + 4, count=60); ok += chr(mu.reg_read(UC_ARM64_REG_W0)) == ch and mu.reg_read(UC_ARM64_REG_PC) == SITE_B + 4; n += 1
    # 훅 C: 한계 w20 → w21 (양수만 −(5w)>>7)
    from unicorn.arm64_const import UC_ARM64_REG_W20, UC_ARM64_REG_W21
    for w20, want in (() if not USE_HOOK_C else ((473, 473 - (473 * 5 >> 7)), (326, 326 - (326 * 5 >> 7)), (0, 0), (0xFFFF, -1), (1, 1), (100, 97))):
        mu = mu0(); mu.reg_write(UC_ARM64_REG_W20, w20); mu.reg_write(UC_ARM64_REG_W21, 0x55)
        mu.emu_start(SITE_C, SITE_C + 4, count=10)
        got = mu.reg_read(UC_ARM64_REG_W21); got = got - (1 << 32) if got >= 1 << 31 else got
        good = got == want and mu.reg_read(UC_ARM64_REG_PC) == SITE_C + 4; ok += good; n += 1
        if not good: print('  X 훅 C', w20, got, '기대', want)
    print('흉내', ok, '/', n); assert ok == n, '훅 흉내 실패'


JOSA = {'은(는)': ('은', '는'), '는(은)': ('은', '는'), '이(가)': ('이', '가'), '가(이)': ('이', '가'), '을(를)': ('을', '를'), '를(을)': ('을', '를'), '과(와)': ('과', '와'), '와(과)': ('과', '와')}
JOSA_MARK = {'은(는)': 0, '는(은)': 0, '이(가)': 1, '가(이)': 1, '을(를)': 2, '를(을)': 2, '과(와)': 3, '와(과)': 3}
JOSA_TOK = re.compile(r'(<(?:FullName|FirstName|LastName|PlayerName|CUSTOM\d+)>)(은|는|이|가|을|를|과|와)(?![가-힣])')
JOSA_KIND = {'은': 0, '는': 0, '이': 1, '가': 1, '을': 2, '를': 2, '과': 3, '와': 3}


def batchim(c):
    if '가' <= c <= '힣': return (ord(c) - 0xAC00) % 28 != 0
    if c.isdigit(): return c in '013678'
    if 'a' <= c.lower() <= 'z': return c.lower() in LETTER_BAT
    return None


def josa(s):
    """앞 글자를 아는 짝은 빌드 때 고르고, 토큰 뒤(짝·맨 조사)는 표식 U+E000~E003 으로(훅 B 가 게임 안에서 고름)"""
    def rep(m):
        b = batchim(m.group(1)) if m.group(1) else None
        if b is None: return m.group(0)
        a = JOSA[m.group(2)]; return m.group(1) + (a[0] if b else a[1])
    s = re.sub(r'(.?)(%s)' % '|'.join(re.escape(k) for k in JOSA), rep, s)
    for k, v in JOSA_MARK.items(): s = s.replace(k, chr(0xE000 + v))
    return JOSA_TOK.sub(lambda m: m.group(1) + chr(0xE000 + JOSA_KIND[m.group(2)]), s)


# 12-20 실기: <plbutton>(+)·<mibutton>(−) 단추 그림은 게임 어디에도 없음(⊠ 로 나옴) → 한글 글에서는 글자로, 뒤 조사는 «버튼»(받침 있음)에 맞춤
BTN_TXT = {'<plbutton>': '+ 버튼', '<mibutton>': '- 버튼'}
BTN_JOSA = [('를', '을'), ('로', '으로'), ('가', '이'), ('는', '은'), ('와', '과'), ('랑', '이랑')]


def btn_text(s):
    for tok, txt in BTN_TXT.items():
        for a, b in BTN_JOSA: s = re.sub(re.escape(tok) + a + r'(?![가-힣])', txt + b, s)
        s = s.replace(tok, txt)
    return s


# 12-21 하스피(스위치 1편 «<A>을 눌러» → «A를»): A·B·X·Y 단추 토큰은 받침 없는 글자(에이·비·엑스·와이) → 뒤 조사를 받침 없는 꼴로
#  (번역 표뿐 아니라 보충·전용 번역까지 다 거치도록 대사 파일을 만드는 마지막 자리에서) · whbutton·blbutton 은 기종마다 그림이 달라 그대로
BTN_JOSA_K = [('을(를)', '를'), ('을', '를'), ('은', '는'), ('이', '가'), ('과', '와'), ('으로', '로'), ('이나', '나'), ('이라', '라')]


def button_josa(t):
    for a, b in BTN_JOSA_K:
        t = re.sub(r'(<[abxy]button>)' + re.escape(a) + (r'(?![가-힣])' if a in ('을', '은', '이', '과') else ''), r'\1' + b, t)
    return t


def unesc(s): return re.sub(r'\\(.)', lambda m: {'n': '\n', 't': '\t', '\\': '\\'}.get(m.group(1), '\\' + m.group(1)), s)


def build_tlk():
    b = open(TLK, 'rb').read(); assert b[:8] == b'TLK V3.0'
    X = aurora.tlk(XTLK); lang, n, so = struct.unpack_from('<III', b, 8)
    ko = {}
    for l in list(open(KO, encoding='utf-8'))[1:]:
        c = l.rstrip('\n').split('\t')
        if len(c) >= 4 and c[0].startswith('T') and re.search('[가-힣]', c[3]): ko[int(c[0][1:])] = c[3]
    byen = {}
    for i, t in sorted(ko.items()):
        if i < len(X): byen.setdefault(X[i][2].strip(), t)
    extra = {}
    for l in list(open(EXTRA, encoding='utf-8'))[1:]:
        c = l.rstrip('\n').split('\t')
        if len(c) >= 2: extra[int(c[0][1:])] = c[1]
    ents = bytearray(b[20:20 + 40 * n]); pool = bytearray(); cnt = {'엑박': 0, '퍼뜨림': 0, '스위치': 0, '토큰 뒤 조사 표식': 0}
    for i in range(n):
        fl, snd, vv, vp, off, ln, sl = struct.unpack_from('<I16sIIIIf', ents, 40 * i)
        s = b[so + off:so + off + ln] if fl & 1 else b''
        t = None
        if fl & 1 and s:
            if i in extra: t = extra[i]; cnt['스위치'] += 1
            elif i in ko and i < len(X) and X[i][2] == s: t = ko[i]; cnt['엑박'] += 1
            elif s.strip() in byen: t = byen[s.strip()]; cnt['퍼뜨림'] += 1
        if t is not None:
            # 12-20: <plbutton>·<mibutton> 단추 그림은 글꼴 0x1A·0x1B 칸에 있음 — 글자로 바꾸지 않음(btn_text 안 씀)
            t = josa(unesc(button_josa(t))); cnt['토큰 뒤 조사 표식'] += len(re.findall('[\ue000-\ue003]', t))
            s = t.encode('utf-8')
        struct.pack_into('<II', ents, 40 * i + 28, len(pool), len(s)); pool += s
    out = b[:20] + bytes(ents) + bytes(pool)
    p = os.path.join(OUT, 'romfs', 'Localized', 'English'); os.makedirs(p, exist_ok=True)
    open(os.path.join(p, 'dialog.tlk'), 'wb').write(out)
    print('dialog.tlk', n, '줄 ·', cnt, '·', len(out), 'B')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build_ips(); build_tlk()
