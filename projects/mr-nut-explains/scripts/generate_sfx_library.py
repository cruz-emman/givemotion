"""Generate and save a permanent, royalty-free Cartoon Explainer SFX library.

Files are only generated if missing (never overwrites existing custom SFX).
Output: projects/mr-nut-explains/audio/sfx/*.wav (44.1 kHz, 16-bit mono)
"""
from pathlib import Path
import math
import random
import struct
import wave

SR = 44100
OUT_DIR = Path(__file__).resolve().parent.parent / "audio" / "sfx"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def write_wav(path: Path, samples: list[float]) -> None:
    if path.exists():
        print(f"skip (already cached): {path.name}")
        return
    peak = max((abs(s) for s in samples), default=1.0) or 1.0
    scale = 0.88 / peak if peak > 0.88 else 1.0
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        frames = bytearray()
        for s in samples:
            v = max(-1.0, min(1.0, s * scale))
            frames.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(frames)
    print(f"saved: {path.name} ({len(samples) / SR:.2f}s)")


def make_bleep(dur: float = 0.38) -> list[float]:
    """Classic TV 1000 Hz censor bleep with smooth 8ms fade in/out."""
    n = int(SR * dur)
    fade = int(SR * 0.008)
    out = []
    for i in range(n):
        t = i / SR
        env = 1.0
        if i < fade:
            env = i / fade
        elif i > n - fade:
            env = (n - i) / fade
        # Slight 3rd harmonic for classic TV bleep bite
        s = 0.78 * math.sin(2 * math.pi * 1000 * t) + 0.08 * math.sin(2 * math.pi * 3000 * t)
        out.append(s * env * 0.75)
    return out


def make_pop(dur: float = 0.14) -> list[float]:
    """Bouncy cartoon upward pitch-sweep pop for expression swaps & icons."""
    n = int(SR * dur)
    out = []
    phase = 0.0
    for i in range(n):
        p = i / n
        freq = 260.0 + (780.0 - 260.0) * (p ** 0.55)
        phase += 2 * math.pi * freq / SR
        env = math.sin(math.pi * min(1.0, p * 1.15)) * ((1.0 - p) ** 0.7)
        out.append(math.sin(phase) * env * 0.85)
    return out


def make_slam(dur: float = 0.36) -> list[float]:
    """Punchy cartoon stamp slam / vine-boom sub drop + transient crack."""
    rng = random.Random(42)
    n = int(SR * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / SR
        freq = 150.0 * math.exp(-t * 11.0) + 46.0
        phase += 2 * math.pi * freq / SR
        sub = math.sin(phase) * math.exp(-t * 7.5)
        crack = (rng.uniform(-1, 1) * math.exp(-t * 55.0)) * 0.65
        out.append((sub * 0.9 + crack) * 0.9)
    return out


def make_whoosh(dur: float = 0.24) -> list[float]:
    """Smooth cartoon swoosh for transitions and flying props."""
    rng = random.Random(7)
    n = int(SR * dur)
    out = []
    lp = 0.0
    for i in range(n):
        p = i / n
        alpha = 0.04 + 0.24 * math.sin(math.pi * p)
        lp += alpha * (rng.uniform(-1, 1) - lp)
        env = math.sin(math.pi * p) ** 1.4
        out.append(lp * env * 1.4)
    return out


def make_bubbles(dur: float = 2.4) -> list[float]:
    """Cartoon bubbling stomach-acid glugs."""
    rng = random.Random(101)
    n = int(SR * dur)
    out = [0.0] * n
    t_cur = 0.05
    while t_cur < dur - 0.14:
        blen = rng.uniform(0.055, 0.095)
        f0 = rng.uniform(220, 420)
        f1 = f0 * rng.uniform(2.0, 2.8)
        start_i = int(t_cur * SR)
        bn = int(blen * SR)
        phase = 0.0
        for j in range(bn):
            if start_i + j >= n:
                break
            p = j / bn
            freq = f0 + (f1 - f0) * (p ** 1.4)
            phase += 2 * math.pi * freq / SR
            env = math.sin(math.pi * p)
            out[start_i + j] += math.sin(phase) * env * 0.42
        t_cur += rng.uniform(0.09, 0.2)
    return out


def make_ding(dur: float = 0.5) -> list[float]:
    """Bright cartoon sparkle chime for plot-twist / vitamins payoff."""
    n = int(SR * dur)
    out = []
    for i in range(n):
        t = i / SR
        env1 = math.exp(-t * 6.5)
        env2 = math.exp(-max(0.0, t - 0.07) * 6.0) if t >= 0.07 else 0.0
        s = (
            0.55 * math.sin(2 * math.pi * 1046.5 * t) * env1
            + 0.45 * math.sin(2 * math.pi * 1318.5 * t) * env2
            + 0.25 * math.sin(2 * math.pi * 2093.0 * t) * env2
        )
        out.append(s * 0.75)
    return out


if __name__ == "__main__":
    write_wav(OUT_DIR / "bleep.wav", make_bleep())
    write_wav(OUT_DIR / "pop.wav", make_pop())
    write_wav(OUT_DIR / "slam.wav", make_slam())
    write_wav(OUT_DIR / "whoosh.wav", make_whoosh())
    write_wav(OUT_DIR / "bubbles.wav", make_bubbles())
    write_wav(OUT_DIR / "ding.wav", make_ding())
