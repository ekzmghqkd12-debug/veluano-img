---
name: veluano-farm-marketing
description: 벨루아노 농수산물 마케팅 작업(상세페이지·인스타 카드뉴스·숏폼 영상·블로그 글·홍보 문구·대표이미지)을 이 저장소의 marketing/ 작업실에서 만들 때 사용. "상세 만들어줘", "릴스/클립 만들어줘", "블로그 써줘", "홍보 문구", "카드뉴스", "대표사진 흰 배경" 요청 때.
---

# 벨루아노 농수산물 마케팅 작업실

대표님 호칭, 한국어로 짧고 쉽게(korean-only-replies). 모르면 '확인 필요'. 지어내지 않는다.

## 0. 먼저
- `bash marketing/setup.sh` (새 세션 한 번).
- 전략은 `reports/벨루아노 인스타 블로그 시장조사.md`를 따른다: **생산자 영상 → 네이버 클립 먼저 → 같은 파일 릴스 → 같은 소재 블로그 주 1편**. 광고비 0원, 주 3~5시간. 유료광고·공구·체험단은 보류.
- 상품: 과일 / 수산물 / 김·건어물·쌀 / 채소·가공품. 농가·어가 직접 계약, 생산자가 직접 발송.
- 사용법·명령은 `marketing/README.md`.

## 1. 만드는 순서 (상품 하나)
1. 상품 JSON: `marketing/products/예시_감귤.json` 복사 → 생산자·스토어 원문 값만. 사진은 `marketing/photos/<상품>/`.
2. `python3 tools/build.py products/<상품>.json` → 상세 860px·카드 5장·블로그 초안·검사.
3. 숏폼: `shorts/<대본>.json` 작성(첫 2초 움직임, 장면 4초 이하, 자막 6단어 안팎) → `python3 tools/shorts.py`.
4. 쿠팡·11번가 대표이미지: `python3 tools/cutout.py` (배경만 흰색).
5. 블로그 삽화·배경 같은 비상품 그림만 `python3 tools/gen_image.py` (Gemini, 그림 안 표시 없음 — 대표님 결정). 키 없음 오류면 대표님께 환경 설정 Network secret(generativelanguage.googleapis.com, 헤더 x-goog-api-key) 안내.
6. 모든 글은 `check_copy.py` 통과 + veluano-instagram 9절 'AI 티 빼기'.
7. 결과를 대표님께 보여 드리고(SendUserFile), **게시는 대표님**. 스토어 수정은 미리보기 → 승인.

## 2. 같이 쓰는 스킬
- 상세 첫 화면 점검: veluano-detail-firstscreen (F1~F10, 860px, 글꼴 2개 이하)
- 상세 이미지 글자 대조: veluano-detail-image-text
- 인스타 캡션·릴스 훅·캐러셀 규칙: veluano-instagram (해시태그 5개 이하)
- 키워드 수요: veluano-naver-data (검색광고 키워드도구·데이터랩)
- 경쟁 상품: veluano-competitor-log · 이익 계산: veluano-finance-check
- 플러그인이 켜져 있으면: Marketing(Anthropic) 플러그인의 브랜드 보이스·캠페인 기능 참고

## 3. 절대 규칙
- **신선식품은 AI로 만든 상품 그림 금지**(네이버 쇼핑). AI 그림은 비상품 삽화에만. AI 사람(모델) 금지.
- AI 그림 워터마크 넣지 않음(대표님 결정). 스마트스토어 상세·대표에 쓸 때만 그림 아래 글자 'AI 활용 이미지'(네이버 쇼핑 2026-07-10 규정). 어떤 그림이 AI인지는 out/ai/AI그림_목록.json.
- 상품 사진·영상은 생산자 원본(사용 허락 받은 것). 배경 제거 외에 모양·색·크기 변경 금지.
- 벨루아노는 생산자가 아니다. "저희 농장·직접 키운" 금지. 정체성: "농부가 아니라 고르는 사람".
- 금지: 효능(면역력·혈당·다이어트·디톡스 등), 최저가·1위, 내돈내산. 인증 표현은 인증번호 있을 때만. 산지직송·당도는 사실·측정값 있을 때만.
- 상세 필수: 원산지, 중량·구성, 보관, 출고 요일, 신선식품 반품 문구.
- 남이 쓰는 글(인플루언서·체험단)은 첫 줄 '광고'/'협찬'.
- 음악은 넣지 않고 올릴 때 앱의 음악 라이브러리 사용.
- SNS 링크는 스마트스토어 + NT 파라미터(`build.py link`). 이름 규칙: nt_source=instagram|naver_clip|naver_blog|youtube|kakao, nt_medium=reels|story|bio|clip|post|message, nt_detail=<상품>_<날짜>.
