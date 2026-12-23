"""Layout markers for the edition stream: kārikā spans (bold verse blocks), paragraph breaks,
and anchors of the DharmaNexus bhāṣya segments (SA_T07_vakobhau) that carry the Tibetan/Chinese alignment.

Input stream items: ("pb", page) | ("text", s) | (kind, obj, base, inner) for kind in app/ej/corr.
Output adds: ("vs", True/False) verse on/off, ("br",) paragraph break, ("seg", k) segment anchor.
"""
import json, os, re, unicodedata, edlib
from rapidfuzz import fuzz

H = os.path.expanduser("~")
SEGDIR = f"{H}/data/akbh-emend/anchors"   # DharmaNexus segments as of 2026-12-22 (3e688853): the anchors are found in this text, not in the edition text DharmaNexus now carries
LET = set("aāiīuūṛṝḷḹeokgcjṭḍtdpbyrlvśṣshṃṅñṇnmḥ")

def norm_map(s):
    out, idx = [], []
    for i, c in enumerate(s):
        c = c.lower()
        if c not in LET: continue
        if c in "ṃṅñṇnm": c = "M"
        if c == "ḥ": continue
        c = {"d": "t", "g": "k", "b": "p", "j": "c", "ḍ": "ṭ", "ś": "s"}.get(c, c)
        out.append(c); idx.append(i)
    return "".join(out), idx
def norm(s): return norm_map(unicodedata.normalize("NFC", s))[0]

def running(stream):
    """concatenate the running text and remember where each item sits"""
    parts, pos, spans = [], 0, []
    for it in stream:
        if it[0] == "text": s = it[1]
        elif it[0] in ("app", "ej", "corr", "note"): s = it[2]
        else: s = ""
        spans.append((pos, pos + len(s))); parts.append(s); pos += len(s)
    return "".join(parts), spans

def find_seq(R, ridx, queries, window, minscore, minlen):
    """monotone placement of normalized queries in R: longest increasing chain of exact hits,
    then fuzzy search for the rest between their placed neighbours. Returns (k, start, end) in original coords."""
    import bisect
    Q = [(k, q) for k, q in queries if len(q) >= minlen]
    seq = []  # (query idx, pos), each query's hits in decreasing pos so LIS takes at most one per query
    for i, (k, q) in enumerate(Q):
        hits, j = [], R.find(q)
        while j >= 0 and len(hits) < 50: hits.append(j); j = R.find(q, j + 1)
        if 0 < len(hits) <= 50: seq += [(i, h) for h in sorted(hits, reverse=True)]
    tails, tidx, prev = [], [], [None] * len(seq)
    for n, (i, h) in enumerate(seq):
        t = bisect.bisect_left(tails, h)
        if t == len(tails): tails.append(h); tidx.append(n)
        else: tails[t] = h; tidx[t] = n
        prev[n] = tidx[t - 1] if t else None
    chain, n = [], tidx[-1] if tidx else None
    while n is not None: chain.append(seq[n]); n = prev[n]
    placed = {i: (h, h + len(Q[i][1])) for i, h in chain}
    # fuzzy between neighbours
    idxs = sorted(placed)
    for i, (k, q) in enumerate(Q):
        if i in placed: continue
        lo = max([placed[j][1] for j in idxs if j < i] or [0]); hi = min([placed[j][0] for j in idxs if j > i] or [len(R)])
        if hi - lo > window: hi = lo + window
        win = R[lo:hi]
        if len(win) < len(q) * 0.8: continue
        k = max(1, int(len(q) * (100 - minscore) / 100))
        r = edlib.align(q, win, mode="HW", task="locations", k=k)
        if r["editDistance"] < 0 or not r["locations"]: continue
        st, en = r["locations"][0]
        placed[i] = (lo + st, lo + en + 1); idxs = sorted(placed)
    return [(Q[i][0], ridx[s], ridx[min(e, len(ridx)) - 1] + 1) for i, (s, e) in sorted(placed.items())]

def karika_halves():
    S = json.load(open(f"{SEGDIR}/SA_T07_vakobhk.json"))
    out = []
    for s in S:
        t = s["original"]
        if "/" not in t: continue
        t = re.sub(r"//\s*VAkK_[\d.]+\s*//", "", t).replace("/", " ")
        words = t.split()
        if len(words) >= 4:  # two pādas, searched separately so that a commentary between them does not hurt
            n = norm(" ".join(words)); half = len(n) // 2
            acc, cut = 0, len(words) // 2
            for i, w in enumerate(words):
                acc += len(norm(w))
                if acc >= half: cut = i + 1; break
            out.append((s["segmentnr"] + "a", norm(" ".join(words[:cut]))))
            out.append((s["segmentnr"] + "b", norm(" ".join(words[cut:]))))
        else: out.append((s["segmentnr"], norm(t)))
    return out

def verse_segments():
    """bhāṣya segment numbers whose text is (almost) only a kārikā line"""
    U = json.load(open(f"{SEGDIR}/SA_T07_vakobhau.json")); K = json.load(open(f"{SEGDIR}/SA_T07_vakobhk.json"))
    un = [norm(re.sub(r"//\s*\d+\s*//", "", u["original"])) for u in U]
    out, u = {}, 0
    for kk in K:
        t = kk["original"]
        if "/" not in t: continue
        q = norm(re.sub(r"//\s*VAkK_[\d.]+\s*//", "", t))
        if len(q) < 12: continue
        for j in range(u, min(len(un), u + 300)):
            if len(un[j]) <= 1.5 * len(q) + 6 and fuzz.partial_ratio(q, un[j]) >= 86 and fuzz.partial_ratio(un[j], q) >= 80:
                out[j] = len(q); u = j + 1; break
    return out

def bhasya_segments():
    S = json.load(open(f"{SEGDIR}/SA_T07_vakobhau.json"))
    return [(int(s["segmentnr"].split(":")[1]), norm(s["original"])[:30]) for s in S]

def annotate(stream, ch1_upto):
    """ch1_upto: index in stream of the first item that is no longer chapter 1 (the e-text uses newlines for paragraphs)"""
    T, spans = running(stream)
    R, ridx = norm_map(T)
    verses = find_seq(R, ridx, karika_halves(), window=6000, minscore=82, minlen=10)
    segs = find_seq(R, ridx, bhasya_segments(), window=2500, minscore=84, minlen=8)
    VS = verse_segments() if os.environ.get("VERSE_SEGS") else {}; sp = sorted((a, k) for k, a, _ in segs)
    import bisect
    for n, (a, k) in enumerate(sp):
        if k in VS:
            nxt = sp[n + 1][0] if n + 1 < len(sp) else len(T)
            fa = bisect.bisect_left(ridx, a); fb = min(len(ridx) - 1, fa + VS[k] - 1)
            b = min(nxt, ridx[fb] + 1)
            if b > a: verses.append((f"seg{k}", a, b))
    # union of overlapping verse spans
    verses.sort(key=lambda v: v[1]); U = []
    for k, a, b in verses:
        if U and a <= U[-1][2]: U[-1] = (U[-1][0], U[-1][1], max(U[-1][2], b))
        else: U.append((k, a, b))
    verses = U
    # verse spans: merge pādas that are separated only by punctuation / numbering
    vs = []
    for _, a, b in verses:
        if vs and re.fullmatch(r"[\s/|0-9.,;'’“”\"-]*", T[vs[-1][1]:a] or ""): vs[-1][1] = b
        else: vs.append([a, b])
    isl = lambda c: c.isalpha() or c in "\u0304\u0323\u0331\u0325\u0303\u0307'’"
    for v in vs:  # whole words only
        while v[0] > 0 and isl(T[v[0] - 1]): v[0] -= 1
        while v[1] < len(T) and isl(T[v[1]]): v[1] += 1
    vs2 = []
    for v in vs:
        if vs2 and v[0] <= vs2[-1][1] + 3 and re.fullmatch(r"[\s/|0-9.,;]*", T[vs2[-1][1]:v[0]] or ""): vs2[-1][1] = max(vs2[-1][1], v[1])
        else: vs2.append(v)
    vs = vs2
    for v in vs:  # extend over a closing daṇḍa and verse number
        m = re.match(r"\s*/+\s*\d*\s*/*", T[v[1]:v[1] + 14])
        if m: v[1] += m.end()
    in_verse = lambda o: any(a <= o < b for a, b in vs)
    # segment anchors: start of the word; inside a verse -> verse start
    seg_pos = {}
    for k, a, _ in segs:
        o = a
        while o > 0 and (T[o - 1].isalpha() or T[o - 1] in "\u0304\u0323\u0331\u0325"): o -= 1
        for va, vb in vs:
            if va <= o < vb: o = va
        seg_pos.setdefault(o, k)
    # paragraph breaks
    br = set()
    ch1_end_pos = spans[ch1_upto][0] if ch1_upto < len(spans) else len(T)
    for m in re.finditer(r"\n", T[:ch1_end_pos]): br.add(m.end())
    for m in re.finditer(r"//\s*(\d+\s*//)?\s*", T):
        if m.start() >= ch1_end_pos and not in_verse(m.start()): br.add(m.end())
    for a, b in vs: br.discard(a); br.discard(b)
    cuts = set(seg_pos) | br | {a for a, _ in vs} | {b for _, b in vs}
    # rebuild
    out = []
    verse_on = False
    def marks(o, before_text=True):
        nonlocal verse_on
        res = []
        for a, b in vs:
            if b == o and verse_on: res.append(("vs", False)); verse_on = False
        if o in br: res.append(("br",))
        if o in seg_pos: res.append(("seg", seg_pos[o]))
        for a, b in vs:
            if a == o and not verse_on: res.append(("vs", True)); verse_on = True
        return res
    for it, (a, b) in zip(stream, spans):
        if it[0] == "text":
            s = it[1]
            pts = sorted(c for c in cuts if a <= c < b)
            last = a
            for c in pts:
                if c > last: out.append(("text", s[last - a:c - a]))
                out.extend(marks(c)); last = c
            if b > last: out.append(("text", s[last - a:]))
        elif it[0] in ("app", "ej", "corr", "note"):
            out.extend(marks(a))
            out.append(it)
            inner = [c for c in cuts if a < c < b]  # verse ends inside an app: close after it
            for c in inner:
                if any(vb == c for _, vb in vs) and verse_on: out.append(("vs", False)); verse_on = False
        else:
            out.append(it)
    if verse_on: out.append(("vs", False))
    # newlines inside chapter-1 text are paragraph markers now; elsewhere page joins
    clean = []
    for it in out:
        if it[0] == "text": clean.append(("text", it[1].replace("\n", " ")))
        else: clean.append(it)
    stats = {"verse_segments": len(VS), "verse_spans": len(verses), "verse_blocks": len(vs), "segments": len(segs)}
    return clean, stats
