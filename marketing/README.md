# 벨루아노 농수산물 마케팅 작업실

상세페이지 · 인스타 카드뉴스 · 숏폼(클립·릴스·쇼츠) · 블로그 초안 · 홍보 문구 검사를 이 폴더에서 한다.
전략·근거: `../reports/벨루아노 인스타 블로그 시장조사.md` (숏폼 주력 + 블로그 받침, 12주 계획, 법규 체크리스트)

## 처음 한 번
```bash
bash marketing/setup.sh
```

## 상품 하나 작업 순서
1. `products/예시_감귤.json`을 복사해 `products/<상품>.json`으로 만들고, **생산자·스토어 원문 값만** 채운다. 모르면 `확인 필요`.
2. 생산자가 보낸 사진·영상은 `photos/<상품>/`에 넣는다(사용 허락 받은 것만).
3. 만들기:
   ```bash
   cd marketing
   python3 tools/build.py products/<상품>.json          # 상세(860px) + 카드 5장 + 블로그 초안 + 검사
   python3 tools/shorts.py shorts/<대본>.json           # 세로 영상 1080x1920 (소리 없음)
   python3 tools/cutout.py photos/<상품>/대표.jpg        # 흰 배경 정사각형 (쿠팡·11번가 대표이미지)
   python3 tools/gen_image.py "겨울 창가 나무 쟁반, 사진풍" --ratio 4:5 --name 블로그배경   # 비상품 그림만
   python3 tools/check_copy.py 문구.txt                  # 아무 글이나 금지 표현 검사
   python3 tools/build.py link <스토어상품주소> --source instagram --medium reels --detail <상품>_<날짜>
   ```
4. 결과는 `out/` (저장소에 안 올라감). 대표님이 보고 → 직접 올린다. **게시는 대표님.**

## 도구
| 파일 | 하는 일 |
|---|---|
| `tools/build.py` | 상품 JSON → 상세 PNG(한 장 + 1500px씩 나눔), 카드 PNG, 블로그 md, NT 추적 링크, 검사 |
| `tools/shorts.py` | 사진·영상 + 자막 → 세로 영상. 안전 구역(위 230·아래 480·오른쪽 230px) 지킴 |
| `tools/cutout.py` | 배경만 지우기(모양·색 그대로). 기본 가벼운 모델, `--best` 정밀 |
| `tools/gen_image.py` | Gemini로 비상품 그림(블로그 삽화·배경) 생성. 그림 안 표시 없음(`--label`로 선택). 만든 그림은 `out/ai/AI그림_목록.json`에 기록. 사람 그림 차단. 키: 환경 Network secret(헤더 `x-goog-api-key`) 또는 환경 변수 `GEMINI_API_KEY` |
| `tools/check_copy.py` | 효능·최상급·생산자 사칭·인증·산지직송·당도 표현 검사. 막힘이면 종료코드 1 |
| `tools/banned_words.json` | 검사 목록 (고치면 바로 반영) |
| `templates/*.j2` | 상세·카드·블로그 틀. 글꼴 Pretendard 1종(OFL) |

## 지킬 것 (요약)
- **신선식품은 AI로 만든 상품 그림 금지**(네이버 쇼핑). AI 그림은 블로그 삽화·배경 같은 비상품 그림에만.
- AI 그림에 워터마크는 넣지 않는다(대표님 결정). 단 스마트스토어 상세·대표에 쓰면 그림 아래 글자 한 줄 'AI 활용 이미지'(네이버 쇼핑 2026-07-10 규정, 원문 확인 필요).
- 상품 사진은 생산자 원본. 배경 제거만 허용, 모양·색·크기 변경 금지.
- 벨루아노는 생산자가 아니다: "저희 농장·직접 키운" 금지. 생산자 말은 주어를 밝혀 옮긴다.
- 효능("면역력·혈당·다이어트" 등)·최저가·1위 금지. 인증(유기농·GAP 등)은 인증번호 있을 때만.
- 원산지·중량·보관·출고·신선식품 반품 문구는 상세에 꼭.
- 법률 자문 아님. 애매하면 대표님 확인.
