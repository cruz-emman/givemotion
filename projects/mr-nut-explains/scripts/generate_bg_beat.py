"""Generate a permanent, royalty-free upbeat cartoon lo-fi hip-hop background beat
(112 BPM, 8-bar seamless loop = 17.14s) saved to projects/mr-nut-explains/audio/sfx/bg-beat.wav.
Designed to sit cleanly at low volume under Mr. Nut's voice (warm bass + muted kick + crisp snap + soft chords).
"""
from pathlib import Path
import math
import random
import struct
import wave

SR = 44100
BPM = 112.0
BEAT = 60.0 / BPM
BARS = 8
DUR = BARS * 4 * BEAT
OUT = Path(__file__).resolve().parent.parent / "audio" / "sfx" / "bg-beat.wav"
OUT.parent.mkdir(parents=True, exist_ok=True)


def main() -> None:
    if OUT.exists():
        print(f"skip (already cached): {OUT.name}")
        return
    n = int(SR * DUR)
    buf = [0.0] * n
    rng = random.Random(2026)

    # 4-bar chord progression repeated twice (Cmaj7 -> Am7 -> Fmaj7 -> G7, warm mellow Rhodes tone)
    chords = [
        [261.63, 329.63, 392.00, 493.88],  # Cmaj7
        [220.00, 261.63, 329.63, 392.00],  # Am7
        [174.61, 220.00, 261.63, 329.63],  # Fmaj7
        [196.00, 246.94, 293.66, 349.23],  # G7
    ]
    basses = [130.81, 110.00, 87.31, 98.00]

    # 1. Warm Rhodes chords + bouncy bassline
    for bar in range(BARS):
        c_idx = bar % 4
        bar_start = int(bar * 4 * BEAT * SR)
        bar_len = int(4 * BEAT * SR)
        # Chord stab on beat 1 and syncopated beat 2.5
        for stab_beat in (0.0, 2.5):
            st = bar_start + int(stab_beat * BEAT * SR)
            slen = int(1.3 * BEAT * SR)
            for i in range(slen):
                idx = st + i
                if idx >= n:
                    break
                t = i / SR
                env = min(1.0, t / 0.015) * math.exp(-t * 2.4)
                val = sum(math.sin(2 * math.pi * f * t) for f in chords[c_idx]) * 0.055
                buf[idx] += val * env

        # Bouncy sub-bass on beats 1, 2.5, 3.5
        bf = basses[c_idx]
        for b_beat in (0.0, 1.5, 2.5, 3.5):
            st = bar_start + int(b_beat * BEAT * SR)
            blen = int(0.65 * BEAT * SR)
            for i in range(blen):
                idx = st + i
                if idx >= n:
                    break
                t = i / SR
                env = min(1.0, t / 0.01) * math.exp(-t * 4.5)
                buf[idx] += (0.24 * math.sin(2 * math.pi * bf * t) + 0.06 * math.sin(4 * math.pi * bf * t)) * env

    # 2. Muted punchy lo-fi kick (beats 1, 2.5, 3) + crisp snare/clap (beats 2, 4) + soft hi-hat (8ths)
    for bar in range(BARS):
        for k_beat in (0.0, 2.5, 3.0):
            st = int((bar * 4 + k_beat) * BEAT * SR)
            klen = int(0.16 * SR)
            phase = 0.0
            for i in range(klen):
                idx = st + i
                if idx >= n:
                    break
                t = i / SR
                freq = 120.0 * math.exp(-t * 24.0) + 46.0
                phase += 2 * math.pi * freq / SR
                buf[idx] += math.sin(phase) * math.exp(-t * 16.0) * 0.34

        for s_beat in (1.0, 3.0):
            st = int((bar * 4 + s_beat) * BEAT * SR)
            slen = int(0.11 * SR)
            for i in range(slen):
                idx = st + i
                if idx >= n:
                    break
                t = i / SR
                noise = rng.uniform(-1.0, 1.0) * math.exp(-t * 28.0) * 0.16
                body = math.sin(2 * math.pi * 195 * t) * math.exp(-t * 32.0) * 0.12
                buf[idx] += noise + body

        for h in range(8):
            st = int((bar * 4 + h * 0.5) * BEAT * SR)
            hlen = int(0.035 * SR)
            amp = 0.055 if h % 2 == 0 else 0.032
            for i in range(hlen):
                idx = st + i
                if idx >= n:
                    break
                t = i / SR
                buf[idx] += rng.uniform(-1.0, 1.0) * math.exp(-t * 95.0) * amp

    # Normalize cleanly
    peak = max((abs(x) for x in buf), default=1.0) or 1.0
    scale = 0.82 / peak
    with wave.open(str(OUT), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        frames = bytearray()
        for x in buf:
            v = max(-1.0, min(1.0, x * scale))
            frames.extend(struct.pack("<h", int(v * 32767)))
        wf.writeframes(frames)
    print(f"saved: {OUT.name} ({DUR:.2f}s @ {BPM:.0f} BPM)")


if __name__ == "__main__":
    main()
