import json, os, re, unicodedata
H = os.path.expanduser("~")
P = {int(k): unicodedata.normalize("NFC", v) for k, v in json.load(open(f"{H}/data/akbh-pradhan-ocr/text1967/pages.json")).items()}
LET = set("aāiīuūṛṝḷḹeokgcjṭḍtdpbyrlvśṣshṃṅñṇnmḥ")
def fold_map(s):
    out, idx = [], []
    for i, c in enumerate(unicodedata.normalize("NFC", s).lower()):
        if c not in LET: continue
        if c in "ṃṅñṇnm": c = "M"
        if c == "ḥ": continue
        c = {"ś": "s", "ṣ": "s"}.get(c, c)
        out.append(c); idx.append(i)
    return "".join(out), idx
