# Paragraph

책을 읽다 마음에 남은 구절을 모아두는 곳. 나중에 다시 찾아보고, 글에 인용하기 위해.

## 구조

```
books/        책 한 권 = 마크다운 파일 하나 (저자-제목.md)
templates/    새 책 파일 양식
scripts/      검색·인용 도구 (Python 3, 설치할 것 없음)
```

## 구절 적는 법

책 파일 맨 위에 서지 정보를, 그 아래에 구절을 `## 위치` 단위로 적습니다.

```markdown
---
title: 책 제목
author: 저자
translator: 역자        # 번역서일 때만
publisher: 출판사
year: 2024
started: 2026-12-01
finished:
tags: [소설, 한국문학]   # 책 전체에 붙는 태그
---

# 책 제목

## p.123
> 인용문은 이렇게 > 로 적습니다.
> 여러 줄도 됩니다.

메모: 이 구절이 왜 남았는지.
#시간 #기억

## 3장
> 쪽수 대신 장, 전자책 위치(47%) 등을 써도 됩니다.
```

- 위치에 숫자만 쓰면(`## 123`) 인용할 때 자동으로 `p.123`이 됩니다.
- `>` 아래의 줄은 모두 메모로 취급되고, 그 안의 `#단어`는 태그가 됩니다.
- GitHub에서 그대로 보기 좋은 마크다운이라, 앱이나 웹에서 바로 추가·수정해도 됩니다.

## 도구

```bash
# 새 책 파일 만들기 → books/저자-제목.md
python3 scripts/quotes.py new "제목" "저자"
python3 scripts/quotes.py new "성경전서"     # 저자가 없는 책 → books/제목.md

# 키워드 검색 (본문·메모·제목·저자)
python3 scripts/quotes.py search 슬픔

# 태그 / 저자 / 책으로 거르기 (조합 가능)
python3 scripts/quotes.py search --tag 시간
python3 scripts/quotes.py search --author 한강 --tag 기억

# 글에 붙여 넣을 인용 형식으로 출력
python3 scripts/quotes.py search 슬픔 --cite
# “인용문” — 저자, 『제목』, 역자 옮김, 출판사, 2024, p.123.

python3 scripts/quotes.py tags      # 태그별 구절 수
python3 scripts/quotes.py random    # 오늘의 구절
python3 scripts/quotes.py stats     # 책별 구절 수
```

### 성경 구절

장·절만 주면 대한성서공회 사이트에서 개역개정 원문을 가져와 `books/성경전서.md`에 저장합니다.

```bash
python3 scripts/quotes.py bible 요한복음 3:16
python3 scripts/quotes.py bible 시 23:1-3 --tag 위로 --memo "힘들 때"
python3 scripts/quotes.py bible 창세기 1장 1절
```

책 이름은 정식 이름(고린도전서)이나 약칭(고전) 모두 됩니다. `www.bskorea.or.kr` 접속이 필요합니다.

구약 구절에는 히브리어 원문의 발음이 영어와 한글로 함께 붙습니다. GitHub에서는 **▸ 발음**을 눌러야 펼쳐집니다.

```markdown
## 창세기 1:1
> 태초에 하나님이 천지를 창조하시니라

<details>
<summary>발음</summary>

영어: bereshit bara' 'elohim 'et hashamayim ve'et ha'aretz

한글: 베레쉬트 바라 엘로힘 에트 하샤마임 베에트 하아레츠

</details>
```

한글 발음은 영어 표기를 규칙에 따라 옮긴 참고용 근사치입니다(히브리어 한글 표기 표준이 없음). 하나님 이름(YHWH)은 "야훼"로 적습니다.

`python3 scripts/quotes.py original` 은 발음이 빠진 구절을 채우고, 이미 있는 구절의 한글 발음도 최신 규칙으로 다시 만듭니다.
인용 형식(`--cite`)에는 한국어 본문만 나옵니다. 신약(그리스어)은 아직 지원하지 않습니다.

## 출처

- 성경 본문: 대한성서공회 『성경전서 개역개정판』 (bskorea.or.kr)
- 히브리어 발음: [STEPBible.org](https://www.stepbible.org) TAHOT, Tyndale House Cambridge, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
  — 레닌그라드 사본 기반.

도구 없이도 `grep -r "단어" books/` 나 GitHub 저장소 검색으로 찾을 수 있습니다.
