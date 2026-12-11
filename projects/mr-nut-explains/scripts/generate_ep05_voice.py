"""Generate Episode 5 (1:30 Mega Episode: 5 Lies Your Parents Told You) voiceover via
ElevenLabs v4 (XAezqB2SuTKEhjCMe7Oy) with word-level timestamps, automatic half-word/full-word
bleeps using cached audio/sfx/bleep.wav, and automatic numeric subtitle normalization.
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
    "[shouting] HEY! STOP SCROLLING! Here are five lies your parents told you that you STILL fucking believe in twenty twenty-six! "
    "Stay for number one—it's the biggest scam of all time! "
    "[furious] Number five: cracking your knuckles gives you arthritis! You motherfucker! "
    "It's literally just nitrogen gas bubbles popping in your joint fluid! "
    "One doctor cracked ONLY his left hand for sixty years and won a prize proving zero arthritis! "
    "[sarcastic] Number four: waiting thirty minutes after eating before swimming! "
    "Seriously... who the hell made you sit by the pool like a fucking hostage?! "
    "Your stomach does NOT steal all the blood from your legs—you are NOT gonna drown from a ham sandwich! "
    "[disgusted] Number three: shaving makes hair grow back thicker and darker! "
    "How the fuck would a razor blade talk to your hair follicle under your skin?! "
    "You just sliced the tapered tip flat so it feels prickly, you dumbass walnut! "
    "[excited] Number two: eating carrots gives you night vision! "
    "WAIT A SECOND—plot twist! That was literal World War Two British propaganda! "
    "In nineteen forty, Britain invented secret radar and lied to newspapers saying their pilots ate tons of carrots so Germany wouldn't find out! "
    "[furious] And number one: humans only use ten percent of their brain! "
    "Bro, if you only used ten percent of your brain, you'd be a fucking houseplant! "
    "Brain scans prove almost one hundred percent of your brain is active—even while you're asleep! "
    "[laughing] Comment how many of these five lies you actually fell for—tag your parents—and follow Mr. Nut Explains before I lose my fucking mind!"
)

BLEEP_RULES = {
    "motherfucker": 0.42,
    "fucking": 0.0,
    "fuck": 0.0,
    "dumbass": 0.45,
    "hell": 0.0,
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
            "style": 0.8,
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
        with urllib.request.urlopen(req, timeout=120) as resp:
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
    """Merge spoken years/numbers into crisp numeric digits for on-screen subtitles."""
    rules = [
        (["twenty", "twenty-six"], "2026"),
        (["nineteen", "forty"], "1940"),
        (["one", "hundred", "percent"], "100%"),
        (["ten", "percent"], "10%"),
        (["world", "war", "two"], "WWII"),
        (["sixty"], "60"),
        (["thirty"], "30"),
        (["zero"], "0"),
        (["five"], "5"),
        (["four"], "4"),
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
        dur = max(0.18, min(0.38, e - s + 0.04))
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
    raw_mp3 = AUDIO_DIR / "ep05-voice-raw.mp3"
    align_json = AUDIO_DIR / "ep05-alignment.json"
    out_mp3 = AUDIO_DIR / "ep05-voice.mp3"
    words_json = AUDIO_DIR / "ep05-words.json"

    if not raw_mp3.exists() or not align_json.exists() or force:
        print(f"Calling ElevenLabs ({MODEL_ID}, voice={VOICE_ID})...")
        data = call_elevenlabs(SCRIPT_TEXT)
        raw_mp3.write_bytes(base64.b64decode(data["audio_base64"]))
        alignment = data.get("normalized_alignment") or data.get("alignment") or {}
        align_json.write_text(json.dumps(alignment, indent=2), encoding="utf-8")
        print(f"Saved raw audio: {raw_mp3.name} ({raw_mp3.stat().st_size} bytes)")
    else:
        print("Using cached ep05-voice-raw.mp3 + ep05-alignment.json")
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
            if core == "motherfucker":
                cleaned_words.append({"word": "MOTHER-", "start": w["start"], "end": bs, "censor": False})
                cleaned_words.append({"word": "$#@%!", "start": bs, "end": w["end"], "censor": True, "len": 6})
            elif core == "dumbass":
                cleaned_words.append({"word": "DUMB-", "start": w["start"], "end": bs, "censor": False})
                cleaned_words.append({"word": "$#@%!", "start": bs, "end": w["end"], "censor": True, "len": 5})
            else:
                cleaned_words.append({"word": "$#@%!", "start": w["start"], "end": w["end"], "censor": True, "len": max(4, min(7, len(core)))})
        else:
            cleaned_words.append({"word": w["word"], "start": w["start"], "end": w["end"], "censor": False})

    cleaned_words = normalize_display_numbers(cleaned_words)
    build_bleeped_audio(raw_mp3, out_mp3, bleeps)
    duration = round(cleaned_words[-1]["end"] + 0.6, 2) if cleaned_words else 88.0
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
