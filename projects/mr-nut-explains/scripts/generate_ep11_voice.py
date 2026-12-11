"""Generate Episode 11 ("America's $36 Trillion National Debt Explained Like You're 5")
voiceover via ElevenLabs v4 (XAezqB2SuTKEhjCMe7Oy) with HIGH-DENSITY rapid-fire bleeps + raw roasts:
- 14+ rapid-fire comedic BLEEPs (fucking/motherfucker/motherfucking/fuck/shit) with bleep.wav + red $#@%! badges
- PLUS raw unbleeped edgy roasts (broke ass, big-ass, dumbass, bullshit, crap, dick, jackasses, stupid-ass)
- Balanced, non-partisan calling out both parties in Washington + crisp numeric subtitle normalization.
"""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PROJ = Path(__file__).resolve().parents[1]
AUDIO_DIR = PROJ / "audio"
SFX_DIR = AUDIO_DIR / "sfx"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

VOICE_ID = "XAezqB2SuTKEhjCMe7Oy"
MODEL_ID = "eleven_v4"

SCRIPT_TEXT = (
    "[shouting] Thirty-six fucking TRILLION dollars?! "
    "That's over one hundred six thousand fucking dollars of debt for EVERY man, woman, and baby in America—and you didn't even get a free fucking pizza out of it! "
    "[furious] Sit your broke ass down, you motherfucker, because I'm gonna explain this fucking mess like you're five years old! "
    "[sarcastic] Forget big-ass Washington numbers—just chop off eight zeros! "
    "Imagine your family makes fifty thousand dollars a year. "
    "Every single year, you spend sixty-eight thousand—blowing eighteen thousand fucking dollars you don't even have! "
    "And you ALREADY have three hundred sixty thousand dollars maxed out on credit cards! "
    "[shouting] If YOUR dumbass did that, the bank would repo your car and kick your ass to the curb! "
    "When Congress does it? Both Republicans AND Democrats just vote to raise their own fucking credit limit and blame the other side! What kind of rigged bullshit is that?! "
    "[excited] Wait—here's the fucking part that should scare the crap out of you! "
    "According to the US Treasury and Congressional Budget Office, America now pays over ONE fucking TRILLION DOLLARS a year JUST in interest! "
    "[shouting] That is MORE than the entire US military budget—burned every single year just paying the minimum balance on Washington's credit card! "
    "Not one bridge fixed, not one school built—just pure fucking interest! What a total dick move to the next generation! "
    "[disgusted] And stop believing the fucking myth that China owns all of it! "
    "Treasury data shows over seventy-five percent of America's debt is actually owned by AMERICANS—your four oh one k, pension funds, Social Security, and US banks! "
    "Foreign countries like Japan and China hold less than a quarter! "
    "Still, when the government borrows trillions every year, it keeps interest rates jacked up—meaning YOUR mortgage, YOUR car loan, and YOUR groceries stay painfully fucking expensive! "
    "[sarcastic] So stop waiting on Washington jackasses to balance a budget! Protect your own ass with three moves! "
    "One: pay off twenty-percent credit cards first—don't copy the government's stupid-ass math! "
    "Two: move lazy cash out of a zero point zero one percent bank account into a four-percent high-yield savings account or US Treasury bills—make that high interest PAY YOU! "
    "Three: keep investing in inflation-beating assets over time so your money doesn't lose value while politicians keep printing shit! "
    "[laughing] Comment YES or NO—do you think America will EVER pay off thirty-six trillion dollars?! "
    "Follow Mr. Nut Explains—before Washington sends your ass a one hundred six thousand dollar fucking invoice!"
)

BLEEP_RULES = {
    "motherfucking": 0.42,
    "motherfucker": 0.42,
    "fucking": 0.0,
    "fuck": 0.0,
    "shit": 0.0,
}


def load_env() -> None:
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def call_elevenlabs(text: str) -> dict:
    api_key = os.environ.get("ELEVENLABS_API_KEY")
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY missing in .env")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}/with-timestamps"
    payload = {
        "text": text,
        "model_id": MODEL_ID,
        "voice_settings": {
            "stability": 0.35,
            "similarity_boost": 0.8,
            "style": 0.85,
            "use_speaker_boost": True,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "xi-api-key": api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=150) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"ElevenLabs HTTP {e.code}: {body}") from e


def extract_words(alignment: dict) -> list[dict]:
    chars = alignment.get("characters", [])
    starts = alignment.get("character_start_times_seconds", [])
    ends = alignment.get("character_end_times_seconds", [])
    words = []
    buf = []
    w_start = None
    w_end = None
    in_bracket = False
    for ch, s, e in zip(chars, starts, ends):
        if ch == "[":
            in_bracket = True
            continue
        if ch == "]":
            in_bracket = False
            continue
        if in_bracket:
            continue
        if ch.isspace() or ch == "—":
            if buf:
                words.append({"word": "".join(buf), "start": round(w_start, 3), "end": round(w_end, 3)})
                buf = []
                w_start = None
        else:
            if w_start is None:
                w_start = s
            w_end = e
            buf.append(ch)
    if buf:
        words.append({"word": "".join(buf), "start": round(w_start, 3), "end": round(w_end, 3)})
    return words


def normalize_display_numbers(words: list[dict]) -> list[dict]:
    rules = [
        (["zero", "point", "zero", "one", "percent"], "0.01%"),
        (["three", "hundred", "sixty", "thousand", "dollars"], "$360,000"),
        (["one", "hundred", "six", "thousand", "dollar"], "$106,000"),
        (["one", "hundred", "six", "thousand"], "$106,000"),
        (["thirty-six", "trillion", "dollars"], "$36 TRILLION"),
        (["fifty", "thousand", "dollars"], "$50,000"),
        (["sixty-eight", "thousand"], "$68,000"),
        (["eighteen", "thousand"], "$18,000"),
        (["seventy-five", "percent"], "75%"),
        (["four", "oh", "one", "k"], "401(k)"),
        (["twenty-percent"], "20%"),
        (["four-percent"], "4%"),
        (["thirty-six"], "$36"),
        (["eight"], "8"),
        (["five"], "5"),
        (["three"], "3"),
        (["two"], "2"),
        (["one"], "1"),
    ]
    out = []
    i = 0
    while i < len(words):
        matched = False
        for seq, replacement in rules:
            n = len(seq)
            if i + n <= len(words):
                cores = [re.sub(r"[^a-zA-Z0-9-]", "", words[i + k]["word"]).lower() for k in range(n)]
                if cores == seq:
                    last_raw = words[i + n - 1]["word"]
                    trailing = re.search(r"[.,!?:]+$", last_raw)
                    punct = trailing.group(0) if trailing else ""
                    out.append({
                        "word": replacement + punct,
                        "start": words[i]["start"],
                        "end": words[i + n - 1]["end"],
                        "censor": False,
                    })
                    i += n
                    matched = True
                    break
        if not matched:
            out.append(words[i])
            i += 1
    return out


def build_bleeped_audio(raw_mp3: Path, out_mp3: Path, bleeps: list[tuple[float, float]]) -> None:
    bleep_wav = SFX_DIR / "bleep.wav"
    if not bleeps:
        out_mp3.write_bytes(raw_mp3.read_bytes())
        return

    mute_expr = "+".join([f"between(t,{s:.3f},{e:.3f})" for s, e in bleeps])
    inputs = ["-y", "-i", str(raw_mp3)]
    for _ in bleeps:
        inputs.extend(["-i", str(bleep_wav)])

    filters = [f"[0:a]volume=enable='{mute_expr}':volume=0[v_muted]"]
    mix_labels = ["[v_muted]"]
    for idx, (s, e) in enumerate(bleeps, start=1):
        dur = max(0.18, min(0.36, e - s + 0.04))
        delay_ms = int(round(s * 1000))
        filters.append(
            f"[{idx}:a]atrim=0:{dur:.3f},volume=0.55,adelay={delay_ms}|{delay_ms}[b{idx}]"
        )
        mix_labels.append(f"[b{idx}]")

    filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[aout]"
    )

    cmd = ["ffmpeg", *inputs, "-filter_complex", ";".join(filters), "-map", "[aout]", "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def main() -> None:
    load_env()
    force = "--force" in sys.argv
    raw_mp3 = AUDIO_DIR / "ep11-voice-raw.mp3"
    align_json = AUDIO_DIR / "ep11-alignment.json"
    out_mp3 = AUDIO_DIR / "ep11-voice.mp3"
    words_json = AUDIO_DIR / "ep11-words.json"

    if not raw_mp3.exists() or not align_json.exists() or force:
        print(f"Calling ElevenLabs ({MODEL_ID}, voice={VOICE_ID})...")
        data = call_elevenlabs(SCRIPT_TEXT)
        raw_mp3.write_bytes(base64.b64decode(data["audio_base64"]))
        alignment = data.get("normalized_alignment") or data.get("alignment") or {}
        align_json.write_text(json.dumps(alignment, indent=2), encoding="utf-8")
        print(f"Saved raw audio: {raw_mp3.name} ({raw_mp3.stat().st_size} bytes)")
    else:
        print("Using cached ep11-voice-raw.mp3 + ep11-alignment.json")
        alignment = json.loads(align_json.read_text(encoding="utf-8"))

    words = extract_words(alignment)
    bleeps = []
    cleaned_words = []
    for w in words:
        core = re.sub(r"[^a-zA-Z]", "", w["word"]).lower()
        if core in BLEEP_RULES:
            frac = BLEEP_RULES[core]
            dur = max(0.12, w["end"] - w["start"])
            bs = round(w["start"] + dur * frac, 3)
            be = round(w["end"] + 0.03, 3)
            bleeps.append((bs, be))
            if core in ("motherfucking", "motherfucker"):
                cleaned_words.append({"word": "MOTHER-", "start": w["start"], "end": bs, "censor": False})
                cleaned_words.append({"word": "$#@%!", "start": bs, "end": w["end"], "censor": True, "len": 6})
            else:
                cleaned_words.append({"word": "$#@%!", "start": w["start"], "end": w["end"], "censor": True, "len": max(4, min(7, len(core)))})
        else:
            cleaned_words.append({"word": w["word"], "start": w["start"], "end": w["end"], "censor": False})

    cleaned_words = normalize_display_numbers(cleaned_words)
    build_bleeped_audio(raw_mp3, out_mp3, bleeps)
    duration = round(cleaned_words[-1]["end"] + 0.6, 2) if cleaned_words else 135.0
    meta = {
        "duration": duration,
        "bleeps": [{"start": s, "end": e} for s, e in bleeps],
        "words": cleaned_words,
    }
    words_json.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Done! Duration: {duration}s | Words: {len(cleaned_words)} | Bleeps: {len(bleeps)}")
    for s, e in bleeps:
        print(f"  BLEEP: {s:.2f}s - {e:.2f}s")


if __name__ == "__main__":
    main()
