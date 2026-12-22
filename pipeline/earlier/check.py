"""check.py RESULT.json -> checks every item: is `old` an exact substring of our transcription of pradhan_page (or a neighbour)?"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); from common import P
d = json.load(open(sys.argv[1])); bad = 0
for i, it in enumerate(d.get("items", [])):
    o, p = it.get("old"), it.get("pradhan_page")
    if not o: print(f"#{i} p.{p} no old: {it.get('comment','')[:80]}"); bad += 1; continue
    hits = [q for q in (p, (p or 0) - 1, (p or 0) + 1) if q in P and o in P[q]]
    n = P.get(p, "").count(o)
    if not hits: print(f"#{i} p.{p} NOT FOUND: {o!r}"); bad += 1
    elif hits[0] != p: print(f"#{i} p.{p} found on p.{hits[0]} instead: {o!r}"); bad += 1
    elif n > 1: print(f"#{i} p.{p} ambiguous ({n}x): {o!r}"); bad += 1
print(f"{len(d.get('items', []))} items, {bad} to fix")
