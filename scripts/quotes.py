#!/usr/bin/env python3
"""Paragraph — 책 속 구절 검색·인용 도구 (표준 라이브러리만 사용).

사용법:
  python3 scripts/quotes.py new "제목" "저자"         새 책 파일 만들기
  python3 scripts/quotes.py search [키워드] [옵션]     구절 검색
      --tag 태그  --author 저자  --book 제목  --cite (인용 형식만 출력)
  python3 scripts/quotes.py tags                       태그 목록과 개수
  python3 scripts/quotes.py random [--tag 태그]        무작위 구절 하나
  python3 scripts/quotes.py stats                      책·구절 통계
  python3 scripts/quotes.py bible 요한복음 3:16 [--tag 태그] [--memo 메모]
                                                       성경 구절 원문(개역개정)을 가져와 저장
"""
import argparse
import datetime
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS = ROOT / "books"
TEMPLATE = ROOT / "templates" / "book.md"
TAG_RE = re.compile(r"(?<![\w&])#([\w-]+)")


def parse_meta(block):
    meta = {}
    for line in block.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip().strip("\"'")
        if value.startswith("[") and value.endswith("]"):
            value = [v.strip().strip("\"'") for v in value[1:-1].split(",") if v.strip()]
        meta[key.strip()] = value
    return meta


def parse_book(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            meta = parse_meta(text[4:end])
            body = text[end + 4:]
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    meta.setdefault("title", path.stem)
    book_tags = meta.get("tags") or []
    if isinstance(book_tags, str):
        book_tags = [book_tags]

    quotes, cur = [], None
    for line in body.splitlines():
        if line.startswith("## "):
            cur = {"loc": line[3:].strip(), "lines": [], "notes": []}
            quotes.append(cur)
        elif cur is None:
            continue
        elif line.startswith(">"):
            content = line[1:]
            cur["lines"].append(content[1:] if content.startswith(" ") else content)
        elif line.strip() and not re.match(r"</?(details|summary)\b", line.strip()):
            cur["notes"].append(line.strip())

    result = []
    for q in quotes:
        text = "\n".join(q["lines"]).strip()
        if not text:
            continue
        notes = q["notes"]
        tags = []
        for n in notes:
            tags += TAG_RE.findall(n)
        memo = [n for n in notes if TAG_RE.sub("", n).strip()]
        memo = [TAG_RE.sub("", n).strip() for n in memo]
        result.append({
            "book": meta, "file": path, "loc": q["loc"], "text": text,
            "memo": "\n".join(memo), "tags": tags, "all_tags": set(tags) | set(book_tags),
        })
    return meta, result


def load_all():
    books, quotes = [], []
    for path in sorted(BOOKS.glob("**/*.md")):
        meta, qs = parse_book(path)
        books.append(meta)
        quotes += qs
    return books, quotes


def fmt_loc(loc):
    return f"p.{loc}" if loc.isdigit() else loc


def citation(q):
    b = q["book"]
    parts = [b["author"]] if b.get("author") else []
    parts.append(f"『{b['title']}』")
    if b.get("translator"):
        parts.append(f"{b['translator']} 옮김")
    if b.get("publisher"):
        parts.append(b["publisher"])
    if b.get("year"):
        parts.append(str(b["year"]))
    parts.append(fmt_loc(q["loc"]))
    return ", ".join(parts) + "."


def show(q, cite_only=False):
    if cite_only:
        print(f"“{' '.join(q['text'].split())}” — {citation(q)}\n")
        return
    print("\n".join("  " + l for l in q["text"].splitlines()))
    print(f"  — {citation(q)}")
    if q["memo"]:
        print("\n".join("    · " + m for m in q["memo"].splitlines()))
    if q["tags"]:
        print("    " + " ".join("#" + t for t in q["tags"]))
    print(f"    ({q['file'].relative_to(ROOT)})\n")


def contains(hay, needle):
    return needle.casefold() in (hay or "").casefold()


def cmd_search(args):
    _, quotes = load_all()
    hits = []
    for q in quotes:
        b = q["book"]
        if args.tag and args.tag.lstrip("#") not in q["all_tags"]:
            continue
        if args.author and not contains(b.get("author"), args.author):
            continue
        if args.book and not contains(b.get("title"), args.book):
            continue
        if args.keyword and not any(
            contains(f, args.keyword) for f in (q["text"], q["memo"], b.get("title"), b.get("author"))
        ):
            continue
        hits.append(q)
    for q in hits:
        show(q, args.cite)
    print(f"{len(hits)}개 구절", file=sys.stderr)


def cmd_tags(_):
    _, quotes = load_all()
    counts = {}
    for q in quotes:
        for t in q["all_tags"]:
            counts[t] = counts.get(t, 0) + 1
    for t, n in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
        print(f"#{t}\t{n}")


def cmd_random(args):
    _, quotes = load_all()
    if args.tag:
        quotes = [q for q in quotes if args.tag.lstrip("#") in q["all_tags"]]
    if not quotes:
        sys.exit("구절이 없습니다.")
    show(random.choice(quotes))


def cmd_stats(_):
    books, quotes = load_all()
    print(f"책 {len(books)}권, 구절 {len(quotes)}개")
    per = {}
    for q in quotes:
        per[q["book"]["title"]] = per.get(q["book"]["title"], 0) + 1
    for title, n in sorted(per.items(), key=lambda x: -x[1]):
        print(f"  {n:>4}  {title}")


def slug(s):
    return re.sub(r"[\s/\\:*?\"<>|]+", "-", s.strip()).strip("-")


def cmd_new(args):
    name = f"{slug(args.author)}-{slug(args.title)}" if args.author else slug(args.title)
    path = BOOKS / f"{name}.md"
    if path.exists():
        sys.exit(f"이미 있습니다: {path.relative_to(ROOT)}")
    text = TEMPLATE.read_text(encoding="utf-8")
    text = text.replace("{today}", datetime.date.today().isoformat())
    text = text.replace("title: 책 제목", f"title: {args.title}", 1)
    text = text.replace("author: 저자", f"author: {args.author or ''}".rstrip(), 1)
    text = text.replace("# 책 제목", f"# {args.title}", 1)
    BOOKS.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(path.relative_to(ROOT))


PRON_RE = re.compile(r"\n<details>\n<summary>발음</summary>\n(?s:.*?)</details>\n|\n발음: [^\n]*\n(?:한글: [^\n]*\n)?")


def pron_block(en):
    """GitHub에서 눌러야 펼쳐지는 발음 칸 (영어·한글)."""
    import hangul
    return (f"\n<details>\n<summary>발음</summary>\n\n영어: {en}\n\n"
            f"한글: {hangul.to_hangul(en)}\n\n</details>\n")


def original_lines(loc):
    """구약이면 히브리어 발음 칸. 신약이거나 실패하면 빈 문자열."""
    import hebrew
    try:
        got = hebrew.fetch(loc)
    except (ValueError, OSError) as e:
        print(f"발음을 가져오지 못했습니다({loc}): {e}", file=sys.stderr)
        return ""
    return pron_block(got[1]) if got else ""


def cmd_original(_):
    """성경 구절의 발음 칸을 채우거나 최신 규칙으로 다시 만들기."""
    import bible
    path = BOOKS / "성경전서.md"
    doc = path.read_text(encoding="utf-8")
    heads = list(re.finditer(r"^## (.+)$", doc, flags=re.M))
    added = refreshed = 0
    for i in reversed(range(len(heads))):           # 뒤에서부터 고쳐야 앞쪽 위치가 안 바뀜
        m = heads[i]
        loc = m.group(1).strip()
        end = heads[i + 1].start() if i + 1 < len(heads) else len(doc)
        block = doc[m.start():end]
        if bible.sort_key(loc) is None:
            continue
        en = re.search(r"^(?:영어|발음): (.*)$", block, flags=re.M)
        if en:                                       # 있던 영어 발음으로 칸을 새로 만듦 (한글 규칙 바뀐 것 반영)
            pron = pron_block(en.group(1))
            block = PRON_RE.sub("", block, count=1)
            refreshed += 1
        else:
            pron = original_lines(loc)
            if not pron:
                continue
            added += 1
        quote_lines = list(re.finditer(r"^>.*\n?", block, flags=re.M))
        if not quote_lines:
            continue
        cut = quote_lines[-1].end()
        doc = doc[:m.start()] + block[:cut] + pron + block[cut:] + doc[end:]
    path.write_text(doc, encoding="utf-8")
    print(f"발음 새로 추가 {added}개, 다시 만듦 {refreshed}개")


def cmd_bible(args):
    import bible
    path = BOOKS / "성경전서.md"
    if not path.exists():
        sys.exit("books/성경전서.md 가 없습니다. 먼저 `new \"성경전서\"` 로 만들어 주세요.")
    try:
        loc, text = bible.fetch(" ".join(args.ref))
    except (ValueError, OSError) as e:
        sys.exit(str(e))
    _, existing = parse_book(path)
    if any(q["loc"] == loc for q in existing):
        sys.exit(f"이미 저장된 구절입니다: {loc}")
    entry = f"\n## {loc}\n> {text}\n" + original_lines(loc)
    if args.memo:
        entry += f"\n메모: {args.memo}\n"
    if args.tag:
        entry += ("" if args.memo else "\n") + " ".join("#" + t.lstrip("#") for t in args.tag) + "\n"
    # 성경 순서(책·장·절)에 맞는 자리에 끼워 넣기
    doc = path.read_text(encoding="utf-8")
    key = bible.sort_key(loc)
    pos = None
    for m in re.finditer(r"^## (.+)$", doc, flags=re.M):
        k = bible.sort_key(m.group(1).strip())
        if k is not None and k > key:
            pos = m.start()
            break
    if pos is None:
        doc = doc.rstrip("\n") + "\n" + entry
    else:
        doc = doc[:pos] + entry.lstrip("\n") + "\n" + doc[pos:]
    path.write_text(doc, encoding="utf-8")
    _, quotes = parse_book(path)
    show(next(q for q in quotes if q["loc"] == loc), cite_only=True)


def main():
    p = argparse.ArgumentParser(description="책 속 구절 검색·인용 도구")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="구절 검색")
    s.add_argument("keyword", nargs="?")
    s.add_argument("--tag")
    s.add_argument("--author")
    s.add_argument("--book")
    s.add_argument("--cite", action="store_true", help="인용 형식 한 줄로 출력")
    s.set_defaults(func=cmd_search)

    t = sub.add_parser("tags", help="태그 목록")
    t.set_defaults(func=cmd_tags)

    r = sub.add_parser("random", help="무작위 구절")
    r.add_argument("--tag")
    r.set_defaults(func=cmd_random)

    st = sub.add_parser("stats", help="통계")
    st.set_defaults(func=cmd_stats)

    n = sub.add_parser("new", help="새 책 파일 만들기")
    n.add_argument("title")
    n.add_argument("author", nargs="?", help="저자 (없으면 생략)")
    n.set_defaults(func=cmd_new)

    bb = sub.add_parser("bible", help="성경 구절을 대한성서공회 개역개정 원문으로 가져와 저장")
    bb.add_argument("ref", nargs="+", help="예: 요한복음 3:16, 시 23:1-3, 창세기 1장 1절")
    bb.add_argument("--tag", nargs="*", default=[])
    bb.add_argument("--memo")
    bb.set_defaults(func=cmd_bible)

    og = sub.add_parser("original", help="구약 구절의 발음 칸(영어·한글)을 채우거나 다시 만들기")
    og.set_defaults(func=cmd_original)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
