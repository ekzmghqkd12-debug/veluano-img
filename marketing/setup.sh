#!/usr/bin/env bash
# 마케팅 작업실 준비 (새 세션에서 한 번). 이미 있으면 건너뜀.
set -e
cd "$(dirname "$0")"
python3 -c "import jinja2, PIL" 2>/dev/null || pip install -q jinja2 pillow
python3 -c "import rembg, onnxruntime" 2>/dev/null || pip install -q rembg onnxruntime
command -v ffmpeg >/dev/null || echo "ffmpeg 없음: 숏폼 만들기 불가 (apt-get install -y ffmpeg)"
node -e "require('playwright')" 2>/dev/null || echo "playwright 없음: 상세·카드 그림 만들기 불가"
ls fonts/Pretendard-*.otf >/dev/null && echo "준비 끝: python3 tools/build.py products/<상품>.json"
