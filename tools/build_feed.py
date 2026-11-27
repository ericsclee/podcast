#!/usr/bin/env python3
"""Build feed.xml from episodes/*/meta.json + episodes/*/episode.mp3.

Usage:
  uv run --with mutagen python tools/build_feed.py --base-url https://USER.github.io/REPO

Each episodes/<slug>/meta.json:
  {"title": "...", "description": "...", "date": "2026-11-27T12:00:00+00:00"}
"""
import argparse
import json
import pathlib
from datetime import datetime
from email.utils import format_datetime
from xml.sax.saxutils import escape

from mutagen.mp3 import MP3

ROOT = pathlib.Path(__file__).resolve().parent.parent

SHOW = {
    "title": "Paper Briefings",
    "description": "Short audio overviews of academic papers.",
    "author": "Paper Briefings",
    "language": "en-us",
    "category": "Education",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    base = ap.parse_args().base_url.rstrip("/")

    items = []
    for meta_path in sorted((ROOT / "episodes").glob("*/meta.json")):
        mp3 = meta_path.parent / "episode.mp3"
        if not mp3.exists():
            continue
        meta = json.loads(meta_path.read_text())
        slug = meta_path.parent.name
        dt = datetime.fromisoformat(meta["date"])
        secs = int(MP3(mp3).info.length)
        url = f"{base}/episodes/{slug}/episode.mp3"
        transcript = ""
        if (meta_path.parent / "episode.vtt").exists():
            transcript = (f'\n      <podcast:transcript url="{base}/episodes/{slug}/episode.vtt" '
                          f'type="text/vtt" language="en"/>')
        items.append((dt, f"""    <item>
      <title>{escape(meta['title'])}</title>
      <description>{escape(meta['description'])}</description>
      <pubDate>{format_datetime(dt)}</pubDate>
      <guid isPermaLink="false">{escape(slug)}</guid>
      <enclosure url="{url}" length="{mp3.stat().st_size}" type="audio/mpeg"/>
      <itunes:duration>{secs}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>{transcript}
    </item>"""))
    items.sort(key=lambda x: x[0], reverse=True)

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:podcast="https://podcastindex.org/namespace/1.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(SHOW['title'])}</title>
    <link>{base}/</link>
    <description>{escape(SHOW['description'])}</description>
    <language>{SHOW['language']}</language>
    <itunes:author>{escape(SHOW['author'])}</itunes:author>
    <itunes:image href="{base}/cover.png"/>
    <itunes:category text="{SHOW['category']}"/>
    <itunes:explicit>false</itunes:explicit>
    <itunes:type>episodic</itunes:type>
    <atom:link href="{base}/feed.xml" rel="self" type="application/rss+xml"/>
{chr(10).join(x[1] for x in items)}
  </channel>
</rss>
"""
    (ROOT / "feed.xml").write_text(xml)
    print(f"wrote feed.xml with {len(items)} episode(s)")


if __name__ == "__main__":
    main()
