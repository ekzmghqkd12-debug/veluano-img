#!/usr/bin/env python3
"""Gemini 음성으로 한국어 해설(내레이션) wav 만들기.

쓰는 법:  python3 tools/tts.py "반으로 가르면 이렇습니다" --out out/voice/a1.wav [--voice Kore]
키: 환경 Network secret(generativelanguage.googleapis.com, 헤더 x-goog-api-key) 또는 환경 변수 GEMINI_API_KEY.
모델 이름은 바뀔 수 있음 → GEMINI_TTS_MODEL 로 바꾸거나 `python3 tools/gen_image.py --models` 처럼 목록 확인.
규칙: 실제 사람 목소리 흉내 금지. 금지 표현 검사를 통과한 문장만 읽힌다.
"""
import argparse
import base64
import json
import os
import sys
import wave
from pathlib import Path

import requests

API = "https://generativelanguage.googleapis.com/v1beta"
MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")


def speak(text, out, voice="Kore", style="밝고 차분한 목소리로 또박또박 읽어 주세요: "):
    body = {
        "contents": [{"parts": [{"text": style + text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    h = {"x-goog-api-key": os.environ.get("GEMINI_API_KEY", "placeholder"), "Content-Type": "application/json"}
    r = requests.post(f"{API}/models/{MODEL}:generateContent", headers=h, data=json.dumps(body), timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"음성 만들기 실패 {r.status_code}: {r.text[:300]}")
    part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
    pcm = base64.b64decode(part["data"])
    rate = 24000
    mt = part.get("mimeType", "")
    if "rate=" in mt:
        rate = int(mt.split("rate=")[1].split(";")[0])
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text"); ap.add_argument("--out", required=True); ap.add_argument("--voice", default="Kore")
    a = ap.parse_args()
    try:
        print(speak(a.text, a.out, a.voice))
    except Exception as e:
        sys.exit(str(e))
