#!/usr/bin/env python3
"""숏폼(클립·릴스·쇼츠 공용) 세로 영상 1080x1920 만들기. 생산자가 보낸 사진·영상 + 자막.

쓰는 법 (marketing 폴더 기준):
  python3 tools/shorts.py shorts/예시_감귤_쇼츠.json
대본 JSON:
  {"id": "감귤_0105", "scenes": [
      {"src": "photos/예시/산지1.jpg", "text": "귤, 상자째 사도 될까?", "sec": 2, "fit": "blur|cover(선택)"},
      {"src": "photos/생산자영상.mp4", "start": 3, "text": "수확 다음 날 보냅니다", "sec": 3}
  ]}
규칙(veluano-instagram 3절): 첫 2초에 움직임, 한 장면 4초 이하, 자막 한 줄 6단어 안팎,
화면 위 230px·아래 480px·오른쪽 230px은 글자 없음. 소리는 넣지 않는다 → 올릴 때 앱의 음악 라이브러리 사용(저작권).
결과: out/shorts/<id>.mp4
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "fonts" / "Pretendard-ExtraBold.otf"
W, H, FPS = 1080, 1920, 30
SAFE_TOP, SAFE_BOTTOM, SAFE_RIGHT, LEFT = 230, 480, 230, 80


def caption_png(text, path):
    """자막 그림(투명 배경). 안전 구역 안, 아래쪽(아래 480px 위)에 놓는다."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    font = ImageFont.truetype(str(FONT), 76)
    max_w = W - LEFT - SAFE_RIGHT
    lines, cur = [], ""
    for word in text.split():
        test = (cur + " " + word).strip()
        if d.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur); cur = word
    lines.append(cur)
    line_h = 96
    y = H - SAFE_BOTTOM - line_h * len(lines) - 20
    for line in lines:
        d.text((LEFT, y), line, font=font, fill="white", stroke_width=6, stroke_fill=(0, 0, 0, 220))
        y += line_h
    im.save(path)


def fit_frame(src, path):
    """가로 사진도 잘리지 않게: 흐린 배경 위에 사진 전체를 놓는다(자막 자리 위쪽)."""
    im = Image.open(src).convert("RGB")
    bg = im.copy()
    s = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * s) + 1, int(bg.height * s) + 1)).crop((0, 0, W, H)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.35)
    fg = im.copy()
    fs = min(W / fg.width, (H - SAFE_TOP - SAFE_BOTTOM) / fg.height)
    fg = fg.resize((int(fg.width * fs), int(fg.height * fs)), Image.LANCZOS)
    y = SAFE_TOP + (H - SAFE_TOP - SAFE_BOTTOM - fg.height) // 2 - 60
    bg.paste(fg, ((W - fg.width) // 2, max(SAFE_TOP // 2, y)))
    bg.save(path, quality=93)
    return path


def scene_clip(sc, i, tmp):
    src = ROOT / sc["src"]
    if src.suffix.lower() not in (".mp4", ".mov", ".m4v") and sc.get("fit", "auto") != "cover":
        im = Image.open(src)
        if sc.get("fit") == "blur" or im.width / im.height > 0.75:   # 세로형이 아니면 잘리지 않게
            src = fit_frame(src, tmp / f"fit{i}.jpg")
    sec = float(sc.get("sec", 2.5))
    cap = tmp / f"cap{i}.png"
    caption_png(sc.get("text", ""), cap)
    out = tmp / f"s{i}.mp4"
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    if src.suffix.lower() in (".mp4", ".mov", ".m4v"):
        inp = ["-ss", str(sc.get("start", 0)), "-t", str(sec), "-i", str(src)]
        vf = f"[0:v]{fit},fps={FPS}[v];[v][1:v]overlay=0:0"
    else:
        # 사진은 천천히 확대(첫 프레임부터 움직임)
        frames = int(sec * FPS)
        inp = ["-loop", "1", "-t", str(sec), "-i", str(src)]
        vf = (f"[0:v]scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
              f"zoompan=z='1+0.0015*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},setsar=1[v];"
              f"[v][1:v]overlay=0:0")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *inp, "-i", str(cap), "-filter_complex", vf,
           "-t", str(sec), "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), str(out)]
    subprocess.run(cmd, check=True)
    return out


def main(script):
    spec = json.loads(Path(script).read_text(encoding="utf-8"))
    for sc in spec["scenes"]:
        if float(sc.get("sec", 2.5)) > 4:
            print(f"주의: '{sc.get('text','')}' 장면이 4초를 넘습니다")
    outdir = ROOT / "out" / "shorts"
    outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        clips = [scene_clip(sc, i, tmp) for i, sc in enumerate(spec["scenes"])]
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{c}'\n" for c in clips))
        out = outdir / f"{spec['id']}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c", "copy", str(out)], check=True)
    total = sum(float(s.get("sec", 2.5)) for s in spec["scenes"])
    print(f"영상: {out} ({total:.1f}초, 소리 없음 → 앱에서 음악 넣기)")
    texts = "\n".join(s.get("text", "") for s in spec["scenes"])
    subprocess.run([sys.executable, str(ROOT / "tools" / "check_copy.py"), "-"], input=texts, text=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    main(sys.argv[1])
