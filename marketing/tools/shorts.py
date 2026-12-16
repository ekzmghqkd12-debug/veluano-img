#!/usr/bin/env python3
"""숏폼(클립·릴스·쇼츠 공용) 세로 영상 1080x1920 만들기. 생산자가 보낸 사진·영상 + 자막.

쓰는 법 (marketing 폴더 기준):
  python3 tools/shorts.py shorts/예시_감귤_쇼츠.json
대본 JSON:
  {"id": "감귤_0105", "scenes": [
      {"src": "photos/예시/산지1.jpg", "text": "귤, 상자째 사도 될까?", "sec": 2, "fit": "blur|cover(선택)"},
      {"src": "photos/생산자영상.mp4", "start": 3, "text": "수확 다음 날 보냅니다", "sec": 3}
  ]}
소리: "music": "따뜻|경쾌|차분|파일경로|없음" (기본 따뜻, 우리가 만든 음악) ·
      장면마다 "voice": "읽을 문장" (Gemini 음성, 키 있을 때) · "voice_name": "Kore"
훅 시험: "hooks": ["첫 자막A", {"text":"첫 자막B","src":"다른 첫 사진.jpg"}, …] → 첫 장면(자막·사진)만 바꾼 영상을 각각 만든다(<id>_hookA.mp4 …)
반복 재생: "loop": true(기본) → 끝에 첫 장면을 0.6초 붙여 자연스럽게 처음으로 이어짐
규칙(veluano-instagram 3절): 첫 2초에 움직임, 한 장면 4초 이하, 자막 한 줄 6단어 안팎,
화면 위 230px·아래 480px·오른쪽 230px은 글자 없음. 남의 음악은 넣지 않는다(저작권) → 유행 음악은 올릴 때 앱 라이브러리로.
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


def add_audio(spec, video, out, tmp, total):
    """배경음악(직접 만든 것) + 장면별 목소리를 영상에 입힌다."""
    sys.path.insert(0, str(ROOT / "tools"))
    import wave as _w
    music = spec.get("music", "따뜻")
    inputs, filters, labels = ["-i", str(video)], [], []
    voices = []
    t = 0.0
    for i, sc in enumerate(spec["scenes"]):
        sec = float(sc.get("sec", 2.5))
        if sc.get("voice"):
            try:
                import tts
                vf = tmp / f"v{i}.wav"
                tts.speak(sc["voice"], vf, sc.get("voice_name", spec.get("voice_name", "Kore")))
                with _w.open(str(vf)) as w:
                    vlen = w.getnframes() / w.getframerate()
                if vlen > sec + 0.3:
                    print(f"주의: 목소리({vlen:.1f}초)가 장면({sec}초)보다 깁니다 → 장면을 늘리세요: {sc['voice']}")
                voices.append((vf, t + 0.15))
            except Exception as e:
                print(f"목소리 건너뜀: {str(e)[:120]}")
        t += sec
    if music and music != "없음":
        mf = Path(music) if Path(music).suffix else None
        if not mf:
            import music as M
            import numpy as np
            data = M.make(music, total + 0.5)
            mf = tmp / "music.wav"
            with _w.open(str(mf), "wb") as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(M.SR); w.writeframes(data.tobytes())
        inputs += ["-i", str(mf)]
        vol = 0.22 if voices else 0.75
        filters.append(f"[1:a]volume={vol},atrim=0:{total},afade=t=out:st={max(0,total-1.2)}:d=1.2[m]")
        labels.append("[m]")
    base = len(inputs) // 2
    for k, (vf, at) in enumerate(voices):
        inputs += ["-i", str(vf)]
        ms = int(at * 1000)
        filters.append(f"[{base + k}:a]aresample=44100,adelay={ms}|{ms},volume=1.6[v{k}]")
        labels.append(f"[v{k}]")
    if not labels:
        Path(video).replace(out)
        return False
    filters.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,atrim=0:{total}[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters),
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)], check=True)
    return bool(voices)


def main(script):
    spec = json.loads(Path(script).read_text(encoding="utf-8"))
    hooks = spec.pop("hooks", None)
    if hooks:
        for k, h in enumerate(hooks):
            v = json.loads(json.dumps(spec))
            v["id"] = f"{spec['id']}_hook{chr(65 + k)}"
            h = h if isinstance(h, dict) else {"text": h}      # {"text":..., "src":...} 이면 첫 장면 사진도 바꿈
            v["scenes"][0]["text"] = h["text"]
            if h.get("src"):
                v["scenes"][0]["src"] = h["src"]
            if v["scenes"][0].get("voice"):
                v["scenes"][0]["voice"] = h.get("voice", h["text"])
            render(v)
        return
    render(spec)


def render(spec):
    for sc in spec["scenes"]:
        if float(sc.get("sec", 2.5)) > 4:
            print(f"주의: '{sc.get('text','')}' 장면이 4초를 넘습니다")
    outdir = ROOT / "out" / "shorts"
    outdir.mkdir(parents=True, exist_ok=True)
    if spec.get("loop", True) and spec["scenes"]:
        first = dict(spec["scenes"][0]); first.update(text="", voice="", sec=0.6)
        spec = dict(spec); spec["scenes"] = spec["scenes"] + [first]
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        clips = [scene_clip(sc, i, tmp) for i, sc in enumerate(spec["scenes"])]
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{c}'\n" for c in clips))
        out = outdir / f"{spec['id']}.mp4"
        silent = tmp / "silent.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c", "copy", str(silent)], check=True)
        total = sum(float(s.get("sec", 2.5)) for s in spec["scenes"])
        has_voice = add_audio(spec, silent, out, tmp, total)
    sound = ("배경음악 '" + str(spec.get("music", "따뜻")) + "'" if spec.get("music", "따뜻") != "없음" else "음악 없음") + (" + 목소리" if has_voice else "")
    print(f"영상: {out} ({total:.1f}초, 소리: {sound})")
    if has_voice:
        print("알림: AI 목소리가 들어갔습니다 → 인스타에 올릴 때 'AI 정보(AI 라벨)'를 켜 주세요(메타 2026-12 정책).")
    texts = "\n".join(s.get("text", "") + "\n" + s.get("voice", "") for s in spec["scenes"])
    subprocess.run([sys.executable, str(ROOT / "tools" / "check_copy.py"), "-"], input=texts, text=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    main(sys.argv[1])
