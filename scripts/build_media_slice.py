"""Curate real Singaporean media (podcasts, broadcast, vlogs, talks) with MANUAL English captions.

Strictly uses human-authored YouTube subtitles (--write-subs, NEVER --write-auto-subs)
so ground truth is never circular YouTube ASR output.

Outputs 16 kHz mono WAV clips + data/sg_media_eval/manifest.json.
"""

from __future__ import annotations

import html
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import soundfile as sf

# 5 verified real Singaporean media sources with human-authored manual English captions
SOURCES = [
    {
        "video_id": "I9hANllp14Q",
        "genre": "podcast",
        "channel": "Mediacorp Fine Whine",
        "title": "Is Retirement a LUXURY for Singaporeans? | Fine Whine EP2",
        "sub_lang": "en",
        "max_clips": 20,
    },
    {
        "video_id": "lFqb9jb7WGk",
        "genre": "podcast_interview",
        "channel": "The Straits Times In Perspective",
        "title": "The key to ageing well? Fighting muscle loss | In Perspective",
        "sub_lang": "en",
        "max_clips": 16,
    },
    {
        "video_id": "HQUBt8BqqUE",
        "genre": "broadcast_street",
        "channel": "CNA Insider (Talking Point)",
        "title": "'Singaporeans Are Bad Drivers'? We Put It To The Test",
        "sub_lang": "en-GB",
        "max_clips": 20,
    },
    {
        "video_id": "ewB-PYv76uU",
        "genre": "vlog_singlish",
        "channel": "TheSmartLocal",
        "title": "Singaporeans Try: Can We Survive On $5 A Day For 72 Hours?",
        "sub_lang": "en",
        "max_clips": 20,
    },
    {
        "video_id": "UT64iIwg9u8",
        "genre": "talk_singlish",
        "channel": "TEDxSingapore",
        "title": "Singlish Is A Language For Our Future, Lah! | Gwee Li Sui",
        "sub_lang": "en",
        "max_clips": 16,
    },
]

_VTT_TIME_RE = re.compile(
    r"(?:(\d{1,2}):)?(\d{2}):(\d{2}\.\d{3})\s*-->\s*(?:(\d{1,2}):)?(\d{2}):(\d{2}\.\d{3})"
)
_TAG_RE = re.compile(r"<[^>]+>")
_NON_SPEECH_ONLY_RE = re.compile(r"^\s*[\[\(][^\]\)]+[\]\)]\s*$")
_BRACKET_SFX_RE = re.compile(
    r"[\[\(]\s*(?:music|applause|laughter|laughing|cheering|sighs?|chuckles?|giggles?|"
    r"inaudible|crosstalk|phone rings?|horn|beeps?|upbeat music|dramatic music|"
    r"speaking in [a-z ]+|in [a-z ]+)[^\]\)]*[\]\)]",
    re.IGNORECASE,
)


def _to_sec(h: str | None, m: str, s: str) -> float:
    return (int(h) * 3600 if h else 0) + int(m) * 60 + float(s)


def parse_vtt(vtt_path: Path) -> list[dict[str, Any]]:
    """Parse manual WebVTT cues into clean (start, end, text) dicts."""
    lines = vtt_path.read_text(encoding="utf-8", errors="replace").splitlines()
    cues: list[dict[str, Any]] = []
    i = 0
    while i < len(lines):
        m = _VTT_TIME_RE.search(lines[i])
        if not m:
            i += 1
            continue
        start = _to_sec(m.group(1), m.group(2), m.group(3))
        end = _to_sec(m.group(4), m.group(5), m.group(6))
        i += 1
        txt_lines = []
        while i < len(lines) and lines[i].strip() != "":
            txt_lines.append(lines[i].strip())
            i += 1
        raw = " ".join(txt_lines)
        raw = html.unescape(_TAG_RE.sub("", raw))
        # Skip cues that are purely sound-effect annotations
        if _NON_SPEECH_ONLY_RE.match(raw):
            continue
        # Remove inline SFX tags like [Music] or (Laughter) and speaker prefix like "HOST:"
        cleaned = _BRACKET_SFX_RE.sub(" ", raw)
        cleaned = re.sub(r"^[A-Z][A-Z0-9 .'-]{1,18}:\s+", "", cleaned)
        cleaned = re.sub(r"^-\s+", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if not cleaned or len(cleaned) < 2:
            continue
        # Deduplicate rolling captions if identical to previous cue
        if cues and cues[-1]["text"] == cleaned and start <= cues[-1]["end"] + 0.1:
            cues[-1]["end"] = max(cues[-1]["end"], end)
            continue
        cues.append({"start": start, "end": end, "text": cleaned})
    return cues


def merge_cues_to_segments(
    cues: list[dict[str, Any]],
    min_dur: float = 8.0,
    max_dur: float = 20.0,
    skip_head_sec: float = 45.0,
    skip_tail_sec: float = 45.0,
    total_dur: float = 0.0,
) -> list[dict[str, Any]]:
    """Merge contiguous VTT cues into natural 8-20s speech segments at sentence/pause boundaries."""
    max_end = (total_dur - skip_tail_sec) if total_dur > 120 else 1e9
    valid_cues = [c for c in cues if c["start"] >= skip_head_sec and c["end"] <= max_end]
    segments: list[dict[str, Any]] = []

    buf: list[dict[str, Any]] = []
    for c in valid_cues:
        if not buf:
            buf = [c]
            continue
        gap = c["start"] - buf[-1]["end"]
        cur_dur = buf[-1]["end"] - buf[0]["start"]
        next_dur = c["end"] - buf[0]["start"]

        # Split if there is a long silence gap (>1.5s) or next cue pushes over max_dur
        # or we already reached min_dur and ended on sentence punctuation / pause >= 0.35s
        prev_ends_sent = bool(re.search(r"[.?!]$", buf[-1]["text"]))
        if gap > 1.5 or next_dur > max_dur or (cur_dur >= min_dur and (prev_ends_sent or gap >= 0.35)):
            if min_dur <= cur_dur <= max_dur + 1.0:
                text = " ".join(x["text"] for x in buf)
                if len(text.split()) >= 12:
                    segments.append({"start": buf[0]["start"], "end": buf[-1]["end"], "text": text})
            buf = [c]
        else:
            buf.append(c)

    if buf:
        cur_dur = buf[-1]["end"] - buf[0]["start"]
        if min_dur <= cur_dur <= max_dur + 1.0:
            text = " ".join(x["text"] for x in buf)
            if len(text.split()) >= 12:
                segments.append({"start": buf[0]["start"], "end": buf[-1]["end"], "text": text})

    return segments


def sample_evenly(items: list[dict[str, Any]], k: int) -> list[dict[str, Any]]:
    """Pick k evenly-spaced segments across the video for speaker & topic diversity."""
    if len(items) <= k:
        return items
    step = len(items) / k
    return [items[int(i * step)] for i in range(k)]


def build_media_dataset(out_dir: Path = Path("data/sg_media_eval")) -> list[dict[str, Any]]:
    ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
    ytdlp_bin = str(Path(".venv/bin/yt-dlp").resolve())
    clips_dir = out_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    manifest: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for src in SOURCES:
            vid = src["video_id"]
            lang = src["sub_lang"]
            url = f"https://www.youtube.com/watch?v={vid}"
            print(f"\n=== [{src['genre']}] {src['channel']}: {src['title']} ({vid}) ===")

            # 1. Download ONLY manual English subtitles first (verify before downloading audio)
            sub_tmpl = str(tmp_path / f"{vid}.%(ext)s")
            subprocess.run(
                [
                    ytdlp_bin,
                    "--skip-download",
                    "--write-subs",
                    "--sub-langs",
                    lang,
                    "--sub-format",
                    "vtt",
                    "-o",
                    sub_tmpl,
                    url,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            vtt_files = list(tmp_path.glob(f"{vid}*.vtt"))
            if not vtt_files:
                print(f"  SKIP {vid}: no manual {lang} VTT found")
                continue
            vtt_path = vtt_files[0]
            cues = parse_vtt(vtt_path)
            print(f"  Parsed {len(cues)} manual VTT cues from {vtt_path.name}")
            if len(cues) < 20:
                print(f"  SKIP {vid}: too few cues")
                continue

            # 2. Download lowest-bandwidth clean audio stream (m4a/opus)
            audio_tmpl = str(tmp_path / f"{vid}_audio.%(ext)s")
            subprocess.run(
                [
                    ytdlp_bin,
                    "-f",
                    "bestaudio[ext=m4a]/bestaudio",
                    "-o",
                    audio_tmpl,
                    url,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            audio_files = list(tmp_path.glob(f"{vid}_audio.*"))
            audio_in = audio_files[0]

            # Convert full audio to 16 kHz mono WAV once via imageio-ffmpeg
            full_wav = tmp_path / f"{vid}_16k.wav"
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-i",
                    str(audio_in),
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-f",
                    "wav",
                    str(full_wav),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            wav, sr = sf.read(str(full_wav), dtype="float32")
            total_dur = len(wav) / sr

            segs = merge_cues_to_segments(cues, total_dur=total_dur)
            chosen = sample_evenly(segs, src["max_clips"])
            print(f"  Merged {len(segs)} candidate segments -> selected {len(chosen)} clips")

            for idx, seg in enumerate(chosen):
                # Add 0.15s boundary padding so first/last phonemes aren't clipped
                s0 = max(0.0, seg["start"] - 0.15)
                s1 = min(total_dur, seg["end"] + 0.15)
                clip_wav = wav[int(s0 * sr) : int(s1 * sr)]
                dur = len(clip_wav) / sr
                if dur < 5.0:
                    continue
                sample_id = f"sg_media_{src['genre']}_{vid}_{idx:02d}"
                rel_wav = f"clips/{sample_id}.wav"
                sf.write(str(out_dir / rel_wav), clip_wav, sr)
                manifest.append(
                    {
                        "sample_id": sample_id,
                        "split": "sg_real_media",
                        "wav_relpath": rel_wav,
                        "duration_sec": round(dur, 2),
                        "raw_ref": seg["text"],
                        "metadata": {
                            "source": f"youtube:{vid}",
                            "genre": src["genre"],
                            "channel": src["channel"],
                            "title": src["title"],
                            "sub_lang": lang,
                            "manual_caption": True,
                            "start_sec": round(s0, 2),
                            "end_sec": round(s1, 2),
                        },
                    }
                )

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    total_s = sum(x["duration_sec"] for x in manifest)
    print(f"\nDONE! Built {len(manifest)} real Singaporean media clips ({total_s/60:.1f} min) -> {manifest_path}")
    return manifest


if __name__ == "__main__":
    build_media_dataset()
