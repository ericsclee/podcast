#!/usr/bin/env python3
"""Render a narration script to MP3 locally with Kokoro (kokoro-onnx).

Usage:
  uv run --with kokoro-onnx --with soundfile --with numpy python tts.py SCRIPT.txt OUT.mp3 [--voice af_heart] [--speed 1.0]

Model files are expected in ../models/ (kokoro-v1.0.onnx, voices-v1.0.bin).
"""
import argparse
import pathlib
import re

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

MODELS = pathlib.Path(__file__).resolve().parent.parent / "models"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("out")
    ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()

    kokoro = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    paras = [p.strip() for p in pathlib.Path(a.script).read_text().split("\n\n") if p.strip()]

    chunks, cues, sr, total = [], [], 24000, 0

    def speak(text):
        nonlocal sr, total
        audio, sr = kokoro.create(text, voice=a.voice, speed=a.speed, lang="en-us")
        cues.append((total / sr, (total + len(audio)) / sr, text))
        chunks.append(audio)
        total += len(audio)

    for i, para in enumerate(paras, 1):
        # Kokoro handles long text poorly; feed it sentence groups of modest size.
        sentences = re.split(r"(?<=[.!?])\s+", para.replace("\n", " "))
        buf = ""
        for s in sentences:
            if len(buf) + len(s) > 300 and buf:
                speak(buf)
                buf = s
            else:
                buf = f"{buf} {s}".strip()
        if buf:
            speak(buf)
        pause = np.zeros(int(sr * 0.6), dtype=np.float32)  # pause between paragraphs
        chunks.append(pause)
        total += len(pause)
        print(f"paragraph {i}/{len(paras)}", flush=True)

    full = np.concatenate(chunks)
    sf.write(a.out, full, sr, format="MP3")

    # Timed transcript (WebVTT) next to the MP3, for the podcast feed.
    def ts(t):
        h, rem = divmod(t, 3600)
        m, s = divmod(rem, 60)
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"

    vtt = pathlib.Path(a.out).with_suffix(".vtt")
    vtt.write_text("WEBVTT\n\n" + "\n\n".join(f"{ts(s)} --> {ts(e)}\n{t}" for s, e, t in cues) + "\n")
    print(f"wrote {a.out}  ({len(full) / sr / 60:.1f} min) and {vtt.name}")


if __name__ == "__main__":
    main()
