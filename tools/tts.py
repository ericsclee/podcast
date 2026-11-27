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

    chunks, sr = [], 24000
    for i, para in enumerate(paras, 1):
        # Kokoro handles long text poorly; feed it sentence groups of modest size.
        sentences = re.split(r"(?<=[.!?])\s+", para.replace("\n", " "))
        buf = ""
        for s in sentences:
            if len(buf) + len(s) > 300 and buf:
                audio, sr = kokoro.create(buf, voice=a.voice, speed=a.speed, lang="en-us")
                chunks.append(audio)
                buf = s
            else:
                buf = f"{buf} {s}".strip()
        if buf:
            audio, sr = kokoro.create(buf, voice=a.voice, speed=a.speed, lang="en-us")
            chunks.append(audio)
        chunks.append(np.zeros(int(sr * 0.6), dtype=np.float32))  # pause between paragraphs
        print(f"paragraph {i}/{len(paras)}", flush=True)

    full = np.concatenate(chunks)
    sf.write(a.out, full, sr, format="MP3")
    print(f"wrote {a.out}  ({len(full) / sr / 60:.1f} min)")


if __name__ == "__main__":
    main()
