"""Generate Episode 8 (US Deep-Dive: Why Buying a House in America Is a Rigged Joke Right Now!)
voiceover via ElevenLabs v4 (XAezqB2SuTKEhjCMe7Oy) in Option A style:
- Raw comedic curses ('dick', 'bullshit', 'ass', 'jackass', 'dumbass', 'screwed') play UNBLEEPED
- Hard F-bombs ('motherfucking', 'motherfucker', 'fucking', 'fuck') are bleeped for FB ad safety
- Instant 0.00s topic hook + crisp numeric subtitle normalization.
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
    "[shouting] Your grandpa bought a four-bedroom house in nineteen eighty-five for eighty-two thousand dollars—and today that same crusty-ass house costs four hundred twenty thousand?! "
    "What kind of rigged bullshit is that?! "
    "[sarcastic] Back in nineteen eighty-five, the average American made twenty-four thousand dollars a year. A house cost about three times your salary! "
    "Today? The average worker makes around sixty-two thousand—and a house costs almost SEVEN times your salary! "
    "[furious] And then some rich jackass on TV has the nerve to tell you, Just stop buying iced coffee! "
    "Are you out of your motherfucking mind?! Skipping a six-dollar latte isn't gonna save my ass eighty-five thousand dollars for a down payment! "
    "[excited] Wait—it gets way worse! Look at the mortgage math banks hope your dumbass never calculates! "
    "Say you buy a four hundred twenty thousand dollar house on a thirty-year loan at six point five percent interest. "
    "You think you're paying four hundred twenty thousand? Hell no! "
    "[shouting] By the time you pay that loan off, you've handed the bank over NINE HUNDRED THOUSAND DOLLARS! "
    "Almost HALF A MILLION dollars in pure interest—just for the privilege of borrowing their money! What a total dick move! "
    "[disgusted] And while you're busting your ass saving pennies, guess who's outbidding you? "
    "Wall Street investors and corporate landlords paying ALL CASH! "
    "They swoop in, buy up starter homes in bulk, slap cheap gray paint on the walls, and rent your own neighborhood back to you for two thousand six hundred dollars a month! "
    "[furious] You're literally paying someone else's mortgage while the bank tells you you're too risky for a one thousand nine hundred dollar loan! That is absolute bullshit! "
    "[excited] So don't just sit there getting screwed! Here's three real moves that actually fight back! "
    "One: look up your state's first-time homebuyer grants—tons of states hand out ten thousand to twenty-five thousand dollars in down-payment assistance that nobody claims! "
    "Two: you do NOT need twenty percent down—an FHA loan gets you in for three point five percent! "
    "Three: if you already own a home, split your mortgage into bi-weekly payments—you'll shave almost five years and tens of thousands of dollars off the bank's interest! "
    "[laughing] Drop your state and what a basic house costs near you in the comments—let's see who's getting ripped off the worst! "
    "Follow Mr. Nut Explains—and stop letting the banks play you like a fool!"
)

# Option A: only bleep hard F-bombs so FB ads stay green; let dick/bullshit/ass/jackass/dumbass play raw!
BLEEP_RULES = {
    "motherfucking": 0.42,
    "motherfucker": 0.42,
    "fucking": 0.0,
    "fuck": 0.0,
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
            "style": 0.82,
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
    """Merge spoken years/dollar amounts/percentages into crisp numeric digits for on-screen subtitles."""
    rules = [
        (["four", "hundred", "twenty", "thousand", "dollar"], "$420,000"),
        (["four", "hundred", "twenty", "thousand"], "$420,000"),
        (["nine", "hundred", "thousand", "dollars"], "$900,000"),
        (["two", "thousand", "six", "hundred", "dollars"], "$2,600"),
        (["one", "thousand", "nine", "hundred", "dollar"], "$1,900"),
        (["eighty-two", "thousand", "dollars"], "$82,000"),
        (["twenty-four", "thousand", "dollars"], "$24,000"),
        (["eighty-five", "thousand", "dollars"], "$85,000"),
        (["twenty-five", "thousand", "dollars"], "$25,000"),
        (["sixty-two", "thousand"], "$62,000"),
        (["ten", "thousand"], "$10,000"),
        (["nineteen", "eighty-five"], "1985"),
        (["six", "point", "five", "percent"], "6.5%"),
        (["three", "point", "five", "percent"], "3.5%"),
        (["twenty", "percent"], "20%"),
        (["three", "times"], "3X"),
        (["seven", "times"], "7X"),
        (["six-dollar"], "$6"),
        (["thirty-year"], "30-YEAR"),
        (["four-bedroom"], "4-BEDROOM"),
        (["five", "years"], "5 YEARS"),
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
    raw_mp3 = AUDIO_DIR / "ep08-voice-raw.mp3"
    align_json = AUDIO_DIR / "ep08-alignment.json"
    out_mp3 = AUDIO_DIR / "ep08-voice.mp3"
    words_json = AUDIO_DIR / "ep08-words.json"

    if not raw_mp3.exists() or not align_json.exists() or force:
        print(f"Calling ElevenLabs ({MODEL_ID}, voice={VOICE_ID})...")
        data = call_elevenlabs(SCRIPT_TEXT)
        raw_mp3.write_bytes(base64.b64decode(data["audio_base64"]))
        alignment = data.get("normalized_alignment") or data.get("alignment") or {}
        align_json.write_text(json.dumps(alignment, indent=2), encoding="utf-8")
        print(f"Saved raw audio: {raw_mp3.name} ({raw_mp3.stat().st_size} bytes)")
    else:
        print("Using cached ep08-voice-raw.mp3 + ep08-alignment.json")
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
    duration = round(cleaned_words[-1]["end"] + 0.6, 2) if cleaned_words else 115.0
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
