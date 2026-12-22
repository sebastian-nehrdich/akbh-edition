"""pr.py PAGE  -> our IAST transcription of Pradhan 1967 page PAGE, and Pradhan's printed lines (Devanagari OCR, numbered) for line references.
The Devanagari OCR was made from a copy with pencil corrections, so a few words may show the pencil, not the print."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__)); from common import P, H
n = int(sys.argv[1])
print(f"=== Pradhan 1967 p. {n}: our IAST transcription (the text the emendations apply to) ===\n{P.get(n, '(no such page)')}\n")
f = f"{H}/data/akbh-pradhan-ocr/pages1967full_flash38/p{n:03d}.txt"
if os.path.exists(f):
    print("=== printed lines (Devanagari OCR; line 1 = first text line under the running head) ===")
    lines = [l for l in open(f).read().split("\n") if l.strip()]
    for i, l in enumerate(lines): print(f"{i:2d}  {l}")
