"""Compare a proposal with an independent OCR of Pradhan's 1967 print (Devanagari, pages1967full_flash38)."""
import os, re, unicodedata, functools
from indic_transliteration import sanscript
P = os.path.expanduser("~/data/akbh-pradhan-ocr/pages1967full_flash38")
LET = set("aāiīuūṛṝḷḹeokgcjṭḍtdpbyrlvśṣshṃṅñṇnmḥ")
def fold(s):
    s = unicodedata.normalize("NFC", s).lower()
    s = "".join(c for c in s if c in LET)
    s = re.sub(r"[ṃṅñṇnm]", "M", s).replace("ḥ", "")
    return s
@functools.lru_cache(None)
def page(n):
    f = f"{P}/p{n:03d}.txt"
    if not os.path.exists(f): return ""
    t = open(f).read().split("=== FOOTNOTES ===")[0]
    t = re.sub(r"[0-9०-९]+", " ", t)
    return fold(sanscript.transliterate(t, sanscript.DEVANAGARI, sanscript.IAST))
def check(pradhan, proposed, pg):
    a, b = fold(pradhan), fold(proposed)
    if a == b: return "same-letters"
    T = page(pg - 1)[-1500:] + page(pg) + page(pg + 1)[:1500]
    ha, hb = a in T, b in T
    if hb and not ha: return "print-has-proposed"
    if ha and not hb: return "print-has-pradhan"
    if ha and hb: return "both"
    return "neither"

# independent OCR of an unannotated copy of the 1967 print (DharmaNexus modern-japanese data)
@functools.lru_cache(None)
def _jp():
    t = open(os.path.expanduser("~/data/dharmanexus-modern-japanese/data/AKBh_Pradhan_1967.txt")).read()
    return fold(sanscript.transliterate(re.sub(r"[0-9०-९]+", " ", t), sanscript.DEVANAGARI, sanscript.IAST))
def jp_check(pradhan, proposed):
    a, b = fold(pradhan), fold(proposed)
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]: i += 1
    j = 0
    while j < min(len(a), len(b)) - i and a[-1 - j] == b[-1 - j]: j += 1
    ca, cb = a[max(0, i - 8):len(a) - j + 8], b[max(0, i - 8):len(b) - j + 8]
    J = _jp(); ha, hb = ca in J, cb in J
    return "proposed" if hb and not ha else "pradhan" if ha and not hb else "unknown"
