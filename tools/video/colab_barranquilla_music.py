#!/usr/bin/env python3
"""
colab_barranquilla_music.py
Runs inside an ephemeral Google Colab T4 VM via `colab-offload --profile t4`.

Priority 1 (--mode auto): fetches one of the authentic Barranquilla period
recordings from recorrido-narrativo/soundtrack.js via yt-dlp, locates the
highest-energy 28-second rhythmic passage (never a quiet intro), applies clean
edge fades, and normalizes to -15 LUFS / -1 dBTP.

Priority 2 (automatic fallback, or --mode musicgen): generates an original,
copyright-safe 28-second 120 BPM Barranquilla Caribbean cumbia/porro
instrumental (clarinet, warm brass, tambor alegre, maracas) on the Colab T4 GPU
using facebook/musicgen-medium, normalized to -15 LUFS / -1 dBTP.

Writes into COLAB_OUT (/content/out):
  - barranquilla-bgm.mp3
  - audio-meta.json
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

TARGET_SECONDS = 28.0
FADE_IN_SEC = 0.35
FADE_OUT_SEC = 1.6

TOUR_SONGS = [
    {
        "id": "OlAa90UpWb8",
        "title": "Viva el Carnaval",
        "artist": "Ángel María Camacho y Cano",
        "year": "1929",
        "origin": "Barranquilla",
    },
    {
        "id": "B-JRl74rvCI",
        "title": "La pollera colorá",
        "artist": "Pedro Salcedo y su Orquesta",
        "year": "1960",
        "origin": "Discos Tropical, Barranquilla",
    },
    {
        "id": "iBwsV9bhqZk",
        "title": "Sultana del Caribe",
        "artist": "Guido Perla y su Orquesta (Emisora Atlántico Jazz Band)",
        "year": "c. 1945",
        "origin": "Barranquilla",
    },
    {
        "id": "qp3TB_1XKRY",
        "title": "Te olvidé",
        "artist": "Sonora Curro",
        "year": "1954",
        "origin": "Barranquilla",
    },
]

MUSICGEN_PROMPT = (
    "120 BPM warm upbeat Barranquilla Colombian Caribbean instrumental cumbia and porro, "
    "vintage clarinet melody, warm brass horns, crisp tambor alegre hand drums and maracas, "
    "clean energetic architectural documentary soundtrack, punchy downbeats, studio quality, no vocals"
)


def run_ffmpeg_normalize(in_wav: Path, out_mp3: Path, duration: float = TARGET_SECONDS) -> None:
    fade_out_start = max(0.0, duration - FADE_OUT_SEC)
    af = (
        f"atrim=0:{duration:.3f},asetpts=PTS-STARTPTS,"
        f"afade=t=in:st=0:d={FADE_IN_SEC:.2f},"
        f"afade=t=out:st={fade_out_start:.3f}:d={FADE_OUT_SEC:.2f},"
        f"loudnorm=I=-15:TP=-1.0:LRA=9"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(in_wav),
            "-af",
            af,
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
            str(out_mp3),
        ],
        check=True,
    )


def extract_strongest_window(src_audio: Path, out_wav: Path, window_sec: float = TARGET_SECONDS) -> float:
    decoded = src_audio.with_suffix(".decoded.wav")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(src_audio),
            "-ar",
            "44100",
            "-ac",
            "2",
            str(decoded),
        ],
        check=True,
    )
    data, sr = sf.read(str(decoded), always_2d=True)
    mono = np.mean(data, axis=1)
    total_sec = len(mono) / sr
    if total_sec <= window_sec + 1.0:
        best_start = 0.0
    else:
        hop = sr // 2
        win = int(window_sec * sr)
        # Skip the first 6 seconds if track is long enough so we never start on a quiet intro
        min_idx = min(int(6.0 * sr), max(0, len(mono) - win))
        max_idx = max(min_idx, len(mono) - win)
        best_score = -1.0
        best_idx = min_idx
        for i in range(min_idx, max_idx + 1, hop):
            seg = mono[i : i + win]
            rms = float(np.sqrt(np.mean(seg * seg) + 1e-12))
            # Prefer segments with strong opening energy too (first 3s)
            head_rms = float(np.sqrt(np.mean(seg[: 3 * sr] ** 2) + 1e-12))
            score = 0.65 * rms + 0.35 * head_rms
            if score > best_score:
                best_score = score
                best_idx = i
        best_start = best_idx / sr

    start_sample = int(best_start * sr)
    end_sample = min(len(data), start_sample + int(window_sec * sr))
    sf.write(str(out_wav), data[start_sample:end_sample], sr)
    return round(best_start, 2)


def try_fetch_tour_song(work_dir: Path, out_mp3: Path) -> dict | None:
    for song in TOUR_SONGS:
        url = f"https://www.youtube.com/watch?v={song['id']}"
        raw_path = work_dir / f"{song['id']}.m4a"
        print(f"[colab-music] Trying Barranquilla tour song: {song['title']} ({song['year']})...", flush=True)
        res = subprocess.run(
            [
                "yt-dlp",
                "--no-playlist",
                "-f",
                "bestaudio[ext=m4a]/bestaudio",
                "-o",
                str(raw_path),
                url,
            ],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0 and raw_path.exists() and raw_path.stat().st_size > 20_000:
            clip_wav = work_dir / "selected_window.wav"
            offset_sec = extract_strongest_window(raw_path, clip_wav, TARGET_SECONDS)
            run_ffmpeg_normalize(clip_wav, out_mp3, TARGET_SECONDS)
            return {
                "source": "tour-song",
                "videoId": song["id"],
                "title": song["title"],
                "artist": song["artist"],
                "year": song["year"],
                "origin": song["origin"],
                "window_start_sec": offset_sec,
                "duration_sec": TARGET_SECONDS,
                "normalized_lufs": -15.0,
            }
        print(
            f"[colab-music] Skipped {song['id']}: {(res.stderr or res.stdout).strip().splitlines()[-1:] }",
            flush=True,
        )
    return None


def generate_musicgen_track(work_dir: Path, out_mp3: Path) -> dict:
    import scipy.io.wavfile as wavfile
    import torch
    from transformers import AutoProcessor, MusicgenForConditionalGeneration

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model_id = "facebook/musicgen-medium" if device == "cuda" else "facebook/musicgen-small"
    print(f"[colab-music] Generating original Barranquilla track with {model_id} on {device}...", flush=True)

    processor = AutoProcessor.from_pretrained(model_id)
    model = MusicgenForConditionalGeneration.from_pretrained(model_id)
    if device == "cuda":
        model = model.to(device=device, dtype=torch.float16)

    inputs = processor(text=[MUSICGEN_PROMPT], padding=True, return_tensors="pt")
    if device == "cuda":
        inputs = {k: v.to(device) for k, v in inputs.items()}

    # ~50 tokens/second for MusicGen -> ~1420 tokens ≈ 28.4 seconds
    torch.manual_seed(1871)
    audio_values = model.generate(**inputs, max_new_tokens=1420, do_sample=True, guidance_scale=3.2)
    sampling_rate = model.config.audio_encoder.sampling_rate
    audio_np = audio_values[0, 0].detach().cpu().float().numpy()
    peak = float(np.max(np.abs(audio_np)) + 1e-9)
    audio_np = np.clip(audio_np / peak * 0.95, -1.0, 1.0)

    raw_wav = work_dir / "musicgen_raw.wav"
    wavfile.write(str(raw_wav), rate=sampling_rate, data=(audio_np * 32767.0).astype(np.int16))
    run_ffmpeg_normalize(raw_wav, out_mp3, TARGET_SECONDS)
    return {
        "source": "musicgen",
        "model": model_id,
        "device": device,
        "prompt": MUSICGEN_PROMPT,
        "duration_sec": TARGET_SECONDS,
        "normalized_lufs": -15.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["auto", "tour", "musicgen"], default=os.environ.get("BGM_MODE", "auto"))
    args = parser.parse_args()

    out_dir = Path(os.environ.get("COLAB_OUT", "/content/out"))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp3 = out_dir / "barranquilla-bgm.mp3"
    meta_path = out_dir / "audio-meta.json"

    with tempfile.TemporaryDirectory(prefix="bq-music-") as tmp:
        work_dir = Path(tmp)
        meta = None
        if args.mode in ("auto", "tour"):
            meta = try_fetch_tour_song(work_dir, out_mp3)
        if meta is None:
            if args.mode == "tour":
                raise RuntimeError("Could not download any Barranquilla tour song in --mode tour.")
            meta = generate_musicgen_track(work_dir, out_mp3)

    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[colab-music] Ready: {out_mp3} ({out_mp3.stat().st_size} bytes)", flush=True)
    print(json.dumps(meta, indent=2, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
