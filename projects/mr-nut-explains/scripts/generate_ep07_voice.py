"""Generate Episode 7 (2-Min US Deep-Dive: Why Your Electric Bill Is Exploding — AI Data Centers
vs. America's Power Grid) voiceover via ElevenLabs v4 (XAezqB2SuTKEhjCMe7Oy) with instant topic
hook (no 'HEY STOP SCROLLING'), automatic bleeps, and numeric subtitle normalization.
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

# ~330 words (~2 minutes 05 seconds) — opens with instant wallet-pain hook!
SCRIPT_TEXT = (
    "[shouting] Did your electric bill just jump fifty bucks for NO fucking reason?! "
    "You didn't leave the bathroom light on—an AI data center three towns over is literally drinking America's power grid dry! "
    "[furious] You motherfucker, sit down! Because nobody is explaining why your twenty twenty-six utility bill looks like a second rent payment! "
    "[sarcastic] Let's break down the math. Every time somebody asks AI to write an email or generate a silly cat video, "
    "it uses up to ten times more electricity than a normal Google search! "
    "Now multiply that by hundreds of millions of people every single day. "
    "A single giant AI data center gulps as much electricity as ONE HUNDRED THOUSAND American homes—running twenty-four hours a day, seven days a week! "
    "[disgusted] Here is where shit gets ugly. Most of America's power grid was built back in the nineteen seventies! "
    "Our transformers, substations, and power lines are literally aging dinosaurs trying to feed Godzilla! "
    "And when utility companies have to spend billions upgrading those power lines so Big Tech can plug in massive server farms—guess whose monthly electric bill gets hiked to help pay for it?! "
    "YOURS, you dumbass walnut! "
    "[excited] WAIT A SECOND—it gets crazier! In December twenty twenty-six, Congress passed a massive federal permitting overhaul just to fast-track new power lines and energy plants across the country! "
    "Supporters say it unlocks huge solar farms and grid upgrades fast. Critics say it rushes fossil fuel pipelines and weakens environmental checks. "
    "Either way, America needs WAY more electricity by twenty thirty—fast! "
    "[sarcastic] So while billionaires fight over gigawatts, what can YOU actually do right now so your bill doesn't wreck your wallet? "
    "One: run your dishwasher and laundry during off-peak night hours when power is cheaper! "
    "Two: check your utility company's website for a time-of-use rate plan—most people never even look! "
    "Three: drop your smart thermostat by two degrees when you leave the house! "
    "[laughing] Comment how much your electric bill jumped this year—tag your roommate who blasts the AC at sixty-five—and follow Mr. Nut Explains before I lose my fucking mind!"
)

BLEEP_RULES = {
    "motherfucker": 0.42,
    "fucking": 0.0,
    "fuck": 0.0,
    "dumbass": 0.45,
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
    """Merge spoken years/numbers into crisp numeric digits for on-screen subtitles."""
    rules = [
        (["one", "hundred", "thousand"], "100,000"),
        (["twenty", "twenty-six"], "2026"),
        (["twenty", "thirty"], "2030"),
        (["nineteen", "seventies"], "1970s"),
        (["fifty", "bucks"], "$50"),
        (["sixty-five"], "65°"),
        (["twenty-four"], "24"),
        (["ten", "times"], "10X"),
        (["seven"], "7"),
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
    raw_mp3 = AUDIO_DIR / "ep07-voice-raw.mp3"
    align_json = AUDIO_DIR / "ep07-alignment.json"
    out_mp3 = AUDIO_DIR / "ep07-voice.mp3"
    words_json = AUDIO_DIR / "ep07-words.json"

    if not raw_mp3.exists() or not align_json.exists() or force:
        print(f"Calling ElevenLabs ({MODEL_ID}, voice={VOICE_ID})...")
        data = call_elevenlabs(SCRIPT_TEXT)
        raw_mp3.write_bytes(base64.b64decode(data["audio_base64"]))
        alignment = data.get("normalized_alignment") or data.get("alignment") or {}
        align_json.write_text(json.dumps(alignment, indent=2), encoding="utf-8")
        print(f"Saved raw audio: {raw_mp3.name} ({raw_mp3.stat().st_size} bytes)")
    else:
        print("Using cached ep07-voice-raw.mp3 + ep07-alignment.json")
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
    duration = round(cleaned_words[-1]["end"] + 0.6, 2) if cleaned_words else 125.0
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
