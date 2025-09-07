#!/usr/bin/env python3
# chunk_chapters.py
import os, sys, math, pathlib

IN = pathlib.Path(sys.argv[1])  # папка с txt главами
OUT = pathlib.Path(sys.argv[2]) # куда писать chunk'и
chunk_size = int(sys.argv[3]) if len(sys.argv)>3 else 4500

OUT.mkdir(parents=True, exist_ok=True)

for p in sorted(IN.glob("*.txt")):
    text = p.read_text(encoding="utf-8").strip()
    if not text:
        continue
    parts = [ text[i:i+chunk_size] for i in range(0, len(text), chunk_size) ]
    base = p.stem
    for idx, part in enumerate(parts, 1):
        fname = OUT / f"{base}__{idx:03d}.txt"
        fname.write_text(part, encoding="utf-8")
    print(f"{p.name} -> {len(parts)} chunks")
