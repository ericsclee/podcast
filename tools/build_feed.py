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


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font: 18px/1.6 -apple-system, system-ui, sans-serif; max-width: 40rem;
       margin: 0 auto; padding: 1.5rem 16px 4rem; }}
h1 {{ font-size: 1.4rem; line-height: 1.3; }}
p.note {{ opacity: .7; font-size: .9rem; }}
</style></head><body>
<h1>{title}</h1>
<p class="note">Narration script, as spoken in the episode.</p>
{body}
</body></html>
"""


HOME = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Paper Briefings</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font: 18px/1.6 -apple-system, system-ui, sans-serif; max-width: 40rem;
       margin: 0 auto; padding: 2rem 16px 4rem; }}
h1 {{ font-size: 1.8rem; margin-bottom: .2rem; }}
h2 {{ font-size: 1.2rem; margin-top: 2.5rem; }}
ul {{ list-style: none; padding: 0; }}
li {{ margin: 0 0 1.8rem; }}
li p {{ margin: .3rem 0; }}
.date {{ display: block; opacity: .65; font-size: .85rem; }}
.links {{ font-size: .95rem; }}
</style></head><body>
<h1>Paper Briefings</h1>
<p>Hi, I'm Eric Lee, a PhD student in finance. This is my AI-powered podcast to quickly listen to summaries of academic papers that I am interested in.</p>
<h2>Episodes</h2>
<ul>
{episodes}
</ul>
<p class="links"><a href="feed.xml">RSS feed</a></p>
</body></html>
"""


def write_script_page(ep_dir, meta):
    paras = [p.strip() for p in (ep_dir / "script.txt").read_text().split("\n\n") if p.strip()]
    body = "\n".join(f"<p>{escape(p)}</p>" for p in paras)
    out = ep_dir / "script.html"
    out.write_text(PAGE.format(title=escape(meta["title"]), body=body))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    base = ap.parse_args().base_url.rstrip("/")

    items, rows = [], []
    for meta_path in sorted((ROOT / "episodes").glob("*/meta.json")):
        mp3 = meta_path.parent / "episode.mp3"
        if not mp3.exists():
            continue
        meta = json.loads(meta_path.read_text())
        slug = meta_path.parent.name
        dt = datetime.fromisoformat(meta["date"])
        secs = int(MP3(mp3).info.length)
        url = f"{base}/episodes/{slug}/episode.mp3"
        notes_text = meta["description"]
        notes_html = f"<p>{escape(meta['description'])}</p>"
        script_txt = meta_path.parent / "script.txt"
        if script_txt.exists():
            write_script_page(meta_path.parent, meta)  # script.txt is local-only; page is committed
        has_page = (meta_path.parent / "script.html").exists()
        if has_page:
            link = f"{base}/episodes/{slug}/script.html"
            notes_text += f"\n\nRead the script: {link}"
            notes_html += f'<p><a href="{link}">Read the script</a></p>'
        rows.append((dt, meta, slug, has_page))
        transcript = ""
        if (meta_path.parent / "episode.vtt").exists():
            transcript = (f'\n      <podcast:transcript url="{base}/episodes/{slug}/episode.vtt" '
                          f'type="text/vtt" language="en"/>')
        items.append((dt, f"""    <item>
      <title>{escape(meta['title'])}</title>
      <description>{escape(notes_text)}</description>
      <content:encoded><![CDATA[{notes_html}]]></content:encoded>
      <pubDate>{format_datetime(dt)}</pubDate>
      <guid isPermaLink="false">{escape(slug)}</guid>
      <enclosure url="{url}" length="{mp3.stat().st_size}" type="audio/mpeg"/>
      <itunes:duration>{secs}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>{transcript}
    </item>"""))
    items.sort(key=lambda x: x[0], reverse=True)

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:podcast="https://podcastindex.org/namespace/1.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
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

    rows.sort(key=lambda r: r[0], reverse=True)
    lis = []
    for dt, meta, slug, has_script in rows:
        links = [f'<a href="episodes/{slug}/episode.mp3">Listen</a>']
        if has_script:
            links.append(f'<a href="episodes/{slug}/script.html">Read the script</a>')
        lis.append(
            f"<li><strong>{escape(meta['title'])}</strong>"
            f"<span class=\"date\">{dt.strftime('%B %-d, %Y')}</span>"
            f"<p>{escape(meta['description'])}</p>"
            f"<p class=\"links\">{' · '.join(links)}</p></li>"
        )
    (ROOT / "index.html").write_text(HOME.format(episodes="\n".join(lis)))
    print(f"wrote feed.xml and index.html with {len(items)} episode(s)")


if __name__ == "__main__":
    main()
