"""Generate Episode 10 ("Why American Healthcare Bills Are Total Bullshit ($40 for One Ibuprofen?!)")
voiceover via ElevenLabs v4 (XAezqB2SuTKEhjCMe7Oy) with HIGH-DENSITY rapid-fire bleeps + raw roasts:
- 14 rapid-fire comedic BLEEPs (fucking/motherfucker/motherfucking/fuck/shit) with bleep.wav + red $#@%! badges
- PLUS raw unbleeped edgy roasts (dick-move, bullshit, ass, cheap-ass, jackass, dumbass, dickhead, bastards)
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
    "[shouting] Forty fucking dollars for ONE ibuprofen?! "
    "You can buy a whole fucking bottle of five hundred pills at Walmart for eight bucks—what kind of dick-move bullshit is this hospital pulling?! "
    "[furious] Sit your broke ass down, you motherfucker, because American medical bills are the biggest fucking scam on planet Earth! "
    "[disgusted] Look at this fucking hospital receipt—I'm not even making this shit up! "
    "One tiny Band-Aid? Sixty-five fucking dollars! "
    "A box of cheap-ass tissues? Thirty-five dollars! "
    "[shouting] Some hospitals literally charge moms forty bucks for skin-to-skin contact—that's charging your ass forty dollars just to hold your OWN fucking baby! "
    "Are you out of your motherfucking mind?! What kind of greedy jackass writes that bill?! "
    "[excited] Wait—why the fuck do they charge ten times what anything costs?! "
    "It's a rigged game between hospitals and insurance companies called the Chargemaster! "
    "Hospitals jack up fake prices by one thousand percent so insurance companies can brag about giving you a discount—while your dumbass STILL gets slapped with a three thousand dollar deductible! "
    "[furious] And don't even get me started on an eighteen hundred dollar ambulance ride! Half of America would rather bleed out in the back of a twenty-dollar Uber than call nine one one! That is total fucking bullshit! "
    "[sarcastic] So stop letting these dickhead billing departments rob your ass! Do these three fucking things before you pay ONE penny! "
    "One: NEVER pay the first bill—call and demand an ITEMIZED BILL with billing codes! Half the fake shit charges magically disappear the second they have to list them! "
    "Two: ask for the Charity Care financial aid form—nonprofit hospitals are legally required to wipe or slash bills for regular working people! "
    "Three: ask for the cash-pay discount—paying cash is often forty to sixty percent cheaper than running your own fucking insurance! "
    "[laughing] Drop the craziest fucking medical bill you've ever seen in the comments—let's roast these hospitals together! "
    "Follow Mr. Nut Explains—before I have a heart attack and owe these bastards one hundred thousand dollars!"
)

# High-density rapid-fire comedic bleeps (14+ hits) while keeping dick/bullshit/ass/dumbass/jackass/bastards raw!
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
        (["one", "hundred", "thousand", "dollars"], "$100,000"),
        (["three", "thousand", "dollar"], "$3,000"),
        (["eighteen", "hundred", "dollar"], "$1,800"),
        (["one", "thousand", "percent"], "1,000%"),
        (["five", "hundred"], "500"),
        (["nine", "one", "one"], "911"),
        (["forty", "bucks"], "$40"),
        (["forty", "dollars"], "$40"),
        (["thirty-five", "dollars"], "$35"),
        (["eight", "bucks"], "$8"),
        (["twenty-dollar"], "$20"),
        (["sixty", "percent"], "60%"),
        (["ten", "times"], "10X"),
        (["sixty-five"], "$65"),
        (["forty"], "40"),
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
    raw_mp3 = AUDIO_DIR / "ep10-voice-raw.mp3"
    align_json = AUDIO_DIR / "ep10-alignment.json"
    out_mp3 = AUDIO_DIR / "ep10-voice.mp3"
    words_json = AUDIO_DIR / "ep10-words.json"

    if not raw_mp3.exists() or not align_json.exists() or force:
        print(f"Calling ElevenLabs ({MODEL_ID}, voice={VOICE_ID})...")
        data = call_elevenlabs(SCRIPT_TEXT)
        raw_mp3.write_bytes(base64.b64decode(data["audio_base64"]))
        alignment = data.get("normalized_alignment") or data.get("alignment") or {}
        align_json.write_text(json.dumps(alignment, indent=2), encoding="utf-8")
        print(f"Saved raw audio: {raw_mp3.name} ({raw_mp3.stat().st_size} bytes)")
    else:
        print("Using cached ep10-voice-raw.mp3 + ep10-alignment.json")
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
