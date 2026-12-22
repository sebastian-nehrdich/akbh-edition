"""Earlier scholarship on Pradhan's text: Hirakawa's corrigenda, the Japanese translations, Lee 2005.

load(G, PAGE_OFF, P)    -> groups: one per (place, reading), each with its list of credits
attach(groups, apps)   -> credits on agreeing agent proposals; pseudo-proposals for the rest
Positive apparatus: every reading in the text lists who proposed it before, earliest first.
"""
import json, glob, os, re, collections, sys
sys.path.insert(0, os.path.dirname(__file__))
from ejima_ch1 import fold, ortho
from rapidfuzz import fuzz

H = os.path.expanduser("~")
R = f"{H}/data/akbh-jp-emend/results"
CITE = {
    "hirakawa1973": ("Hirakawa 1973", 1973, "A. Hirakawa et al., Index to the Abhidharmakośabhāṣya (P. Pradhan Edition), Part One, Tokyo: Daizō Shuppan 1973, Corrigenda of the text"),
    "ch12_sakurabe1969": ("Sakurabe 1969", 1969, "H. Sakurabe, 倶舎論の研究 界・根品, Kyoto: Hōzōkan 1969"),
    "ch12_genten": ("Sakurabe 1969", 1969, "H. Sakurabe, 倶舎論の研究 界・根品, Kyoto: Hōzōkan 1969"),
    "ch3_sekenhon": ("Yamaguchi & Funahashi 1955", 1955, "S. Yamaguchi and I. Funahashi, 倶舎論の原典解明 世間品, Kyoto: Hōzōkan 1955"),
    "ch4_funahashi": ("Funahashi 1987", 1987, "I. Funahashi, 倶舎論の原典解明 業品, Kyoto: Hōzōkan 1987"),
    "ch5_odani_honjo": ("Odani & Honjō 2007", 2007, "N. Odani and Y. Honjō, 倶舎論の原典研究 随眠品, Tokyo: Daizō Shuppan 2007"),
    "ch6_sakurabe_odani": ("Sakurabe & Odani 1999", 1999, "H. Sakurabe and N. Odani, 倶舎論の原典解明 賢聖品, Kyoto: Hōzōkan 1999"),
    "ch78_sakurabe_odani_honjo": ("Sakurabe, Odani & Honjō 2004", 2004, "H. Sakurabe, N. Odani and Y. Honjō, 倶舎論の原典研究 智品・定品, Tokyo: Daizō Shuppan 2004"),
    "ch9_sakurabe1959": ("Sakurabe 1959", 1959, "H. Sakurabe, 破我品の研究, 大谷大學研究年報 12, 1959"),
    "kk_123": ("Fukuhara 1973", 1973, "R. Fukuhara (ed.), 阿毘達磨倶舎論本頌の研究 界品・根品・世間品, Kyoto: Nagata Bunshōdō 1973"),
    "kk_45": ("Fukuhara 1974", 1974, "R. Fukuhara (ed.), 阿毘達磨倶舎論本頌の研究 業品・随眠品, Kyoto: Nagata Bunshōdō 1974"),
    "ch9_murakami1993a": ("Murakami 1993a", 1993, "S. Murakami, 倶舎論破我品訳注 (1), 1993"),
    "ch9_murakami1993b": ("Murakami 1993b", 1993, "S. Murakami, 倶舎論破我品訳注 (2), 1993"),
    "ch2_nasu2007": ("Nasu 2007a", 2007, "Y. Nasu, 倶舎論根品心不相応行論 世親本論と諸注釈の和訳研究 (2), 2007"),
    "ch5_nasu2007": ("Nasu 2007b", 2007, "E. Nasu, 『倶舎論』とその諸注釈における作用をめぐる論争, 2007"),
    "ejima1989": ("Ejima 1989", 1989, "Y. Ejima (ed.), Abhidharmakośabhāṣya of Vasubandhu, Chapter I: Dhātunirdeśa, Tokyo: Sankibo 1989"),
    "nehrdich2026": ("Nehrdich 2026", 2026, "S. Nehrdich, edition of Abhidharmakośabhāṣya chapter 6, Pradhan pp. 327–335 (draft, 2026)"),
    "lee2005": ("Lee 2005", 2005, "J. Lee, Abhidharmakośabhāṣya of Vasubandhu, Chapter IX: Ātmavādapratiṣedha, with critical notes by Y. Ejima, Tokyo: Sankibo 2005"),
}
# full references as verified on the title pages (bench/bibliography.json)
_BIB = f"{os.path.expanduser('~')}/data/akbh-emend/bench/bibliography.json"
if os.path.exists(_BIB):
    for _b in json.load(open(_BIB)):
        if _b["tag"] in CITE and _b.get("full_ref"): CITE[_b["tag"]] = (CITE[_b["tag"]][0], CITE[_b["tag"]][1], _b["full_ref"])
BIBL_ID = {k: re.sub(r"[^A-Za-z0-9]", "", v[0]) for k, v in CITE.items()}

def _items():
    seen = set()
    for f in sorted(glob.glob(f"{R}/*.json")):
        if f.endswith(".audit.json"): continue
        a = f[:-5] + ".audit.json"
        use = a if os.path.exists(a) else f
        try: d = json.load(open(use))
        except Exception: continue
        tag = os.path.basename(f).rsplit("_", 1)[0]
        for it in d.get("items", []):
            if it.get("audit") == "removed" or it.get("target") == "uncertain": continue
            it = dict(it, tag=tag, file=os.path.basename(use)); yield it
    # S. Nehrdich's draft edition of ch. 6 (pp. 327-335): adopted readings go into the text with priority
    for it in json.load(open(f"{H}/data/akbh-emend/bench/nehrdich/ch6_draft.json")):
        yield {"tag": "nehrdich2026", "old": it["old"], "new": it["new"], "pradhan_page": it["pradhan_page"], "stance": it["stance"], "quote": it["quote"],
               "printed_page": "", "note": it["id"], "evidence": [], "kind": "replace", "priority": it["stance"] == "emends"}
    # Ejima 1989's own apparatus (ch. 1), OCRed and extracted in the first pass
    for f in sorted(glob.glob(f"{H}/data/akbh-pradhan-ocr/emend/ch1_ejima/*.json")):
        try: x = json.load(open(f))
        except Exception: continue
        for it in x if isinstance(x, list) else x.get("items", []) if isinstance(x, dict) else []:
            if not isinstance(it, dict) or not it.get("old") or not it.get("new") or it.get("target", "AKBh") != "AKBh": continue
            try: pg = int(str(it.get("pradhan_ref", "")).split(".")[0])
            except ValueError: pg = None
            yield {"tag": "ejima1989", "old": it["old"], "new": it["new"], "pradhan_page": pg, "stance": "emends", "quote": it.get("jp_quote", ""),
                   "printed_page": it.get("jp_page", ""), "note": it.get("note", ""), "evidence": it.get("evidence", []), "kind": it.get("kind", "replace")}
    for f in sorted(glob.glob(f"{H}/data/akbh-pradhan-ocr/emend/ch9_lee/*.json")):
        try: x = json.load(open(f))
        except Exception: continue
        for it in x if isinstance(x, list) else []:
            if not isinstance(it, dict) or not it.get("old") or not it.get("new"): continue
            k = (it.get("old"), it.get("new"))
            if k in seen: continue
            seen.add(k)
            pg = (it.get("pages") or [None])[0]
            yield {"tag": "lee2005", "old": it["old"], "new": it["new"], "pradhan_page": pg, "stance": "emends", "quote": it.get("jp_quote", ""),
                   "printed_page": it.get("jp_page", ""), "note": it.get("note", ""), "evidence": it.get("evidence", []), "kind": it.get("kind", "replace")}

def ref_of(it):
    pp = str(it.get("printed_page") or "").strip()
    n = str(it.get("note") or "").strip()
    if it["tag"] == "nehrdich2026": return f"draft edition, at Pradhan p. {it.get('pradhan_page')}"
    if it["tag"] == "hirakawa1973": return f"corrigenda to Pradhan {it.get('pradhan_page')}.{it.get('pradhan_line') or '?'}"
    s = f"p. {pp}" if pp else f"PDF p. {it.get('jp_page')}"
    if n and n not in ("text", "table", "corrigenda"): s += f", n. {n}"
    elif n in ("table", "corrigenda"): s += " (corrigenda)"
    return s

def load(G, PAGE_OFF, P, LOG=print):
    """locate every earlier correction in G; group identical changes at the same place"""
    raw, bad = [], collections.Counter()
    for it in _items():
        old, new = it.get("old") or "", it.get("new") or ""
        try: pg = int(it.get("pradhan_page"))
        except Exception: bad["no page"] += 1; continue
        if not old or old == new and not it.get("already"): bad["no change"] += 1; continue
        span = None
        for q in (pg, pg - 1, pg + 1, pg - 2, pg + 2):
            if q in P and P[q].count(old) >= 1:
                i = P[q].find(old); span = (PAGE_OFF[q] + i, PAGE_OFF[q] + i + len(old)); pg = q; break
        if not span: bad["old not in text"] += 1; continue
        if it["tag"] != "nehrdich2026" and ortho(fold(old)) == ortho(fold(new)) and re.sub(r"\s", "", old) == re.sub(r"\s", "", new): bad["same letters"] += 1; continue
        cite, year, full = CITE.get(it["tag"], (it["tag"], 9999, it["tag"]))
        raw.append({"span": span, "page": pg, "old": old, "new": new, "already": bool(it.get("already")),
                    "credit": {"tag": it["tag"], "cite": cite, "year": year, "ref": ref_of(it), "stance": it.get("stance", "emends"),
                               "quote": (it.get("quote") or "")[:400], "evidence": it.get("evidence", []), "comment": it.get("comment", "")}})
    LOG(f"earlier corrections located {len(raw)}, dropped {dict(bad)}")
    # group: same place and same resulting text
    raw.sort(key=lambda r: r["span"])
    groups = []
    for r in raw:
        for g in groups[-12:]:
            if g["span"][0] < r["span"][1] and r["span"][0] < g["span"][1] and same(G, g["span"], g["new"], r["span"], r["new"]):
                if all(c["cite"] != r["credit"]["cite"] for c in g["credits"]): g["credits"].append(r["credit"])
                break
        else: groups.append({"span": r["span"], "page": r["page"], "old": r["old"], "new": r["new"], "already": r["already"], "credits": [r["credit"]]})
    for g in groups: g["credits"].sort(key=lambda c: (c["year"], c["cite"]))
    return groups

def _apply(G, w0, w1, span, new): return G[w0:span[0]] + new + G[span[1]:w1]
def same(G, s1, n1, s2, n2):
    """do two edits of G produce the same text (orthography and spacing aside)?"""
    w0, w1 = min(s1[0], s2[0]), max(s1[1], s2[1])
    a, b = ortho(fold(_apply(G, w0, w1, s1, n1))), ortho(fold(_apply(G, w0, w1, s2, n2)))
    if a == b: return True
    base = ortho(fold(G[w0:w1]))
    return False   # credits must report exactly what a scholar reads: no fuzzy agreement

def top(g): return any(c.get("tag") == "nehrdich2026" and c["stance"] == "emends" for c in (g.get("credits") or g.get("prior") or []))
def emends(g): return any(c["stance"] == "emends" for c in g["credits"])

def attach(G, groups, apps, ch_of_page, LOG=print):
    """credits onto agreeing agent proposals. Returns (pseudo_apps for the text, apparatus-only notes, stats).
    Conflict at the same place: the agents' reading stays only if 'certain'; otherwise the earlier reading goes in."""
    st = collections.Counter(); pseudo, notes = [], []
    by_start = sorted(apps, key=lambda p: p["span"][0])
    starts = [p["span"][0] for p in by_start]
    import bisect
    drop = set()
    for k, g in enumerate(groups, 1):
        a, b = g["span"]
        i = bisect.bisect_left(starts, a - 400)
        over = [p for p in by_start[i:i + 60] if p["span"][0] < b and a < p["span"][1]]
        agree = [p for p in over if same(G, p["span"][:2], p.get("proposed", ""), g["span"], g["new"])]
        if agree:
            for p in agree: p.setdefault("prior", []).extend(c for c in g["credits"] if c["cite"] not in {x["cite"] for x in p.get("prior", [])})
            st["credited to agents' reading"] += 1; continue
        if g["already"]: st["already in our text, no entry"] += 1; continue
        gid = f"h{g['page']:03d}-{k:04d}"
        pa = {"id": gid, "page": g["page"], "pradhan": G[a:b], "proposed": g["new"], "confidence": "prior", "type": "earlier emendation",
              "rationale": "; ".join(f"{c['cite']}, {c['ref']}: {c['quote']}" for c in g["credits"]), "witnesses": {}, "crops": [],
              "src": "prior", "prior": g["credits"], "span": (a, b, 100), "print": ""}
        if not emends(g):
            pa["confidence"] = "prior-note"; notes.append(pa); st["suggestion only (apparatus)"] += 1; continue
        if over:
            certain = [] if top(g) else [p for p in over if p.get("confidence") == "certain"]
            if certain:
                for p in certain: p.setdefault("prior_alt", []).append({"reading": g["new"], "credits": g["credits"]})
                st["conflict: agents certain, earlier reading in apparatus"] += 1; continue
            for p in over: drop.add(p["id"]); pa.setdefault("agents_alt", []).append(p)
            st["conflict: earlier reading in text, agents in apparatus"] += 1
        else: st["earlier emendation into the text"] += 1
        pseudo.append(pa)
    # pseudo apps must not overlap each other
    pseudo.sort(key=lambda p: (p["span"][0], -(p["span"][1] - p["span"][0])))
    keep = []
    for p in pseudo:
        if keep and p["span"][0] < keep[-1]["span"][1] and top(p) and not top(keep[-1]):   # the editor's own reading wins
            q = keep.pop(); p.setdefault("prior_alt_other", []).append({"reading": q["proposed"], "credits": q["prior"]}); keep.append(p); st["overlapping earlier readings merged"] += 1; continue
        if keep and p["span"][0] < keep[-1]["span"][1]:
            keep[-1].setdefault("prior_alt_other", []).append({"reading": p["proposed"], "credits": p["prior"]}); st["overlapping earlier readings merged"] += 1; continue
        keep.append(p)
    LOG("earlier scholarship:", dict(st))
    return keep, notes, drop, st
