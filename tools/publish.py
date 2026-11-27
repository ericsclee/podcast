#!/usr/bin/env python3
"""Publish an episode: write meta.json, rebuild feed.xml, commit, push, wait for Pages.

Usage:
  uv run --with mutagen python tools/publish.py SLUG --title "..." --description "..."

Expects episodes/SLUG/episode.mp3 to exist. Run only after the user approves publishing.
"""
import argparse
import json
import pathlib
import subprocess
import time
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE_URL = "https://ericsclee.github.io/podcast"


def run(*cmd):
    subprocess.run(cmd, cwd=ROOT, check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--title", required=True)
    ap.add_argument("--description", required=True)
    a = ap.parse_args()

    ep = ROOT / "episodes" / a.slug
    if not (ep / "episode.mp3").exists():
        raise SystemExit(f"missing {ep}/episode.mp3")

    meta = {
        "title": a.title,
        "description": a.description,
        "date": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }
    (ep / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")

    run("uv", "run", "--with", "mutagen", "python", "tools/build_feed.py", "--base-url", BASE_URL)

    files = [f"episodes/{a.slug}/{n}" for n in ("episode.mp3", "episode.vtt", "script.html", "meta.json")
             if (ep / n).exists()]
    run("git", "add", *files, "feed.xml", "index.html")
    run("git", "commit", "-m",
        f"Add episode: {a.title}\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>")
    run("git", "push")

    url = f"{BASE_URL}/episodes/{a.slug}/episode.mp3"
    for _ in range(36):
        try:
            req = urllib.request.Request(url, method="HEAD")
            if urllib.request.urlopen(req, timeout=10).status == 200:
                print(f"live: {url}")
                print(f"feed: {BASE_URL}/feed.xml")
                return
        except Exception:
            pass
        time.sleep(10)
    print("pushed, but Pages has not served the MP3 yet; check again in a few minutes")


if __name__ == "__main__":
    main()
