#!/usr/bin/env python3
"""생산자 사진의 배경만 지우고 흰 배경 정사각형(쿠팡·11번가 대표이미지용)으로 만든다.

쓰는 법:  python3 tools/cutout.py 사진.jpg [사진2.jpg ...] [--size 1000] [--best]
결과:     out/cutout/<이름>_white.jpg  (+ 투명 배경 <이름>_cut.png)
규칙: 상품의 모양·색·크기는 바꾸지 않는다(배경만). 결과는 꼭 눈으로 확인한다 — 가장자리가 먹히면 원본을 쓴다.
처음 한 번은 배경 제거 모델을 내려받는다(기본 isnet 약 170MB, --best 는 bria 약 1GB·더 정확·더 느림).
"""
import sys
from pathlib import Path

from PIL import Image
from rembg import new_session, remove

ROOT = Path(__file__).resolve().parent.parent


def main(args):
    size = 1000
    model = "isnet-general-use"
    if "--best" in args:
        args.remove("--best"); model = "bria-rmbg"
    session = new_session(model)
    if "--size" in args:
        i = args.index("--size"); size = int(args[i + 1]); del args[i:i + 2]
    out = ROOT / "out" / "cutout"
    out.mkdir(parents=True, exist_ok=True)
    for a in args:
        src = Path(a)
        cut = remove(Image.open(src).convert("RGB"), session=session)          # RGBA
        bbox = cut.getbbox()
        if bbox:
            cut = cut.crop(bbox)
        cut.save(out / f"{src.stem}_cut.png")
        # 상품이 정사각형의 약 85%를 차지하게, 비율 유지
        scale = (size * 0.85) / max(cut.size)
        obj = cut.resize((max(1, int(cut.width * scale)), max(1, int(cut.height * scale))), Image.LANCZOS)
        canvas = Image.new("RGB", (size, size), "white")
        canvas.paste(obj, ((size - obj.width) // 2, (size - obj.height) // 2), obj)
        f = out / f"{src.stem}_white.jpg"
        canvas.save(f, quality=92)
        print(f)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    main(sys.argv[1:])
