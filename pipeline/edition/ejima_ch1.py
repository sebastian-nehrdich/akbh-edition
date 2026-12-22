"""Chapter 1 on the basis of Ejima 1989 (Ej), compared through an e-text of his edition.

Ejima's text is the running text. Every substantive place where it differs from Pradhan becomes an
apparatus entry of kind "ej" (lemma Ej, rejected reading Pr). Sandhi, orthography and punctuation
differences are not recorded. The agents' proposals are sorted into three groups:
  agree: Ej already has the proposed reading -> the agents' evidence is attached to the Ej entry
  alt:   Ej changes the same place differently -> Ej stands, the agents' reading goes into the apparatus
  apply: Ej keeps Pradhan's reading -> the agents' reading goes into the text, with Ej and Pr rejected
"""
import re, bisect, difflib, unicodedata, os

ETEXT = os.path.expanduser("~/data/akbh-emend/bench/ejima_ch1_etext.txt")
LET = set("aāiīuūṛṝḷḹeokgcjṭḍtdpbyrlvśṣshṃṅñṇnmḥ")

def fold_map(s):
    out, idx = [], []
    for i, c in enumerate(s):
        c = c.lower()
        if c not in LET: continue
        if c in "ṃṅñṇnm": c = "M"
        if c == "ḥ": continue
        out.append(c); idx.append(i)
    return "".join(out), idx
def fold(s): return fold_map(unicodedata.normalize("NFC", s))[0]

def ortho(x):
    x = re.sub(r"r([kgcjṭḍtdpbmyvśṣsn])\1", r"r\1", x)
    x = x.replace("cch", "ch").replace("tś", "ch").replace("cś", "ch").replace("kch", "ch").replace("tch", "ch")
    x = re.sub(r"([kgcjṭḍtdpbmyvsn])\1(?=[yvr])", r"\1", x)
    x = x.replace("ś", "s")
    return x.translate(str.maketrans("dgbjḍ", "tkpcṭ"))

SANDHI = set()
for pr in ("t:,t:d,a:,i:y,e:a,s:,t:M,:s,d:t,:r,y:i,c:,ā:a,ā:,o:a,d:,y:,a:ā,r:,a:o,:M,āu:o,M:,tś:cch,:c,aa:ā,ii:ī,au:o,aa:o,ā:aa,:a,k:g,ai:e,i:,u:v,v:u,"
           "ī:i,ī:ii,e:,o:,:y,:v,u:,ū:uu,uu:ū,:t,:d,M:t,M:d,t:c,c:t,t:l,l:t,t:j,j:t,s:r,r:s,s:ś,ś:s,ś:,:ś,:ṣ,ṣ:,o:ā,ā:o,e:ā,ā:e,a:e,ai:ā,ā:ai,o:au,au:ā,ā:au,"
           "t:n,n:t,d:n,M:n,n:M,:i,a:y,y:a,i:e,e:i").split(","):
    x, y = pr.split(":"); SANDHI.add((x.replace("n", "M"), y.replace("n", "M")))

def load_etext_ch1():
    H = unicodedata.normalize("NFC", open(ETEXT).read())
    a = H.index("ācāryavasubandhuviracitam"); b = H.index("prathamaṃ kośasthānaṃ samāptam iti//") + len("prathamaṃ kośasthānaṃ samāptam iti//")
    return H[a:b]

def align(bf, hf):
    ops, bi, hi, BLK = [], 0, 0, 4000
    while bi < len(bf):
        b1 = min(len(bf), bi + BLK); h1 = min(len(hf), hi + int((b1 - bi) * 1.15) + 400)
        sm = difflib.SequenceMatcher(None, bf[bi:b1], hf[hi:h1], autojunk=False)
        blocks = sm.get_matching_blocks(); solid = [m for m in blocks if m.size >= 30]
        if b1 < len(bf) and solid: cut_b, cut_h = solid[-1].a + solid[-1].size, solid[-1].b + solid[-1].size
        else: cut_b, cut_h = b1 - bi, len(hf) - hi
        sm = difflib.SequenceMatcher(None, bf[bi:bi + cut_b], hf[hi:hi + cut_h], autojunk=False)
        for tag, a0, a1, c0, c1 in sm.get_opcodes(): ops.append((tag, bi + a0, bi + a1, hi + c0, hi + c1))
        bi += cut_b; hi += cut_h
        if cut_b == 0: break
    return ops

def build(G, PAGE_OFF, ch1_end, apps, page_at, print_check, jp_check):
    """G[0:ch1_end] is Pradhan ch. 1 (our transcription). Returns (stream, consumed_app_ids, n_ej, ejtext)."""
    B = G[:ch1_end]
    H = load_etext_ch1()
    bf, bidx = fold_map(B); hf, hidx = fold_map(H)
    ops = align(bf, hf)
    b2h = [0] * (len(bf) + 1); h2b = [0] * (len(hf) + 1)
    for tag, a0, a1, c0, c1 in ops:
        for k in range(a0, a1): b2h[k] = c0 + (k - a0 if tag == "equal" else 0)
        for k in range(c0, c1): h2b[k] = a0 + (k - c0 if tag == "equal" else 0)
    b2h[len(bf)] = len(hf); h2b[len(hf)] = len(bf)
    hb = lambda o: bisect.bisect_left(hidx, o)  # original e-text offset -> folded index
    bb = lambda o: bisect.bisect_left(bidx, o)

    def isword(c): return c.isalpha() or c in "\u0331\u0325\u0323\u0304\u0303\u0307"
    def expand(s, a, b):
        while a > 0 and isword(s[a - 1]): a -= 1
        while b < len(s) and isword(s[b]): b += 1
        return a, b
    def gap_has_break(s, idx, i):
        if i <= 0 or i >= len(idx): return True
        return bool(re.search(r"[^\w]|['\u2019]", s[idx[i - 1] + 1:idx[i]]))

    # ---- Ejima's departures from Pradhan ----
    raw = []
    for tag, a0, a1, c0, c1 in ops:
        if tag == "equal": continue
        if raw and a0 - raw[-1][1] <= 3: raw[-1] = [raw[-1][0], a1, raw[-1][2], c1]
        else: raw.append([a0, a1, c0, c1])
    ej = []
    for a0, a1, c0, c1 in raw:
        bseg, hseg = bf[a0:a1], hf[c0:c1]
        if not (bseg or hseg): continue
        # original spans, widened to whole words in the e-text
        hs = hidx[c0] if c0 < len(hidx) else len(H)
        he = hidx[c1 - 1] + 1 if c1 > c0 else hs
        if c1 == c0:  # pure omission in Ej: anchor on the neighbouring letters
            hs = hidx[max(0, c0 - 1)]; he = hidx[min(len(hidx) - 1, c0)] + 1
        hs, he = expand(H, hs, he)
        f0, f1 = hb(hs), hb(he)
        pa, pb_ = h2b[f0], h2b[f1] if f1 < len(hf) else len(bf)
        ps = bidx[pa] if pa < len(bidx) else len(B)
        pe = bidx[pb_ - 1] + 1 if pb_ > pa else ps
        if pe - ps > 3 * max(8, he - hs):  # runaway mapping: fall back to the letters of the diff itself
            ps = bidx[min(a0, len(bidx) - 1)]; pe = bidx[max(a0, a1 - 1)] + 1 if a1 > a0 else ps
        ctxb, ctxh = fold(B[ps:pe]), fold(H[hs:he])
        kind = "diff"
        if ortho(ctxb) == ortho(ctxh): kind = "ortho"
        elif (bseg, hseg) in SANDHI and (any(gap_has_break(B, bidx, i) for i in range(a0, max(a1, a0) + 1)) or
                                         any(gap_has_break(H, hidx, i) for i in range(c0, max(c1, c0) + 1))): kind = "sandhi"
        if kind != "diff": continue
        pg = page_at(ps)
        cb, ch_ = B[max(0, ps - 15):pe + 15], H[max(0, hs - 15):he + 15]
        if print_check(cb, ch_, pg) == "print-has-proposed" or jp_check(cb, ch_) == "proposed":
            continue  # our transcription was wrong; Ej agrees with Pradhan's print
        ej.append({"hs": hs, "he": he, "ps": ps, "pe": pe, "page": pg})
    # merge overlapping / touching entries
    ej.sort(key=lambda e: e["hs"]); M = []
    for e in ej:
        if M and e["hs"] <= M[-1]["he"] + 1:
            M[-1]["he"] = max(M[-1]["he"], e["he"]); M[-1]["pe"] = max(M[-1]["pe"], e["pe"]); M[-1]["ps"] = min(M[-1]["ps"], e["ps"])
        else: M.append(dict(e))
    ej = M
    for k, e in enumerate(ej, 1):
        e["id"] = f"ej{e['page']:03d}-{k:03d}"; e["lem"] = H[e["hs"]:e["he"]]; e["pr"] = B[e["ps"]:e["pe"]]; e["agents"] = []

    # ---- the agents' proposals in ch. 1 ----
    applied, consumed = [], set()
    def pn(s): return re.sub(r"\s+", "", re.sub(r"[|।]", "/", s)).replace("//", "/")
    for p in apps:
        a, b = p["span"][0], p["span"][1]
        if b > ch1_end: continue
        fa, fb = bb(a), bb(b)
        if fb <= fa: continue
        h0 = min(b2h[fa], len(hidx) - 1); h1 = min(max(b2h[fb - 1] + 1, h0 + 1), len(hidx))
        hs, he = hidx[h0], hidx[h1 - 1] + 1
        hseg, fp, fq = hf[h0:h1], fold(p.get("pradhan", "")), fold(p.get("proposed", ""))
        if fq != fp and len(fq) >= 6 and ortho(hseg) != ortho(fq):
            w0 = max(0, h0 - 60); j = hf.find(fq, w0, h1 + 60 + len(fq))
            if j >= 0:  # Ej already reads the proposal a little wider than our span: widen to it
                h0, h1 = j, j + len(fq); hs, he = hidx[h0], hidx[h1 - 1] + 1; hseg = hf[h0:h1]
        over = [e for e in ej if e["hs"] < he and hs < e["he"]]
        if fp == fq:  # punctuation proposal
            ws, we = expand(H, hs, he)
            while ws > 0 and not isword(H[ws - 1]) and H[ws - 1] != "\n": ws -= 1
            while we < len(H) and not isword(H[we]) and H[we] != "\n": we += 1
            agree = pn(H[ws:we]).strip("/") == pn(p["proposed"]).strip("/") or pn(p["proposed"]).replace("/", "") != "" and pn(p["proposed"]) in pn(H[max(0, ws - 3):we + 3])
            rel = "agree" if agree else "alt"
        elif ortho(hseg) == ortho(fq) or (over and any(ortho(fold(e["lem"])).find(ortho(fq)) >= 0 for e in over)): rel = "agree"
        elif ortho(fq) in ortho(hf[max(0, h0 - 60):h1 + 60]) and len(fq) >= 6: rel = "agree"  # Ej already reads it (e.g. a phrase Pradhan lost)
        elif over: rel = "alt"
        elif ortho(hseg) == ortho(fp): rel = "apply"
        else: rel = "alt"
        consumed.add(p["id"])
        if rel == "apply":
            applied.append({"p": p, "hs": hs, "he": he, "page": p["page"]}); continue
        if over: target = over[0]
        else:
            ws, we = expand(H, hs, he); ps_, pe_ = expand(B, a, b)
            target = {"hs": ws, "he": we, "ps": ps_, "pe": pe_, "page": p["page"], "lem": H[ws:we], "pr": B[ps_:pe_], "agents": [],
                      "id": f"ej{p['page']:03d}-a{len(ej) + 1:03d}", "only_agents": True}
            ej.append(target)
        target["agents"].append({"rel": rel, "p": p})
    ej.sort(key=lambda e: e["hs"])
    # applied proposals must not overlap Ej entries (guaranteed above) or each other
    applied.sort(key=lambda x: x["hs"]); keep = []
    for x in applied:
        if keep and x["hs"] < keep[-1]["he"]: continue
        keep.append(x)
    applied = keep

    # ---- Pradhan's page breaks inside the e-text ----
    pbs = []
    for pg in sorted(PAGE_OFF):
        o = PAGE_OFF[pg]
        if o >= ch1_end: break
        fi = bb(o)
        h = hidx[b2h[fi]] if fi < len(bf) and b2h[fi] < len(hidx) else len(H)
        if pg == 1: h = 0
        while h > 0 and isword(H[h - 1]): h -= 1  # never split a word
        pbs.append((h, pg))
    # ---- stream ----
    ev = [(e["hs"], e["he"], "ej", e) for e in ej] + [(x["hs"], x["he"], "app", x) for x in applied]
    ev.sort(key=lambda t: t[0])
    clean, last = [], -1
    for t in ev:
        if t[0] < last: continue
        clean.append(t); last = t[1]
    cuts = sorted(set([h for h, _ in pbs] + [t[0] for t in clean] + [t[1] for t in clean] + [len(H)]))
    pbmap = {}
    for h, pg in pbs: pbmap.setdefault(h, []).append(pg)
    evmap = {t[0]: t for t in clean}
    stream, pos = [], 0
    while pos < len(H):
        for pg in pbmap.get(pos, []): stream.append(("pb", pg))
        if pos in evmap:
            s, e, kind, x = evmap[pos]
            inner = [pg for h, pg in pbs if s < h < e]
            if kind == "ej": stream.append(("ej", x, H[s:e], inner))
            else:
                x["p"]["ej_base"] = H[s:e]
                stream.append(("app", x["p"], H[s:e], inner))
            pos = e; continue
        nxt = min([c for c in cuts if c > pos] or [len(H)])
        stream.append(("text", H[pos:nxt])); pos = nxt
    return stream, consumed, ej, applied
