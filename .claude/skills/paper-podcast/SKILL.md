---
name: paper-podcast
description: Turn an academic paper (PDF in paper/) into a 10-15 minute single-narrator podcast episode, render it locally with Kokoro TTS, and publish it to the user's private-ish GitHub Pages podcast feed for Apple Podcasts. Use when the user asks to make, render, or publish a podcast episode, audio summary, or briefing from a paper.
---

# Paper to podcast episode

Project root: `/Users/ericsclee/Claude/podcast`. Feed: `https://ericsclee.github.io/podcast/feed.xml`.
Run all commands from the project root.

## Workflow

1. **Find the paper.** Use the PDF the user names; otherwise the newest PDF in `paper/`. Pick a slug like `firstauthor-year-keyword` (lowercase, hyphens), e.g. `gupta-2024-pe-nursing`. Episode folder: `episodes/<slug>/`.

2. **Extract text.**
   `uv run --with pypdf python -I tools/extract_pdf.py "paper/NAME.pdf" work/paper.txt`
   Then read the whole text with the Read tool in chunks (the file is long). Read the introduction, institutional background, empirical strategy, main results, mechanisms, and conclusion. Do not rely on the abstract alone. Check every number against the text.

3. **Write `episodes/<slug>/script.txt`** following the style guide below. Plain paragraphs separated by blank lines (the TTS tool pauses between paragraphs).

4. **Render.**
   `uv run --with kokoro-onnx --with soundfile --with numpy python tools/tts.py episodes/<slug>/script.txt episodes/<slug>/episode.mp3`
   Default voice `af_heart`, normal speed. Takes about a minute. It also writes a timed transcript `episodes/<slug>/episode.vtt` next to the MP3; `publish.py` commits it and the feed links it so Apple Podcasts shows a synced transcript. Never edit the VTT by hand; fix the script and re-render. Target 10-15 minutes; a little over is fine. Do not speed up the audio to fit. If it is far outside the range, edit the script. If `models/` is missing, ask before re-downloading `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the `thewh1teagle/kokoro-onnx` `model-files-v1.0` release.

5. **Send the MP3 to the user** with SendUserFile and wait for their feedback. They iterate on the script. When revising, keep older drafts as `script-v1.txt` and `episode-v1.mp3` (both are gitignored, so they stay local) and re-render.

6. **Publish only after the user says to.** The repo is public, so publishing is outward-facing.
   `uv run --with mutagen python tools/publish.py <slug> --title "..." --description "..."`
   Title: short, e.g. "Private Equity in Nursing Homes (Gupta, Howell, Yannelis & Gupta, 2024)". Description: one or two sentences. The script writes `meta.json`, rebuilds `feed.xml`, commits, pushes, and waits for Pages. Then tell the user to pull down on the show in Apple Podcasts to refresh.

Never commit `paper/`, `models/`, `work/`, or script drafts (already in `.gitignore`).

## Audience and style (from the user's feedback)

Think of it as the **first 10-15 minutes of a seminar**, before going into the weeds. Audience: a strong PhD student in an economics-related field who may not know this literature.

- **Language: simple and not verbose.** Short sentences, plain words. No jargon the audience would not use in conversation.
- **Content focus.** Spend the most time on:
  - the question and why it matters
  - the setting and institutional facts that drive the economics
  - the economic rationale and the mechanisms the authors have in mind
  - the main results and the evidence on mechanisms
- **Literature: holistic, by theme, not by author.** Four or so strands: what has been done in general, what the findings tend to be, and what gap this paper fills. Avoid lists of names and years.
- **Empirical design: light touch.** Say what they use (for example difference-in-differences, and if so staggered or stacked; instrumental variable; regression discontinuity) and what the authors claim about why it is valid. Do not walk through robustness checks or how alternatives are ruled out. Do not explain textbook methods.
- **No critique** of the paper by the narrator. Report the authors' own caveats only when they bear on interpretation.
- Single narrator, no "host" banter. Open by naming the paper, authors, and venue and year, with a one-line roadmap. Close with the authors' takeaway and "Thanks for listening."

## Pure theory / model papers (user's format)

For papers whose main contribution is a model (no empirical design), replace the empirical-design and results parts with this structure. Same audience, same simple language, still about 11-15 minutes:

1. **Motivation.** Why the authors write this model and why it matters: the puzzle, fact, or gap in the literature it addresses.
2. **Key assumptions.** The few assumptions that drive the results, in words, and why they are reasonable or what they stand in for.
3. **Rough sketch of the set-up.** Who the economic agents are, what each wants, what problem each solves, what constraints they face, what hurts them in this economy, and what frictions exist. Do NOT recite equations or notation. Describe the economy as a story.
4. **Key results.** The main propositions or findings, stated in words with the economic intuition for why they hold.
5. **Extensions: light touch.** Mention extensions only briefly, one line each at most, and only if they matter for the takeaways. No detailed treatment.
6. **Wrap up with the authors' key takeaways**, as for empirical papers, then "Thanks for listening."

Literature is still covered holistically by theme, not by author name. Still no narrator critique.

## Writing for text-to-speech

- Spell out numbers and units in words ("seventy-five percent", "two thousand four", "five hundred fifteen dollars").
- Avoid acronyms the voice will mangle. Say "private equity", "instrumental variable", "ordinary least squares" or "the simple comparison". Hyphenate or spell oddly pronounced terms.
- No tables, equations, parentheses, or citations in running text. Rephrase.
- Roughly 1,700-2,200 words gives 11-15 minutes at the default pace (about 155 words per minute).
- Check proper names that the voice may mispronounce after rendering; if the user flags one, respell it phonetically in the script.
