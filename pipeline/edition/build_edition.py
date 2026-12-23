"""Build the AKBh edition: Pradhan 1967 base text + agent proposals as an apparatus.
Outputs: edition/akbh_pradhan_apparatus.tei.xml, site/data/ch{1..9}.json, site/crops/*.jpg, edition/placement.tsv
"""
import difflib, json, glob, os, re, unicodedata, html, datetime, collections
from rapidfuzz import fuzz
from PIL import Image
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from printcheck import check as print_check, jp_check

H = os.path.expanduser("~")
D = f"{H}/data/akbh-emend"
PAGES = {int(k): unicodedata.normalize("NFC", v) for k, v in json.load(open(f"{H}/data/akbh-pradhan-ocr/text1967/pages.json")).items()}
CH_START = [1, 38, 111, 192, 277, 327, 391, 432, 461]
CH_NAME = ["dhātunirdeśa", "indriyanirdeśa", "lokanirdeśa", "karmanirdeśa", "anuśayanirdeśa", "mārgapudgalanirdeśa", "jñānanirdeśa", "samāpattinirdeśa", "pudgalaviniścaya"]
def chapter_of(p): return max(i for i, s in enumerate(CH_START) if p >= s) + 1
CONF = {"certain": 3, "probable": 2, "possible": 1}
CERT = {"certain": "high", "probable": "medium", "possible": "low"}

LET = set("aāiīuūṛṝḷḹeoṃḥkgṅcjñṭḍṇtdnpbmyrlvśṣsh/")
def nmap(s):
    s = unicodedata.normalize("NFC", s).lower(); c, ix = [], []
    for i, ch in enumerate(s):
        if ch in LET: c.append(ch); ix.append(i)
    return "".join(c), ix
def letters(s): return nmap(s)[0].replace("/", "")

# ---------- global text ----------
G_parts, PAGE_OFF = [], {}
off = 0
for p in sorted(PAGES):
    PAGE_OFF[p] = off; G_parts.append(PAGES[p] + "\n"); off += len(PAGES[p]) + 1
G = "".join(G_parts)
def page_at(o): return max(p for p, s in PAGE_OFF.items() if s <= o)

# ---------- collect proposals ----------
def ms_refs_from_text(t):
    out = []
    for m in re.finditer(r"(\d)\.(\d+)\s*([ab])\b[^.;]{0,25}?\blines?\s*(\d+)", t or ""):
        out.append({"side": f"{m.group(1)}.{int(m.group(2))}{m.group(3)}", "line": int(m.group(4))})
    return out[:2]

props, tsus = [], []
for f in sorted(glob.glob(f"{D}/results/p*.json")):
    d = json.load(open(f)); ch = os.path.basename(f)[:-5]
    for k, p in enumerate(d.get("proposals", []), 1):
        p["id"] = f"{ch}-{k:02d}"; p["chunk"] = ch; props.append(p)
    for t in d.get("transcription_suspects", []): t["chunk"] = ch; tsus.append(t)
# chapter 6 pilot (same recipe, older output format)
for f in sorted(glob.glob(f"{H}/data/akbh-ch6-emend/results/c*.json")):
    d = json.load(open(f)); n = int(os.path.basename(f)[1:3]); a = 327 + 3 * (n - 1); ch = f"p{a:03d}-{min(a + 2, 391):03d}"
    for k, p in enumerate(d.get("proposals", []), 1):
        ev = p.get("evidence", {})
        p["id"] = f"{ch}-{k:02d}"; p["chunk"] = ch
        p.setdefault("ms_ref", ms_refs_from_text(ev.get("ms", "")))
        p.setdefault("witnesses", {})
        props.append(p)
    for t in d.get("transcription_suspects", []): t["chunk"] = ch; tsus.append(t)

# ---------- placement ----------
def locate(needle, page):
    nn, _ = nmap(needle)
    if len(nn) < 2: return None
    lo = PAGE_OFF.get(page - 1, PAGE_OFF.get(page, 0)); hi = PAGE_OFF.get(page + 2, len(G))
    W = G[lo:hi]; wn, wix = nmap(W)
    hits = [m.start() for m in re.finditer(re.escape(nn), wn)]
    if hits:
        pref = PAGE_OFF.get(page, lo) - lo
        s = min(hits, key=lambda h: abs(wix[h] - pref)); e = s + len(nn) - 1; score = 100
    else:
        al = fuzz.partial_ratio_alignment(nn, wn)
        if al is None or al.score < 86 or al.dest_end - al.dest_start < 0.7 * len(nn): return None
        s, e, score = al.dest_start, al.dest_end - 1, al.score
    a, b = lo + wix[s], lo + wix[e] + 1
    return a, b, score

placed, unplaced = [], []
for p in props:
    try: pg = int(p.get("page"))
    except Exception: pg = int(p["chunk"][1:4])
    p["page"] = pg
    loc = locate(p.get("pradhan", ""), pg)
    if loc: p["span"] = loc; placed.append(p)
    else: unplaced.append(p)
for p in placed:
    p["print"] = print_check(p.get("pradhan", ""), p.get("proposed", ""), p["page"])
    if p["print"] == "print-has-proposed" and jp_check(p.get("pradhan", ""), p.get("proposed", "")) == "pradhan": p["print"] = "ocr-disagree"
# overlap resolution: higher confidence first, then shorter
placed.sort(key=lambda p: (-CONF.get(p.get("confidence"), 0), p["span"][1] - p["span"][0]))
taken, apps, clash = [], [], []
for p in placed:
    a, b, _ = p["span"]
    if any(a < y and x < b for x, y in taken): clash.append(p); continue
    taken.append((a, b)); apps.append(p)
tfix = []  # proposals are never silently reclassified: the scanned copy carries pencil corrections
# transcription suspects
corrs = []
# every suspect was checked on Pradhan's printed page (tscheck/results); without that check nothing is applied
TSV = {}
for _f in glob.glob(f"{H}/data/akbh-emend/tscheck/results/c*.json"):
    for r in json.load(open(_f)): TSV[r["id"]] = r
for _f in sorted(glob.glob(f"{H}/data/akbh-emend/tscheck/results/*_recheck.json")):   # rechecks win (p. 282-283 had the wrong image)
    for r in json.load(open(_f)): TSV[r["id"]] = r
TSE = {(e["page"], e["pradhan"]): e["id"] for e in (json.load(open(f"{H}/data/akbh-emend/tscheck/entries.json")) if os.path.exists(f"{H}/data/akbh-emend/tscheck/entries.json") else [])}
TSST = collections.Counter()
tsus = [dict(t) for t in tsus]
for e in (json.load(open(f"{H}/data/akbh-emend/tscheck/entries.json")) if os.path.exists(f"{H}/data/akbh-emend/tscheck/entries.json") else []):
    if e["id"].startswith("h2-"): tsus.append({"page": e["page"], "base": e["pradhan"], "probably": "", "chunk": "comparison", "_id": e["id"]})
for t in tsus:
    try: _pg = int(t.get("page"))
    except Exception: continue
    r = TSV.get(t.get("_id") or TSE.get((_pg, t.get("base", ""))))
    if not r: TSST["not checked"] += 1; t["probably"] = ""; continue
    TSST[r["verdict"]] += 1
    t["probably"] = r.get("print", "") if r["verdict"] in ("print_has_proposed", "print_other") else ""
for t in tsus:
    base, prob = t.get("base", ""), t.get("probably", "")
    if not base or not prob: continue
    try: pg = int(t.get("page"))
    except Exception: continue
    if re.sub(r"\s", "", base) == re.sub(r"\s", "", prob): TSST["applied: no change (spacing only)"] += 1; continue
    i0 = -1
    for q in (pg, pg + 1, pg - 1):   # exact place first; the agents copied our transcription
        if q in PAGES and PAGES[q].count(base) == 1: i0 = PAGE_OFF[q] + PAGES[q].index(base); break
    if i0 >= 0: loc = (i0, i0 + len(base), 100)
    else: loc = locate(base, pg)
    if not loc or loc[2] < 100: TSST["applied: place not found"] += 1; continue
    a, b, _ = loc
    if any(a < y and x < b for x, y in taken): TSST["applied: overlaps an entry"] += 1; continue
    TSST["applied: corrected"] += 1
    taken.append((a, b)); corrs.append({"span": (a, b), "base": G[a:b], "probably": prob, "page": pg, "chunk": t["chunk"]})
# two OCRs of the printed pages (Argon and the MITRA OCR), voted word by word and checked on the print
# (~/data/akbh-pradhan-ocr/heal/final.json, made by heal/finalize.py): silent transcription fixes, never over an entry
HLST = collections.Counter(); HLMEET = []; HLSAME = []; HLEDGE = []
def _clash(u0, u1): return any(u0 < x[1] and x[0] < u1 for x in taken) or any(u0 < c["span"][1] and c["span"][0] < u1 for c in corrs)
def _add_edit(x0, x1, rep, pg):
    """one edit as a fix of its own: the whole word, else the smallest span; never over an entry or another fix"""
    w0, w1 = x0, x1
    while w0 > 0 and not G[w0 - 1].isspace(): w0 -= 1
    while w1 < len(G) and not G[w1].isspace(): w1 += 1
    if _clash(w0, w1):
        w0, w1 = x0, x1
        if w0 == w1:
            if not _clash(w0 - 1, w1): w0 -= 1
            elif not _clash(w0, w1 + 1): w1 += 1
        if w0 == w1 or _clash(w0, w1): return "left (no free span)"
    corrs.append({"span": (w0, w1), "base": G[w0:w1], "probably": G[w0:x0] + rep + G[x1:w1], "page": pg, "chunk": "ocr-vote"})
    return "applied"
_hf = f"{H}/data/akbh-pradhan-ocr/heal/final.json"
for t in (json.load(open(_hf)) if os.path.exists(_hf) else []):
    pg, base, new = t["page"], unicodedata.normalize("NFC", t["base"]), unicodedata.normalize("NFC", t["new"])
    if pg not in PAGES: HLST["no page"] += 1; continue
    a = PAGE_OFF[pg] + t["start"]
    if G[a:a + len(base)] != base:
        a = PAGE_OFF[pg] + PAGES[pg].index(base) if PAGES[pg].count(base) == 1 else -1
    if a < 0: HLST["place not found"] += 1; continue
    b = a + len(base)
    if any(a < y and x < b for x, y in [c["span"] for c in corrs]):
        _c = [c for c in corrs if a < c["span"][1] and c["span"][0] < b][0]
        HLST["same place as an earlier transcription fix" + (" (same reading)" if re.sub(r"\W", "", _c["probably"]) == re.sub(r"\W", "", new) else "")] += 1
        HLSAME.append({"page": pg, "span": (a, b), "base": base, "new": new, "why": t["why"], "old_span": _c["span"], "old_base": _c["base"], "old_new": _c["probably"]})
        # the earlier fix stays as it is; the new fix's other edits become small fixes of their own
        def _ops(x0, x1, txt):
            return [(x0 + i1, x0 + i2, txt[j1:j2]) for tg, i1, i2, j1, j2 in difflib.SequenceMatcher(None, G[x0:x1], txt, autojunk=False).get_opcodes() if tg != "equal"]
        o0, o1 = _c["span"]; old_ops = _ops(o0, o1, _c["probably"])
        for x0, x1, rep in _ops(a, b, new):
            if any(x0 <= f[1] and f[0] <= x1 for f in old_ops) or (o0 <= x0 and x1 <= o1): continue
            HLST["extra edit beside an earlier fix: " + _add_edit(x0, x1, rep, pg)] += 1
        continue
    if any(a < y and x < b for x, y in taken):
        HLST["meets an entry"] += 1; HLMEET.append({"page": pg, "span": (a, b), "base": base, "new": new}); continue
    taken.append((a, b)); corrs.append({"span": (a, b), "base": base, "probably": new, "page": pg, "chunk": "ocr-vote"})
    HLST["applied (" + t["why"] + ")"] += 1
print("two-OCR fixes:", dict(HLST)); json.dump(HLSAME, open(f"{H}/data/akbh-pradhan-ocr/heal/same_place.json", "w"), ensure_ascii=False, indent=1)
for p in tfix: corrs.append({"span": p["span"][:2], "base": G[p["span"][0]:p["span"][1]], "probably": p.get("proposed", ""), "page": p["page"], "chunk": p["chunk"], "app": p})
print("transcription suspects checked on the print:", dict(TSST))
print(f"proposals {len(props)}: emendations {len(apps)}, print already has it {len(tfix)}, overlapping {len(clash)}, not found {len(unplaced)}; transcription corrections {len(corrs)}")
print(collections.Counter(p["print"] for p in apps))

# ---------- crops ----------
OCR = {}
def ocr_lines(side):
    if side not in OCR:
        ch, rest = side.split("."); fo, sd = int(rest[:-1]), rest[-1]
        f = f"{D}/ocr/{int(ch)}_{fo:03d}{sd}.json"
        if not os.path.exists(f): OCR[side] = None
        else:
            d = json.load(open(f)); d["lines"] = sorted(d["segments"], key=lambda s: (s["row"], {"L": 0, "F": 0, "R": 1}.get(s["half"], 0))); OCR[side] = d
    return OCR[side]
os.makedirs(f"{D}/edition/crops", exist_ok=True)
IMG = {}
SHEET = collections.defaultdict(list)
def crop(p, k, ref, cands):
    d = ocr_lines(ref.get("side", ""))
    if not d: return None
    ln = ref.get("line")
    if not isinstance(ln, int) or not (1 <= ln <= len(d["lines"])): return None
    s = d["lines"][ln - 1]; aks = s.get("aks") or []; sc = d.get("scale", 1.0) or 1.0
    if not aks: return None
    lt = "".join(letters(a[0]) for a in aks); amap = []
    for i, a in enumerate(aks): amap += [i] * len(letters(a[0]))
    best = None
    for c in cands:
        c = letters(c)
        if len(c) < 2: continue
        al = fuzz.partial_ratio_alignment(c, lt)
        if al and (best is None or al.score > best[0]): best = (al.score, al.dest_start, al.dest_end)
    if best and best[0] >= 55 and best[2] > best[1]:
        i0, i1 = amap[best[1]], amap[min(best[2], len(amap)) - 1]
        i0, i1 = max(0, i0 - 3), min(len(aks) - 1, i1 + 3); exact = True
    else:
        i0, i1 = 0, len(aks) - 1; exact = False
    xs = [q[0] for a in aks[i0:i1 + 1] for q in a[1]]; ys = [q[1] for q in s["poly"]]
    x0, x1, y0, y1 = min(xs) / sc, max(xs) / sc, min(ys) / sc, max(ys) / sc; h = y1 - y0
    if d["image"] not in IMG: IMG[d["image"]] = Image.open(d["image"]).convert("L")
    im = IMG[d["image"]]
    c = im.crop((int(max(0, x0 - 8)), int(max(0, y0 - 0.55 * h)), int(min(im.width, x1 + 8)), int(min(im.height, y1 + 0.55 * h))))
    if c.width > 900: c = c.resize((900, int(c.height * 900 / c.width)), Image.LANCZOS)
    name = f"{p['id']}_{k}.jpg"; c.save(f"{D}/edition/crops/{name}", quality=78)
    SHEET[p["chunk"]].append((name, c))
    return {"src": f"crops/{name}", "side": ref["side"], "line": ln, "located": exact, "w": c.width, "h": c.height}

for p in apps + tfix + clash + unplaced:
    w = p.get("witnesses") or {}
    msr = w.get("MS") or ""
    cands = [x for x in (msr if not re.search(r"illegib|unread|not (on|visible)", msr, re.I) else "", p.get("proposed", ""), p.get("pradhan", "")) if x]
    p["crops"] = []
    for k, ref in enumerate((p.get("ms_ref") or [])[:3], 1):
        try:
            c = crop(p, k, ref, cands)
            if c: p["crops"].append(c)
        except Exception as e:
            print("crop failed", p["id"], ref, e)
os.makedirs(f"{D}/site/sheets", exist_ok=True)
for f in glob.glob(f"{D}/site/sheets/*.jpg"): os.remove(f)
POS = {}
for chk, lst in SHEET.items():
    W = max(c.width for _, c in lst); Hh = sum(c.height for _, c in lst)
    sh = Image.new("L", (W, Hh), 255); y = 0
    for name, c in lst: sh.paste(c, (0, y)); POS[name] = (f"sheets/{chk}.jpg", y, W, Hh); y += c.height
    sh.save(f"{D}/site/sheets/{chk}.jpg", quality=72, optimize=True, progressive=True)
for p in apps + tfix + clash + unplaced:
    for c in p["crops"]:
        sht, y, W, Hh = POS[c["src"].split("/")[-1]]; c.update(sheet=sht, y=y, W=W, H=Hh)
print("crops", sum(len(p["crops"]) for p in apps + clash + unplaced), "for", sum(1 for p in apps if p["crops"]), "placed proposals")

# ---------- witness labels ----------
EVK = [("ms", "MS"), ("tib", "Tib"), ("xuanzang", "T1558"), ("paramartha", "T1559"), ("sanghabhadra", "T1563"), ("yasomitra", "Yaś"), ("pradhan_fn", "Pr fn"), ("other", "Other")]
def wit_rows(p):
    ev, w = p.get("evidence") or {}, p.get("witnesses") or {}
    rows = []
    for k, sig in EVK:
        rd = w.get(sig) or (w.get("Yas") if sig == "Yaś" else None)
        if ev.get(k) or rd: rows.append({"sig": sig, "reading": rd or "", "note": ev.get(k) or ""})
    for sig, rd in w.items():
        if sig not in {s for _, s in EVK} and sig != "Yas" and rd: rows.append({"sig": sig, "reading": rd, "note": ""})
    return rows
def credits_json(cs): return [{k: c.get(k) for k in ("cite", "ref", "stance", "quote", "evidence", "comment")} for c in cs or []]
def app_json(p):
    d = app_json0(p)
    if p.get("src"): d["src"] = p["src"]
    if p.get("prior"): d["prior"] = credits_json(p["prior"])
    if p.get("prior_alt") or p.get("prior_alt_other"): d["prior_alt"] = [{"reading": x["reading"], "credits": credits_json(x["credits"])} for x in (p.get("prior_alt", []) + p.get("prior_alt_other", []))]
    if p.get("agents_alt"): d["agents_alt"] = [dict(app_json0(q), prior=q.get("prior", [])) for q in p["agents_alt"]]
    return d
_VAGUE = re.compile(r"\b[Aa]ll three (Tib\.?|Tibetan) (versions|witnesses|texts)")
_OTHER_TIB = re.compile(r"D ?4091|D ?4095|D ?4090-2|D ?3\d{3}|D ?4421|Marmapradīpa|'[Dd]us bzang")
def _unvague(t):
    """the Tibetan witness is D4090 only: sentences citing other Tibetan texts are removed, vague 'all Tibetan versions' made specific"""
    t = _VAGUE.sub("the Tibetan (D4090)", t or "")
    parts = re.split(r"(?<=[.;])\s+", t)
    return " ".join(x for x in parts if not _OTHER_TIB.search(x))
def app_json0(p):
    return {"id": p["id"], "page": p["page"], "pr": p.get("pradhan", ""), "lem": p.get("proposed", ""), "type": p.get("type", ""),
            "conf": p.get("confidence", ""), "wit": [dict(w, reading=_unvague(w["reading"]), note=_unvague(w["note"])) for w in wit_rows(p)], "why": _unvague(p.get("rationale", "")), "crops": p.get("crops", []), "print": p.get("print", ""), **({"pc": 1} if p.get("pc") else {})}

# ---------- earlier scholarship (Hirakawa, Japanese translations, Lee) ----------
import prior, ejima_ch1
EJ_BASE = os.environ.get("CH1_BASE", "pradhan") == "ejima"   # public build: Pradhan throughout, Ejima's readings as earlier scholarship
CH1_END = PAGE_OFF[CH_START[1]]
PR_GROUPS = prior.load(G, PAGE_OFF, PAGES)
if not EJ_BASE:
    _s, _c, _ej, _ap = ejima_ch1.build(G, PAGE_OFF, CH1_END, [], page_at, print_check, jp_check)
    n_new = n_merged = 0
    for e in _ej:
        if e.get("only_agents"): continue
        cr = {"tag": "ejima1989", "cite": "Ejima 1989", "year": 1989, "ref": f"text (Pradhan p. {e['page']})", "stance": "emends", "quote": "", "evidence": [], "comment": ""}
        span = (e["ps"], e["pe"])
        for g in PR_GROUPS:
            if g["span"][0] < span[1] and span[0] < g["span"][1] and prior.same(G, g["span"], g["new"], span, e["lem"]):
                if any(c["tag"] == "ejima1989" for c in g["credits"]): n_merged += 1; break   # already credited from his apparatus
                g["credits"].append(cr); g["credits"].sort(key=lambda c: (c["year"], c["cite"])); n_merged += 1; break
        else:
            PR_GROUPS.append({"span": span, "page": e["page"], "old": e["pr"], "new": e["lem"], "already": False, "credits": [cr]}); n_new += 1
    PR_GROUPS.sort(key=lambda g: g["span"])
    print(f"Ejima 1989 as earlier scholarship: {n_new} new places, {n_merged} merged with other scholars")
PSEUDO, PNOTES, DROP, PST = prior.attach(G, PR_GROUPS, apps, chapter_of)
# ---- every Ejima credit checked against his printed text and apparatus (bench/ejver) ----
EJV = {}
for _b in glob.glob(f"{H}/data/akbh-emend/bench/ejver/batch*.json"):
    _r = _b.replace("batch", "result")
    if not os.path.exists(_r): continue
    _res = {x["n"]: x for x in json.load(open(_r))}
    for x in json.load(open(_b)):
        if x["n"] in _res: EJV[(x["page"], x["pradhan"] or "", x["reading"] or "")] = _res[x["n"]]
EJ_FIX = json.load(open(f"{H}/data/akbh-emend/bench/ejver/fix_reading.json")) if os.path.exists(f"{H}/data/akbh-emend/bench/ejver/fix_reading.json") else {}
EJST = collections.Counter(); EJ_ALT = []
def _ejv(page, pr, lem, credits):
    """apply the verdict to a credit list; returns the new list"""
    out = []
    for c in credits:
        if c.get("tag") != "ejima1989": out.append(c); continue
        v = EJV.get((page, pr or "", lem or ""))
        if not v: EJST["unverified, credit removed"] += 1; print("  unverified Ejima credit:", page, repr(pr)[:60], repr(lem)[:60]); continue
        vd = v["verdict"]
        if vd in ("not_ejima", "note_only", "unclear"): EJST[vd + ", credit removed"] += 1; continue
        notes = v.get("notes") or []
        c = dict(c, ref=v.get("ref") or ("text, p. " + str(v.get("printed_page", ""))),
                 quote="; ".join(f"({n.get('n')}) {n.get('text')}" for n in notes)[:600], verified=True)
        if vd == "fix_reading":   # Ejima reads otherwise: credit off here, his own reading goes to the apparatus of an agents' entry
            EJST["fix_reading, credit moved to his own reading"] += 1; EJ_ALT.append((page, pr, {"reading": v.get("ejima_text", ""), "credits": [c]})); continue
        out.append(c); EJST[vd] += 1
    return out
if EJV:
    _keep = []
    for p in PSEUDO:
        p["prior"] = _ejv(p["page"], p.get("pradhan"), p.get("proposed"), p.get("prior", []))
        for k in ("prior_alt", "prior_alt_other"):   # other scholars' readings at the same place
            if p.get(k):
                for x in p[k]: x["credits"] = _ejv(p["page"], x.get("old", p.get("pradhan")), x["reading"], x["credits"])
                p[k] = [x for x in p[k] if x["credits"]]
        if p["prior"]: _keep.append(p); continue
        # no credit left: the agents' own proposal(s) at the place come back
        for q in p.get("agents_alt", []): DROP.discard(q["id"]) if isinstance(DROP, set) else None
        EJST["earlier entry dropped"] += 1
    PSEUDO = _keep
    for p in apps: 
        if p.get("prior"): p["prior"] = _ejv(p["page"], p.get("pradhan"), p.get("proposed"), p["prior"])
        for k in ("prior_alt", "prior_alt_other"):
            if p.get(k):
                for x in p[k]: x["credits"] = _ejv(p["page"], p.get("pradhan"), x["reading"], x["credits"])
                p[k] = [x for x in p[k] if x["credits"]]
    # agents' readings that Ejima's printed text already has (punctuation included), checked on the page images
    _ra = f"{H}/data/akbh-emend/bench/ejver/result_agents_ch1.json"
    if os.path.exists(_ra):
        _res = {x["n"]: x for x in json.load(open(_ra))}
        _q = {(x["page"], x["pradhan"], x["reading"]): _res.get(x["n"]) for x in json.load(open(f"{H}/data/akbh-emend/bench/ejver/agents_ch1.json"))}
        for p in apps:
            v = _q.get((p["page"], p.get("pradhan", ""), p.get("proposed", "")))
            if v and v["verdict"] == "exact":
                notes = v.get("notes") or []
                p.setdefault("prior", []).append({"tag": "ejima1989", "cite": "Ejima 1989", "year": 1989, "ref": v.get("ref", ""), "stance": "emends",
                    "quote": "; ".join(f"({n.get('n')}) {n.get('text')}" for n in notes)[:600], "evidence": [], "comment": "", "verified": True})
                p["prior"].sort(key=lambda c: (c["year"], c["cite"])); EJST["agents' reading also in Ejima's text"] += 1
            elif v and v["verdict"] == "fix_reading" and not any(c.get("cite") == "Ejima 1989" for x in p.get("prior_alt") or [] for c in x["credits"]) \
                    and not any(c.get("cite") == "Ejima 1989" for x in EJ_ALT if x[0] == p["page"] and (x[1] or "") == p.get("pradhan", "") for c in x[2]["credits"]):
                notes = v.get("notes") or []
                p.setdefault("prior_alt", []).append({"reading": v.get("ejima_text", ""), "credits": [{"tag": "ejima1989", "cite": "Ejima 1989", "year": 1989, "ref": v.get("ref", ""), "stance": "emends",
                    "quote": "; ".join(f"({n.get('n')}) {n.get('text')}" for n in notes)[:600], "evidence": [], "comment": "", "verified": True}]})
                EJST["Ejima reads otherwise than the agents, his reading in the apparatus"] += 1
    for p in apps:   # Ejima's own reading where it differs from the agents' (only for agents' entries)
        for (pg, pr, alt) in EJ_ALT:
            if p.get("src") != "prior" and p["page"] == pg and (p.get("pradhan") or "") == (pr or ""):
                p.setdefault("prior_alt", []).append(alt)
    PNOTES = [n for n in PNOTES if not n.get("prior") or (n.__setitem__("prior", _ejv(n["page"], n.get("pradhan"), n.get("proposed"), n["prior"])) or n["prior"])]
    print("Ejima credits checked against the print:", dict(EJST))
# ---- transcription errors of our Pradhan text found while checking Ejima against the 1967 scan ----
_TF = json.load(open(f"{H}/data/akbh-emend/bench/ejver/transcription_fixes.json"))
_DA = {(d["page"], d["pradhan"], d["reading"]) for d in json.load(open(f"{H}/data/akbh-emend/bench/ejver/drop_apps.json"))}
_n0 = len(apps); apps = [p for p in apps if (p["page"], p.get("pradhan", ""), p.get("proposed", "")) not in _DA]
EJST["agents' entry only restored Pradhan's print, removed"] += _n0 - len(apps)
for t in _TF:
    q = PAGES[t["page"]]; i = q.find(t["base"])
    assert i >= 0 and q.count(t["base"]) == 1, t
    a0 = PAGE_OFF[t["page"]] + i; b0 = a0 + len(t["base"])
    hit = [p for p in apps + PSEUDO if p["span"][0] < b0 and a0 < p["span"][1]]
    for p in hit:   # an "emendation" that only restores Pradhan's print is not one
        _fixed = G[p["span"][0]:p["span"][1]].replace(t["base"], t["probably"]) if t["base"] in G[p["span"][0]:p["span"][1]] else None
        if p.get("src") == "prior" or prior.ortho(prior.fold(p.get("proposed", ""))) in prior.ortho(prior.fold(t["probably"])) \
           or (_fixed and prior.ortho(prior.fold(_fixed)) == prior.ortho(prior.fold(p.get("proposed", "")))):
            (PSEUDO if p in PSEUDO else apps).remove(p); EJST["entry was a transcription error"] += 1
        elif t.get("drop_overlapping"): (PSEUDO if p in PSEUDO else apps).remove(p); EJST["entry built on a lost line, removed"] += 1
        else: print("transcription fix overlaps an emendation, kept:", p["id"]); break
    else:
        corrs.append({"span": (a0, b0), "base": G[a0:b0], "probably": t["probably"], "page": t["page"], "chunk": "ejima-check", "why": t["why"]})
# ---- every agents-only reading checked on Pradhan's printed page (printcheck/results) ----
PCST = collections.Counter()
_PC = {}
for _f in glob.glob(f"{H}/data/akbh-emend/printcheck/results/c*.json"):
    for r in json.load(open(_f)): _PC[r["id"]] = r
for p in list(apps):
    r = _PC.get(p["id"])
    if not r: continue
    vd = r.get("verdict"); a0, b0 = p["span"][0], p["span"][1]
    if vd == "print_has_proposed":
        apps.remove(p); corrs.append({"span": (a0, b0), "base": G[a0:b0], "probably": p.get("proposed", ""), "page": p["page"], "chunk": "printcheck"}); PCST["print already had the reading: entry removed"] += 1
    elif vd == "print_other" and r.get("print"):
        if prior.ortho(prior.fold(r["print"])) == prior.ortho(prior.fold(p.get("proposed", ""))):
            apps.remove(p); corrs.append({"span": (a0, b0), "base": G[a0:b0], "probably": p.get("proposed", ""), "page": p["page"], "chunk": "printcheck"}); PCST["print other = proposal: entry removed"] += 1
        else:
            p["pradhan"] = r["print"]; p["print_fixed"] = True; p["pc"] = 1; PCST["print other: Pradhan's reading corrected, entry kept"] += 1
    else:
        PCST[vd] += 1
        if vd == "print_as_transcribed": p["pc"] = 1
print("print check:", dict(PCST))
# two-OCR fixes inside agents' entries, edit by edit: inside an entry -> its Pradhan reading (the entry goes if the
# print then has the agents' reading), outside every entry -> the text, across an entry edge -> left
for m in HLMEET:
    a, b = m["span"]
    ops = [(a + i1, a + i2, m["new"][j1:j2]) for tg, i1, i2, j1, j2 in difflib.SequenceMatcher(None, G[a:b], m["new"], autojunk=False).get_opcodes() if tg != "equal"]
    for x0, x1, rep in ops:
        q = next((q for q in apps if q["span"][0] <= x0 and x1 <= q["span"][1]), None)
        if q:
            if q.get("print_fixed"): HLST["entry: already checked on the print, left"] += 1
            else: q.setdefault("_heal", []).append((x0, x1, rep)); HLST["entry: edit inside an entry"] += 1
            continue
        if any(x0 < q["span"][1] and q["span"][0] < x1 + (x0 == x1) for q in apps): HLST["entry: edit across an entry edge, left"] += 1; continue
        w0, w1 = x0, x1
        while w0 > 0 and not G[w0 - 1].isspace(): w0 -= 1
        while w1 < len(G) and not G[w1].isspace(): w1 += 1
        _own = next((c for c in corrs if c.get("_ops") and c["span"][0] <= w0 and w1 <= c["span"][1]), None)
        if _own:   # a second edit in a word already fixed here
            _own["_ops"].append((x0, x1, rep)); u0, u1 = _own["span"]; txt = G[u0:u1]
            for e0, e1, r in sorted(_own["_ops"], key=lambda e: -e[0]): txt = txt[:e0 - u0] + r + txt[e1 - u0:]
            _own["probably"] = txt; HLST["entry: edit outside the entry, applied"] += 1; continue
        _clash = lambda u0, u1: any(u0 < q["span"][1] and q["span"][0] < u1 for q in apps) or any(u0 < c["span"][1] and c["span"][0] < u1 for c in corrs)
        if _clash(w0, w1):
            w0, w1 = x0, x1   # smallest span; an insertion takes the letter before it, or after it
            if w0 == w1:
                if not _clash(w0 - 1, w1): w0 -= 1
                elif not _clash(w0, w1 + 1): w1 += 1
            if w0 == w1 or _clash(w0, w1): HLST["entry: edit next to an entry, left"] += 1; continue
            HLST["entry: edit next to an entry, smallest span"] += 1
        corrs.append({"span": (w0, w1), "base": G[w0:w1], "probably": G[w0:x0] + rep + G[x1:w1], "page": m["page"], "chunk": "ocr-vote", "_ops": [(x0, x1, rep)]}); HLST["entry: edit outside the entry, applied"] += 1
for p in list(apps):
    if p.get("_heal"):
        x, y = p["span"][0], p["span"][1]; txt = G[x:y]
        for x0, x1, rep in sorted(set(p.pop("_heal")), key=lambda e: -e[0]): txt = txt[:x0 - x] + rep + txt[x1 - x:]
        if prior.ortho(prior.fold(txt)) == prior.ortho(prior.fold(p.get("proposed", ""))):
            apps.remove(p); corrs.append({"span": (x, y), "base": G[x:y], "probably": p.get("proposed", ""), "page": p["page"], "chunk": "ocr-vote"}); HLST["entry: print already had the reading, entry removed"] += 1
        else: p["pradhan"] = txt; p["print_fixed"] = True; p["pc"] = 1; HLST["entry: Pradhan's reading corrected, entry kept"] += 1
print("two-OCR fixes in entries:", {k: v for k, v in HLST.items() if k.startswith("entry")}); json.dump(HLEDGE, open(f"{H}/data/akbh-pradhan-ocr/heal/edge_left.json", "w"), ensure_ascii=False, indent=1)
print("transcription fixes from the Ejima check:", sum(1 for c in corrs if c.get("chunk") == "ejima-check"))
# ---- where an earlier emendation is wrong and the agents' reading at the same place is right (checked 2026-12-23):
# the agents' entry goes into the text, the earlier reading stays in its apparatus with its credit ----
PREFER_AGENTS = {"h078-0258"}   # Hirakawa: sthātur read jātur (not a Sanskrit form); agents: jāter (Tib. skye bas, Chin. 生)
for p in list(PSEUDO):
    if p["id"] not in PREFER_AGENTS: continue
    ids = {a["id"] for a in p.get("agents_alt", [])}
    q = next((x for x in apps if x["id"] in ids), None)
    if not q: print("PREFER_AGENTS: no agents' entry for", p["id"]); continue
    q.setdefault("prior_alt", []).append({"reading": p.get("proposed", ""), "credits": p.get("prior", [])})
    q.pop("agents_alt", None); DROP.discard(q["id"]); PSEUDO.remove(p)
DROPPED = [p for p in apps if p["id"] in DROP]
apps = [p for p in apps if p["id"] not in DROP] + PSEUDO
_taken = sorted((p["span"][0], p["span"][1]) for p in apps)
PNOTES = [n for n in PNOTES if not any(n["span"][0] < y and x < n["span"][1] for x, y in _taken)]
for p in PSEUDO + PNOTES: p["print"] = print_check(p.get("pradhan", ""), p.get("proposed", ""), p["page"])

# ---------- chapter 1: Ejima (e-text) as running text (private build only) ----------
if not EJ_BASE: CH1_END = 0
ch1_stream, ch1_consumed, EJ, EJ_APPLIED = ([], set(), [], []) if not EJ_BASE else ejima_ch1.build(G, PAGE_OFF, CH1_END, [p for p in apps if p["span"][1] <= CH1_END], page_at, print_check, jp_check)
EJREL = {}
for e in EJ:
    for ag in e["agents"]: EJREL[ag["p"]["id"]] = "ej-" + ag["rel"]
for x in EJ_APPLIED: EJREL[x["p"]["id"]] = "on-ej"
lost = [p for p in apps if p["span"][1] <= CH1_END and p["id"] not in ch1_consumed]
print(f"ch1: Ejima entries {sum(1 for e in EJ if not e.get('only_agents'))}, agents agree {sum(1 for v in EJREL.values() if v == 'ej-agree')}, alt {sum(1 for v in EJREL.values() if v == 'ej-alt')}, applied on Ej {len(EJ_APPLIED)}, not handled {len(lost)}")
unplaced += lost

# a transcription fix never overrides an entry: where they meet, the entry stays (its Pradhan reading is what the scholar reports)
_occ = sorted([(p["span"][0], p["span"][1], p) for p in apps] + [(n["span"][0], n["span"][1], n) for n in PNOTES])
CONFL = []
def _hits(a, b): return [q for x, y, q in _occ if x < b and a < y or (x == y == a)]
_keepc = []
# recheck on the print (tscheck/recheck_result.json): where Pradhan's print already has the scholar's reading, the
# "earlier emendation" only arose from our OCR: the entry goes, the transcription fix stays
_RK = {}
if os.path.exists(f"{H}/data/akbh-emend/tscheck/recheck_result.json"):
    _rin = {x["id"]: x for x in json.load(open(f"{H}/data/akbh-emend/tscheck/recheck_scholars.json"))}
    for r in json.load(open(f"{H}/data/akbh-emend/tscheck/recheck_result.json")):
        x = _rin.get(r["id"])
        if x: _RK[(x["page"], x["our_transcription"])] = r["verdict"]
RKST = collections.Counter(); RKLOG = []
for c in corrs:
    h = _hits(*c["span"])
    if h and _RK.get((c["page"], c["base"])) == "print_has_scholar" and all(q.get("src") == "prior" for q in h):
        for q in h:
            if q in apps: apps.remove(q)
            elif q in PNOTES: PNOTES.remove(q)
        RKST["earlier entry was only our OCR: removed"] += 1; _keepc.append(c); continue
    if h and all(q.get("src") == "prior" for q in h):
        # the fix was checked on the print: if the printed text over the entry is the scholar's own reading, the
        # "earlier emendation" only arose from our OCR (as above)
        a0, b0 = c["span"]
        u0, u1 = min([a0] + [q["span"][0] for q in h]), max([b0] + [q["span"][1] for q in h])
        printed = G[u0:a0] + c["probably"] + G[b0:u1]; theirs = G[u0:u1]
        for q in sorted(h, key=lambda q: -q["span"][0]):
            if q in PNOTES: continue   # a note does not change the text
            theirs = theirs[:q["span"][0] - u0] + q.get("proposed", "") + theirs[q["span"][1] - u0:]
        same = prior.ortho(prior.fold(printed)) == prior.ortho(prior.fold(theirs)) and any(q in apps for q in h)
        if same:
            for q in h:
                if q in apps: apps.remove(q)
                elif q in PNOTES: PNOTES.remove(q)
            RKLOG.append({"page": c["page"], "our": c["base"], "print": c["probably"], "chunk": c.get("chunk"), "entries": [(q.get("pradhan"), q.get("proposed"), q.get("why", "")[:160]) for q in h]})
            RKST["the print has the scholar's reading (checked fix): entry removed"] += 1; _keepc.append(c); continue
    if h:
        if any(q.get("src") == "prior" for q in h): CONFL.append({"page": c["page"], "our": c["base"], "print_check": c["probably"], "entry": [(q.get("pradhan"), q.get("proposed"), [x["cite"] for x in q.get("prior", [])]) for q in h]})
        continue
    _keepc.append(c)
print("scholar conflicts rechecked on the print:", dict(RKST)); json.dump(RKLOG, open(f"{H}/data/akbh-emend/tscheck/scholar_entries_removed_by_print.json", "w"), ensure_ascii=False, indent=1)
_occ = sorted([(p["span"][0], p["span"][1], p) for p in apps] + [(n["span"][0], n["span"][1], n) for n in PNOTES])
print(f"transcription fixes dropped where they meet an entry: {len(corrs) - len(_keepc)} (earlier scholars' entries: {len(CONFL)})")
corrs = _keepc
json.dump(CONFL, open(f"{H}/data/akbh-emend/tscheck/conflicts_with_scholars.json", "w"), ensure_ascii=False, indent=1)
# an earlier scholar's pure insertion right beside an entry that already makes the same insertion with the same credit
_LL = lambda s: re.sub(r"[^a-zāīūṛṝḷḹṃḥñṅṇṭḍśṣ]", "", (s or "").lower())
_dupins = []
for p in apps:
    if p.get("src") != "prior" or _LL(p.get("pradhan")) or not _LL(p.get("proposed")): continue
    cites = {c.get("cite") for c in p.get("prior", [])}
    for q in apps:
        gap = G[q["span"][1]:p["span"][0]] if q["span"][1] <= p["span"][0] else G[p["span"][1]:q["span"][0]]
        if q is p or len(gap) > 3 or _LL(gap): continue
        added = _LL(q.get("proposed")).replace(_LL(q.get("pradhan")), "", 1)
        if _LL(p["proposed"]) in added and cites & {c.get("cite") for c in q.get("prior", [])}:
            _dupins.append(p["id"]); print("   dup", p["id"], p["span"], repr(p["proposed"]), "beside", q["id"], q["span"], repr(q.get("pradhan")), "->", repr(q.get("proposed"))); break
apps = [p for p in apps if p["id"] not in _dupins]
print("earlier scholars' insertions already made by the entry beside them:", _dupins)
# ---------- notes and footnote numerals inside readings ----------
# a proposal's reading may end in the proposer's note, e.g. "... (no daṇḍa after sarvatragāḥ; ...)", "(kārikā 53c begins
# here: ...)", "(om. pṛthag)", or carry Pradhan's footnote numerals; the note goes to the rationale, the numerals are dropped
_LEMNOTE = re.compile(r"\s*\((?!=)[^()]*\)\s*$")
_LEMNUM = re.compile(r"(?<![/\d])(?<!/ )\b\d{1,2}\b(?! ?/)(?![\d.])")
for p in apps + [q for x in apps for q in x.get("agents_alt", [])]:
    lem = p.get("proposed") or ""
    m = _LEMNOTE.search(lem)
    if m:
        note = m.group(0).strip()[1:-1].strip()
        if re.search(r"\b(the|no|after|before|begins|here|run|continues)\b|\bom\.|kārikā", note):
            p["proposed"] = lem[:m.start()].rstrip()
            p["rationale"] = (f"Note with the reading: {note}. " + (p.get("rationale") or "")).strip()
            print("   lem note moved", p.get("id"), "|", note[:60])
    lem = p.get("proposed") or ""
    new = re.sub(r"\s{2,}", " ", _LEMNUM.sub("", lem)).strip()
    if new != lem.strip():
        print("   lem numeral dropped", p.get("id"), "|", lem[:60]); p["proposed"] = new

# ---------- readings that run on into the following text ----------
# a proposal placed on a short span whose reading goes on past it (p. 286 "sabhāgadhātu-" -> the whole sentence
# continued on p. 287) would print the following text twice: the reading is cut where it repeats what follows
_RL = re.compile(r"[a-zāīūṛṝḷḹṃḥñṅṇṭḍśṣ]")
for p in apps:
    lem = p.get("proposed") or ""; pos = [m.start() for m in _RL.finditer(lem.lower())]; ll = "".join(lem.lower()[i] for i in pos)
    fol = letters(G[p["span"][1]:p["span"][1] + 1500]); prl = letters(p.get("pradhan") or "")
    # the tail of the reading that repeats the start of the following text (letters, small differences allowed)
    best = max([n for n in range(20, len(ll) + 1) if ll[-n:][:15] == fol[:15] and ll[-n:] not in prl
                and len(ll) - len(prl) >= 0.8 * n and difflib.SequenceMatcher(None, ll[-n:], fol[:n], autojunk=False).ratio() >= 0.9] or [0])
    if best:
        cut = pos[len(ll) - best]
        p["proposed"] = lem[:cut].rstrip(' "“”')
        p["rationale"] = (f"The proposal also covers the text that follows here ({lem[cut:cut + 60].strip()}...); only its first part is shown at this place. " + (p.get("rationale") or "")).strip()
        print("   run-on reading cut", p["id"], best, "letters |", p["proposed"][-50:])

# ---------- assemble stream ----------
_starts = collections.Counter()
events = [(p["span"][0], p["span"][1], "app", p) for p in apps if p["span"][0] >= CH1_END] + [(n["span"][0], n["span"][1], "note", n) for n in PNOTES if n["span"][0] >= CH1_END] + [(c["span"][0], c["span"][1], "corr", c) for c in corrs if c["span"][0] >= CH1_END]
events.sort(key=lambda e: e[0])
def chunks_of_text(a, b):
    """yield text and page-break items for G[a:b]"""
    out, pos = [], a
    for p in sorted(PAGE_OFF):
        o = PAGE_OFF[p]
        if a < o < b or (o == a and o != 0 and False): pass
    return out
pb_offsets = sorted((o, p) for p, o in PAGE_OFF.items())
stream = list(ch1_stream)  # list of (kind, payload)
pos = CH1_END; ei = 0
cuts = sorted(set([o for o, _ in pb_offsets] + [e[0] for e in events] + [e[1] for e in events] + [len(G)]))
pbset = {o: p for o, p in pb_offsets}
evstart = {e[0]: e for e in events}
i = 0
while pos < len(G):
    if pos in pbset: stream.append(("pb", pbset[pos]))
    if pos in evstart:
        a, b, kind, p = evstart.pop(pos)   # pop: a zero-length insertion must not repeat
        # page breaks inside an app span are noted on the app
        inner = [pbset[o] for o in pbset if a < o < b]
        stream.append((kind, p, G[a:b], inner)); pos = b; continue
    nxt = min([c for c in cuts if c > pos] or [len(G)])
    stream.append(("text", G[pos:nxt])); pos = nxt

# ---------- TEI ----------
X = lambda s: html.escape(s or "", quote=True)
SIG = {"MS": "#MS", "Tib": "#Tib", "T1558": "#Xz", "T1559": "#Pm", "T1563": "#Sb", "Yaś": "#Ya", "Pr fn": "#Pr"}
def tei_evidence(p, target):
    parts = []
    for r in wit_rows(p):
        w = SIG.get(r["sig"])
        body = (f'<seg type="reading">{X(r["reading"])}</seg> ' if r["reading"] else "") + X(r["note"])
        if w: parts.append(f'<witDetail wit="{w}" target="#{X(target)}">{body}</witDetail>')
        else: parts.append(f'<note type="evidence" subtype="{X(r["sig"])}">{body}</note>')
    for c in p.get("crops", []):
        parts.append(f'<witDetail wit="#MS" type="image" target="#{X(target)}"><ref target="{X(c["src"])}">MS {X(c["side"])}, line {c["line"]}</ref><graphic url="{X(c["src"])}"/></witDetail>')
    return parts
def tei_credits(p, target):
    out = []
    for c in p.get("prior", []):
        out.append(f'<note type="priority" source="#{X(prior.BIBL_ID.get(c["tag"], c["tag"]))}" target="#{X(target)}"><bibl>{X(c["cite"])}, {X(c["ref"])}</bibl>{(" " + X(c["quote"])) if c.get("quote") else ""}</note>')
    for x in p.get("prior_alt", []) + p.get("prior_alt_other", []):
        out.append(f'<rdg source="{" ".join("#" + X(prior.BIBL_ID.get(c["tag"], c["tag"])) for c in x["credits"])}">{X(x["reading"])}</rdg>')
    return out
def tei_ej(e, base, inner):
    parts = [f'<app xml:id="{X(e["id"])}" type="{"conjecture" if e.get("only_agents") else "edition"}">']
    agree = [ag["p"] for ag in e["agents"] if ag["rel"] == "agree"]; alt = [ag["p"] for ag in e["agents"] if ag["rel"] == "alt"]
    parts.append(f'<lem wit="#Ej"{" resp=\"#agents\"" if agree else ""}>{X(base)}</lem><rdg wit="#Pr">{X(e["pr"])}</rdg>')
    for p in alt: parts.append(f'<rdg resp="#agents" cert="{CERT.get(p.get("confidence"), "unknown")}" type="conjecture" xml:id="{X("a" + p["id"])}">{X(p.get("proposed"))}</rdg>')
    for p in agree + alt:
        if p.get("src") == "prior":
            parts += [x.replace("<note ", f'<note n="{"agree" if p in agree else "different"}" ', 1) for x in tei_credits(p, e["id"]) if x.startswith("<note")]; continue
        rel = "independently proposed the reading of Ej" if p in agree else "propose a different reading here (not adopted)"
        parts.append(f'<note type="agents" n="{X(p["id"])}">The agents {rel}; confidence {X(p.get("confidence"))}. {X(p.get("rationale"))}</note>')
        parts += [x for x in tei_credits(p, e["id"]) if x.startswith("<note")]
        parts += tei_evidence(p, e["id"])
    if inner: parts.append(f'<note type="pagebreak">Pradhan page break(s) inside the lemma: {", ".join(map(str, inner))}</note>')
    parts.append('</app>'); return "".join(parts)
def tei_app(p, base, inner):
    t = re.sub(r"[^a-z]+", "-", (p.get("type") or "").lower()).strip("-") or "emendation"
    src = " ".join("#" + X(prior.BIBL_ID.get(c["tag"], c["tag"])) for c in p.get("prior", []))
    if p.get("src") == "prior":
        rdg = (f'<rdg wit="#Ej">{X(p["ej_base"])}</rdg><rdg wit="#Pr">{X(p["pradhan"] if p.get("print_fixed") else G[p["span"][0]:p["span"][1]])}</rdg>' if "ej_base" in p else f'<rdg wit="#Pr">{X(base)}</rdg>')
        parts = [f'<app xml:id="{X("a" + p["id"])}" type="emendation" subtype="earlier">', f'<lem source="{src}">{X(p.get("proposed"))}</lem>', rdg]
        parts += [f'<rdg resp="#agents" cert="{CERT.get(q.get("confidence"), "unknown")}" type="conjecture">{X(q.get("proposed"))}</rdg>' for q in p.get("agents_alt", [])]
        parts += tei_credits(p, "a" + p["id"])
        if inner: parts.append(f'<note type="pagebreak">Pradhan page break(s) inside the lemma: {", ".join(map(str, inner))}</note>')
        return "".join(parts) + "</app>"
    rdg = (f'<rdg wit="#Ej">{X(p["ej_base"])}</rdg><rdg wit="#Pr">{X(p["pradhan"] if p.get("print_fixed") else G[p["span"][0]:p["span"][1]])}</rdg>' if "ej_base" in p else f'<rdg wit="#Pr">{X(base)}</rdg>')
    parts = [f'<app xml:id="{X("a" + p["id"])}" type="emendation" subtype="{X(t)}">',
             f'<lem resp="#agents" cert="{CERT.get(p.get("confidence"), "unknown")}"{f" source=\"{src}\"" if src else ""}>{X(p.get("proposed"))}</lem>', rdg]
    parts += [x for x in tei_credits(p, "a" + p["id"]) if x.startswith("<rdg")]
    for r in wit_rows(p):
        w = SIG.get(r["sig"])
        body = (f'<seg type="reading">{X(r["reading"])}</seg> ' if r["reading"] else "") + X(r["note"])
        if w: parts.append(f'<witDetail wit="{w}" target="#{X("a" + p["id"])}">{body}</witDetail>')
        else: parts.append(f'<note type="evidence" subtype="{X(r["sig"])}">{body}</note>')
    for c in p.get("crops", []):
        parts.append(f'<witDetail wit="#MS" type="image" target="#{X("a" + p["id"])}"><ref target="{X(c["src"])}">MS {X(c["side"])}, line {c["line"]}</ref><graphic url="{X(c["src"])}"/></witDetail>')
    if inner: parts.append(f'<note type="pagebreak">Pradhan page break(s) inside the lemma: {", ".join(map(str, inner))}</note>')
    parts += [x for x in tei_credits(p, "a" + p["id"]) if x.startswith("<note")]
    parts.append(f'<note type="rationale">{X(p.get("rationale"))}</note></app>')
    return "".join(parts)
# ---------- layout: kārikās, paragraphs, DharmaNexus segment anchors ----------
import layout
stream, LSTATS = layout.annotate(stream, len(ch1_stream))
print("layout:", LSTATS)
body, cur_ch, in_vs = [], 0, False
for it in stream:
    if it[0] == "vs":
        if it[1] and not in_vs: body.append('</p><lg type="karika"><l>'); in_vs = True
        elif not it[1] and in_vs: body.append('</l></lg><p>'); in_vs = False
    elif it[0] == "br":
        if not in_vs: body.append("</p>\n<p>")
    elif it[0] == "seg": body.append(f'<milestone unit="segment" n="SA_T07_vakobhau:{it[1]}"/>')
    elif it[0] == "pb":
        ch = chapter_of(it[1])
        if ch != cur_ch:
            if in_vs: body.append('</l></lg><p>'); in_vs = False
            if cur_ch: body.append("</p></div>\n")
            body.append(f'<div type="kosasthana" n="{ch}"><head>{X(CH_NAME[ch - 1])}</head><p>'); cur_ch = ch
        body.append(f'<pb n="{it[1]}" edRef="#Pr"/>')
    elif it[0] == "text": body.append(X(it[1]).replace("\n", " "))
    elif it[0] == "app": body.append(tei_app(it[1], it[2], it[3]))
    elif it[0] == "ej": body.append(tei_ej(it[1], it[2], it[3]))
    elif it[0] == "note":
        n = it[1]; srcs = " ".join("#" + X(prior.BIBL_ID.get(c["tag"], c["tag"])) for c in n["prior"])
        body.append(f'<app xml:id="{X("a" + n["id"])}" type="suggestion"><lem wit="#Pr">{X(it[2])}</lem><rdg source="{srcs}">{X(n["proposed"])}</rdg>' + "".join(x for x in tei_credits(n, "a" + n["id"]) if x.startswith("<note")) + "</app>")
    elif it[0] == "corr":
        body.append(X(it[1]["probably"]))   # our transcription corrected to Pradhan's print: plain text
if in_vs: body.append('</l></lg><p>')
body.append("</p></div>\n")
back = ['<div type="unplaced"><head>Proposals not placed in the text</head><listApp>']
for p in clash + unplaced:
    why = "overlaps a proposal of higher confidence" if p in clash else "Pradhan string not found in the base text"
    back.append(tei_app(p, p.get("pradhan", ""), []).replace("<app ", f'<app n="p. {p["page"]}" ana="#{"overlap" if p in clash else "notfound"}" ', 1).replace('</app>', f'<note type="placement">{why}</note></app>'))
back.append("</listApp></div>")
today = datetime.date.today().isoformat()
TEI_PRIV = EJ_BASE
T_TITLE = "<titleStmt><title>Abhidharmakośabhāṣya: Ejima's text of chapter 1 and Pradhan's text of chapters 2–9, with an apparatus of proposed emendations</title>" if TEI_PRIV else "<titleStmt><title>Abhidharmakośabhāṣya: Pradhan's text with a positive apparatus of emendations</title>"
T_WEJ = '<witness xml:id="Ej">Y. Ejima (ed.), Abhidharmakośabhāṣya of Vasubandhu, Chapter I: Dhātunirdeśa, Tokyo: Sankibo 1989, in an e-text, which corrects a few misprints of the print. Base text of chapter 1.</witness>' if TEI_PRIV else ""
T_DECL = ("<editorialDecl><p>Base text. Chapter 1 follows Ejima's critical edition (#Ej), which was made from the manuscript; chapters 2–9 follow Pradhan (#Pr). Pradhan's page numbers are kept as <gi>pb</gi> throughout.</p>" + "\n" + '<p>Chapter 1. Every place where Ej differs from Pradhan in wording is recorded as an <gi>app</gi> of type "edition" (lem wit="#Ej", rdg wit="#Pr"). Differences of sandhi, orthography and punctuation between the two editions are not recorded: Ejima applies sandhi, Pradhan does not. Where the agents independently proposed Ej\'s reading, their evidence is attached as notes. Where Ej changes the same place differently, Ej\'s reading stands and the agents\' reading is given as a rdg with resp="#agents". Only where Ej keeps Pradhan\'s reading does an agents\' proposal enter the text (lem resp="#agents", rdg wit="#Ej" and wit="#Pr"). Those lemmata are given in the agents\' wording, which follows Pradhan\'s practice of not applying sandhi.</p>' + "\n" + "<p>Chapters 2–9. Pradhan's text with the agents' proposals as lemmata.</p>") if TEI_PRIV else (
  "<editorialDecl><p>Base text. Pradhan's edition (#Pr), as transcribed, with his page numbers as <gi>pb</gi>.</p>\n"
  "<p>Positive apparatus. Every <gi>app</gi> gives the reading adopted (<gi>lem</gi>) and Pradhan's reading (<gi>rdg</gi> wit=\"#Pr\"). Who proposed the adopted reading is given in <gi>lem</gi>/@source (earlier scholarship, see <gi>listBibl</gi>) and @resp=\"#agents\" (the agents' own proposals), and in <gi>note</gi> type=\"priority\" with page and note of each work, earliest first.</p>\n"
  "<p>Earlier scholarship. Every correction of Pradhan's text in the works of the listBibl was recorded, each page read twice by AI agents. Emendations stated by a scholar are adopted. Where the agents propose a different reading at the same place, theirs is adopted only if rated certain, and the other is given as <gi>rdg</gi>. Readings a scholar only suggests are given as <gi>app</gi> type=\"suggestion\" with Pradhan's reading as lemma. Ejima's readings in chapter 1 (Ejima 1989) were taken by comparing his text with Pradhan's. Differences of sandhi, orthography and punctuation between the two editions are not recorded.</p>\n"
  "<p>The agents' proposals. Adopted with their confidence in @cert.</p>")
T_LAY = '<p>Layout. Kārikās are marked as <gi>lg</gi> type="karika", located by matching the kārikā text of DharmaNexus (SA_T07_vakobhk). Paragraphs follow Ejima\'s text in chapter 1 and Pradhan\'s double daṇḍas in chapters 2–9. <gi>milestone</gi> unit="segment" marks the start of each DharmaNexus bhāṣya segment (SA_T07_vakobhau), which is how the Tibetan and Chinese translations are aligned.</p></editorialDecl>' if TEI_PRIV else '<p>Layout. Kārikās are marked as <gi>lg</gi> type="karika", located by matching the kārikā text of DharmaNexus (SA_T07_vakobhk). Paragraphs follow Ejima\'s text in chapter 1 and Pradhan\'s double daṇḍas in chapters 2–9. <gi>milestone</gi> unit="segment" marks the start of each DharmaNexus bhāṣya segment (SA_T07_vakobhau), which is how the Tibetan and Chinese translations are aligned.</p></editorialDecl>'.replace("Paragraphs follow Ejima's text in chapter 1 and Pradhan's double daṇḍas in chapters 2–9.", "Paragraphs follow Pradhan's double daṇḍas.")
tei = f'''<?xml version="1.0" encoding="UTF-8"?>
<?xml-model href="http://www.tei-c.org/release/xml/tei/custom/schema/relaxng/tei_all.rng" type="application/xml" schematypens="http://relaxng.org/ns/structure/1.0"?>
<TEI xmlns="http://www.tei-c.org/ns/1.0" xml:lang="sa-Latn">
<teiHeader>
<fileDesc>
{T_TITLE}
<author>Vasubandhu</author>
<respStmt xml:id="agents"><resp>proposals, evidence and arguments</resp><name>Claude agents (Anthropic), one per three Pradhan pages, working from the witnesses listed below; not yet reviewed by an editor</name></respStmt>
<respStmt xml:id="transcription"><resp>transcription of the base text</resp><name>OCR of the 1967 print (DharmaMitra)</name></respStmt>
</titleStmt>
<publicationStmt><p>Working draft, generated {today}. Not for citation.</p></publicationStmt>
<sourceDesc><listWit>
<witness xml:id="Pr">P. Pradhan (ed.), Abhidharmakośabhāṣyam of Vasubandhu, Patna 1967. Base text, as transcribed. Page numbers throughout are his.</witness>
{T_WEJ}
<witness xml:id="MS">Palm-leaf manuscript photographed by Rāhula Sāṅkṛtyāyana; read on the photographs, with an OCR (MITRA MoLE r12) as finding aid.</witness>
<witness xml:id="Tib">Tibetan translation of the Abhidharmakośabhāṣya, Derge Tengyur no. 4090, Chos mngon pa'i mdzod kyi bshad pa, mngon pa ku 26b1–khu 95a7 (Peking no. 5591), Esukhia's digital edition of the Derge Tengyur (DharmaNexus corpus). No other Tibetan text is used as a witness.</witness>
<witness xml:id="Xz">Xuanzang's Chinese translation, Taishō 1558, CBETA e-text as held at DharmaMitra.</witness>
<witness xml:id="Pm">Paramārtha's Chinese translation, Taishō 1559, CBETA e-text as held at DharmaMitra.</witness>
<witness xml:id="Sb">Saṅghabhadra, Abhidharmasamayapradīpikā, Taishō 1563, CBETA e-text as held at DharmaMitra.</witness>
<witness xml:id="Ya">Yaśomitra, Sphuṭārthā Abhidharmakośavyākhyā, ed. Wogihara.</witness>
</listWit>
<listBibl><head>Earlier proposals cited in the apparatus</head>
{"".join(f'<bibl xml:id="{prior.BIBL_ID[k]}">{X(v[2])}</bibl>' for k, v in prior.CITE.items() if k != "ch12_genten")}
</listBibl></sourceDesc>
</fileDesc>
<encodingDesc>
<variantEncoding method="parallel-segmentation" location="internal"/>
<p>Every <gi>app</gi> pairs Pradhan's reading (<gi>rdg</gi> wit="#Pr") with a proposed reading (<gi>lem</gi>); @cert gives the agent's confidence (high = certain, medium = probable, low = possible). <gi>witDetail</gi> records what each witness reads at the place, with crops of the manuscript photograph. <gi>choice</gi>/<gi>sic</gi>/<gi>corr</gi> marks places where our transcription departs from Pradhan's print. Orthographic variation, gemination and daṇḍa variants of the manuscript are not recorded.</p>
<p>Translations are cited from automatic sentence alignment (MITRA-parallel); Yaśomitra by DharmaNexus passage links.</p>
{T_DECL}
{T_LAY}
</encodingDesc>
</teiHeader>
<text><body>
{"".join(body)}
</body><back>
{"".join(back)}
</back></text>
</TEI>
'''
os.makedirs(f"{D}/edition", exist_ok=True)
open(f"{D}/edition/akbh_pradhan_apparatus.tei.xml", "w").write(tei)

# ---------- site data per chapter ----------
os.makedirs(f"{D}/site/data", exist_ok=True)
chap = collections.defaultdict(list); cur = 1
for it in stream:
    if it[0] == "pb": cur = chapter_of(it[1]); chap[cur].append({"pb": it[1]})
    elif it[0] == "vs": chap[cur].append({"vs": int(it[1])})
    elif it[0] == "br": chap[cur].append({"br": 1})
    elif it[0] == "seg": chap[cur].append({"seg": it[1]})
    elif it[0] == "text": chap[cur].append(it[1])
    elif it[0] == "app": chap[cur].append({"app": dict(app_json(it[1]), **({"ej": it[1]["ej_base"]} if "ej_base" in it[1] else {})), "base": it[2]})
    elif it[0] == "ej":
        e = it[1]
        chap[cur].append({"ej": {"id": e["id"], "page": e["page"], "lem": it[2], "pr": e["pr"], "conj": bool(e.get("only_agents")),
                                 "agents": [dict(app_json(ag["p"]), rel=ag["rel"]) for ag in e["agents"]]}, "base": e["pr"]})
    elif it[0] == "note": chap[cur].append({"note": app_json(it[1]), "base": it[2]})
    elif it[0] == "corr": chap[cur].append(it[1]["probably"])   # corrected transcription, plain text
# ---- which Tibetan text each quoted Tibetan reading comes from (the dossiers mixed several Derge texts) ----
TIBNAME = {"BO_T07_D4090": "D4090", "BO_T07_D4090-2": "D4090", "BO_T07_D4091": "D4091", "BO_T07_D4095": "D4095"}
TIBSEG = collections.defaultdict(list)
for r in json.load(open(f"{D}/parallels_all.json")):
    if r["work"] == "D4090":
        w = r["tgt_seg"][0].split(":")[0]
        for sn in r["src"]: TIBSEG[sn].append((TIBNAME.get(w, w.replace("BO_", "").split("_")[-1]), r["tgt"]))
def _tn(x): return re.sub(r"[^a-z']", "", x.lower().replace("_", " "))
def tib_source(reading, note, seg):
    cands = [c for k in range(seg - 4, seg + 5) for c in TIBSEG.get(k, [])] if seg is not None else []
    found = []
    for q in re.findall(r"[a-zA-Z' ]{6,}", (reading or "") + " | " + (note or "")):
        qq = _tn(q)
        if len(qq) < 8: continue
        for w, t in cands:
            if qq in _tn(t) and w not in found: found.append(w)
    named = re.findall(r"D ?(40\d\d)", (reading or "") + " " + (note or ""))
    for n in named:
        if "D" + n not in found: found.append("D" + n)
    return found
TST = collections.Counter()
for ch in chap:
    seg = None
    for x in chap[ch]:
        if not isinstance(x, dict): continue
        if "seg" in x: seg = x["seg"]; continue
        objs = [x.get("app"), x.get("note")] + [y for y in ((x.get("app") or {}).get("agents_alt") or [])]
        for a in objs:
            if not isinstance(a, dict): continue
            for w in a.get("wit", []):
                if w.get("sig") != "Tib": continue
                w["ed"] = tib_source(w.get("reading"), w.get("note"), seg)
                TST["D4090" if "D4090" in w["ed"] else ("other Tibetan text only: " + ",".join(w["ed"])) if w["ed"] else "not identified"] += 1
            # only the Tibetan Abhidharmakośabhāṣya (D4090) is a witness
            a["wit"] = [w for w in a.get("wit", []) if w.get("sig") != "Tib" or "D4090" in w.get("ed", [])]
            for w in a["wit"]:
                if w.get("sig") == "Tib": w["ed"] = ["D4090"]
print("Tibetan readings by source text:", dict(TST))

# parallels per chapter, keyed by the first bhāṣya segment of each alignment
PAR = collections.defaultdict(list)
for r in json.load(open(f"{D}/parallels_all.json")):
    if r["work"] == "D4090" and not r["tgt_seg"][0].startswith(("BO_T07_D4090:", "BO_T07_D4090-2:")): continue   # synoptic column: the Tibetan Abhidharmakośabhāṣya only
    if r["work"] in ("D4090", "T1558", "T1559"): PAR[r["src"][0]].append(r)
meta = []
for ch in range(1, 10):
    segs = [x["seg"] for x in chap[ch] if isinstance(x, dict) and "seg" in x]
    if segs:
        out, done = {}, set()
        nxt = segs[1:] + [segs[-1] + 40]
        for k, k2 in zip(segs, nxt):
            rows = {}
            for j in range(k, max(k + 1, k2)):
                for r in PAR.get(j, []):
                    key = (r["work"], tuple(r["tgt_seg"]))
                    if key in done: continue
                    done.add(key); rows.setdefault(r["work"], []).append(r["tgt"])
            if rows: out[k] = rows
        json.dump(out, open(f"{D}/site/data/par{ch}.json", "w"), ensure_ascii=False)
for ch in range(1, 10):
    items = chap[ch]
    json.dump({"ch": ch, "name": CH_NAME[ch - 1], "items": items}, open(f"{D}/site/data/ch{ch}.json", "w"), ensure_ascii=False)
    n = collections.Counter(x["app"]["conf"] for x in items if isinstance(x, dict) and "app" in x and "corr" not in x)
    pages = [x["pb"] for x in items if isinstance(x, dict) and "pb" in x]
    meta.append({"ch": ch, "name": CH_NAME[ch - 1], "pages": [pages[0], pages[-1]] if pages else [], "apps": dict(n),
                 "ej": sum(1 for x in items if isinstance(x, dict) and "ej" in x and not x["ej"]["conj"]),
                 "corr": sum(1 for x in items if isinstance(x, dict) and "corr" in x)})
json.dump({"chapters": meta, "unplaced": [dict(app_json(p), why="overlap" if p in clash else "notfound") for p in clash + unplaced],
           "built": today, "total": len(props)}, open(f"{D}/site/data/meta.json", "w"), ensure_ascii=False)
with open(f"{D}/edition/placement.tsv", "w") as f:
    f.write("id\tpage\tstatus\tscore\tpradhan\tproposed\n")
    for p in props:
        st = EJREL.get(p["id"]) or "placed" if p in apps else "transcription" if p in tfix else "overlap" if p in clash else "notfound"
        f.write(f"{p['id']}\t{p['page']}\t{st}\t{p.get('span', (0, 0, ''))[2]}\t{p.get('pradhan', '')}\t{p.get('proposed', '')}\n")
print(json.dumps(meta, ensure_ascii=False))
