"""대한성서공회 성경 본문 가져오기 (개역개정 등)."""
import html
import re
import urllib.parse
import urllib.request

URL = "https://www.bskorea.or.kr/bible/korbibReadpage.php"

# (사이트 코드, 정식 이름, 약칭들)
BOOKS = [
    ("gen", "창세기", "창"), ("exo", "출애굽기", "출"), ("lev", "레위기", "레"),
    ("num", "민수기", "민"), ("deu", "신명기", "신"), ("jos", "여호수아", "수"),
    ("jdg", "사사기", "삿"), ("rut", "룻기", "룻"), ("1sa", "사무엘상", "삼상"),
    ("2sa", "사무엘하", "삼하"), ("1ki", "열왕기상", "왕상"), ("2ki", "열왕기하", "왕하"),
    ("1ch", "역대상", "대상"), ("2ch", "역대하", "대하"), ("ezr", "에스라", "스"),
    ("neh", "느헤미야", "느"), ("est", "에스더", "에"), ("job", "욥기", "욥"),
    ("psa", "시편", "시"), ("pro", "잠언", "잠"), ("ecc", "전도서", "전"),
    ("sng", "아가", "아"), ("isa", "이사야", "사"), ("jer", "예레미야", "렘"),
    ("lam", "예레미야애가", "애"), ("ezk", "에스겔", "겔"), ("dan", "다니엘", "단"),
    ("hos", "호세아", "호"), ("jol", "요엘", "욜"), ("amo", "아모스", "암"),
    ("oba", "오바댜", "옵"), ("jnh", "요나", "욘"), ("mic", "미가", "미"),
    ("nam", "나훔", "나"), ("hab", "하박국", "합"), ("zep", "스바냐", "습"),
    ("hag", "학개", "학"), ("zec", "스가랴", "슥"), ("mal", "말라기", "말"),
    ("mat", "마태복음", "마"), ("mrk", "마가복음", "막"), ("luk", "누가복음", "눅"),
    ("jhn", "요한복음", "요"), ("act", "사도행전", "행"), ("rom", "로마서", "롬"),
    ("1co", "고린도전서", "고전"), ("2co", "고린도후서", "고후"), ("gal", "갈라디아서", "갈"),
    ("eph", "에베소서", "엡"), ("php", "빌립보서", "빌"), ("col", "골로새서", "골"),
    ("1th", "데살로니가전서", "살전"), ("2th", "데살로니가후서", "살후"),
    ("1ti", "디모데전서", "딤전"), ("2ti", "디모데후서", "딤후"), ("tit", "디도서", "딛"),
    ("phm", "빌레몬서", "몬"), ("heb", "히브리서", "히"), ("jas", "야고보서", "약"),
    ("1pe", "베드로전서", "벧전"), ("2pe", "베드로후서", "벧후"), ("1jn", "요한일서", "요일"),
    ("2jn", "요한이서", "요이"), ("3jn", "요한삼서", "요삼"), ("jud", "유다서", "유"),
    ("rev", "요한계시록", "계"),
]
_ALIASES = {}
for code, name, short in BOOKS:
    for a in (name, short, code):
        _ALIASES[a] = (code, name)
_ALIASES["시편"] = ("psa", "시편")


def parse_ref(ref):
    """'창세기 1:1', '창 1:1-3', '요한복음 3장 16절', '시 23:1~6' → (코드, 이름, 장, 시작절, 끝절)."""
    s = ref.strip()
    s = re.sub(r"\s*장\s*", ":", s)
    s = re.sub(r"\s*절", "", s)
    s = re.sub(r"\s*[~～–—]\s*", "-", s)
    m = re.fullmatch(r"(.+?)\s*(\d+)\s*:\s*(\d+)(?:\s*-\s*(\d+))?", s)
    if not m:
        raise ValueError(f"구절 형식을 알 수 없습니다: {ref} (예: 창세기 1:1, 요한복음 3장 16절)")
    book = m.group(1).replace(" ", "")
    if book not in _ALIASES:
        raise ValueError(f"성경 이름을 알 수 없습니다: {m.group(1)}")
    code, name = _ALIASES[book]
    chap, v1 = int(m.group(2)), int(m.group(3))
    v2 = int(m.group(4) or v1)
    if v2 < v1:
        raise ValueError(f"절 범위가 거꾸로입니다: {ref}")
    return code, name, chap, v1, v2


def fetch_chapter(code, chap, version="GAE"):
    q = urllib.parse.urlencode({"version": version, "book": code, "chap": chap, "sec": 1})
    with urllib.request.urlopen(f"{URL}?{q}", timeout=20) as r:
        page = r.read().decode("utf-8", "replace")
    page = re.sub(r"<div[^>]*class=D2.*?</div>", "", page, flags=re.S)      # 각주 본문
    page = re.sub(r"<a[^>]*class=comment.*?</a>", "", page, flags=re.S)     # 각주 번호
    verses = {}
    for m in re.finditer(r'<span class="number">(\d+)(?:&nbsp;|\s)*</span>(.*?)(?=</span>)',
                         page, flags=re.S):
        text = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
        verses.setdefault(int(m.group(1)), " ".join(text.split()))
    return verses


def fetch(ref, version="GAE"):
    """→ (위치 문자열, 본문)."""
    code, name, chap, v1, v2 = parse_ref(ref)
    verses = fetch_chapter(code, chap, version)
    missing = [v for v in range(v1, v2 + 1) if v not in verses]
    if not verses or missing:
        raise ValueError(f"{name} {chap}장에서 {missing or '본문'}을(를) 찾지 못했습니다.")
    loc = f"{name} {chap}:{v1}" + (f"-{v2}" if v2 != v1 else "")
    text = " ".join(verses[v] for v in range(v1, v2 + 1))
    return loc, text


def sort_key(loc):
    """'창세기 2:16-17' → (책 순서, 장, 절). 알 수 없으면 None."""
    try:
        code, _, chap, v1, _ = parse_ref(re.split(r"[,;]", loc)[0])
    except ValueError:
        return None
    order = [c for c, _, _ in BOOKS].index(code)
    return (order, chap, v1)
