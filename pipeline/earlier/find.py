"""find.py "iast words" [--near PAGE] [--n 6]  -> best fuzzy matches in our Pradhan transcription: page, offset, context.
Folding ignores diacritic-less OCR (s/ś/ṣ, nasals, visarga, spaces, punctuation), so 'kasmad' also finds 'kasmād'."""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(__file__)); from common import P, fold_map
from rapidfuzz import fuzz
ap = argparse.ArgumentParser(); ap.add_argument("q"); ap.add_argument("--near", type=int); ap.add_argument("--n", type=int, default=6); a = ap.parse_args()
q = fold_map(a.q)[0]
if len(q) < 4: sys.exit("query too short")
pages = sorted(P) if not a.near else [p for p in sorted(P) if abs(p - a.near) <= 12]
hits = []
for p in pages:
    t = P[p]; f, idx = fold_map(t)
    j = f.find(q)
    while j >= 0:
        hits.append((100, p, idx[j], idx[min(j + len(q), len(idx)) - 1] + 1)); j = f.find(q, j + 1)
    if not any(h[1] == p for h in hits) and len(f) >= len(q):
        al = fuzz.partial_ratio_alignment(q, f)
        if al and al.score >= 75: hits.append((al.score, p, idx[al.dest_start], idx[max(al.dest_start, al.dest_end - 1)] + 1))
hits.sort(key=lambda h: (-h[0], abs(h[1] - (a.near or h[1]))))
for sc, p, s, e in hits[:a.n]:
    t = P[p]; print(f"p.{p} score {sc:.0f} offset {s}: …{t[max(0, s - 80):s]}【{t[s:e]}】{t[e:e + 80]}…")
if not hits: print("no match")
