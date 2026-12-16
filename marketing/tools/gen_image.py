#!/usr/bin/env python3
"""Gemini API로 '비상품' 그림(블로그 삽화·배경·아이콘)을 만든다. 그림 안 표시는 기본으로 넣지 않는다(대표님 결정).

쓰는 법 (marketing 폴더 기준):
  python3 tools/gen_image.py "겨울 창가에 놓인 나무 쟁반, 따뜻한 햇살, 사진풍" --ratio 4:5 --name 블로그_겨울배경
  python3 tools/gen_image.py --models          # 쓸 수 있는 이미지 모델 이름 보기
결과: out/ai/<이름>.png  (--label 을 주면 그림 안 오른쪽 아래에 'AI 활용' 표시)
만든 그림은 out/ai/AI그림_목록.json 에 기록된다 → 스마트스토어 상세·대표에 쓰면 그림 아래 글자로 'AI 활용 이미지' 안내(네이버 쇼핑 2026-07-10 규정).

절대 규칙
- 신선식품 '상품' 그림(귤·생선·김 등 우리가 파는 것 자체)을 만들지 않는다. 네이버 쇼핑은 신선식품 AI 그림 금지.
  상품 사진은 생산자 원본만. 이 도구는 배경·삽화·도식에만.
- 사람(모델) 그림 금지.
키: 환경의 Network secret(헤더 x-goog-api-key)가 있으면 네트워크 중개기가 붙여 준다. 없으면 환경 변수 GEMINI_API_KEY.
"""
import argparse
import base64
import json
import os
import sys
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
API = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
BLOCK = ["사람", "모델", "여자", "남자", "아이", "얼굴", "person", "woman", "man", "face"]


def headers():
    # Network secret이 있으면 중개기가 이 값을 진짜 키로 바꿔 넣는다(자리 값).
    return {"x-goog-api-key": os.environ.get("GEMINI_API_KEY", "placeholder"), "Content-Type": "application/json"}


def list_models():
    r = requests.get(f"{API}/models?pageSize=200", headers=headers(), timeout=30)
    if r.status_code != 200:
        sys.exit(f"모델 목록 실패 {r.status_code}: {r.text[:300]}")
    for m in r.json().get("models", []):
        if "image" in m["name"].lower():
            print(m["name"].split("/")[-1], "-", m.get("displayName", ""))


def label(path_in, path_out):
    im = Image.open(path_in).convert("RGB")
    d = ImageDraw.Draw(im)
    size = max(18, im.width // 40)
    font = ImageFont.truetype(str(ROOT / "fonts" / "Pretendard-SemiBold.otf"), size)
    text = "AI 활용"
    w = d.textlength(text, font=font)
    pad = size // 2
    x, y = im.width - w - pad * 3, im.height - size - pad * 3
    d.rounded_rectangle((x - pad, y - pad // 2, x + w + pad, y + size + pad), radius=pad, fill=(0, 0, 0))
    d.text((x, y), text, font=font, fill="white")
    im.save(path_out)


def record(name, prompt, model):
    f = ROOT / "out" / "ai" / "AI그림_목록.json"
    rows = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    rows.append({"파일": f"{name}.png", "프롬프트": prompt, "모델": model})
    f.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


def generate(prompt, ratio, name, model, add_label=False):
    hit = [b for b in BLOCK if b in prompt.lower()]
    if hit:
        sys.exit(f"막힘: 사람 그림은 만들지 않습니다 ({', '.join(hit)})")
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": ratio}},
    }
    r = requests.post(f"{API}/models/{model}:generateContent", headers=headers(), data=json.dumps(body), timeout=180)
    if r.status_code != 200:
        sys.exit(f"생성 실패 {r.status_code}: {r.text[:400]}")
    parts = r.json()["candidates"][0]["content"]["parts"]
    data = next((p["inlineData"]["data"] for p in parts if "inlineData" in p), None)
    if not data:
        sys.exit(f"그림이 안 왔습니다: {json.dumps(parts, ensure_ascii=False)[:300]}")
    out = ROOT / "out" / "ai"
    out.mkdir(parents=True, exist_ok=True)
    final = out / f"{name}.png"
    final.write_bytes(base64.b64decode(data))
    if add_label:
        label(final, final)
    record(name, prompt, model)
    print(final)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt", nargs="?")
    ap.add_argument("--ratio", default="4:5", help="1:1, 4:5, 3:4, 9:16, 16:9")
    ap.add_argument("--name", default="ai_image")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--models", action="store_true")
    ap.add_argument("--label", action="store_true", help="그림 안에 'AI 활용' 표시 넣기(기본: 안 넣음)")
    a = ap.parse_args()
    if a.models:
        return list_models()
    if not a.prompt:
        ap.print_help(); return
    generate(a.prompt, a.ratio, a.name, a.model, a.label)


if __name__ == "__main__":
    main()
