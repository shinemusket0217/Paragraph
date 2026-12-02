"""히브리어 영어 발음 표기(STEPBible 방식) → 한글 발음.

히브리어 한글 표기 표준이 없어 규칙에 따른 참고용 근사치입니다.
하나님 이름(YHWH)은 "야웨"로 적습니다.
"""
import re

CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
JONG = ["", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ", "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ",
        "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ"]

CONS = {  # 긴 것부터 맞춘다
    "tz": "ㅊ", "sh": "sh", "ch": "ㅎ", "kh": "ㅋ", "ts": "ㅊ",
    "b": "ㅂ", "v": "ㅂ", "g": "ㄱ", "d": "ㄷ", "h": "ㅎ", "z": "ㅈ", "t": "ㅌ", "y": "y", "k": "ㅋ",
    "q": "ㅋ", "l": "ㄹ", "m": "ㅁ", "n": "ㄴ", "s": "ㅅ", "p": "ㅍ", "f": "ㅍ", "r": "R", "w": "w",
    "'": "ㅇ", "j": "ㅈ", "c": "ㅋ", "x": "ㅋ",
}
VOW = {"a": "ㅏ", "e": "ㅔ", "i": "ㅣ", "o": "ㅗ", "u": "ㅜ"}
Y = {"ㅏ": "ㅑ", "ㅔ": "ㅖ", "ㅗ": "ㅛ", "ㅜ": "ㅠ", "ㅣ": "ㅣ"}
SH = {"ㅏ": "ㅑ", "ㅔ": "ㅖ", "ㅗ": "ㅛ", "ㅜ": "ㅠ", "ㅣ": "ㅟ"}   # 샤 셰 쇼 슈 쉬
W = {"ㅏ": "ㅘ", "ㅔ": "ㅞ", "ㅣ": "ㅟ", "ㅗ": "ㅝ", "ㅜ": "ㅜ"}
CODA = {"ㄴ", "ㅁ", "ㄹ"}             # 받침으로 쓰는 끝소리


def syl(c, v, j=""):
    return chr(0xAC00 + (CHO.index(c) * 21 + JUNG.index(v)) * 28 + JONG.index(j))


def tokens(w):
    out, i = [], 0
    while i < len(w):
        for n in (2, 1):
            p = w[i:i + n]
            if p in CONS and (n == 1 or p in ("tz", "sh", "ch", "kh", "ts")):
                out.append(("C", CONS[p])); i += n; break
            if n == 1 and p in VOW:
                out.append(("V", VOW[p])); i += 1; break
        else:
            i += 1
    return out


def word(w):
    if w in ("yahweh", "yhwh"):
        return "야웨"
    w = w.replace("aiyi", "ayi")
    w = re.sub(r"h$", "", w) if re.search(r"[aeiou]h$", w) else w   # 끝의 묵음 h (torah → 토라)
    t = tokens(w)
    res = []   # [초성, 중성, 종성]
    i = 0
    while i < len(t):
        kind, x = t[i]
        if kind == "V":
            res.append(["ㅇ", x, ""]); i += 1; continue
        nxt = t[i + 1] if i + 1 < len(t) else None
        if nxt and nxt[0] == "V":
            v = nxt[1]
            if x == "sh": c, v = "ㅅ", SH[v]
            elif x == "y": c, v = "ㅇ", Y[v]
            elif x == "w": c, v = "ㅇ", W[v]
            elif x == "R": c = "ㄹ"
            else: c = x
            # 모음 사이 ㄹ은 앞 음절 받침으로 한 번 더 (엘로힘, 샬롬)
            if x == "ㄹ" and res and not res[-1][2] and i > 0 and t[i - 1][0] == "V":
                res[-1][2] = "ㄹ"
            res.append([c, v, ""]); i += 2; continue
        # 모음이 뒤따르지 않는 자음
        if x in CODA and res and not res[-1][2]:
            res[-1][2] = x
        elif x == "y":
            res.append(["ㅇ", "ㅣ", ""])
        elif x == "sh":
            res.append(["ㅅ", "ㅟ", ""])
        elif x == "w":
            res.append(["ㅇ", "ㅜ", ""])
        elif x == "R":
            res.append(["ㄹ", "ㅡ", ""])
        elif x == "ㅇ":
            pass
        else:
            res.append([x, "ㅡ", ""])
        i += 1
    return "".join(syl(*r) for r in res)


def to_hangul(tr):
    return " ".join(w if w == "/" else "-".join(word(p) for p in w.split("-")) for w in tr.split())
