"""구약 히브리어 원문과 영어 발음 표기 가져오기.

자료: STEPBible.org TAHOT (Translators Amalgamated Hebrew OT), Tyndale House Cambridge, CC BY 4.0
https://github.com/STEPBible/STEPBible-Data
처음 쓸 때 해당 책이 든 파일(10~25MB)을 내려받아 .cache/ 에 보관합니다.
"""
import re
import urllib.parse
import urllib.request
from pathlib import Path

import bible

CACHE = Path(__file__).resolve().parent.parent / ".cache" / "tahot"
BASE = ("https://raw.githubusercontent.com/STEPBible/STEPBible-Data/master/"
        "Translators Amalgamated OT+NT/TAHOT {} - Translators Amalgamated Hebrew OT - STEPBible.org CC BY.txt")
FILES = {
    "Gen-Deu": "Gen Exo Lev Num Deu",
    "Jos-Est": "Jos Jdg Rut 1Sa 2Sa 1Ki 2Ki 1Ch 2Ch Ezr Neh Est",
    "Job-Sng": "Job Psa Pro Ecc Sng",
    "Isa-Mal": "Isa Jer Lam Ezk Dan Hos Jol Amo Oba Jon Mic Nam Hab Zep Hag Zec Mal",
}
ROW = re.compile(r"^([1-3]?[A-Z][a-z]+)\.(\d+)\.(\d+)(?:\([^)]*\))?#[\d.]+=(\S+)\t([^\t]*)\t([^\t]*)")
# 자음·모음 부호·마깝만 남기고 칸틸레이션(억양 부호)·메텍·파섹·소프 파수크 등은 뺀다
HEB_KEEP = re.compile(r"[^ְ-ּ־ׇֿׁׂׅׄא-תיִ-ﭏ]")
_books = {}


def tahot_code(code):
    if code == "jnh":
        return "Jon"
    return code[0] + code[1].upper() + code[2:] if code[0].isdigit() else code.capitalize()


def _file_for(book):
    for name, books in FILES.items():
        if book in books.split():
            return name
    return None


def _load(book):
    if book in _books:
        return _books[book]
    name = _file_for(book)
    path = CACHE / f"{name}.txt"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        url = urllib.parse.quote(BASE.format(name), safe=":/")
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as r, tmp.open("wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
        tmp.rename(path)
    verses = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if not line.startswith(book + "."):
                continue
            m = ROW.match(line)
            if not m or m.group(1) != book:
                continue
            kind = m.group(4)
            if not (kind.startswith("L") or kind.startswith("Q")):   # X = 레닌그라드 사본에 없는 낱말
                continue
            verses.setdefault((int(m.group(2)), int(m.group(3))), []).append((m.group(5), m.group(6)))
    _books[book] = verses
    return verses


def _join(words):
    heb, tr = "", ""
    for h, t in words:
        h = re.sub(r"\\(?!\u05BE)[^\\]*", "", h)   # 문단 표시(פ ס)·소프 파수크 등 \ 뒤 기호 제거, 마깝은 유지
        h = HEB_KEEP.sub("", h)
        t = re.sub(r"[^a-z'-]", "", t.lower())
        if not h:
            continue
        heb += h + ("" if h.endswith("־") else " ")
        tr += t + ("" if t.endswith("-") else " ")
    return heb.strip(), tr.strip()


def fetch(loc):
    """'창세기 1:1', '창세기 2:16-17', '창세기 7:24, 8:3' → (히브리어, 발음). 신약이면 None."""
    parts, book_name = [], None
    for piece in re.split(r"[,;]", loc):
        piece = piece.strip()
        if re.match(r"^\d", piece) and book_name:
            piece = f"{book_name} {piece}"
        code, book_name, chap, v1, v2 = bible.parse_ref(piece)
        book = tahot_code(code)
        if not _file_for(book):
            return None
        verses = _load(book)
        words = []
        for v in range(v1, v2 + 1):
            if (chap, v) not in verses:
                raise ValueError(f"히브리어 원문에서 {book_name} {chap}:{v}를 찾지 못했습니다.")
            words += verses[(chap, v)]
        parts.append(_join(words))
    return " / ".join(p[0] for p in parts), " / ".join(p[1] for p in parts)
