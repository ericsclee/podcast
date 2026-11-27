#!/usr/bin/env python3
"""Extract text from a paper PDF.

Usage:
  uv run --with pypdf python -I tools/extract_pdf.py paper/NAME.pdf work/paper.txt
"""
import sys

import pypdf

src, out = sys.argv[1], sys.argv[2]
reader = pypdf.PdfReader(src)
text = "\n\n=====PAGE=====\n".join(p.extract_text() or "" for p in reader.pages)
open(out, "w").write(text)
print(f"{len(reader.pages)} pages, {len(text.split())} words -> {out}")
