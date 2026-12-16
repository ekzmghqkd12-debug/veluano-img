#!/usr/bin/env python3
"""홍보 문구 금지 표현 검사기 (농수산물).

쓰는 법:
  python3 marketing/tools/check_copy.py 파일.md [파일2 ...]     # 글 검사
  python3 marketing/tools/check_copy.py --detail 파일.html         # 상세페이지: 필수 칸까지 검사
  echo "문구" | python3 marketing/tools/check_copy.py -            # 바로 검사

결과: 막힘(올리면 안 됨) / 주의(근거 있을 때만) / 빠짐(상세 필수 칸). 막힘이 있으면 종료코드 1.
법률 자문이 아니라 1차 거르기용이다. 마지막 판단은 대표님.
"""
import html
import json
import re
import sys
from pathlib import Path

RULES = json.loads((Path(__file__).with_name("banned_words.json")).read_text(encoding="utf-8"))


def plain(text: str) -> str:
    """HTML이면 태그를 빼고 글자만 남긴다."""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "\n", text)
    return html.unescape(text)


def check(text: str, detail: bool = False):
    found = []
    lines = text.splitlines()
    for level in ("막힘", "주의"):
        for rule in RULES[level]:
            for word in rule["말"]:
                for no, line in enumerate(lines, 1):
                    if word.lower() in line.lower():
                        found.append((level, word, no, line.strip()[:60], rule["이유"]))
    missing = []
    if detail:
        for name, keys in RULES["상세_필수"].items():
            if not any(k in text for k in keys):
                missing.append(name)
    return found, missing


def main(argv):
    detail = "--detail" in argv
    paths = [a for a in argv if a != "--detail"]
    if not paths:
        print(__doc__)
        return 2
    blocked = False
    for p in paths:
        raw = sys.stdin.read() if p == "-" else Path(p).read_text(encoding="utf-8")
        raw = re.sub(r"<!--.*?-->", " ", raw, flags=re.S)  # 안내 주석은 검사하지 않음
        text = plain(raw) if (p.endswith((".html", ".htm")) or detail) else raw
        found, missing = check(text, detail)
        print(f"== {p}")
        if not found and not missing:
            print("  통과: 걸리는 표현 없음")
        for level, word, no, line, why in sorted(found, key=lambda x: (x[0] != "막힘", x[2])):
            print(f"  [{level}] '{word}' ({no}줄) {line}\n         → {why}")
        for m in missing:
            print(f"  [빠짐] 상세 필수 칸 '{m}'이(가) 안 보임")
        blocked |= any(f[0] == "막힘" for f in found) or bool(missing)
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
