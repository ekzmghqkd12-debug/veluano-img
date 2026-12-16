#!/usr/bin/env python3
"""숏폼용 배경음악을 코드로 직접 만든다(저작권 걱정 없음: 우리가 만든 소리).

쓰는 법 (marketing 폴더 기준):
  python3 tools/music.py --mood 따뜻 --sec 20 --out out/music/따뜻_20.wav
  python3 tools/music.py --mood 경쾌 --sec 15
분위기: 따뜻(느린 기타·패드, 선물·명절) / 경쾌(빠른 뜯는 소리, 간식·생활) / 차분(피아노 느낌, 정보·보관법)
"""
import argparse
import wave
from pathlib import Path

import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parent.parent
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def hz(name, octave):
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave + 1) - 69) / 12)


def pluck(f, dur, bright=0.5, rng=None):
    """카플러스-스트롱 현 뜯는 소리(부드럽게: 초기 잡음을 걸러 둥근 기타 소리)."""
    n = int(SR * dur)
    p = max(2, int(SR / f))
    buf = rng.random(p) * 2 - 1
    for _ in range(3):                      # 초기 잡음 부드럽게
        buf = 0.5 * (buf + np.roll(buf, 1))
    buf *= 0.6
    out = np.empty(n)
    for i in range(n):
        j = i % p
        out[i] = buf[j]
        buf[j] = 0.4985 * (buf[j] + buf[(j + 1) % p])
    t = np.arange(n) / SR
    env = np.minimum(1, t / 0.004) * np.exp(-t * 1.2)
    return out * env


def keys(f, dur):
    """피아노 비슷한 소리(배음 + 빠른 감쇠)."""
    t = np.arange(int(SR * dur)) / SR
    s = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.6 for k in range(1, 6))
    env = np.exp(-t * 2.8) * np.minimum(1, t / 0.006)
    return s * env * 0.35


def pad(freqs, dur):
    t = np.arange(int(SR * dur)) / SR
    s = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.003 * t) for f in freqs)
    att, rel = 0.6, 0.8
    env = np.minimum(1, t / att) * np.minimum(1, (dur - t) / rel).clip(0)
    return s * env / len(freqs) * 0.07


def place(track, sig, start):
    i = int(start * SR)
    j = min(len(track), i + len(sig))
    if i < len(track):
        track[i:j] += sig[: j - i]


MOODS = {
    # (박자 BPM, 화음 진행, 음색, 아르페지오 간격 박)
    "따뜻": (78, [("F", "A", "C"), ("C", "E", "G"), ("D", "F", "A"), ("A#", "D", "F")], "pluck", 0.5),
    "경쾌": (104, [("G", "B", "D"), ("D", "F#", "A"), ("E", "G", "B"), ("C", "E", "G")], "pluck", 0.25),
    "차분": (70, [("C", "E", "G"), ("A", "C", "E"), ("F", "A", "C"), ("G", "B", "D")], "keys", 0.5),
}


def make(mood, sec, seed=7):
    rng = np.random.default_rng(seed)
    bpm, prog, tone, step = MOODS[mood]
    beat = 60 / bpm
    bar = beat * 4
    L = np.zeros(int(SR * (sec + 3)))
    t, k = 0.0, 0
    while t < sec:
        chord = prog[k % len(prog)]
        root = [hz(n, 3) for n in chord]
        place(L, pad([f / 2 for f in root] + root, bar + 0.8), t)
        pattern = [0, 1, 2, 1, 2, 1, 0, 2] if step == 0.5 else [0, 1, 2, 1, 0, 2, 1, 2, 0, 1, 2, 1, 2, 1, 0, 2]
        for i, idx in enumerate(pattern):
            f = hz(chord[idx], 4 + (1 if i % 4 == 3 else 0))
            dur = beat * step * 3
            sig = pluck(f, dur, bright=0.55, rng=rng) * 0.9 if tone == "pluck" else keys(f, dur)
            place(L, sig, t + i * beat * step + rng.normal(0, 0.006))
        if mood == "경쾌":  # 가벼운 쉐이커
            for i in range(8):
                nz = rng.normal(0, 1, int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / 300) * 0.04
                place(L, nz, t + i * beat / 2 + beat / 4)
        t += bar
        k += 1
    L = L[: int(SR * sec)]
    fade = int(SR * 1.5)
    L[-fade:] *= np.linspace(1, 0, fade)
    L[: int(SR * 0.3)] *= np.linspace(0, 1, int(SR * 0.3))
    # 아주 짧은 잔향 느낌
    d = int(0.09 * SR)
    R = L.copy()
    R[d:] += 0.25 * L[:-d]
    L[int(0.05 * SR):] += 0.2 * L[: -int(0.05 * SR)]
    st = np.stack([L, R], 1)
    st /= np.abs(st).max() + 1e-9
    return (st * 0.7 * 32767).astype(np.int16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mood", default="따뜻", choices=list(MOODS))
    ap.add_argument("--sec", type=float, default=20)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out")
    a = ap.parse_args()
    out = Path(a.out) if a.out else ROOT / "out" / "music" / f"{a.mood}_{int(a.sec)}s.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    data = make(a.mood, a.sec, a.seed)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
    print(out)


if __name__ == "__main__":
    main()
